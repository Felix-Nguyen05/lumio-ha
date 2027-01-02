# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Pure helpers for Lumio Link v1 messages and WSS pairing."""

import base64
import hashlib
import hmac
import logging
import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, cast

from . import (
    card_look,
    card_tap,
    inverter,
    media_cmd,
    panel_battery,
    saver_config,
    self_test,
    wallpaper,
)
from .const import API_VERSION

_LOGGER = logging.getLogger(__name__)

V1_COMMANDS = frozenset(
    {
        "screen",
        "wake",
        "restart_app",
        "notify",
        "update_check",
        "unpair",
    }
)
CAP_MESSAGE = "message"  # contract C-050
CONTROL_COMMANDS = {
    "ha_credentials",
    "config",
    "sync_templates",
    "speak",
    "set_wifi",
    "settings_visible",
    "edit_visible",
    "set_pin",
    "reset_pin",
    "kiosk",
    "set_layout",
    "media_play",
    "media_stop",
    "set_channel",
    "camera_snapshot",
    "show_page",
    "backup_now",
    "restore_backup",
    "voice_config",
    "voice_end",
    "show_camera",
    "energy_summary",  # PLAN-050 B17, contract C-015
    "energy_roles",  # contract C-033
    "simple_mode",  # PLAN-050 B11, contract C-012
    "maintenance",  # contract C-046
    CAP_MESSAGE,
    "camera_stills",  # contract C-028
    "camera_stream",  # contract C-029
    "screenshot",  # contract C-063
    # C-075. In v1 from the start, but no app before 1.2.2 did it: only with the cap.
    "reboot",
}
_ENUM_COMMANDS = {"set_channel": ("channel", ("stable", "beta"))}
# PLAN-048 cap `analytics_v1` (one flag, not a cap per command).
ANALYTICS_COMMANDS = frozenset(
    {"set_analytics", "analytics_pull", "analytics_ack", "analytics_wipe"}
)
# PLAN-052 cap `saver_config` (C-019); the command name differs from the cap.
CAP_SAVER = "saver_config"
# C-019 1.1: the panel draws the faces in screensaver_clocks; HA may send `clock`.
CAP_SAVER_CLOCK = "saver_clock"
SAVER_COMMANDS = frozenset({"set_saver_config"})
# PLAN-056 cap `accent` (C-020): 16 base colours, shade/tone after the panel's rails.
CAP_ACCENT = "accent"
ACCENT_COMMANDS = frozenset({"set_accent"})
# LM-2612-0304 cap `wallpaper`: home screen wallpaper (wallpaper.py).
CAP_WALLPAPER = wallpaper.CAP_WALLPAPER
WALLPAPER_COMMANDS = frozenset({wallpaper.COMMAND})
CARD_TAP_COMMANDS = frozenset({card_tap.COMMAND})  # C-053, cap `card_tap`
# C-073, cap `card_look`.
CARD_LOOK_COMMANDS = frozenset({card_look.COMMAND, card_look.DRAW})
# C-045: `voice_config` may carry `turn_on`, the user's yes to the assistant.
CAP_VOICE_TURN_ON = "voice_turn_on"
# C-059: the app can talk to other panels; whether it may is turned on there. No
# command: what a microphone does is never asked for over the Link.
CAP_CALL = "calls"
# C-076: the app can talk with Gemini Live through Home Assistant. Whether it does is
# set in `voice_config`, which has `live` only for such an app.
CAP_LIVE = "live"
# C-061: the app sounds for smoke, gas and water until somebody says they know. Whether
# it does is turned on there; the cap tells it from an app that is too old.
CAP_HAZARD = "hazards"
# C-071: the app shows and sounds when somebody calls for help at another panel. One
# with CAP_HAZARD alone drops that kind of alert, so it gets a red notice instead.
CAP_HELP = "help"
# C-065: the app counts the timers of its own list and sounds when one is over, also
# without Home Assistant. An app that cannot gets no list, so nobody trusts in it.
CAP_TIMERS = "timers"
UPDATE_CHANNELS = ("stable", "beta")  # C-022a, the app only
# C-036 cap `packs`: themes, icon, sound and card sets the panel downloads by itself.
CAP_PACKS = "packs"
PACK_COMMANDS = frozenset(
    {"pack_install", "pack_look_back", "pack_cancel", "pack_remove"}
)
PACK_DEFAULTS = (
    "theme-default",
    "icons-default",
    "sfx-default",
    "tiles-default",
    "scene-default",
)
_PACK_ID = re.compile(r"(theme|icons|sfx|house|scene|tiles|intro|set)-[a-z0-9-]{1,40}")
_MAX_PACKS = 64  # a panel keeps 32, and season sets on top: those only name packs
ACCENT_IDS = (
    "red",
    "coral",
    "copper",
    "orange",
    "amber",
    "lime",
    "sprout",
    "green",
    "teal",
    "sky",
    "blue",
    "indigo",
    "violet",
    "orchid",
    "rose",
    "silver",
)
ACCENT_RANGE = (-100, 100)
_HEX = re.compile(r"#[0-9A-F]{6}")
_ON_ACCENT = ("#1A1206", "#FFFFFF")
_COMMANDS = (
    V1_COMMANDS
    | CONTROL_COMMANDS
    | ANALYTICS_COMMANDS
    | SAVER_COMMANDS
    | ACCENT_COMMANDS
    | WALLPAPER_COMMANDS
    | CARD_TAP_COMMANDS
    | CARD_LOOK_COMMANDS
    | PACK_COMMANDS
)
_CONFIG_TYPES = {
    "theme": str,
    "screensaver": bool,
    "screensaver_theme": str,
    "layout": str,
    "idle_s": int,
    "volume": int,
    "sfx": bool,
    "rail_mic": bool,
    "rail_motion": bool,
    "flip_180": bool,
    "camera": bool,
    "camera_mode": str,
    "camera_light": str,
    "camera_light_level": str,
    "camera_fps": int,
}
_CHOICES = {
    "theme": "themes",
    "layout": "layouts",
    "screensaver_theme": "screensaver_themes",
    "camera_mode": "camera_modes",
    "camera_light": "camera_lights",
    "camera_light_level": "camera_light_levels",
}
CAMERA_MODES = ("off", "motion", "stream")
CAMERA_FPS = (1, 5)
LAYOUT_OPTIONS = {
    "style": ["grid", "compact_list", "by_room", "minimal"],
    "density": ["comfortable", "compact"],
    "default_page": ["home", "rooms", "scenes"],
}
_BLOCK_IDS = {"weather", "clock", "rooms", "scenes", "favorites", "camera", "energy"}
_MAX_REVISION = 2**63 - 1
_LAYOUT_V2, LAYOUT_V3 = 2, 3
_LAYOUT_VERSIONS = (1, _LAYOUT_V2, LAYOUT_V3)
_GRID_COLS, _MAX_GRID_ROWS, _MAX_GRID_GAP, _MAX_GRID_MARGIN = (12, 24), 24, 32, 64
_MAX_PAGES, _MAX_PAGE_KEY, _MAX_TILES, _MAX_TILE_ID = 64, 64, 256, 255
_MAX_TILE_W, _MAX_TILE_H = 4, 3
_MAX_LABEL = 64
_RAIL_MODES = ("show", "auto")
_MIN_CELSIUS, _MAX_CELSIUS = -50, 200
_MIN_IDLE, _MAX_IDLE = 15, 3600
_MAX_VOLUME, _MAX_MINUTES = 100, 60
_MAX_MESSAGE, _MAX_SSID = 500, 32
_MIN_PASSWORD, _MAX_PASSWORD = 8, 63
_RGB_CHANNELS = 3
_UPDATE_PHASES = {
    "idle",
    "checking",
    "downloading",
    "verifying",
    "installing",
    "installed",
    "rolled_back",
}
_STATE_TYPES: dict[str, type[Any] | tuple[type[Any], ...]] = {
    "thermal_zones": list,
    "overheated": bool,
    "layout_config": dict,
    # Checked in merge_state against the themes of the same frame (C-019 §3.1).
    "saver_config": dict,
    "accent": dict,  # checked in merge_state like saver_config (C-020 §3.1)
    "wallpaper": dict,  # checked in merge_state (wallpaper.valid)
    "packs": dict,  # C-036, checked in merge_state
    "pack_job": dict,
    "icon_set": str,
    "sfx_set": str,
    "tile_set": str,
    "scene_set": str,
    "look_set": str,
    "screensaver_clock": str,
    "screensaver_clocks": list,
    "area_id": (str, type(None)),  # C-045: the room chosen on the panel
    "maintenance": dict,  # C-046, checked in merge_state
    "card_tap": dict,  # C-053, checked in merge_state
    "card_look": dict,  # C-073, the same
    self_test.STATE: (dict, type(None)),  # C-062, checked in merge_state
    panel_battery.STATE: (dict, type(None)),  # C-074, the same
    inverter.STATE: (list, type(None)),  # C-068, the same
    "panel_name": str,  # C-045: and the name typed there
    **_CONFIG_TYPES,
    **dict.fromkeys(_CHOICES.values(), list),
    "settings_visible": bool,
    "settings_escape": bool,
    "edit_visible": bool,
    "pin_set": bool,
    "pin_reset_pending": bool,
    "kiosk": str,
    "wifi_ssid": (str, type(None)),
    "screen": str,
    "brightness": int,
    "motion": bool,
    "charging": bool,
    "wifi_rssi": int,
    "ip": str,
    "boot_time": str,
    "app_version": str,
    "core_version": str,
    "rom_version": str,
    # PLAN-074 B4 + PLAN-085: "j2" | "j3" | "e1" | "h1", absent when the BOM is
    # unreadable or names two.
    "board": str,
    "update_kind": (str, type(None)),
    "update_state": str,
    "update_progress": (int, type(None)),
    "media_state": str,
    "analytics": dict,
    "power_mode": str,  # C-013
    # Checked in merge_state (C-022).
    "update_channel": str,
    "update_last": dict,
    "update_checked_at": int,
    "update_found": (dict, type(None)),
    "voltage_mv": int,
}
_STATE_LIMITS = {"brightness": 255, "update_progress": 100}
_STATE_RANGES = {
    "idle_s": (_MIN_IDLE, _MAX_IDLE),
    "volume": (0, _MAX_VOLUME),
    "camera_fps": CAMERA_FPS,
    "voltage_mv": (0, 20000),
}
_STATE_ENUMS: dict[str, tuple[str, ...]] = {
    "screen": ("on", "screensaver", "off"),
    "media_state": ("idle", "playing"),
    "kiosk": ("locked", "temporary_exit", "unavailable"),
    # Panels before 0.5.8 send the first two; newer ones only no_battery (C-013).
    "power_mode": ("battery", "wall_dummy", "no_battery"),
}


