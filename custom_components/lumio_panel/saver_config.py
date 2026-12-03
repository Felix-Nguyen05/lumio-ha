# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Contract C-019 `saver_config` v1.1: validation, presets and patches.

Standard library only: the simulator loads this file by path, and the panel
(Java `SaverConfig`) must give the same answers on the shared vectors in
`ha/tests/fixtures/saver_config`.
"""

import copy
import re
from typing import Any

MAX_REVISION = 2147483647
PRESETS = ("scene", "classic", "photo", "minimal", "dashboard", "custom")
LAYOUTS = ("stack", "split", "overlay", "center")
BACKGROUNDS = ("scene", "image", "album", "color")
FITS = ("cover", "contain")
ZONES = ("main", "side", "bar")
NIGHT_MODES = ("clock", "dim")
# C-019 1.1: optional root key `clock`, only for panels with cap `saver_clock`.
CLOCK_STYLES = ("digital", "analog", "solar", "lunar", "bold")
CLOCK_KEYS = frozenset({"style"})
DEFAULT_CLOCK = {"style": "digital"}
BLOCK_IDS = (
    "clock",
    "date",
    "lunar",
    "weather",
    "aqi",
    "indoor",
    "activity",
    "notices",
    "sensors",
)
_TIME_BLOCKS = ("clock", "date", "lunar")  # home zone "main"; the rest live in "side"
MAX_IMAGES, MAX_SENSORS, MAX_ORDER, MAX_ENTITY = 24, 4, 15, 255
IMAGE_ID = re.compile(r"[dh]-[0-9a-f]{16}\.jpg")
_COLOR = re.compile(r"#[0-9A-Fa-f]{6}")
_ENTITY = re.compile(r"[a-z_]+\.[a-z0-9_]+")
_TOP = ("version", "revision", "preset", "layout", "background", "blocks")
TOP_KEYS = frozenset({*_TOP, "sensors", "brightness", "night"})
BACKGROUND_KEYS = frozenset(
    {"type", "scene", "color", "image", "images", "interval_s", "shuffle", "fit", "dim"}
)
NIGHT_KEYS = frozenset({"mode", "brightness"})
_BLOCK_KEYS = frozenset({"id", "on", "zone", "order"})
# Preset table (C-019 §1.3): layout, background type (photo decides later),
# blocks switched on per zone in order, and night.mode.
_PRESETS: dict[str, tuple[str, str | None, tuple[tuple[str, str], ...], str]] = {
    "scene": (
        "stack",
        "scene",
        (("clock", "main"), ("date", "main"), ("lunar", "main"))
        + (("weather", "side"), ("indoor", "side")),
        "clock",
    ),
    "classic": (
        "split",
        "color",
        (("clock", "main"), ("date", "main"), ("lunar", "main"))
        + (("weather", "side"), ("aqi", "side"), ("indoor", "side"))
        + (("activity", "side"),),
        "dim",
    ),
    "photo": (
        "overlay",
        None,
        (("clock", "bar"), ("date", "bar"), ("weather", "bar")),
        "dim",
    ),
    "minimal": ("center", "color", (("clock", "main"),), "clock"),
    "dashboard": (
        "split",
        "color",
        (("clock", "main"), ("date", "main"), ("weather", "side"))
        + (("aqi", "side"), ("sensors", "side"), ("notices", "side")),
        "dim",
    ),
}


class SaverError(Exception):
    """A C-019 error code: `invalid_args` or `stale_revision`."""

    def __init__(self, code: str = "invalid_args") -> None:
        super().__init__(code)
        self.code = code


def _int(value: object, low: int, high: int) -> bool:
    return type(value) is int and low <= value <= high


def _check_background_field(key: str, value: object) -> bool:  # noqa: PLR0911
    if key == "type":
        return value in BACKGROUNDS
    if key == "scene":
        return isinstance(value, str) and value != "flat"
    if key == "color":
        return isinstance(value, str) and _COLOR.fullmatch(value) is not None
    if key == "image":
        return value is None or (
            isinstance(value, str) and IMAGE_ID.fullmatch(value) is not None
        )
    if key == "images":
        return (
            isinstance(value, list)
            and len(value) <= MAX_IMAGES
            and all(isinstance(i, str) and IMAGE_ID.fullmatch(i) for i in value)
            and len(set(value)) == len(value)
        )
    if key == "interval_s":
        return _int(value, 10, 3600)
    if key == "shuffle":
        return type(value) is bool
    if key == "fit":
        return value in FITS
    return key == "dim" and _int(value, 0, 80)


def _check_blocks(value: object) -> bool:
    if not isinstance(value, list) or len(value) != len(BLOCK_IDS):
        return False
    seen: set[tuple[str, int]] = set()
    for block in value:
        if not (
            isinstance(block, dict)
            and block.keys() == _BLOCK_KEYS
            and type(block["on"]) is bool
            and block["zone"] in ZONES
            and _int(block["order"], 0, MAX_ORDER)
        ):
            return False
        seen.add((block["zone"], block["order"]))
    ids = [b["id"] for b in value]
    return sorted(ids, key=str) == sorted(BLOCK_IDS) and len(seen) == len(value)


def _check_field(key: str, value: object) -> bool:  # noqa: PLR0911
    """Type and range of one top-level field; sub-objects may be partial."""
    if key == "version":
        return type(value) is int and value == 1
    if key == "revision":
        return _int(value, 0, MAX_REVISION)
    if key == "preset":
        return value in PRESETS
    if key == "layout":
        return value in LAYOUTS
    if key == "background":
        return (
            isinstance(value, dict)
            and value.keys() <= BACKGROUND_KEYS
            and all(_check_background_field(k, v) for k, v in value.items())
        )
    if key == "blocks":
        return _check_blocks(value)
    if key == "sensors":
        return (
            isinstance(value, list)
            and len(value) <= MAX_SENSORS
            and all(
                isinstance(s, str) and len(s) <= MAX_ENTITY and _ENTITY.fullmatch(s)
                for s in value
            )
            and len(set(value)) == len(value)
        )
    if key == "brightness":
        return _int(value, 5, 40)
    if key == "clock":
        return (
            isinstance(value, dict)
            and value.keys() == CLOCK_KEYS
            and value["style"] in CLOCK_STYLES
        )
    if key == "night":
        return (
            isinstance(value, dict)
            and value.keys() <= NIGHT_KEYS
            and ("mode" not in value or value["mode"] in NIGHT_MODES)
            and ("brightness" not in value or _int(value["brightness"], 1, 10))
        )
    return False


def _sort_key(block: dict[str, Any]) -> tuple[int, int, str]:
    return ZONES.index(block["zone"]), block["order"], block["id"]


def _top_keys(config: dict[str, Any], clock: bool) -> bool:
    """`clock` may be absent (= digital); a panel without the cap refuses it."""
    return config.keys() == TOP_KEYS or (
        clock and config.keys() == TOP_KEYS | {"clock"}
    )


def validate(
    config: object, themes: list[str] | tuple[str, ...], *, clock: bool = True
) -> dict[str, Any]:
    """Return a normalized copy (blocks sorted) or raise `SaverError`."""
    if not (
        isinstance(config, dict)
        and _top_keys(config, clock)
        and all(_check_field(k, v) for k, v in config.items())
        and config["background"].keys() == BACKGROUND_KEYS
        and config["night"].keys() == NIGHT_KEYS
    ):
        raise SaverError
    background = config["background"]
    if (
        background["scene"] not in themes
        or (background["type"] == "scene") != (config["layout"] == "stack")
        or (background["type"] == "image" and background["image"] is None)
        or (background["type"] == "album" and not background["images"])
        or (
            background["image"] is not None
            and background["image"] not in background["images"]
        )
    ):
        raise SaverError
    result = copy.deepcopy(config)
    result["blocks"].sort(key=_sort_key)
    return result


def preset_blocks(on: tuple[tuple[str, str], ...]) -> list[dict[str, Any]]:
    """On blocks in table order; off blocks follow in their home zone."""
    blocks: dict[str, dict[str, Any]] = {}
    next_order: dict[str, int] = {}
    for block_id, zone in on:
        blocks[block_id] = {
            "id": block_id,
            "on": True,
            "zone": zone,
            "order": next_order.get(zone, 0),
        }
        next_order[zone] = next_order.get(zone, 0) + 1
    for block_id in BLOCK_IDS:
        if block_id not in blocks:
            zone = "main" if block_id in _TIME_BLOCKS else "side"
            blocks[block_id] = {
                "id": block_id,
                "on": False,
                "zone": zone,
                "order": next_order.get(zone, 0),
            }
            next_order[zone] = next_order.get(zone, 0) + 1
    return sorted(blocks.values(), key=_sort_key)


def load_preset(config: dict[str, Any], name: str) -> dict[str, Any]:
    """Apply a preset row; library, timing, dim, sensors and brightness stay."""
    if name not in _PRESETS:
        raise SaverError
    layout, kind, on, night_mode = _PRESETS[name]
    result = copy.deepcopy(config)
    background = result["background"]
    image = None
    if kind is None:  # photo: depends on the library size
        images = background["images"]
        if not images:
            raise SaverError
        kind = "album" if len(images) >= 2 else "image"  # noqa: PLR2004
        image = images[0] if kind == "image" else None
    background.update(type=kind, scene="glass", color="#000000", image=image)
    result.update(preset=name, layout=layout, blocks=preset_blocks(on))
    result["night"]["mode"] = night_mode
    return result


def default_config() -> dict[str, Any]:
    """Preset `scene` at revision 0 (the panel's first-run value)."""
    base = {
        "version": 1,
        "revision": 0,
        "preset": "scene",
        "layout": "stack",
        "background": {
            "type": "scene",
            "scene": "glass",
            "color": "#000000",
            "image": None,
            "images": [],
            "interval_s": 30,
            "shuffle": True,
            "fit": "cover",
            "dim": 35,
        },
        "blocks": [],
        "sensors": [],
        "brightness": 12,
        "night": {"mode": "clock", "brightness": 2},
    }
    return load_preset(base, "scene")


def check_patch(patch: object, *, clock: bool = True) -> dict[str, Any]:
    """Step 1 (C-019 §2): shape, types, unknown keys and preset rules."""
    allowed = TOP_KEYS - {"version"} | ({"clock"} if clock else set())
    if not (
        isinstance(patch, dict)
        and "revision" in patch
        and patch.keys() <= allowed
        and all(_check_field(k, v) for k, v in patch.items())
    ):
        raise SaverError
    if "preset" in patch and (patch["preset"] == "custom" or len(patch) != 2):  # noqa: PLR2004
        raise SaverError
    return patch


def apply_patch(
    current: dict[str, Any],
    patch: object,
    themes: list[str] | tuple[str, ...],
    *,
    clock: bool = True,
) -> tuple[dict[str, Any], bool]:
    """Return (new config, changed). Raises `SaverError` and changes nothing."""
    checked = check_patch(patch, clock=clock)
    if checked["revision"] != current["revision"]:
        raise SaverError("stale_revision")
    if "preset" in checked:
        merged = load_preset(current, checked["preset"])
    else:
        merged = copy.deepcopy(current)
        for key, value in checked.items():
            if key in ("background", "night"):
                merged[key].update(copy.deepcopy(value))
            elif key != "revision":
                merged[key] = copy.deepcopy(value)
    merged = validate(merged, themes, clock=clock)
    before = validate(current, themes, clock=clock) if current else current
    changed = _without_revision(merged) != _without_revision(before)
    if not changed:
        return before, False
    if "preset" not in checked:
        merged["preset"] = "custom"
    if current["revision"] >= MAX_REVISION:
        raise SaverError
    merged["revision"] = current["revision"] + 1
    return merged, True


def _without_revision(config: dict[str, Any]) -> dict[str, Any]:
    # An absent clock is digital: setting digital on such a config is no change.
    return {"clock": DEFAULT_CLOCK} | {
        k: v for k, v in config.items() if k != "revision"
    }


def clock_style(config: dict[str, Any]) -> str:
    """The clock face a config shows (C-019 1.1, absent = digital)."""
    style: str = config.get("clock", DEFAULT_CLOCK)["style"]
    return style


def image_ids(config: dict[str, Any]) -> set[str]:
    """Every image id the config still references."""
    background = config["background"]
    ids = set(background["images"])
    if background["image"]:
        ids.add(background["image"])
    return ids
