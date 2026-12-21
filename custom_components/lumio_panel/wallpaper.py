# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Home screen wallpaper (LM-2612-0304, FB-C): cap/state `wallpaper`.

Command `set_wallpaper` sends a patch.

The panel is the source of truth; HA sends patches. Photos use the screensaver
image rules (`screensaver.py`) in their own folder, served by the wallpaper view.
Per-page or day/night wallpapers: an automation changes the type select.
"""

from pathlib import Path
from typing import TYPE_CHECKING, Any

from .const import DOMAIN
from .saver_config import IMAGE_ID

if TYPE_CHECKING:
    # protocol.py imports this module and must load without Home Assistant.
    from homeassistant.core import HomeAssistant

    from .coordinator import LumioConfigEntry

CAP_WALLPAPER = "wallpaper"
COMMAND = "set_wallpaper"
TYPES = ("default", "color", "image", "album", "saver")
MAX_BLUR = 20
MAX_DIM = 80
MAX_IMAGES = 24
KEYS = frozenset({"type", "color", "image", "images", "blur", "dim"})


def store_root(hass: HomeAssistant) -> Path:
    return Path(hass.config.path(DOMAIN, "wallpaper"))


def _hex(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 7  # noqa: PLR2004
        and value[0] == "#"
        and all(c in "0123456789abcdefABCDEF" for c in value[1:])
    )


def _ha_image(value: object) -> bool:
    return (
        isinstance(value, str)
        and IMAGE_ID.fullmatch(value) is not None
        and value.startswith("h-")
    )


def _level(value: object, maximum: int) -> bool:
    return type(value) is int and 0 <= value <= maximum


def check_patch(patch: object) -> bool:
    """Value checks of the keys present (the panel checks the merged result)."""
    if not isinstance(patch, dict) or patch.keys() - KEYS:
        return False
    images = patch.get("images", [])
    return (
        patch.get("type", "default") in TYPES
        and _hex(patch.get("color", "#000000"))
        and (patch.get("image") is None or _ha_image(patch["image"]))
        and isinstance(images, list)
        and len(images) <= MAX_IMAGES
        and all(_ha_image(i) for i in images)
        and len(set(images)) == len(images)
        and _level(patch.get("blur", 0), MAX_BLUR)
        and _level(patch.get("dim", 0), MAX_DIM)
    )


def valid(state: object) -> bool:
    """The panel's state object: exactly the six keys, consistent type."""
    return (
        isinstance(state, dict)
        and state.keys() == KEYS
        and check_patch(state)
        and not (state["type"] == "image" and state["image"] is None)
        and not (state["type"] == "album" and not state["images"])
    )


def image_ids(state: dict[str, Any]) -> set[str]:
    ids = set(state["images"])
    if state["image"]:
        ids.add(state["image"])
    return ids


def async_track_cleanup(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """Drop wallpaper files the panel no longer names (after the upload grace)."""
    from homeassistant.core import callback  # noqa: PLC0415

    from . import screensaver  # noqa: PLC0415

    coordinator = entry.runtime_data.coordinator
    seen: dict[str, Any] = {"ids": None}

    @callback
    def changed() -> None:
        state = coordinator.data.get("wallpaper")
        if not state or not entry.unique_id:
            return  # absent (old panel) or invalid means "keep"
        ids = image_ids(state)
        if ids == seen["ids"]:
            return
        seen["ids"] = ids
        hass.async_add_executor_job(
            screensaver.cleanup, store_root(hass), entry.unique_id, ids
        )

    entry.async_on_unload(coordinator.async_add_listener(changed))