class ProtocolError(ValueError):
    """The peer or caller supplied an invalid v1 message or field."""


@dataclass(frozen=True, slots=True)
class Hello:
    """Panel identity and challenge from the opening frame."""

    api: int
    id: str
    name: str
    model: str
    sw_version: str
    nonce: str
    paired: bool
    caps: frozenset[str] = V1_COMMANDS
    # docs/protocol/layout-v3.md §2: 3 when the panel takes fine-grid layouts.
    layout_version: int = 1
    # C-034: energy tile id -> sizes it is drawn at, [] for all; None: no such tiles.
    energy_tiles: dict[str, list[str]] | None = None
    # C-037: binary_sensor classes drawn besides door, garage_door, opening, motion.
    binary_sensor_classes: list[str] | None = None
    # C-043: domains and sensor classes drawn besides those of every panel.
    entity_domains: list[str] | None = None
    sensor_classes: list[str] | None = None
    # C-049: cards of time and date, as energy_tiles.
    day_tiles: dict[str, list[str]] | None = None
    # C-048: cards of its own besides clock, weather and energy, such as lumio_house.
    widgets: list[str] | None = None
    # C-052: domains drawn only where a layout puts them, such as person.
    placed_domains: list[str] | None = None


def fingerprint(cert_der: bytes) -> str:
    """Return the lowercase SHA-256 fingerprint of the observed DER certificate."""
    if not isinstance(cert_der, bytes) or not cert_der:
        raise ProtocolError("invalid_certificate")
    return hashlib.sha256(cert_der).hexdigest()


def _nonce_bytes(nonce: str) -> bytes:
    # A 16-byte challenge has 22 base64url characters (4 unused trailing bits).
    if not isinstance(nonce, str) or not re.fullmatch(
        r"[A-Za-z0-9_-]{21}[AQgw](?:==)?", nonce
    ):
        raise ProtocolError("invalid_nonce")
    return base64.urlsafe_b64decode(nonce[:22] + "==")


def pair_proof(
    code: str, nonce_b64: str, fingerprint_hex: str | None, *, secret_kind: str = "code"
) -> str:
    """Bind the decoded challenge to the certificate seen on this WSS connection."""
    pattern = {"code": r"[0-9]{6}", "qr": r"[A-Za-z0-9_-]{21}[AQgw]"}.get(secret_kind)
    if not pattern or not isinstance(code, str) or not re.fullmatch(pattern, code):
        raise ProtocolError("invalid_code")
    if not isinstance(fingerprint_hex, str) or not re.fullmatch(
        r"[0-9a-f]{64}", fingerprint_hex
    ):
        raise ProtocolError("invalid_fingerprint")
    message = _nonce_bytes(nonce_b64) + fingerprint_hex.encode("ascii")
    return hmac.digest(code.encode("ascii"), message, "sha256").hex()


_OWN_TILE = re.compile(r"(energy|day)_[a-z0-9_]+(@[a-z0-9_]+(\.[a-z0-9-]+)?)?")
_OWN_TILE_SIZES = ("1x1", "2x1", "2x2", "4x2")
_MAX_OWN_TILES = 64


def _own_tiles(kind: str, value: object) -> dict[str, list[str]] | None:
    """C-034, C-049: the first 64 well-formed rows; an odd one breaks no hello."""
    if not isinstance(value, dict):
        return None
    rows = [
        (tile, sizes)
        for tile, sizes in value.items()
        if len(tile) <= _MAX_TILE_ID
        and (own := _OWN_TILE.fullmatch(tile))
        and own[1] == kind
        and isinstance(sizes, list)
        and all(size in _OWN_TILE_SIZES for size in sizes)
    ]
    return dict(rows[:_MAX_OWN_TILES])


_MAX_NAMES = 32


def _names(value: object) -> list[str] | None:
    """C-037, C-043: the first 32 well-formed names; an odd one is dropped."""
    if not isinstance(value, list):
        return None
    names = [
        name
        for name in value
        if isinstance(name, str) and re.fullmatch(r"[a-z0-9_]{1,32}", name)
    ]
    return list(dict.fromkeys(names))[:_MAX_NAMES]


def parse_hello(msg: Any) -> Hello:
    """Parse a v1 hello, ignoring extension fields."""
    if not isinstance(msg, dict) or msg.get("type") != "hello":
        raise ProtocolError("invalid_hello")
    api = msg.get("api")
    if type(api) is not int:
        raise ProtocolError("invalid_hello")
    if api != API_VERSION:
        raise ProtocolError("unsupported_api")
    fields = ("id", "name", "model", "sw_version", "nonce")
    if not all(isinstance(msg.get(field), str) for field in fields):
        raise ProtocolError("invalid_hello")
    if not re.fullmatch(r"[a-z0-9]{8,32}", msg["id"]):
        raise ProtocolError("invalid_device_id")
    if type(msg.get("paired")) is not bool:
        raise ProtocolError("invalid_hello")
    _nonce_bytes(msg["nonce"])
    caps = msg.get("caps", [])
    if not isinstance(caps, list) or not all(isinstance(cap, str) for cap in caps):
        raise ProtocolError("invalid_hello")
    layout_version = msg.get("layout_version", 1)
    if type(layout_version) is not int or layout_version < 1:
        layout_version = 1  # an odd extension field must not break the hello
    return Hello(
        api,
        msg["id"],
        msg["name"],
        msg["model"],
        msg["sw_version"],
        msg["nonce"],
        msg["paired"],
        V1_COMMANDS.union(caps),
        layout_version,
        _own_tiles("energy", msg.get("energy_tiles")),
        _names(msg.get("binary_sensor_classes")),
        _names(msg.get("entity_domains")),
        _names(msg.get("sensor_classes")),
        _own_tiles("day", msg.get("day_tiles")),
        _names(msg.get("widgets")),
        _names(msg.get("placed_domains")),
    )


def parse_update_state(s: object) -> tuple[str, str | None]:
    """Split a documented update phase or an error with its panel-supplied code."""
    if isinstance(s, str):
        if s in _UPDATE_PHASES:
            return s, None
        phase, _, code = s.partition(":")
        if phase == "error" and code:
            return phase, code
    raise ProtocolError("invalid_update_state")


def _validate_state_value(key: str, value: Any) -> None:
    if not isinstance(value, _STATE_TYPES[key]) or (
        isinstance(value, bool) and _STATE_TYPES[key] is not bool
    ):
        raise ProtocolError("invalid_state_value")
    if (
        key in _STATE_LIMITS
        and value is not None
        and not 0 <= value <= _STATE_LIMITS[key]
    ):
        raise ProtocolError("invalid_state_value")
    if key in _STATE_ENUMS and value not in _STATE_ENUMS[key]:
        raise ProtocolError("invalid_state_value")
    if key in (*_CHOICES.values(), "screensaver_clocks") and not all(
        isinstance(item, str) for item in value
    ):
        raise ProtocolError("invalid_state_value")
    if key in _STATE_RANGES and not (
        _STATE_RANGES[key][0] <= value <= _STATE_RANGES[key][1]
    ):
        raise ProtocolError("invalid_state_value")
    if key == "camera_mode" and value not in CAMERA_MODES:
        raise ProtocolError("invalid_state_value")
    if key == "update_state":
        parse_update_state(value)
    if key == "thermal_zones" and not valid_thermal_zones(value):
        raise ProtocolError("invalid_state_value")
    if key == "analytics" and not valid_analytics_state(value):
        raise ProtocolError("invalid_state_value")
    if key == "layout_config" and not (
        {"version", "blocks", *LAYOUT_OPTIONS} <= value.keys() and _valid_layout(value)
    ):
        raise ProtocolError("invalid_state_value")


