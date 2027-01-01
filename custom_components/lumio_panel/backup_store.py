# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""The copies of how each panel is set up, on disk and as one file to take (C-060).

A copy holds what the panel gave (its settings, no password, PIN or token among them),
what Home Assistant knew about it then, and the names of the devices on it: another Home
Assistant may call the same devices otherwise. Copies outlive their panel, that is what
they are for. Everything here touches the disk and runs in the executor.
"""

import json
import logging
import re
import shutil
import threading
import zipfile
from collections.abc import Awaitable, Callable, Collection, Iterable, Mapping
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from typing import Any, NamedTuple, TypedDict, cast

from homeassistant.core import HomeAssistant
from homeassistant.util.file import WriteError, write_utf8_file_atomic
from homeassistant.util.hass_dict import HassKey

from . import saver_config, wallpaper
from .const import DOMAIN
from .protocol import ProtocolError, merge_state, valid_accent
from .screensaver import MAX_JPEG, PANEL_ID, image_id, panel_dir

_LOGGER = logging.getLogger(__name__)
FORMAT, VERSION = "lumio-backup", 1
SCHEMA = 1  # ConfigBackup.SCHEMA: how the panel writes its settings
AUTO, MANUAL, BEFORE = "auto", "manual", "before"
KINDS = (AUTO, MANUAL, BEFORE)
# What Home Assistant may hold of a panel's look, by its key in the panel's state.
STATES = ("layout_config", "saver_config", "wallpaper", "accent")

# How many copies of one panel stay: the newest, one a day, one a week, those asked for.
NEWEST, DAYS, WEEKS, ASKED = 3, 7, 4, 5
MAX_COPY = 1024 * 1024
MAX_STATE = 60 * 1024
MAX_COPIES = 64  # in one file
MAX_FILE = 64 * 1024 * 1024
_TEXT = 200  # characters of a name
_MANIFEST, _PICTURES = "lumio-backup.json", "pictures"
_PICTURE = re.compile(r"h-[0-9a-f]{16}\.jpg")
_ID = re.compile(r"[0-9]{1,10}")
_LOCK = threading.RLock()


class Copy(TypedDict):
    """One panel at one time."""

    at: int  # seconds since 1970; 0: not known
    kind: str
    imported: bool  # came in a file; never dropped by itself
    panel: dict[str, str | None]  # id, name, area, model, app
    backup: dict[str, Any]  # as the panel wrote it: {"schema", "prefs"}
    states: dict[str, dict[str, Any]]  # by STATES
    home_auto: bool  # the Home page in it was written by Home Assistant (C-044)
    size: int  # bytes of a state frame that was known to work
    # entity id -> name, area, device, unique (a hash, see backup_match.py)
    entities: dict[str, dict[str, str]]
    areas: dict[str, str]  # area id -> name


class Ref(NamedTuple):
    """Names a copy: the panel it is from and its file."""

    panel: str
    copy_id: str  # not "id": that is the number of a WebSocket message


class Exchange:
    """What goes on between a panel and its backup right now.

    The panel takes and gives its settings through http.BackupView, which asks here
    whether Home Assistant is the one who wanted that.
    """

    def __init__(self, taken: Callable[[str, str, Any], Awaitable[None]]) -> None:
        self.asked: dict[str, str] = {}  # panel id -> AUTO or BEFORE
        self.served: dict[str, bytes] = {}  # panel id -> in place of its last backup
        self.taken = taken  # (panel id, kind, the settings): keep a copy


EXCHANGE: HassKey[Exchange] = HassKey(f"{DOMAIN}_backup_exchange")


class FileError(Exception):
    """A file that is no backup of Lumio: not_a_backup, newer_version, too_large."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def store_root(hass: HomeAssistant) -> Path:
    return Path(hass.config.path(DOMAIN, "backup_copies"))


def pictures_dir(root: Path) -> Path:
    return root / f".{_PICTURES}"  # no panel id begins with a dot


def _path(root: Path, ref: Ref) -> Path | None:
    if not PANEL_ID.fullmatch(ref.panel) or not _ID.fullmatch(ref.copy_id):
        return None
    return panel_dir(root, ref.panel) / f"{ref.copy_id}.json"


def pictures_of(copy: Copy) -> set[str]:
    """The photos from Home Assistant this copy shows; those on the panel stay there."""
    found: set[str] = set()
    if saver := copy["states"].get("saver_config"):
        found |= saver_config.image_ids(saver)
    if paper := copy["states"].get("wallpaper"):
        found |= wallpaper.image_ids(paper)
    return {name for name in found if _PICTURE.fullmatch(name)}


