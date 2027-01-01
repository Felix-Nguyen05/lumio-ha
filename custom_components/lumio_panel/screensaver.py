# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""HA-side screensaver image library per panel (PLAN-052, contract C-019 §4).

Everything that touches disk or Pillow runs in the executor.
"""

import hashlib
import io
import logging
import os
import re
import shutil
import struct
import tempfile
import threading
import time
from collections.abc import Callable, Iterable, Mapping
from collections.abc import Set as AbstractSet
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple

from homeassistant.core import HomeAssistant, callback

from . import wallpaper
from .client import LinkCommandError
from .const import DOMAIN, PICTURES_SEEN, PICTURES_WAITING
from .protocol import CAP_SAVER_CLOCK
from .saver_config import IMAGE_ID, MAX_IMAGES, image_ids

if TYPE_CHECKING:
    from .coordinator import LumioConfigEntry

_LOGGER = logging.getLogger(__name__)
MAX_UPLOAD = 15 * 1024 * 1024
MAX_PIXELS = 40_000_000
MAX_JPEG = 600 * 1024
FRAME = (1280, 720)
QUALITIES = (85, 70)
GRACE_S = 600  # an upload may reach saver_config this long after the POST
SEND_TRIES = 3  # connections on which a new panel may leave us without an answer
PANEL_ID = re.compile(r"[a-z0-9_-]{1,64}")
# BUG-1202-49, 52: count-then-write, and cleanup's look-then-delete, must not
# interleave with another upload.
_SAVE_LOCK = threading.Lock()
_PNG = b"\x89PNG\r\n\x1a\n"


class ImageError(Exception):
    """A C-019 upload code (unsupported_type, too_large, library_full, not_found)."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def store_root(hass: HomeAssistant) -> Path:
    return Path(hass.config.path(DOMAIN, "screensaver"))


class Library(NamedTuple):
    """One kind of pictures: their folder and the panel settings that name them."""

    root: Callable[[HomeAssistant], Path]
    ids: Callable[[dict[str, Any]], set[str]]
    untouched: Callable[[dict[str, Any]], bool]  # nobody chose anything yet
    command: str


LIBRARIES = {  # by the key in the panel's state
    "saver_config": Library(
        store_root,
        image_ids,
        lambda config: config["revision"] == 0,
        "set_saver_config",
    ),
    "wallpaper": Library(
        wallpaper.store_root,
        wallpaper.image_ids,
        wallpaper.untouched,
        wallpaper.COMMAND,
    ),
}


def panel_dir(root: Path, panel_id: str) -> Path:
    """The panel's folder; ids are checked before any path is built."""
    if not isinstance(panel_id, str) or not PANEL_ID.fullmatch(panel_id):
        raise ImageError("not_found")
    folder = root / panel_id
    if not folder.resolve().is_relative_to(root.resolve()):
        raise ImageError("not_found")
    return folder


def image_path(root: Path, panel_id: str, image_id: str) -> Path:
    if (
        not isinstance(image_id, str)
        or not IMAGE_ID.fullmatch(image_id)
        or not image_id.startswith("h-")
    ):
        raise ImageError("not_found")
    folder = panel_dir(root, panel_id)
    path = folder / image_id
    if not path.resolve().is_relative_to(folder.resolve()):
        raise ImageError("not_found")
    return path


def _kind(data: bytes) -> str:
    """Trust the first bytes only, never the name or Content-Type."""
    if data[:3] == b"\xff\xd8\xff":
        return "JPEG"
    if data[:8] == _PNG:
        return "PNG"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        from PIL import features  # noqa: PLC0415

        # HAOS wheels may lack WebP (research/saver-custom.md): refuse, not crash.
        if features.check("webp"):
            return "WEBP"
    raise ImageError("unsupported_type")