def valid_thermal_zones(zones: object) -> bool:
    """Check the panel's named readings before creating entities or firing events."""
    if not isinstance(zones, list):
        return False
    seen: set[str] = set()
    for zone in zones:
        if not (
            isinstance(zone, dict)
            and zone.keys() == {"name", "type", "celsius"}
            and isinstance(zone["name"], str)
            and zone["name"]
            and zone["name"] not in seen
            and isinstance(zone["type"], str)
            and zone["type"]
            and type(zone["celsius"]) is int
            and _MIN_CELSIUS <= zone["celsius"] <= _MAX_CELSIUS
        ):
            return False
        seen.add(zone["name"])
    return True


def _page_key(value: object) -> bool:
    return isinstance(value, str) and 1 <= len(value) <= _MAX_PAGE_KEY


_PANEL_EVENT_FIELDS = {
    "card_tapped": {"entity_id", "page"},
    "scene_activated": {"entity_id"},
    "unlock_held": {"entity_id"},
    "page_changed": {"page"},
}
_EVENT_DOMAINS = {"scene_activated": ("scene.", "script."), "unlock_held": ("lock.",)}


def valid_panel_event(name: str, data: dict[str, Any]) -> bool:
    """PLAN-035 panel events: exact fields, entity ids and page keys as strings."""
    fields = _PANEL_EVENT_FIELDS[name]
    if data.keys() != fields:
        return False
    if "page" in fields and not _page_key(data["page"]):
        return False
    if "entity_id" in fields:
        entity_id = data["entity_id"]
        if not (
            isinstance(entity_id, str)
            and re.fullmatch(r"[a-z0-9_]+\.[a-z0-9_]+", entity_id)
            and entity_id.startswith(_EVENT_DOMAINS.get(name, ""))
        ):
            return False
    return True


def _cell(value: object, low: int) -> bool:
    return type(value) is int and value >= low


def _valid_tile(tile: object, v3: bool) -> bool:
    """v2 flow tile, or (v3) a placed tile; extra v3 keys are the panel's to ignore."""
    if not (
        isinstance(tile, dict)
        and isinstance(tile.get("id"), str)
        and 1 <= len(tile["id"]) <= _MAX_TILE_ID
    ):
        return False
    if v3 and ("x" in tile or "y" in tile):
        # Overlap and grid overflow are the panel's call (layout-v3.md §3.2).
        return all(_cell(tile.get(k), 0) for k in "xy") and all(
            _cell(tile.get(k), 1) for k in "wh"
        )
    return (
        (tile.keys() >= {"id", "w", "h"} if v3 else tile.keys() == {"id", "w", "h"})
        and type(tile["w"]) is int
        and 1 <= tile["w"] <= _MAX_TILE_W
        and type(tile["h"]) is int
        and 1 <= tile["h"] <= _MAX_TILE_H
    )


def _valid_grids(grids: object) -> bool:
    """layout-v3.md §3.1: {} drops a board's grid; unknown grid keys are ignored."""
    if not isinstance(grids, dict) or len(grids) > _MAX_PAGES:
        return False
    for key, grid in grids.items():
        if not (_page_key(key) and isinstance(grid, dict)):
            return False
        if grid and not (
            type(grid.get("cols")) is int
            and grid["cols"] in _GRID_COLS
            and _cell(grid.get("rows"), 1)
            and grid["rows"] <= _MAX_GRID_ROWS
            and all(
                _cell(grid.get(k, 0), 0) and grid.get(k, 0) <= top
                for k, top in (("gap", _MAX_GRID_GAP), ("margin", _MAX_GRID_MARGIN))
            )
        ):
            return False
    return True


def _valid_pages(pages: object, v3: bool = False) -> bool:
    """LayoutConfig v2/v3 tiles per page. HA stores them without interpreting sizes."""
    if not isinstance(pages, dict) or len(pages) > _MAX_PAGES:
        return False
    for key, tiles in pages.items():
        if not (
            _page_key(key) and isinstance(tiles, list) and len(tiles) <= _MAX_TILES
        ):
            return False
        ids: set[str] = set()
        for tile in tiles:
            if not _valid_tile(tile, v3) or tile["id"] in ids:
                return False
            ids.add(tile["id"])
    return True


def _short_text(value: object) -> bool:
    return isinstance(value, str) and 1 <= len(value) <= _MAX_LABEL


def _valid_rail(rail: Any) -> bool:
    """Side rail boards. Extra scalar keys pass through for newer panels."""
    if not (
        isinstance(rail, dict)
        and rail.get("mode", "show") in _RAIL_MODES
        and _short_text(rail.get("main", "home"))
        and type(rail.get("scroll_bar", False)) is bool
        and isinstance(rail.get("boards"), list)
        and len(rail["boards"]) <= _MAX_PAGES
    ):
        return False
    ids: set[str] = set()
    for board in rail["boards"]:
        if not (
            isinstance(board, dict)
            and len(board) <= _MAX_LABEL
            and all(_short_text(board.get(k)) for k in ("id", "name", "icon"))
            and type(board.get("show")) is bool
            and board["id"] not in ids
            and all(
                isinstance(k, str) and isinstance(v, str | int | float | bool | None)
                for k, v in board.items()
            )
        ):
            return False
        ids.add(board["id"])
    # An empty rail still names its default main board, "home".
    return (
        "main" not in rail
        or rail["main"] in ids
        or (not ids and rail["main"] == "home")
    )


def _valid_layout(layout: dict[str, Any]) -> bool:
    revision = layout.get("revision")
    version = layout.get("version", 1)
    v3 = version == LAYOUT_V3 and type(version) is int
    fields = {"blocks", *LAYOUT_OPTIONS} | (
        {"pages", "rail"} if version in (_LAYOUT_V2, LAYOUT_V3) else set()
    )
    if (
        type(revision) is not int
        or not 0 <= revision <= _MAX_REVISION
        or type(version) is not int
        or version not in _LAYOUT_VERSIONS
        # v3: unknown keys go to the panel, which answers with `ignored` (§3.4).
        or (not v3 and layout.keys() - {"version", "revision", *fields})
        or (not v3 and not layout.keys() & fields)
        or ("pages" in layout and not _valid_pages(layout["pages"], v3))
        or ("grids" in layout and not (v3 and _valid_grids(layout["grids"])))
        or ("rail" in layout and not _valid_rail(layout["rail"]))
        or any(
            layout[k] not in options
            for k, options in LAYOUT_OPTIONS.items()
            if k in layout
        )
    ):
        return False
    if "blocks" not in layout:
        return True
    blocks = layout["blocks"]
    if not isinstance(blocks, list) or len(blocks) != len(_BLOCK_IDS):
        return False
    ids: set[str] = set()
    orders: set[int] = set()
    for block in blocks:
        if not (
            isinstance(block, dict)
            and block.keys() == {"id", "order", "visible"}
            and isinstance(block["id"], str)
            and type(block["order"]) is int
            and type(block["visible"]) is bool
        ):
            return False
        ids.add(block["id"])
        orders.add(block["order"])
    return ids == _BLOCK_IDS and orders == set(range(len(blocks)))


def merge_state(old: dict[str, Any], msg: Any) -> dict[str, Any]:
    """Return a new state snapshot, replacing the cache on a full frame."""
    if not isinstance(msg, dict) or msg.get("type") != "state":
        raise ProtocolError("invalid_state")
    data = msg.get("data")
    full = msg.get("full", False)
    if not isinstance(data, dict) or type(full) is not bool:
        raise ProtocolError("invalid_state")
    state = {} if full else {k: v for k, v in old.items() if k in _STATE_TYPES}
    for key, value in data.items():
        if key in _LOOSE_KEYS:
            if _LOOSE_KEYS[key](value):
                state[key] = value
            else:  # drop only this key, an older copy stays (C-020 §3.1, C-022)
                _LOGGER.debug("Ignoring invalid %s from the panel", key)
        elif key in _STATE_TYPES and key != "saver_config":
            _validate_state_value(key, value)
            state[key] = value
    if "saver_config" in data:
        try:
            state["saver_config"] = saver_config.validate(
                data["saver_config"], state.get("screensaver_themes", ())
            )
        except saver_config.SaverError:
            # Panel-side bug: drop only this key (an older copy stays), C-019 §3.1.
            _LOGGER.debug("Ignoring invalid saver_config from the panel")
    return state


