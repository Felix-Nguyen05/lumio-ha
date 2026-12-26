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


def untouched(state: dict[str, Any]) -> bool:
    """Lumio's own background and no photo to choose, as after a flash."""
    return state["type"] == "default" and not image_ids(state)


def image_ids(state: dict[str, Any]) -> set[str]:
    ids = set(state["images"])
    if state["image"]:
        ids.add(state["image"])
    return ids