def normalize(data: bytes) -> bytes:
    """JPEG q85 (q70 fallback) within 1280x720, EXIF-rotated, no metadata."""
    if len(data) > MAX_UPLOAD:
        raise ImageError("too_large")
    kind = _kind(data)
    from PIL import Image, ImageOps, UnidentifiedImageError  # noqa: PLC0415

    # Pillow raises in Image.open past 2x MAX_IMAGE_PIXELS and only warns past 1x.
    # Refusing anything past 1x here has the same effect as warning-as-error
    # without a process-wide warnings filter (not thread-safe, BUG-1202-50).
    limit = min(MAX_PIXELS, Image.MAX_IMAGE_PIXELS or MAX_PIXELS)
    try:
        with Image.open(io.BytesIO(data), formats=[kind]) as source:
            width, height = source.size  # header only, nothing decoded yet
            if width * height > limit:
                raise ImageError("too_large")
            image = ImageOps.exif_transpose(source)
            if image.mode in ("RGBA", "LA", "P"):
                image = image.convert("RGBA")
                flat = Image.new("RGB", image.size)
                flat.paste(image, mask=image.getchannel("A"))
                image = flat
            else:
                image = image.convert("RGB")
            image.thumbnail(FRAME, Image.Resampling.LANCZOS)
    except Image.DecompressionBombError:
        raise ImageError("too_large") from None
    # struct.error: a broken EXIF block (BUG-1202-46).
    except UnidentifiedImageError, OSError, SyntaxError, ValueError, struct.error:
        raise ImageError("unsupported_type") from None
    image.info.clear()  # no JPEG comment or other metadata survives (BUG-1202-48)
    for quality in QUALITIES:
        out = io.BytesIO()
        image.save(out, "JPEG", quality=quality, optimize=True)
        if out.tell() <= MAX_JPEG:
            return out.getvalue()
    raise ImageError("too_large")


def image_id(jpeg: bytes) -> str:
    return f"h-{hashlib.sha256(jpeg).hexdigest()[:16]}.jpg"