def _valid_outcome(value: Any) -> bool:
    """C-022b: how the last update of one kind ended; None: none yet."""
    if value is None:
        return True
    if not isinstance(value, dict):
        return False
    code = value.get("code", "")
    return (
        value.get("result") in ("installed", "rolled_back", "error")
        and (
            isinstance(code, str) and code != ""
            if value["result"] == "error"
            else code is None
        )
        and isinstance(value.get("from"), str)
        and isinstance(value.get("to"), str)
        and _cell(value.get("t"), 0)
    )


def _valid_update_last(value: Any) -> bool:
    return isinstance(value, dict) and all(
        kind in value and _valid_outcome(value[kind]) for kind in ("app", "rom")
    )


def _valid_update_found(value: Any) -> bool:
    """C-022c: the release Core found and has not installed; None: nothing waits."""
    if value is None:
        return True
    if not isinstance(value, dict):
        return False
    version = value.get("version")
    if value.get("kind") == "rom":
        return _ROM_NAME(version)  # shown in a notice
    return value.get("kind") == "app" and isinstance(version, str) and version != ""


_NONE = type(None)


def _fields(value: object, **types: type[Any] | tuple[type[Any], ...]) -> bool:
    """A dict whose fields have exactly these types: true is no number here."""
    return isinstance(value, dict) and all(
        type(value.get(key)) in (kind if isinstance(kind, tuple) else (kind,))
        for key, kind in types.items()
    )


def valid_packs(value: Any) -> bool:
    """C-036 state `packs`. An unknown reason or a new field is no fault."""
    return (
        _fields(
            value,
            installed=list,
            used_kb=int,
            limit_kb=int,
            custom_wallpaper=bool,
            prev=(dict, _NONE),
            dropped=list,
        )
        and len(value["installed"]) <= _MAX_PACKS
        and all(
            _fields(pack, id=str, v=int, kb=int, type=str, name=dict)
            and _fields(pack["name"], vi=str, en=str)
            for pack in value["installed"]
        )
        and all(
            _fields(pack, id=str, type=str, reason=str) for pack in value["dropped"]
        )
        and (
            value.get("prev") is None
            or _fields(value["prev"], pack=str, n=int, live=bool)
        )
    )


def valid_pack_job(value: Any) -> bool:
    """C-036 state `pack_job`. An unknown mode, phase or code is kept."""
    if not _fields(value, job=(dict, _NONE), error=(dict, _NONE)):
        return False
    job, error = value.get("job"), value.get("error")
    return (
        job is None
        or _fields(
            job,
            n=int,
            id=(str, _NONE),
            v=(int, _NONE),
            mode=str,
            phase=str,
            pct=(int, _NONE),
        )
    ) and (
        error is None
        or _fields(
            error,
            n=int,
            code=str,
            id=(str, _NONE),
            mode=str,
            need_kb=(int, _NONE),  # with storage_full
            limit=(int, _NONE),  # with too_many
            version=(int, _NONE),  # with up_to_date: the installed one
        )
    )


def _valid_pack_args(cmd: str, args: dict[str, Any]) -> bool:
    if cmd in ("pack_look_back", "pack_cancel"):
        return args.keys() == {"n"} and type(args["n"]) is int
    pack = args.get("id")
    if not isinstance(pack, str) or not _PACK_ID.fullmatch(pack):
        return False
    if cmd == "pack_remove":
        return args.keys() == {"id"} and pack not in PACK_DEFAULTS
    if (
        args.keys() - {"id", "version", "mode", "keep_wallpaper"}
        or type(args.get("keep_wallpaper", True)) is not bool
    ):
        return False
    if pack in PACK_DEFAULTS:  # built in: no version, nothing to try or to store
        return "version" not in args and args.get("mode") == "use"
    version = args.get("version")
    # Sounds and standby screens have no trial from here: somebody at the panel tries
    # them there. An intro plays by itself when its theme is new.
    modes = {
        "sfx": ("use", "store"),
        "scene": ("use", "store"),
        "intro": ("store",),
    }.get(pack.split("-")[0], ("use", "try", "store"))
    return type(version) is int and version > 0 and args.get("mode") in modes


def _accent_level(value: object) -> bool:
    return type(value) is int and ACCENT_RANGE[0] <= value <= ACCENT_RANGE[1]


def valid_accent(value: object) -> bool:
    """C-020 state: the six keys, colours as #RRGGBB upper case."""
    return (
        isinstance(value, dict)
        and value.keys() == {"id", "shade", "tone", "color", "second", "on_accent"}
        and value["id"] in ACCENT_IDS
        and _accent_level(value["shade"])
        and _accent_level(value["tone"])
        and all(
            isinstance(value[k], str) and _HEX.fullmatch(value[k])
            for k in ("color", "second")
        )
        and value["on_accent"] in _ON_ACCENT
    )


MAX_REASON = 120  # C-046
_MAX_TIME = 253402300799  # seconds since 1970, the end of year 9999


def _valid_time(value: Any) -> bool:
    return type(value) is int and 0 < value <= _MAX_TIME


MAX_MESSAGE, MAX_SENDER = 200, 80
_DEVICE_ID = re.compile(r"[0-9a-f]{32}")


def _valid_line(value: Any, most: int) -> bool:
    return (
        isinstance(value, str)
        and 0 < len(value.strip()) <= most
        and not any(unicodedata.category(c) == "Cc" for c in value.strip())
    )


def valid_message(args: dict[str, Any]) -> bool:
    """C-050 `message`: {text, from, from_device?}, the last when it can be answered."""
    device = args.get("from_device")
    return (
        {"text", "from"} <= args.keys() <= {"text", "from", "from_device"}
        and _valid_line(args["text"], MAX_MESSAGE)
        and _valid_line(args["from"], MAX_SENDER)
        and (
            "from_device" not in args
            or (isinstance(device, str) and _DEVICE_ID.fullmatch(device) is not None)
        )
    )


def valid_maintenance_args(args: dict[str, Any]) -> bool:
    """C-046 `maintenance`: {enabled, reason?, until?}, the last two only to start."""
    return (
        type(args.get("enabled")) is bool
        and args.keys()
        <= ({"enabled", "reason", "until"} if args["enabled"] else {"enabled"})
        and ("reason" not in args or _valid_line(args["reason"], MAX_REASON))
        and ("until" not in args or _valid_time(args["until"]))
    )


def valid_maintenance(value: Any) -> bool:
    """C-046 state: {on, reason, until, since}; None: not given."""
    return (
        isinstance(value, dict)
        and value.keys() == {"on", "reason", "until", "since"}
        and type(value["on"]) is bool
        and (value["reason"] is None or _valid_line(value["reason"], MAX_REASON))
        and all(value[k] is None or _valid_time(value[k]) for k in ("until", "since"))
    )


_MAX_PANEL_NAME = 128
_LOOSE_KEYS: dict[str, Callable[[Any], bool]] = {
    "accent": valid_accent,
    "wallpaper": wallpaper.valid,
    "update_channel": lambda value: value in UPDATE_CHANNELS,
    "update_last": _valid_update_last,
    "update_checked_at": lambda value: _cell(value, 0),
    "update_found": _valid_update_found,
    "packs": valid_packs,
    "pack_job": valid_pack_job,
    "area_id": lambda value: value is None or isinstance(value, str),  # C-045
    "maintenance": valid_maintenance,
    "card_tap": card_tap.valid,
    "card_look": card_look.valid,
    self_test.STATE: self_test.valid,
    panel_battery.STATE: panel_battery.valid,
    inverter.STATE: inverter.valid,
    "panel_name": lambda value: (
        isinstance(value, str) and 0 < len(value.strip()) <= _MAX_PANEL_NAME
    ),
}


def _valid_accent_args(args: dict[str, Any]) -> bool:
    return (
        args.keys() <= {"id", "shade", "tone"}
        and args.get("id") in ACCENT_IDS
        and all(_accent_level(args[k]) for k in ("shade", "tone") if k in args)
    )


def _valid_saver_args(args: dict[str, Any]) -> bool:
    if args.keys() != {"config"}:
        return False
    try:
        saver_config.check_patch(args["config"])
    except saver_config.SaverError:
        return False
    return True


def valid_state_data(data: dict[str, Any]) -> dict[str, Any]:
    """Keep only the known keys whose values pass validation."""
    valid: dict[str, Any] = {}
    for key, value in data.items():
        if key in _STATE_TYPES:
            try:
                _validate_state_value(key, value)
            except ProtocolError:
                continue
            valid[key] = value
    return valid