def as_dict(raw: object) -> dict[str, Any]:
    """JSON that should be an object; its keys are always texts."""
    return raw if isinstance(raw, dict) else {}


def clean_states(raw: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Only what a panel could have reported; the rest is left out."""
    states: dict[str, dict[str, Any]] = {}
    for key in STATES:
        value = raw.get(key)
        if not isinstance(value, dict):
            continue
        try:
            if key == "saver_config":
                scene = value["background"]["scene"]
                states[key] = saver_config.validate(value, [scene])
            elif key == "accent":
                if valid_accent(value):
                    states[key] = value
            else:
                data = {"type": "state", "full": True, "data": {key: value}}
                states |= merge_state({}, data)
        except (ProtocolError, saver_config.SaverError, KeyError, TypeError) as err:
            _LOGGER.debug("Left %s out of a backup: %s", key, err)
    return states


def _texts(raw: object, keys: Iterable[str]) -> dict[str, str]:
    if not isinstance(raw, dict):
        return {}
    return {key: raw[key][:_TEXT] for key in keys if isinstance(raw.get(key), str)}


def parse(raw: object, *, imported: bool) -> Copy | None:
    """A copy read from disk or from a file somebody gave us; None if it is none."""
    if not isinstance(raw, dict):
        return None
    backup, at, panel = raw.get("backup"), raw.get("at"), raw.get("panel")
    if (
        not isinstance(backup, dict)
        or backup.get("schema") != SCHEMA
        or not isinstance(backup.get("prefs"), dict)
        or type(at) is not int
        or not 0 <= at < 2**32
        or not isinstance(panel, dict)
        or not isinstance(panel.get("id"), str)
        or not PANEL_ID.fullmatch(panel["id"])
    ):
        return None
    kind, size = raw.get("kind"), raw.get("size")
    return Copy(
        at=at,
        kind=kind if kind in KINDS else AUTO,
        imported=imported or raw.get("imported") is True,
        panel={
            "name": None,
            "area": None,
            "model": None,
            "app": None,
            **_texts(panel, ("id", "name", "area", "model", "app")),
        },
        backup={"schema": SCHEMA, "prefs": backup["prefs"]},
        states=clean_states({**states_of(backup), **as_dict(raw.get("states"))}),
        home_auto=raw.get("home_auto") is True,
        # A file may say anything; the panel drops the Link over 64 KiB.
        size=min(size, MAX_STATE) if type(size) is int else 0,
        entities={
            key[:_TEXT]: _texts(value, ("name", "area", "device", "unique"))
            for key, value in as_dict(raw.get("entities")).items()
        },
        areas={
            key[:_TEXT]: value[:_TEXT]
            for key, value in as_dict(raw.get("areas")).items()
            if isinstance(value, str)
        },
    )


def load(root: Path, ref: Ref) -> Copy | None:
    path = _path(root, ref)
    try:
        if path is None or path.stat().st_size > MAX_COPY:
            return None
        return parse(json.loads(path.read_bytes()), imported=False)
    except OSError, ValueError, RecursionError:
        return None


def refs(root: Path, panel_id: str) -> list[Ref]:
    """The copies of one panel, the newest first."""
    folder = panel_dir(root, panel_id)
    if not folder.is_dir():
        return []
    ids = [path.stem for path in folder.glob("*.json") if _ID.fullmatch(path.stem)]
    return [Ref(panel_id, name) for name in sorted(ids, key=int, reverse=True)]


def every(root: Path) -> list[tuple[Ref, Copy]]:
    """All copies that can be read, the newest first."""
    if not root.is_dir():
        return []
    found = [
        (ref, copy)
        for folder in root.iterdir()
        if folder.is_dir() and PANEL_ID.fullmatch(folder.name)
        for ref in refs(root, folder.name)
        if (copy := load(root, ref))
    ]
    return sorted(found, key=lambda item: item[1]["at"], reverse=True)


def newest(
    root: Path, panel_id: str, *, settled: bool = False
) -> tuple[Ref, Copy] | None:
    """settled: how the panel was used, not what it was in between two restores."""
    spare = None
    for ref in refs(root, panel_id):
        if copy := load(root, ref):
            if not settled or copy["kind"] != BEFORE:
                return ref, copy
            spare = spare or (ref, copy)
    return spare


def _look(copy: Copy) -> tuple[Any, ...]:
    """What makes two copies different: not the revisions, which only count."""
    states = {
        key: {k: v for k, v in value.items() if k != "revision"}
        for key, value in copy["states"].items()
    }
    prefs = {k: v for k, v in copy["backup"]["prefs"].items() if k not in STATES}
    return prefs, states, copy["home_auto"]


def save(root: Path, copy: Copy, pictures: Collection[Path] = ()) -> Ref:
    """Keep a copy and the pictures it shows, from any of these folders.

    The same look as the newest copy only gets the newer time. Raises OSError.
    """
    panel_id = cast(str, copy["panel"]["id"])
    with _LOCK:
        last = newest(root, panel_id)
        folder = panel_dir(root, panel_id)
        name = copy["at"]
        while (folder / f"{name}.json").exists():
            if (there := load(root, Ref(panel_id, str(name)))) == copy:
                return Ref(panel_id, str(name))  # the same file brought in again
            if there is None:
                break
            name += 1
        folder.mkdir(parents=True, exist_ok=True)
        shelf = pictures_dir(root)
        for picture in pictures_of(copy):
            places = (folder / picture for folder in pictures)
            source = next((path for path in places if path.is_file()), None)
            if source and not (shelf / picture).is_file():
                shelf.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, shelf / f".{picture}")
                (shelf / f".{picture}").replace(shelf / picture)
        again = (
            last is not None
            and not copy["imported"]
            and not last[1]["imported"]
            and last[1]["at"] <= copy["at"]
            and _look(last[1]) == _look(copy)
        )
        if again and last:  # what somebody asked for stays asked for
            kinds = (last[1]["kind"], copy["kind"])
            kind = next(kind for kind in (MANUAL, AUTO, BEFORE) if kind in kinds)
            copy = {**copy, "kind": kind}
        text = json.dumps(copy, ensure_ascii=False, separators=(",", ":"))
        try:
            write_utf8_file_atomic(str(folder / f"{name}.json"), text, private=True)
        except WriteError as err:
            raise OSError(str(err)) from err
        ref = Ref(panel_id, str(name))
        if again and last:
            (folder / f"{last[0].copy_id}.json").unlink(missing_ok=True)
        if not copy["imported"]:
            prune(root, panel_id)
        return ref


def _kept(copies: list[tuple[Ref, Copy]]) -> set[Ref]:
    """Of the copies of one panel, newest first, those worth their place."""
    own = [(ref, copy) for ref, copy in copies if not copy["imported"]]
    keep = {ref for ref, copy in copies if copy["imported"]}
    keep |= {ref for ref, _ in own[:NEWEST]}
    keep |= set([ref for ref, copy in own if copy["kind"] == MANUAL][:ASKED])
    for most, span in ((DAYS, "%Y-%j"), (WEEKS, "%G-%V")):
        seen: set[str] = set()
        for ref, copy in own:
            when = datetime.fromtimestamp(copy["at"], UTC).strftime(span)
            if when not in seen and len(seen) < most:
                seen.add(when)
                keep.add(ref)
    return keep


def prune(root: Path, panel_id: str) -> None:
    """Drop the copies of a panel that newer ones stand in for."""
    copies = [(ref, copy) for ref in refs(root, panel_id) if (copy := load(root, ref))]
    keep = _kept(copies)
    for ref, _ in copies:
        if ref not in keep:
            delete(root, ref)


def delete(root: Path, ref: Ref) -> bool:
    path = _path(root, ref)
    with _LOCK:
        if path is None or not path.is_file():
            return False
        path.unlink()
        if not refs(root, ref.panel):
            shutil.rmtree(path.parent, ignore_errors=True)
    return True


def sweep(root: Path) -> None:
    """Drop the pictures no copy shows any more."""
    shelf = pictures_dir(root)
    with _LOCK:
        if not shelf.is_dir():
            return
        used: set[str] = set()
        for folder in root.iterdir():
            if folder.is_dir() and PANEL_ID.fullmatch(folder.name):
                for ref in refs(root, folder.name):
                    if (copy := load(root, ref)) is None:
                        return  # what it shows is not known: nothing may go
                    used |= pictures_of(copy)
        for path in shelf.iterdir():
            if path.name not in used:
                path.unlink(missing_ok=True)


def move(root: Path, old_id: str, new_id: str) -> None:
    """A replaced panel (new Link id) keeps its copies. A disk error only loses them."""
    try:
        old, new = panel_dir(root, old_id), panel_dir(root, new_id)
        with _LOCK:
            if old == new or not old.is_dir():
                return
            new.mkdir(parents=True, exist_ok=True)
            for path in old.glob("*.json"):
                if not (new / path.name).exists():
                    path.replace(new / path.name)
            shutil.rmtree(old, ignore_errors=True)
    except OSError as err:
        _LOGGER.warning("The copies of the replaced panel did not move: %s", err)


# ---- one file to take along ----


def pack(root: Path, which: Collection[Ref]) -> bytes:
    """These copies and their pictures as one file. Raises FileError, OSError."""
    copies = [copy for ref in which if (copy := load(root, ref))]
    if not copies:
        raise FileError("not_found")
    out, size = BytesIO(), 0
    manifest = {
        "format": FORMAT,
        "version": VERSION,
        "copies": [{**copy, "imported": False} for copy in copies],
    }
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as file:
        file.writestr(_MANIFEST, json.dumps(manifest, ensure_ascii=False))
        for name in sorted(set().union(*(pictures_of(copy) for copy in copies))):
            path = pictures_dir(root) / name
            if path.is_file():
                data = path.read_bytes()
                if (size := size + len(data)) > MAX_FILE - MAX_COPIES * MAX_COPY // 2:
                    raise FileError("too_large")
                file.writestr(f"{_PICTURES}/{name}", data, zipfile.ZIP_STORED)
    return out.getvalue()


def _read(file: zipfile.ZipFile, name: str, limit: int) -> bytes:
    """At most `limit` bytes, whatever the file says about itself."""
    with file.open(name) as entry:
        data = entry.read(limit + 1)
    if len(data) > limit:
        raise FileError("too_large")
    return data


def unpack(root: Path, data: bytes) -> list[Ref]:
    """Keep the copies of a file somebody brought. Raises FileError, OSError."""
    try:
        with zipfile.ZipFile(BytesIO(data)) as file:
            manifest = json.loads(_read(file, _MANIFEST, MAX_COPIES * MAX_COPY // 2))
            if not isinstance(manifest, dict) or manifest.get("format") != FORMAT:
                raise FileError("not_a_backup")
            if manifest.get("version") != VERSION:
                raise FileError("newer_version")
            raw = manifest.get("copies")
            copies = [
                copy
                for item in (raw if isinstance(raw, list) else [])[:MAX_COPIES]
                if (copy := parse(item, imported=True))
            ]
            if not copies:
                raise FileError("not_a_backup")
            names = set(file.namelist())
            shelf = pictures_dir(root)
            for name in set().union(*(pictures_of(copy) for copy in copies)):
                if f"{_PICTURES}/{name}" not in names or (shelf / name).is_file():
                    continue
                picture = _read(file, f"{_PICTURES}/{name}", MAX_JPEG)
                # Its name is its hash, so nothing but the picture itself passes.
                if picture[:3] == b"\xff\xd8\xff" and image_id(picture) == name:
                    shelf.mkdir(parents=True, exist_ok=True)
                    (shelf / name).write_bytes(picture)
    except (
        zipfile.BadZipFile,
        zipfile.LargeZipFile,
        KeyError,
        ValueError,
        RecursionError,
        NotImplementedError,
        RuntimeError,  # an encrypted file
    ) as err:
        raise FileError("not_a_backup") from err
    return [save(root, copy) for copy in copies]


def adopt_old(
    root: Path,
    folder: Path,
    panels: Mapping[str, Mapping[str, str | None]],
    saved_at: Callable[[str], int | None],
) -> None:
    """The backups of before C-060, one file for each panel, join the copies once."""
    for path in folder.glob("*.json") if folder.is_dir() else ():
        panel_id = path.stem
        if not PANEL_ID.fullmatch(panel_id) or refs(root, panel_id):
            continue  # also leaves out <id>.previous and <id>.times
        try:
            backup = as_dict(json.loads(path.read_bytes()))
            about = panels.get(panel_id, {})
            raw = {
                "at": saved_at(panel_id) or 0,
                "kind": MANUAL,
                "panel": {**about, "id": panel_id},
                "backup": backup,
            }
            if copy := parse(raw, imported=False):
                save(root, copy)
        except (OSError, ValueError, RecursionError) as err:
            _LOGGER.debug("An old backup did not join the copies: %s", err)


def states_of(backup: Mapping[str, Any]) -> dict[str, Any]:
    """The look in the settings themselves, where Home Assistant saw no state."""
    found = {}
    for key in ("layout_config", "saver_config"):
        try:
            found[key] = json.loads(as_dict(backup.get("prefs"))[key])
        except KeyError, TypeError, ValueError, RecursionError:
            continue
    return found