def _library(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []
    return [p for p in folder.iterdir() if p.is_file() and IMAGE_ID.fullmatch(p.name)]


def save(
    root: Path, panel_id: str, jpeg: bytes, spare: AbstractSet[str] = frozenset()
) -> str:
    """Store a normalized JPEG; the same picture keeps its id (and restarts grace).

    `spare` pictures are only kept for a restore and do not fill the library.
    """
    name = image_id(jpeg)
    path = image_path(root, panel_id, name)
    with _SAVE_LOCK:
        if path.is_file():
            path.touch()
            return name
        if sum(p.name not in spare for p in _library(path.parent)) >= MAX_IMAGES:
            raise ImageError("library_full")
        _store(path, jpeg)
    return name


def _store(path: Path, jpeg: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".up-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(jpeg)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def sizes(folder: Path) -> dict[str, int]:
    """The pictures in a folder and their bytes."""
    return {path.name: path.stat().st_size for path in _library(folder)}


def adopt(root: Path, panel_id: str, source: Path, names: Iterable[str]) -> None:
    """Give a panel the pictures of another folder, and each the upload grace again.

    One full library may take the place of another (C-031), so nothing is counted here:
    the old files go at the next cleanup.
    """
    for name in names:
        path = image_path(root, panel_id, name)
        with _SAVE_LOCK:
            if path.is_file():
                path.touch()
            elif (source / name).is_file():
                _store(path, (source / name).read_bytes())


def _make_room(hass: HomeAssistant, entry: LumioConfigEntry, kind: str) -> set[str]:
    """Pictures that a backup or a replaced panel names, but not this panel now.

    Drops those that nothing names: a newer backup may have been the last to go.
    """
    runtime = getattr(entry, "runtime_data", None)
    state = runtime.coordinator.data.get(kind) if runtime else None
    if not state or not entry.unique_id:
        return set()  # what the panel shows is not known: they all count
    from .http import backup_images  # noqa: PLC0415 -- http imports this module

    library = LIBRARIES[kind]
    used = library.ids(state)
    names: set[str] = set()
    if waits := entry.data.get(PICTURES_WAITING, {}).get(kind):
        names = library.ids(waits["config"])
    try:
        names |= backup_images(hass, entry.unique_id)
    except OSError:
        return names - used  # what it names is not known: nothing may go
    if runtime.coordinator.available:
        cleanup(library.root(hass), entry.unique_id, used | names)
    return names - used


def add(hass: HomeAssistant, entry: LumioConfigEntry, kind: str, data: bytes) -> str:
    """Check, shrink and store a picture for one panel."""
    root = LIBRARIES[kind].root(hass)
    assert entry.unique_id is not None  # the callers looked the panel up by it
    return save(root, entry.unique_id, normalize(data), _make_room(hass, entry, kind))


def read(root: Path, panel_id: str, name: str) -> bytes:
    try:
        return image_path(root, panel_id, name).read_bytes()
    except OSError:
        raise ImageError("not_found") from None


def delete(root: Path, panel_id: str, name: str) -> None:
    try:
        image_path(root, panel_id, name).unlink()
    except OSError:
        raise ImageError("not_found") from None


def cleanup(
    root: Path, panel_id: str, keep: set[str], now: float | None = None
) -> list[str]:
    """Drop `h-` files the config no longer names, once past the upload grace."""
    now = time.time() if now is None else now
    removed: list[str] = []
    for path in _library(panel_dir(root, panel_id)):
        if path.name in keep:
            continue
        try:
            with _SAVE_LOCK:
                if path.stat().st_mtime > now - GRACE_S:
                    continue
                path.unlink()
        except OSError:
            continue
        removed.append(path.name)
    return removed


def move_panel(root: Path, old_id: str, new_id: str) -> None:
    """A replaced panel (new Link id) keeps its library (BUG-1202-47).

    Never raises for a disk error: the panel is paired already.
    """
    old, new = panel_dir(root, old_id), panel_dir(root, new_id)
    failed: OSError | None = None
    try:
        if old == new or not old.is_dir():
            return
        new.mkdir(parents=True, exist_ok=True)
        for path in _library(old):
            try:
                if not (new / path.name).exists():
                    path.replace(new / path.name)
            except OSError as err:
                failed = err  # the others may still go
    except OSError as err:
        failed = err
    if failed:  # what is left stays in the old folder
        _LOGGER.warning("The replaced panel's pictures did not all move: %s", failed)
        return
    shutil.rmtree(old, ignore_errors=True)


def remove_panel(root: Path, panel_id: str) -> None:
    shutil.rmtree(panel_dir(root, panel_id), ignore_errors=True)


def read_media(path: Path, media_dirs: list[str]) -> bytes:
    """A local media file, only inside a configured media dir (symlinks resolved)."""
    target = path.resolve()
    if not any(target.is_relative_to(Path(d).resolve()) for d in media_dirs):
        raise ImageError("not_found")
    try:
        if not target.is_file():
            raise ImageError("not_found")
        if target.stat().st_size > MAX_UPLOAD:
            raise ImageError("too_large")
        return target.read_bytes()
    except OSError:
        raise ImageError("not_found") from None


def waiting(data: Mapping[str, Any]) -> dict[str, Any]:
    """What the panel that takes over this entry gets back, from the entry's data."""
    last = {k: v["config"] for k, v in data.get(PICTURES_WAITING, {}).items()}
    last |= data.get(PICTURES_SEEN, {})
    return {k: {"config": v, "tries": SEND_TRIES} for k, v in last.items()}


def _patch(
    kind: str, old: dict[str, Any], data: dict[str, Any], caps: AbstractSet[str]
) -> dict[str, Any]:
    """The replaced panel's settings as a change to the new one's state `data`."""
    if kind == "wallpaper":
        return old
    now, background = data[kind], dict(old["background"])
    if background["scene"] not in data.get("screensaver_themes", ()):
        background["scene"] = now["background"]["scene"]
    # The panel's own `d-` photos went with the flash. An `h-` one is always left.
    images = [i for i in background["images"] if i.startswith("h-")]
    if background["image"] not in images:
        background["image"] = images[0] if background["type"] == "image" else None
    patch = {k: v for k, v in old.items() if k not in ("version", "preset")}
    patch["revision"] = now["revision"]
    patch["background"] = {**background, "images": images}
    if CAP_SAVER_CLOCK not in caps:
        patch.pop("clock", None)
    return patch


def _clean(hass: HomeAssistant, panel_id: str, kind: str, keep: set[str]) -> None:
    from .http import backup_images  # noqa: PLC0415 -- http imports this module

    try:
        keep = keep | backup_images(hass, panel_id)
    except OSError as err:
        _LOGGER.warning("Kept all pictures, a settings backup is unreadable: %s", err)
        return
    cleanup(LIBRARIES[kind].root(hass), panel_id, keep)


@callback
def async_track_pictures(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """Clean both libraries, and give a re-flashed panel its settings back (H-357).

    The new panel names no picture. What the replaced one showed last waits in the
    entry's data, over a restart too, and goes out once while nothing was chosen.
    """
    client, coordinator = entry.runtime_data.client, entry.runtime_data.coordinator
    cleaned: dict[str, Any] = {}
    tried: set[str] = set()  # on this connection

    @callback
    def put(key: str, kind: str, value: dict[str, Any] | None) -> None:
        known = entry.data.get(key, {})
        kinds = {k: v for k, v in {**known, kind: value}.items() if v is not None}
        if kinds != known:
            hass.config_entries.async_update_entry(
                entry, data={**entry.data, key: kinds}
            )

    async def send(kind: str, config: dict[str, Any]) -> None:
        patch = _patch(kind, config, coordinator.data, coordinator.hello.caps)
        try:
            await client.command(LIBRARIES[kind].command, {"config": patch})
        except LinkCommandError as err:
            if err.code in ("disconnected", "timeout"):
                return  # no answer: the next connection tries again
            _LOGGER.warning("The new panel refused the old %s: %s", kind, err.code)
            put(PICTURES_WAITING, kind, None)
        else:
            if kind in entry.data[PICTURES_WAITING]:
                # Never again, but keep the pictures until the panel names them.
                put(PICTURES_WAITING, kind, {"config": config, "tries": 0})

    @callback
    def changed() -> None:
        if not coordinator.available:
            tried.clear()
            return
        for kind, library in LIBRARIES.items():
            state = coordinator.data.get(kind)
            # merge_state stores only valid ones, so absent or invalid means "keep".
            if not state or not entry.unique_id:
                continue
            waits, sending = entry.data.get(PICTURES_WAITING, {}).get(kind), False
            if waits and not library.untouched(state):
                waits = None  # it has them, or its owner chose something else
            elif waits and kind not in tried:
                tried.add(kind)
                sending = waits["tries"] > 0
                waits = {**waits, "tries": waits["tries"] - 1} if sending else None
                if not sending:
                    _LOGGER.warning(
                        "The new panel did not take the old %s; it is not sent again",
                        kind,
                    )
            put(PICTURES_WAITING, kind, waits)
            if waits and sending:  # counted first: it may answer at once
                entry.async_create_background_task(
                    hass,
                    send(kind, waits["config"]),
                    f"Lumio {kind} of the replaced panel",
                )
            names = library.ids(state)
            worth = kind == "wallpaper" or any(i.startswith("h-") for i in names)
            put(
                PICTURES_SEEN,
                kind,
                state if worth and not library.untouched(state) else None,
            )
            keep = names | (library.ids(waits["config"]) if waits else set())
            if cleaned.get(kind) != (state, keep):
                cleaned[kind] = state, keep
                hass.async_add_executor_job(_clean, hass, entry.unique_id, kind, keep)

    entry.async_on_unload(coordinator.async_add_listener(changed))
    changed()