def _valid_wifi(args: dict[str, Any]) -> bool:
    ssid = args.get("ssid")
    if (
        not isinstance(ssid, str)
        or not ssid
        or args.keys() - {"ssid", "security", "password", "hidden"}
        or type(args.get("hidden", False)) is not bool
    ):
        return False
    try:
        if len(ssid.encode("utf-8")) > _MAX_SSID:
            return False
    except UnicodeEncodeError:
        return False
    if args.get("security") == "open":
        return "password" not in args
    password = args.get("password")
    return (
        args.get("security") in ("wpa", "wep")
        and isinstance(password, str)
        and _MIN_PASSWORD <= len(password) <= _MAX_PASSWORD
    )


def _valid_config(args: dict[str, Any], state: dict[str, Any] | None) -> bool:
    if not args or args.keys() - _CONFIG_TYPES.keys():
        return False
    for key, value in args.items():
        try:
            _validate_state_value(key, value)
        except ProtocolError:
            return False
        if state is not None and key not in state:
            return False
        if key in _CHOICES and (
            not value
            or (state is not None and value not in state.get(_CHOICES[key], []))
        ):
            return False
    return True


def valid_template(row: Any) -> bool:
    """Match the panel's ArgbTemplate wire representation."""

    def integer(value: object, maximum: int) -> bool:
        return type(value) is int and 0 <= value <= maximum

    return (
        isinstance(row, dict)
        and not row.keys() - {"id", "name", "order", "colors", "effect", "speed"}
        and all(isinstance(row.get(k), str) and row[k].strip() for k in ("id", "name"))
        and integer(row.get("order"), 2**31 - 1)
        and integer(row.get("speed"), 100)
        and (row.get("effect") is None or isinstance(row["effect"], str))
        and isinstance(row.get("colors"), list)
        and all(
            isinstance(rgb, list)
            and len(rgb) == _RGB_CHANNELS
            and all(integer(c, 255) for c in rgb)
            for rgb in row["colors"]
        )
    )


def validate_args(  # noqa: PLR0912 -- one branch per command family
    cmd: str, args: dict[str, Any], state: dict[str, Any] | None = None
) -> None:
    """Check control fields before dispatch. Validation never echoes peer input."""
    if not isinstance(args, dict):
        raise ProtocolError("invalid_args")
    if cmd in ANALYTICS_COMMANDS:
        valid = valid_analytics_args(cmd, args)
    elif cmd == "energy_summary":
        valid = valid_energy_summary(args)
    elif cmd == "energy_roles":
        valid = valid_energy_roles(args)
    elif cmd == "simple_mode":
        valid = valid_simple_mode(args)
    elif cmd == "maintenance":
        valid = valid_maintenance_args(args)
    elif cmd == CAP_MESSAGE:
        valid = valid_message(args)
    elif cmd == "camera_stills":
        valid = _valid_camera_stills(args)
    elif cmd == "camera_stream":
        valid = (
            args.keys() <= {"version", "video"}
            and type(args.get("version")) is int
            and type(args.get("video", True)) is bool
        )
    elif cmd in SAVER_COMMANDS:
        valid = _valid_saver_args(args)
    elif cmd in ACCENT_COMMANDS:
        valid = _valid_accent_args(args)
    elif cmd in WALLPAPER_COMMANDS:
        valid = args.keys() == {"config"} and wallpaper.check_patch(args["config"])
    elif cmd in CARD_TAP_COMMANDS:
        valid = card_tap.check_args(args)
    elif cmd == card_look.COMMAND:
        valid = card_look.check_args(args)
    elif cmd == card_look.DRAW:
        valid = card_look.check_draw(args)
    elif cmd in PACK_COMMANDS:
        valid = _valid_pack_args(cmd, args)
    else:
        valid = cmd in V1_COMMANDS or _valid_control_args(cmd, args, state)
    if not valid:
        raise ProtocolError("invalid_args")


_CAMERA_ID = re.compile(r"camera\.[a-z0-9_]+")
MAX_CAMERAS = 200  # C-028: one 64 KiB Link frame
_EMPTY_COMMANDS = frozenset(
    {
        "reset_pin",
        "media_stop",
        "camera_snapshot",
        "screenshot",
        "backup_now",
        "restore_backup",
        "voice_end",
        "reboot",
    }
)
_KIOSK_MINUTES = 10


def _valid_kiosk(args: dict[str, Any]) -> bool:
    minutes = args.get("minutes", _KIOSK_MINUTES)
    return (
        args.keys() <= {"enabled", "minutes"}
        and type(args.get("enabled")) is bool
        and type(minutes) is int
        and 1 <= minutes <= _MAX_MINUTES
    )


def _valid_camera_stills(args: dict[str, Any]) -> bool:
    cameras = args.get("cameras")
    return (
        args.keys() == {"cameras"}
        and isinstance(cameras, dict)
        and len(cameras) <= MAX_CAMERAS
        and all(
            _CAMERA_ID.fullmatch(camera) and mode in ("tap", "normal")
            for camera, mode in cameras.items()
        )
    )


def _valid_simple_control_args(cmd: str, args: dict[str, Any]) -> bool | None:
    if cmd in _EMPTY_COMMANDS:
        return not args
    if cmd == "kiosk":
        return _valid_kiosk(args)
    if cmd == "voice_config":
        return _valid_voice_config(args)
    if cmd == "show_camera":
        camera = args.get("entity_id")
        return (
            args.keys() == {"entity_id"}
            and isinstance(camera, str)
            and _CAMERA_ID.fullmatch(camera) is not None
        )
    if cmd in _ENUM_COMMANDS:
        field, allowed = _ENUM_COMMANDS[cmd]
        return args.keys() == {field} and args.get(field) in allowed
    return None


# PLAN-039 voice session settings: (type, minimum, maximum, default).
VOICE_SESSION: dict[str, tuple[type[Any], int | None, int | None, bool | int]] = {
    "follow_up": (bool, None, None, True),
    "follow_up_window_s": (int, 2, 15, 8),
    "end_silence_ms": (int, 300, 2000, 700),
    "max_turns": (int, 1, 20, 10),
    "session_idle_s": (int, 10, 600, 60),
    "chime": (bool, None, None, True),
}
TTS_MODES = ("fast", "natural")


def valid_voice_session(session: object) -> bool:
    """Every key present, exact types, inside the ranges."""
    if not isinstance(session, dict) or session.keys() != VOICE_SESSION.keys():
        return False
    for key, (kind, low, high, _) in VOICE_SESSION.items():
        value = session[key]
        if type(value) is not kind or (low is not None and not low <= value <= high):
            return False
    return True


def valid_live(live: object) -> bool:
    """C-076: {"on": bool, "voice": name of a voice, or None for one like that of the
    assistant}. `agreed`: somebody has read what it means for this panel."""
    return (
        isinstance(live, dict)
        and live.keys() - {"agreed"} == {"on", "voice"}
        and type(live["on"]) is bool
        and type(live.get("agreed", False)) is bool
        and (
            live["voice"] is None
            or (
                isinstance(live["voice"], str)
                and re.fullmatch("[A-Za-z]{2,40}", live["voice"]) is not None
            )
        )
    )


def valid_wake_word(wake: object) -> bool:
    """C-007: {"enabled": bool, "id": wake word id or None}."""
    return (
        isinstance(wake, dict)
        and wake.keys() == {"enabled", "id"}
        and type(wake["enabled"]) is bool
        and (wake["id"] is None or _page_key(wake["id"]))
    )


def _valid_pushed_wake(wake: object) -> bool:
    """The stored choice and `entity`: the engine in the pipeline, None without one."""
    return (
        isinstance(wake, dict)
        and isinstance(wake.get("entity"), str | None)
        and valid_wake_word({k: v for k, v in wake.items() if k != "entity"})
    )


def _valid_turn_on(ask: object) -> bool:
    """C-045: {"id": 16 hex digits, "listen": bool}."""
    return (
        isinstance(ask, dict)
        and ask.keys() == {"id", "listen"}
        and isinstance(ask["id"], str)
        and re.fullmatch("[0-9a-f]{16}", ask["id"]) is not None
        and type(ask["listen"]) is bool
    )


MAX_WAKE_WORDS = 50
# What the panel's own assistant page shows and edits; a panel may ignore them.
_VOICE_TEXT = {"name": 40, "rules": 4000, "language": 2}


def _valid_reader(reader: object) -> bool:
    """The voice the assistant reads with: the id of the list and its name (C-054)."""
    return (
        isinstance(reader, dict)
        and reader.keys() == {"id", "name"}
        and all(isinstance(text, str) for text in reader.values())
    )


def _valid_wake_words(words: object) -> bool:
    return (
        isinstance(words, list)
        and len(words) <= MAX_WAKE_WORDS
        and all(
            isinstance(word, dict)
            and word.keys() == {"id", "name"}
            and all(isinstance(text, str) and text for text in word.values())
            for word in words
        )
    )


