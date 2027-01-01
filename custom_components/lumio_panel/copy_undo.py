# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""What a panel looked like before the last copy (C-031), one step back for each panel.

Kept on disk with its pictures: Home Assistant may restart in the middle of a copy, and
the panel's own folder drops what it no longer names. Everything here touches the disk
and runs in the executor.
"""

import json
import logging
import shutil
from collections.abc import Collection, Mapping
from pathlib import Path
from typing import Any, TypedDict, cast

from homeassistant.core import HomeAssistant
from homeassistant.util.file import WriteError, write_utf8_file_atomic

from .const import DOMAIN
from .screensaver import panel_dir

_LOGGER = logging.getLogger(__name__)
# D-017 says 7 days in the description of undo_copy; change both together.
KEEP_DAYS = 7
_FILE = "point.json"


class Point(TypedDict):
    """The way back of one panel."""

    at: int  # seconds since 1970, when the copy began
    source: str  # the name of the panel it was copied from
    done: bool  # every part arrived; until then a new copy keeps `before`
    home_auto: bool  # the Home page in `before` was written by Home Assistant (C-044)
    size: int  # bytes of the state frame, which the panel could send then
    before: dict[str, dict[str, Any]]  # part -> its state
    after: dict[str, dict[str, Any] | None]  # parts sent; None: not known if it came


def store_root(hass: HomeAssistant) -> Path:
    return Path(hass.config.path(DOMAIN, "copy_undo"))


def load(root: Path, panel_id: str, now: float) -> Point | None:
    """The way back, None without one or when it is too old."""
    try:
        text = (panel_dir(root, panel_id) / _FILE).read_text("utf-8")
        point = json.loads(text)
        if point.keys() != Point.__annotations__.keys():
            return None
        return cast(Point, point) if now - point["at"] < KEEP_DAYS * 86400 else None
    except OSError, ValueError, AttributeError, TypeError:
        return None


def save(root: Path, panel_id: str, point: Point) -> None:
    """Raises OSError when it cannot be kept."""
    path = panel_dir(root, panel_id) / _FILE
    try:
        write_utf8_file_atomic(str(path), json.dumps(point), private=True)
    except WriteError as err:
        raise OSError(str(err)) from err


def create(
    root: Path,
    panel_id: str,
    point: Point,
    pictures: Mapping[str, tuple[Path, Collection[str]]],
) -> None:
    """Replace the way back. pictures: by library, where they are and which to keep.

    The older one goes only when the new one is complete.
    """
    folder, new = panel_dir(root, panel_id), root / f".{panel_id}"
    shutil.rmtree(new, ignore_errors=True)
    try:
        for kind, (source, names) in pictures.items():
            (new / kind).mkdir(parents=True)
            for name in names:
                if (source / name).is_file():
                    shutil.copyfile(source / name, new / kind / name)
        (new / _FILE).write_text(json.dumps(point), "utf-8")
        shutil.rmtree(folder, ignore_errors=True)
        new.rename(folder)
    except BaseException:
        shutil.rmtree(new, ignore_errors=True)
        raise


def drop(root: Path, panel_id: str) -> None:
    shutil.rmtree(panel_dir(root, panel_id), ignore_errors=True)


def sweep(root: Path, panel_ids: Collection[str], now: float) -> None:
    """Drop what is too old and what belongs to a panel that is gone or replaced."""
    if not root.is_dir():
        return
    for folder in root.iterdir():
        if folder.name not in panel_ids or load(root, folder.name, now) is None:
            shutil.rmtree(folder, ignore_errors=True)
            _LOGGER.debug("Dropped the undo point of a copy: %s", folder.name[-4:])
