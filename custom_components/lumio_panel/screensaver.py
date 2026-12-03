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
from pathlib import Path
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN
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
PANEL_ID = re.compile(r"[a-z0-9_-]{1,64}")
# BUG-1202-49: count-then-write must not interleave between two uploads.
_SAVE_LOCK = threading.Lock()
_PNG = b"\x89PNG\r\n\x1a\n"


class ImageError(Exception):
    """A C-019 upload code (unsupported_type, too_large, library_full, not_found)."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def store_root(hass: HomeAssistant) -> Path:
    return Path(hass.config.path(DOMAIN, "screensaver"))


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


def save(root: Path, panel_id: str, jpeg: bytes) -> str:
    """Store a normalized JPEG; the same picture keeps its id (and restarts grace)."""
    name = image_id(jpeg)
    path = image_path(root, panel_id, name)
    with _SAVE_LOCK:
        if path.is_file():
            path.touch()
            return name
        if len(_library(path.parent)) >= MAX_IMAGES:
            raise ImageError("library_full")
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".up-", suffix=".tmp")
        try:
            with os.fdopen(fd, "wb") as out:
                out.write(jpeg)
            os.replace(tmp, path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
    return name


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
            if path.stat().st_mtime > now - GRACE_S:
                continue
            path.unlink()
        except OSError:
            continue
        removed.append(path.name)
    return removed


def move_panel(root: Path, old_id: str, new_id: str) -> None:
    """A replaced panel (new Link id) keeps its library (BUG-1202-47)."""
    old, new = panel_dir(root, old_id), panel_dir(root, new_id)
    if old == new or not old.is_dir():
        return
    new.mkdir(parents=True, exist_ok=True)
    for path in _library(old):
        target = new / path.name
        if not target.exists():
            path.replace(target)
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


@callback
def async_track_cleanup(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """Clean the library whenever a new valid saver_config revision arrives."""
    coordinator = entry.runtime_data.coordinator
    seen: dict[str, Any] = {"revision": None}

    @callback
    def changed() -> None:
        config = coordinator.data.get("saver_config")
        # merge_state stores only valid configs, so absent or invalid means "keep".
        if not config or config["revision"] == seen["revision"] or not entry.unique_id:
            return
        seen["revision"] = config["revision"]
        hass.async_add_executor_job(
            cleanup, store_root(hass), entry.unique_id, image_ids(config)
        )

    entry.async_on_unload(coordinator.async_add_listener(changed))