def _valid_voice_config(args: dict[str, Any]) -> bool:
    pipeline = args.get("pipeline_id")
    return (
        args.keys()
        - {"wake_word", "offline_voice", "turn_on", "wake_words", "reader", "live"}
        - _VOICE_TEXT.keys()
        == {"configured", "pipeline_id", "tts_mode", "session"}
        and all(
            isinstance(args[key], str) and 0 < len(args[key]) <= most
            for key, most in _VOICE_TEXT.items()
            if key in args
        )
        and ("wake_words" not in args or _valid_wake_words(args["wake_words"]))
        and ("reader" not in args or _valid_reader(args["reader"]))
        and ("wake_word" not in args or _valid_pushed_wake(args["wake_word"]))
        and ("turn_on" not in args or _valid_turn_on(args["turn_on"]))
        and ("live" not in args or valid_live(args["live"]))
        and (
            args.get("offline_voice") is None
            or (
                isinstance(args["offline_voice"], str)
                and re.fullmatch("lumio-voice-[a-z0-9-]{1,52}", args["offline_voice"])
                is not None
            )
        )
        and type(args["configured"]) is bool
        and (pipeline is None or _page_key(pipeline))
        and args["tts_mode"] in TTS_MODES
        and valid_voice_session(args["session"])
    )


_HOME_ID = re.compile(r"[0-9A-Za-z_-]{8,64}")  # as the app reads it: HomeChange.id


def _is_home_id(value: object) -> bool:
    return isinstance(value, str) and _HOME_ID.fullmatch(value) is not None


def _valid_control_args(
    cmd: str, args: dict[str, Any], state: dict[str, Any] | None
) -> bool:
    simple = _valid_simple_control_args(cmd, args)
    if simple is not None:
        return simple
    if cmd == "ha_credentials":
        home = args.get("home", "")  # only for a panel with the ha_home cap (C-018)
        valid = (
            args.keys() - {"home"} == {"url", "token"}
            and isinstance(args["url"], str)
            and args["url"].startswith(("https://", "http://"))
            and isinstance(args["token"], str)
            and bool(args["token"])
            and ("home" not in args or _is_home_id(home))
        )
    elif cmd == "config":
        valid = _valid_config(args, state)
    elif cmd == "set_layout":
        valid = _valid_layout(args)
    elif cmd == "sync_templates":
        rows = args.get("templates")
        valid = (
            args.keys() == {"templates"}
            and isinstance(rows, list)
            and all(valid_template(row) for row in rows)
            and len({row["id"] for row in rows}) == len(rows)
        )
    elif cmd == "speak":
        msg = args.get("message")
        valid = (
            args.keys() <= {"message", "lang"}
            and isinstance(msg, str)
            and bool(msg.strip())
            and len(msg) <= _MAX_MESSAGE
            and args.get("lang", "vi") in ("vi", "en")
        )
    elif cmd == "set_wifi":
        valid = _valid_wifi(args)
    elif cmd in ("settings_visible", "edit_visible"):
        # Only settings_visible takes `escape`.
        valid = (
            args.keys()
            <= ({"visible", "escape"} if cmd == "settings_visible" else {"visible"})
            and type(args.get("visible")) is bool
            and type(args.get("escape", True)) is bool
        )
    elif cmd == "set_pin":
        pin = args.get("pin")
        valid = (
            args.keys() == {"pin"}
            and isinstance(pin, str)
            and re.fullmatch("[0-9]{4,8}", pin) is not None
        )
    elif cmd == "show_page":
        valid = args.keys() == {"page"} and _page_key(args["page"])
    elif cmd == "media_play":
        valid = (
            args.keys() <= {"url", "announce"}
            and media_cmd.valid_url(args.get("url"))
            and type(args.get("announce", False)) is bool
        )
    else:
        raise ProtocolError("unknown_command")
    return valid


SIMPLE_TILE_DOMAINS = (
    "light.",
    "cover.",
    "climate.",
    "fan.",
    "switch.",
    "input_boolean.",
    "media_player.",
    "scene.",
    "script.",
)
SIMPLE_TILES_MIN, SIMPLE_TILES_MAX, _MAX_TILE = 4, 6, 255


def valid_simple_mode(args: dict[str, Any]) -> bool:
    """C-012 `simple_mode`: {enabled, tiles?}; tiles are 4–6 distinct entity ids."""
    tiles = args.get("tiles", [])
    return (
        {"enabled"} <= args.keys() <= {"enabled", "tiles"}
        and type(args["enabled"]) is bool
        and isinstance(tiles, list)
        and ("tiles" not in args or SIMPLE_TILES_MIN <= len(tiles) <= SIMPLE_TILES_MAX)
        and len(set(map(str, tiles))) == len(tiles)
        and all(
            isinstance(tile, str)
            and len(tile) <= _MAX_TILE
            and "\n" not in tile
            and "\r" not in tile
            and tile.startswith(SIMPLE_TILE_DOMAINS)
            and len(tile.split(".", 1)[1]) > 0
            for tile in tiles
        )
    )


_ENERGY_KEYS = {
    "v",
    "unit",
    "currency",
    "hours",
    "days",
    "month_kwh",
    "month_cost",
    "vat",
    "tiers",
    "updated",
}
_HOURS, _DAYS, _MAX_TIERS, _MAX_TIMESTAMP, _MAX_KWH, _MAX_VAT = 24, 30, 10, 40, 1e7, 100


def _kwh(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and 0 <= value < _MAX_KWH
    )


def valid_energy_summary(args: dict[str, Any]) -> bool:
    """C-015 `energy_summary`: 24 hourly and 30 daily kWh plus EVN tiered cost."""
    tiers = args.get("tiers")
    return (
        args.keys() == _ENERGY_KEYS
        and args["v"] == 1
        and args["unit"] == "kWh"
        and args["currency"] == "VND"
        and isinstance(args["hours"], list)
        and len(args["hours"]) == _HOURS
        and isinstance(args["days"], list)
        and len(args["days"]) == _DAYS
        and all(_kwh(v) for v in args["hours"] + args["days"])
        and _kwh(args["month_kwh"])
        and type(args["month_cost"]) is int
        and args["month_cost"] >= 0
        and type(args["vat"]) in (int, float)
        and 0 <= args["vat"] <= _MAX_VAT
        and isinstance(tiers, list)
        and 0 < len(tiers) <= _MAX_TIERS
        and all(
            isinstance(t, dict)
            and t.keys() == {"up_to", "price", "kwh"}
            and (t["up_to"] is None or (type(t["up_to"]) is int and t["up_to"] > 0))
            and type(t["price"]) is int
            and t["price"] > 0
            and _kwh(t["kwh"])
            for t in tiers
        )
        and isinstance(args["updated"], str)
        and len(args["updated"]) <= _MAX_TIMESTAMP
    )


ENERGY_GROUPS = {"solar": 32, "grid": 4, "battery": 4}
MAX_ENERGY_NAME = 40
_SENSOR_ID = re.compile(r"sensor\.[a-z0-9_]+")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_ENERGY_ITEM_KEYS = {
    "solar": {"name", "w", "neg"},
    "grid": {"name", "w", "neg", "buy", "sell"},
    "battery": {"name", "w", "neg", "soc", "volt", "amp"},
}
_ENERGY_SUMS = {"solar", "home", "buy", "sell", "charge", "discharge"}


def valid_sensor_id(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) <= _MAX_TILE
        and _SENSOR_ID.fullmatch(value) is not None
    )


def _valid_energy_items(items: object, group: str) -> bool:
    def valid(key: str, value: object) -> bool:
        if key == "name":
            return isinstance(value, str) and 0 < len(value) <= MAX_ENERGY_NAME
        if key in ("w", "soc", "volt", "amp"):
            return valid_sensor_id(value)
        return type(value) is bool

    return (
        isinstance(items, list)
        and len(items) <= ENERGY_GROUPS[group]
        and all(
            isinstance(item, dict)
            and item.keys() <= _ENERGY_ITEM_KEYS[group]
            and all(valid(key, value) for key, value in item.items())
            for item in items
        )
    )


def _valid_energy_day(day: object) -> bool:
    def kwh(value: object) -> bool:
        return value is None or _kwh(value)

    return (
        isinstance(day, dict)
        and {"date", "until", "sum"} <= day.keys()
        and day.keys() <= {"date", "until", "sum", "solar", "home"}
        and isinstance(day["date"], str)
        and _DATE.fullmatch(day["date"]) is not None
        and type(day["until"]) is int
        and 0 <= day["until"] <= _HOURS
        and all(
            isinstance(day[key], list)
            and len(day[key]) == _HOURS
            and all(kwh(value) for value in day[key])
            for key in ("solar", "home")
            if key in day
        )
        and isinstance(day["sum"], dict)
        and day["sum"].keys() <= _ENERGY_SUMS
        and all(kwh(value) for value in day["sum"].values())
    )


