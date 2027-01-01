# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Find the devices of a copy again in a home that names them otherwise (C-060).

In another Home Assistant the lamp of the hall may be `light.0x0017` instead of
`light.hall`. What stays is the serial number behind it, else its name and its room.
"""

import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping
from difflib import get_close_matches
from typing import Any, NamedTuple, cast

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import slugify

from .backup_store import Copy
from .home_rule import HOME

# What a panel may have on a board, in the pull-down, among its scenes or as a source.
DOMAINS = (
    "alarm_control_panel|automation|binary_sensor|button|calendar|camera|climate|cover"
    "|device_tracker|event|fan|humidifier|image|input_boolean|input_button"
    "|input_datetime|input_number|input_select|input_text|lawn_mower|light|lock"
    "|media_player|number|person|remote|scene|script|select|sensor|siren|sun|switch"
    "|text|timer|todo|update|vacuum|valve|water_heater|weather|zone"
)
_ENTITY = re.compile(rf"(?<![\w.-])(?:{DOMAINS})\.[a-z0-9_]+(?![\w.-])")
SAME, NAMED, CODE, MISSING = "same", "name", "id", "missing"
_NEAR = 3  # devices proposed for one that was not found
_NEAR_ENOUGH = 0.55


class Found(NamedTuple):
    """Where a device of the copy is now."""

    to: str | None
    how: str  # SAME: sure; NAMED: by its name; CODE: only the entity id; MISSING
    near: tuple[str, ...] = ()


# ---- what a copy tells about its devices ----


def _each(value: object, use: Callable[[str], str]) -> Any:
    """The same value with `use` on every text in it, keys too."""
    if isinstance(value, str):
        return use(value)
    if isinstance(value, list):
        return [_each(item, use) for item in value]
    if isinstance(value, dict):
        return {use(key): _each(item, use) for key, item in value.items()}
    return value


def entity_ids(*values: object) -> set[str]:
    found: set[str] = set()

    def look(text: str) -> str:
        found.update(_ENTITY.findall(text))
        return text

    for value in values:
        _each(value, look)
    return found


def area_ids(layout: Mapping[str, Any], prefs: Mapping[str, Any]) -> set[str]:
    """The pages that may be rooms, and the room of the panel."""
    rail = layout.get("rail", {})
    found = {*layout.get("pages", {}), *layout.get("grids", {}), rail.get("main")}
    found |= {board["id"] for board in rail.get("boards", ())}
    found.add(prefs.get("panel_area"))
    return {name for name in found if isinstance(name, str)} - {HOME}


@callback
def _hash(row: er.RegistryEntry) -> str:
    """Tells a device again without giving its serial number away in the file."""
    text = f"{row.platform}|{row.domain}|{row.unique_id}"
    return hashlib.sha256(text.encode()).hexdigest()[:16]


@callback
def describe(hass: HomeAssistant, ids: Iterable[str]) -> dict[str, dict[str, str]]:
    """Name, room, device and identity of these, as far as they are here."""
    entities, devices = er.async_get(hass), dr.async_get(hass)
    areas = ar.async_get(hass)
    found = {}
    for entity_id in ids:
        state, row = hass.states.get(entity_id), entities.async_get(entity_id)
        if state is None and row is None:
            continue
        device = devices.async_get(row.device_id) if row and row.device_id else None
        area_id = (row and row.area_id) or (device and device.area_id)
        area = areas.async_get_area(area_id) if area_id else None
        about = {
            "name": state.name
            if state
            else row and (row.name or row.original_name or row.entity_id),
            "area": area and area.name,
            "device": device and (device.name_by_user or device.name),
            "unique": row and _hash(row),
        }
        found[entity_id] = {key: str(value) for key, value in about.items() if value}
    return found


@callback
def everything(hass: HomeAssistant) -> dict[str, dict[str, str]]:
    """All devices of this home that a panel could show."""
    ids = {state.entity_id for state in hass.states.async_all()}
    ids |= {
        row.entity_id
        for row in er.async_get(hass).entities.values()
        if not row.disabled
    }
    return describe(hass, (i for i in ids if _ENTITY.fullmatch(i)))


@callback
def area_names(hass: HomeAssistant) -> dict[str, str]:
    return {area.id: area.name for area in ar.async_get(hass).async_list_areas()}


# ---- finding them again ----


def _plain(text: str | None) -> str:
    return " ".join(unicodedata.normalize("NFC", text or "").casefold().split())


def _domain(entity_id: str) -> str:
    return entity_id.partition(".")[0]


def find(
    wanted: Mapping[str, Mapping[str, str]], home: Mapping[str, Mapping[str, str]]
) -> dict[str, Found]:
    """wanted: what the copy knows of its devices, which may be nothing.

    The surest way goes first for all of them, and a device here is taken only once.
    """
    index: dict[tuple[str, ...], list[str]] = defaultdict(list)
    for entity_id, about in home.items():
        domain, name = _domain(entity_id), _plain(about.get("name"))
        index["unique", about.get("unique", entity_id)].append(entity_id)
        index["room", domain, name, _plain(about.get("area"))].append(entity_id)
        index["name", domain, name].append(entity_id)
        index["slug", domain, slugify(about.get("name"))].append(entity_id)

    found: dict[str, Found] = {}
    taken: set[str] = set()

    def same_code(old: str, about: Mapping[str, str]) -> str | None:
        here = home.get(old)
        name = about.get("name")
        sure = here is not None and (
            not name or _plain(name) == _plain(here.get("name"))
        )
        # Another serial number under the same name and code is what a new home gives
        # the same lamp when it was added anew.
        return old if sure else None

    def only(*key: str) -> str | None:
        free = [i for i in index.get(key, ()) if i not in taken]
        return free[0] if len(free) == 1 else None

    def by_name(old: str, about: Mapping[str, str]) -> str | None:
        name = _plain(about.get("name"))
        return only("name", _domain(old), name) if name else None

    def by_room(old: str, about: Mapping[str, str]) -> str | None:
        name, area = _plain(about.get("name")), _plain(about.get("area"))
        return only("room", _domain(old), name, area) if name and area else None

    def by_slug(old: str, about: Mapping[str, str]) -> str | None:
        """Nobody noted a name: the code is often made of it."""
        domain, _, code = old.partition(".")
        return None if about.get("name") else only("slug", domain, code)

    ways: tuple[tuple[str, Callable[[str, Mapping[str, str]], str | None]], ...] = (
        (SAME, lambda _, about: only("unique", about.get("unique", ""))),
        (SAME, same_code),
        (NAMED, by_room),
        (NAMED, by_name),
        (NAMED, by_slug),
        (CODE, lambda old, _: old if old in home else None),
    )
    for how, way in ways:
        for old in sorted(wanted.keys() - found.keys()):
            to = way(old, wanted[old])
            if to and to not in taken:
                found[old] = Found(to, how)
                taken.add(to)
    for old in wanted.keys() - found.keys():
        found[old] = Found(None, MISSING, _near(old, wanted[old], home, taken))
    return found


def _near(
    old: str,
    about: Mapping[str, str],
    home: Mapping[str, Mapping[str, str]],
    taken: set[str],
) -> tuple[str, ...]:
    domain, _, code = old.partition(".")
    names: dict[str, str] = {}
    for entity_id, here in home.items():
        if _domain(entity_id) == domain and entity_id not in taken:
            names.setdefault(slugify(here.get("name") or entity_id), entity_id)
    name = slugify(about["name"]) if about.get("name") else code
    close = get_close_matches(name, names, _NEAR, _NEAR_ENOUGH)
    return tuple(names[text] for text in close)


def find_areas(wanted: Mapping[str, str], home: Mapping[str, str]) -> dict[str, str]:
    """Old room id -> the one here with the same name; only what changes."""
    by_name = {_plain(name): area_id for area_id, name in home.items()}
    return {
        old: new
        for old, name in wanted.items()
        if _plain(home.get(old)) != _plain(name)
        and (new := by_name.get(_plain(name))) is not None
    }


# ---- writing them into the copy ----


def remap(
    copy: Copy, entities: Mapping[str, str | None], areas: Mapping[str, str]
) -> Copy:
    """The copy with other device and room ids. A device that is None loses its card."""
    gone = {old for old, new in entities.items() if new is None}

    def change(text: str) -> str:
        return _ENTITY.sub(lambda hit: entities.get(hit[0]) or hit[0], text)

    prefs = dict(copy["backup"]["prefs"])
    chosen = prefs.get("selectedEntities")
    if isinstance(chosen, list):
        kept = [i for i in chosen if i not in gone]
        prefs["selectedEntities"] = list(dict.fromkeys(_each(kept, change)))
    quick = prefs.get("quick_tiles")
    if isinstance(quick, str):  # QuickGrid: one tile between two ";"
        tiles = [t for t in quick.split(";") if not gone.intersection(entity_ids(t))]
        prefs["quick_tiles"] = ";".join(tiles)
    for key, value in prefs.items():
        if key not in ("selectedEntities", "layout_config", "panel_name"):
            prefs[key] = _each(value, change)
    if isinstance(area := prefs.get("panel_area"), str):
        prefs["panel_area"] = areas.get(area, area)
    states = dict(copy["states"])
    if layout := states.get("layout_config"):
        states["layout_config"] = _layout(layout, change, gone, areas)
        text = json.dumps(states["layout_config"], ensure_ascii=False)
        prefs["layout_config"] = text
    backup = {**copy["backup"], "prefs": prefs}
    return cast(Copy, {**copy, "backup": backup, "states": states})


def _layout(
    layout: dict[str, Any],
    change: Callable[[str], str],
    gone: set[str],
    areas: Mapping[str, str],
) -> dict[str, Any]:
    new = dict(layout)
    pages: dict[str, list[dict[str, Any]]] = {}
    for page, tiles in layout.get("pages", {}).items():
        kept: dict[str, dict[str, Any]] = {}
        for tile in tiles:
            if tile["id"] not in gone:
                tile_id = change(tile["id"])
                kept.setdefault(tile_id, {**tile, "id": tile_id})
        name = areas.get(page, page)
        if kept and name not in pages:
            pages[name] = list(kept.values())
    old = layout.get("grids", {})
    grids = {areas.get(page, page): grid for page, grid in old.items()}
    for key, value in (
        ("pages", pages),
        ("grids", {page: grid for page, grid in grids.items() if page in pages}),
    ):
        if key in layout:
            new[key] = value
    if rail := layout.get("rail"):
        boards, seen = [], set()
        for board in rail.get("boards", ()):
            board_id = areas.get(board["id"], board["id"])
            if board_id not in seen:
                seen.add(board_id)
                boards.append({**board, "id": board_id})
        new["rail"] = {**rail, "boards": boards}
        if "main" in rail:
            new["rail"]["main"] = areas.get(rail["main"], rail["main"])
    return new