def valid_energy_roles(args: dict[str, Any]) -> bool:
    """C-033 `energy_roles`: sensors to read and today's kWh; no group, no such flow."""
    return (
        {"v", "updated"} <= args.keys()
        and args.keys() <= {"v", "updated", "home", "day", *ENERGY_GROUPS}
        and args["v"] == 1
        and all(
            _valid_energy_items(args[group], group)
            for group in ENERGY_GROUPS
            if group in args
        )
        and (
            "home" not in args
            or (
                isinstance(args["home"], dict)
                and args["home"].keys() == {"w"}
                and valid_sensor_id(args["home"]["w"])
            )
        )
        and ("day" not in args or _valid_energy_day(args["day"]))
        and isinstance(args["updated"], str)
        and len(args["updated"]) <= _MAX_TIMESTAMP
    )


def command(
    id: int, cmd: str, args: dict[str, Any], *, state: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Build the v1 command envelope using the caller's sequence number."""
    if type(id) is not int or not isinstance(args, dict):
        raise ProtocolError("invalid_command")
    if not isinstance(cmd, str) or cmd not in _COMMANDS:
        raise ProtocolError("unknown_command")
    validate_args(cmd, args, state)
    return {"type": "command", "id": id, "cmd": cmd, "args": args}


# --- PLAN-048 analytics_v1 (C-011). Unknown fields drop the record, never the link.
_MAX_COUNT = 10_000_000
_MAX_POLICY = 1000
_MAX_PULL_RECORDS = 1000
_MAX_LOG_LINES, _MAX_LOG_LINE = 300, 500
_MAX_FRAMES, _MAX_FRAME, _MAX_CLASS = 30, 300, 200
CRASH_KINDS = ("crash", "anr", "ota_error", "boot_loop")
# Page keys are fixed names: area pages report "room" so area names never leave.
PAGE_KEYS = frozenset(
    {
        "camera",
        "energy",
        "home",
        "house",
        "message",
        "other",
        "room",
        "scenes",
        "settings",
        "store",
    }
)
HA_DOMAINS = frozenset(
    {
        "alarm_control_panel",
        "automation",
        "binary_sensor",
        "button",
        "calendar",
        "camera",
        "climate",
        "counter",
        "cover",
        "date",
        "datetime",
        "device_tracker",
        "event",
        "fan",
        "group",
        "humidifier",
        "image",
        "input_boolean",
        "input_button",
        "input_datetime",
        "input_number",
        "input_select",
        "input_text",
        "lawn_mower",
        "light",
        "lock",
        "media_player",
        "notify",
        "number",
        "person",
        "remote",
        "scene",
        "script",
        "select",
        "sensor",
        "siren",
        "switch",
        "text",
        "time",
        "timer",
        "todo",
        "update",
        "vacuum",
        "valve",
        "water_heater",
        "weather",
        "zone",
    }
)
_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
_CODE = re.compile(r"[A-Za-z0-9_]{1,40}")
_VERSION = re.compile(r"[0-9A-Za-z._+-]{1,40}")
_CLASS = re.compile(r"[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*){0,30}")
_THREAD = re.compile(r"[A-Za-z0-9_ .#-]{1,64}")
_FRAME = re.compile(
    r"(?:vn\.lumio|android|java)\.[\w$.<>-]{1,200}"
    r"\((?:[\w$.-]{1,100}(?::\d{1,6})?|Native Method|Unknown Source)\)"
)
_DAY = re.compile(r"20\d\d-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])")


type _Check = Callable[[Any], bool]


def _count(value: object) -> bool:
    return type(value) is int and 0 <= value <= _MAX_COUNT


def _enum(*allowed: str) -> _Check:
    return lambda value: isinstance(value, str) and value in allowed


def _match(pattern: re.Pattern[str]) -> _Check:
    return lambda value: isinstance(value, str) and pattern.fullmatch(value) is not None


def _counts(valid_key: _Check, limit: int = 64) -> _Check:
    return lambda value: (
        isinstance(value, dict)
        and len(value) <= limit
        and all(valid_key(k) and _count(v) for k, v in value.items())
    )


def _frames(value: object) -> bool:
    return (
        isinstance(value, list)
        and len(value) <= _MAX_FRAMES
        and all(
            isinstance(f, str) and len(f) <= _MAX_FRAME and _FRAME.fullmatch(f)
            for f in value
        )
    )


_VALID_VERSION = _match(_VERSION)
_VALID_ID = _match(_ID)
_VALID_CODE = _match(_CODE)
VOICE_ROUTES = ("local", "llm")
_VOICE_TTFA = frozenset(
    f"{route}_{bucket}"
    for route in VOICE_ROUTES
    for bucket in ("lt1000", "lt1500", "lt2000", "lt3000", "lt5000", "ge5000")
)
_VOICE_STAGES = frozenset(
    f"{route}_{stage}" for route in VOICE_ROUTES for stage in ("ttfa", "stt", "intent")
)
# C-064: the counts of `usage` that have names. A panel sends these names only, never
# one the user gave; tests/fixtures/usage_fields.json keeps app and server alike.
USAGE_KEYS: dict[str, frozenset[str]] = {
    "page_views": PAGE_KEYS,
    "card_taps": HA_DOMAINS | {"other"},
    "settings_tabs": frozenset(
        {
            "assistant",
            "cards",
            "datetime",
            "device",
            "home",
            "language",
            "light",
            "modules",
            "network",
            "night",
            "power",
            "privacy",
            "restart",
            "saver",
            "sensor",
            "speech",
            "text",
            "theme",
            "update",
            "volume",
        }
    ),
    "features": frozenset(
        {
            "call_in",
            "call_out",
            "card_edit",
            "guide_done",
            "quick_edit",
            "season_theme",
            "self_test",
            "text_change",
            "theme_try",
            "theme_use",
            "voice_pick",
        }
    ),
    "given_up": frozenset(
        {"call_out", "card_edit", "guide", "quick_edit", "self_test", "theme_try"}
    ),
    # 1 or 0, as the panel is set now: replaced, never summed.
    "choices": frozenset(
        {
            "auto_update",
            "calls",
            "motion_off",
            "night",
            "saver_off",
            "season",
            "simple",
            "sound_off",
            "text_own",
            "theme_own",
            "wake_word",
        }
    ),
}
ANALYTICS_FIELDS: dict[str, dict[str, _Check]] = {
    "usage": {
        **{name: _counts(keys.__contains__) for name, keys in USAGE_KEYS.items()},
        "scene_runs": _count,
        "voice_sessions": _count,
        "voice_errors": _counts(_VALID_CODE, 32),
        "camera_open_min": _count,
        "screensaver_min": _count,
        "settings_opens": _count,
        "quick_settings_opens": _count,
    },
    "activity": {
        "uptime_h": _count,
        "screen_on_min": _count,
        "boots": _count,
        "link_reconnects": _count,
        "link_offline_min": _count,
        "wifi_rssi_bucket": _enum("ge-60", "ge-70", "ge-80", "lt-80"),
        "ram_free_mb_p50": _count,
        "thermal_max_c": lambda v: type(v) is int and _MIN_CELSIUS <= v <= _MAX_CELSIUS,
        "overheat_events": _count,
        "app_version": _VALID_VERSION,
        "core_version": _VALID_VERSION,
        "rom_version": _VALID_VERSION,
        "board": _enum("j2", "j3", "e1", "h1"),
        "lang": _enum("vi", "en"),
    },
    "error": {"anr": _count, "ha_errors": _counts(_VALID_CODE, 32)},
    # PLAN-075 ★4 (app VoiceTiming.analytics): counts and summed milliseconds per
    # route only; no words, URLs or entity names. Usage consent, merged per day.
    "voice": {
        "turns": _counts(lambda k: k in VOICE_ROUTES, len(VOICE_ROUTES)),
        "ttfa": _counts(lambda k: k in _VOICE_TTFA, len(_VOICE_TTFA)),
        "stage_ms": _counts(lambda k: k in _VOICE_STAGES, len(_VOICE_STAGES)),
    },
    "crash": {
        "crash_id": _VALID_ID,
        "kind": _enum(*CRASH_KINDS),
        "exception": lambda v: (
            isinstance(v, str)
            and len(v) <= _MAX_CLASS
            and _CLASS.fullmatch(v) is not None
        ),
        "frames": _frames,
        "thread": _match(_THREAD),
        "app_version": _VALID_VERSION,
    },
    "ota": {
        "kind": _enum("app", "core", "rom", "voice"),
        "code": _VALID_CODE,
        "version": _VALID_VERSION,
    },
}


def _revision(value: object) -> bool:
    return type(value) is int and 0 <= value <= _MAX_REVISION


def valid_analytics_state(value: Any) -> bool:
    """State key `analytics`: {consent, rev, policy, pending?, crash?, crash_rev?}.

    `consent`/`rev` cover periodic usage; `crash`/`crash_rev` (PLAN-050 B02) the
    separate crash-report box, sent together by newer panels.
    """
    return (
        isinstance(value, dict)
        and {"consent", "rev", "policy"}
        <= value.keys()
        <= {"consent", "rev", "policy", "pending", "crash", "crash_rev"}
        and value["consent"] in (True, False, None)
        and _revision(value["rev"])
        and type(value["policy"]) is int
        and 0 <= value["policy"] <= _MAX_POLICY
        and _count(value.get("pending", 0))
        and ("crash" in value) == ("crash_rev" in value)
        and value.get("crash", False) in (True, False, None)
        and _revision(value.get("crash_rev", 0))
    )


def valid_analytics_args(cmd: str, args: dict[str, Any]) -> bool:
    if cmd == "set_analytics":
        # No `kind` means usage, which old panels expect (PLAN-048 §15).
        return (
            {"consent", "rev", "policy"}
            <= args.keys()
            <= {"consent", "rev", "policy", "kind"}
            and args.get("kind", "usage") in ("usage", "crash")
            and type(args["consent"]) is bool
            and _revision(args["rev"])
            and type(args["policy"]) is int
            and 1 <= args["policy"] <= _MAX_POLICY
        )
    if cmd == "analytics_pull":
        return (
            {"after_seq", "logs"} <= args.keys() <= {"after_seq", "logs", "crash_id"}
            and _revision(args["after_seq"])
            and type(args["logs"]) is bool
            and ("crash_id" not in args or _VALID_ID(args["crash_id"]))
        )
    if cmd == "analytics_ack":
        return args.keys() == {"upto_seq"} and _revision(args["upto_seq"])
    return not args  # analytics_wipe


def valid_crash_event(data: dict[str, Any]) -> bool:
    """Event `crash_reported`: exactly {crash_id, kind}."""
    return (
        data.keys() == {"crash_id", "kind"}
        and _VALID_ID(data["crash_id"])
        and data["kind"] in CRASH_KINDS
    )


ROLLBACK_REASONS = ("install", "menu", "hang", "health", "key")
_ROM_NAME = _match(re.compile(r"[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}(-dev)?"))


def valid_rom_rollback(data: dict[str, Any]) -> bool:
    """Event `update_rolled_back` that names the ROM taken back and the one running.

    Older panels send {} or only the kind; fields a newer panel adds are ignored.
    """
    return (
        data.get("kind") == "rom"
        and _ROM_NAME(data.get("version"))
        and _ROM_NAME(data.get("from"))
    )


def valid_analytics_record(record: Any) -> bool:
    """One pulled record: {seq, day, type, data} with allowlisted data only."""
    if not (
        isinstance(record, dict)
        and record.keys() == {"seq", "day", "type", "data"}
        and type(record["seq"]) is int
        and 1 <= record["seq"] <= _MAX_REVISION
        and _match(_DAY)(record["day"])
        and isinstance(record["type"], str)
        and record["type"] in ANALYTICS_FIELDS
        and isinstance(record["data"], dict)
    ):
        return False
    fields = ANALYTICS_FIELDS[record["type"]]
    return all(
        key in fields and fields[key](value) for key, value in record["data"].items()
    )


def known_analytics_record(record: Any) -> dict[str, Any] | None:
    """What this version knows of a pulled record, None when that is nothing.

    Panels are updated before Home Assistant is: a new counter must not cost the whole
    day. A crash or an update is one thing and is taken whole or not at all.
    """
    if valid_analytics_record(record):
        return cast(dict[str, Any], record)
    if not (
        isinstance(record, dict)
        and isinstance(record.get("data"), dict)
        and isinstance(record.get("type"), str)
        and record["type"] in ANALYTICS_FIELDS.keys() - {"crash", "ota"}
    ):
        return None
    fields = ANALYTICS_FIELDS[record["type"]]
    data: dict[str, Any] = {}
    for key, value in record["data"].items():
        if (check := fields.get(key)) is None:
            continue
        kept = (
            {k: v for k, v in value.items() if check({k: v})}
            if isinstance(value, dict)
            else value
        )
        if kept != {} and check(kept):
            data[key] = kept
    known = {**record, "data": data}
    return known if data and valid_analytics_record(known) else None


def parse_analytics_pull(
    result: Any,
) -> tuple[list[dict[str, Any]], int, bool, list[str]]:
    """Return (valid records, next_seq, more, redacted log lines)."""
    if not (
        isinstance(result, dict)
        and {"records", "next_seq", "more"} <= result.keys()
        and isinstance(result["records"], list)
        and len(result["records"]) <= _MAX_PULL_RECORDS
        and _revision(result["next_seq"])
        and type(result["more"]) is bool
        and isinstance(result.get("logs", []), list)
    ):
        raise ProtocolError("invalid_analytics")
    lines = [
        redact(line[:_MAX_LOG_LINE])
        for line in result.get("logs", [])[:_MAX_LOG_LINES]
        if isinstance(line, str)
    ]
    records = [r for x in result["records"] if (r := known_analytics_record(x))]
    return records, result["next_seq"], result["more"], lines


# Plan 3.3 redaction (C-011). The app's Redactor.RULES holds the same pattern texts
# in the same order and both run tests/fixtures/redact_vectors.json. Patterns use
# only syntax that Python re, the desktop JVM and Android 6 ICU read alike: explicit
# ASCII classes instead of \w \b \d \s (Unicode-aware in Python and ICU, ASCII on
# the JVM), scoped (?i:...) instead of flags, and no class opening with ":" (ICU
# reads "[:x:]" as a POSIX set).
_W = "A-Za-z0-9_"
_SP = "\t\n\x0b\f\r "
_HEX4 = "[0-9A-Fa-f]{1,4}"
# Redaction covers every HA domain, wider than the entity domains the panel accepts.
_REDACT_DOMAINS = HA_DOMAINS | {
    "assist_satellite",
    "conversation",
    "stt",
    "sun",
    "timer_list",
    "tts",
}
REDACT_RULES: tuple[tuple[str, str], ...] = (
    (f"(?<![{_W}])(?i:bearer)[{_SP}]+[^{_SP}]+", "<redacted:token>"),
    (
        f"(?<![{_W}])([A-Za-z][A-Za-z0-9+.-]{{0,30}})://[^{_SP}\"'<>]+",
        r"\1://<redacted:url>",
    ),
    (
        "(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}",
        "<redacted:email>",
    ),
    (
        f"(?<![{_W}])((?i:b?ssid)(?:[{_SP}]*[=:][{_SP}]*|[{_SP}]+)(?=[\"'])"
        f"|(?i:b?ssid)[{_SP}]*[=:][{_SP}]*)"
        f"(\"[^\"]*\"|'[^']*'|[^{_SP},;]+)",
        r"\1<redacted:ssid>",
    ),
    (
        f"(?<![{_W}:])(?:[0-9A-Fa-f]{{2}}[-:]){{5}}[0-9A-Fa-f]{{2}}(?![{_W}:])",
        "<redacted:mac>",
    ),
    (
        f"(?<![{_W}:.])(?:(?:{_HEX4}:){{7}}{_HEX4}"
        f"|(?:{_HEX4}:){{1,7}}:(?:{_HEX4}(?::{_HEX4}){{0,6}})?"
        f"|::{_HEX4}(?::{_HEX4}){{0,6}})(?:%[{_W}]+)?(?![{_W}:])",
        "<redacted:ip>",
    ),
    (f"(?<![{_W}.])(?:[0-9]{{1,3}}\\.){{3}}[0-9]{{1,3}}(?![{_W}.])", "<redacted:ip>"),
    (
        f"(?<![{_W}+])(?:(?:\\+84|84|0)[35789][0-9]{{8}}"
        f"|0[0-9]{{2,3}}[ .][0-9]{{3,4}}[ .][0-9]{{3,4}}"
        f"|\\+[0-9][0-9 .-]{{6,16}}[0-9])(?![{_W}])",
        "<redacted:phone>",
    ),
    (
        f"(?:/sdcard|/storage|/data|/mnt)(?:/[^{_SP}/\"']+)*/([^{_SP}/\"']+)",
        r"<redacted:path>/\1",
    ),
    (f"(?<![{_W}])VS[0-9][0-9A-Z]{{10}}(?![{_W}])", "<redacted:serial>"),
    (
        f"(?<![{_W}+/-])(?=[A-Za-z_+/-]*[0-9])(?=[0-9_+/-]*[A-Za-z])"
        f"[A-Za-z0-9+/_-]{{20,}}={{0,2}}(?![{_W}+/=-])",
        "<redacted:token>",
    ),
    (
        f"(?<![{_W}.])(?:"
        + "|".join(sorted(_REDACT_DOMAINS, key=lambda d: (-len(d), d)))
        + f")\\.[a-z0-9_]+(?![{_W}.])",
        "<redacted:entity>",
    ),
)
_REDACTIONS = tuple((re.compile(pattern), repl) for pattern, repl in REDACT_RULES)


def redact(text: str) -> str:
    """Replace personal data in free text with `<redacted:kind>` markers."""
    for pattern, replacement in _REDACTIONS:
        text = pattern.sub(replacement, text)
    return text
