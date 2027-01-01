# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Which devices come to the Home page of the panels by themselves (C-044).

A panel puts everything it can draw on a Home page nobody has arranged. Unless the
owner allows all, only what has a room in Home Assistant belongs there, so Home
Assistant writes that page: again whenever rooms or devices change, for as long as the
page is the one written here. A page somebody arranged is theirs and stays as it is.
"""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.websocket_api.decorators import (
    async_response,
    require_admin,
    websocket_command,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.dispatcher import (
    async_dispatcher_connect,
    async_dispatcher_send,
)
from homeassistant.helpers.storage import Store
from homeassistant.util.hass_dict import HassKey

from .client import LinkCommandError
from .const import DOMAIN
from .entries import of_inverter, of_panel

if TYPE_CHECKING:
    from collections.abc import Iterator

    from homeassistant.components.websocket_api.connection import ActiveConnection
    from homeassistant.core import Event

    from .coordinator import LumioConfigEntry
    from .protocol import Hello

    type Page = list[dict[str, Any]]

_LOGGER = logging.getLogger(__name__)
_RULE: HassKey[HomeRule] = HassKey(f"{DOMAIN}_home_rule")
_STORE_KEY = f"{DOMAIN}.home_rule"
_SIGNAL = f"{DOMAIN}_home_rule"

HOME = "home"
COOLDOWN = 5.0  # s: a new integration registers its devices one by one
UNCONFIRMED = 3  # the panel takes the page but never reports it: stop asking
PAGE_TILES, ALL_TILES = 256, 512  # LayoutConfig.MAX_TILES, MAX_TOTAL_TILES

# As lumio-manage-data.js, which has it from the app: DomainMap.kind and TileRules.
# Scenes and scripts have a page of their own.
_CONTROLS = frozenset(
    {
        "alarm_control_panel",
        "camera",
        "climate",
        "cover",
        "fan",
        "input_boolean",
        "input_number",
        "light",
        "lock",
        "media_player",
        "switch",
    }
)
_CLASSES = {
    "sensor": frozenset({"temperature", "humidity", "power", "energy"}),
    "binary_sensor": frozenset({"door", "garage_door", "opening", "motion"}),
}
_WIDE = frozenset({"light", "alarm_control_panel"})
_LARGE = frozenset({"cover", "climate", "camera"})
# C-048: the card that counts these for the whole home; without any it is empty.
HOUSE = "lumio_house"
_COUNTED = frozenset({"camera", "climate", "cover", "fan", "light", "lock"})
# Never kept back: nobody should miss smoke because the sensor has no room yet.
ALWAYS = frozenset({"smoke", "gas", "carbon_monoxide", "moisture"})


class HomeRule:
    """The rule of the house and the pages written for it."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, 1, _STORE_KEY)
        self.everything = False
        # Entry id -> the pages last written, newest last. Two while the panel has not
        # reported the newest: it may still have the one before.
        self._written: dict[str, list[Page]] = {}

    async def async_load(self) -> None:
        stored = await self._store.async_load() or {}
        self.everything = stored.get("all", False)
        self._written = stored.get("written", {})

    async def _async_save(self) -> None:
        entries = self._hass.config_entries
        self._written = {
            key: pages
            for key, pages in self._written.items()
            if entries.async_get_entry(key)
        }
        await self._store.async_save({"all": self.everything, "written": self._written})

    async def async_allow_all(self, everything: bool) -> None:
        self.everything = everything
        await self._async_save()
        async_dispatcher_send(self._hass, _SIGNAL)

    def wrote(self, entry_id: str, page: Page) -> bool:
        return page in self._written.get(entry_id, ())

    async def async_note(self, entry_id: str, *pages: Page) -> None:
        """Remember these as written here; none: the page is somebody else's."""
        kept = [page for page in pages if page]  # an empty one is no page
        if kept == self._written.get(entry_id, []):
            return
        self._written.pop(entry_id, None)
        if kept:
            self._written[entry_id] = kept
        await self._async_save()


def _draws(hello: Hello, domain: str, kind: str | None) -> bool:
    if domain in _CONTROLS or domain in (hello.entity_domains or ()):
        return True
    if domain == "humidifier":
        major = hello.sw_version.split(".")[0]
        return major.isdecimal() and int(major) >= 1
    more = {
        "sensor": hello.sensor_classes,
        "binary_sensor": hello.binary_sensor_classes,
    }
    return kind in _CLASSES.get(domain, ()) or kind in (more.get(domain) or ())


def _late(domain: str, kind: str | None) -> int:
    """HaRegistry.newOnesLast: what the app learnt to draw later comes behind."""
    if domain == "humidifier":
        return 2
    if domain in _CLASSES:
        return 0 if kind in _CLASSES[domain] else 1 if kind == "window" else 3
    return 0 if domain in _CONTROLS else 4


def _tile(entity_id: str) -> dict[str, Any]:
    domain = entity_id.split(".", 1)[0]
    large = domain in _LARGE
    return {
        "id": entity_id,
        "w": 2 if large or domain in _WIDE else 1,
        "h": 2 if large else 1,
    }


def _drawn(
    hass: HomeAssistant, hello: Hello
) -> Iterator[tuple[er.RegistryEntry, str | None, bool]]:
    """What the panel can put on its home page: entity, class, whether it has a room."""
    areas = ar.async_get(hass).areas
    devices = dr.async_get(hass)

    def has_room(row: er.RegistryEntry, device: dr.DeviceEntry | None) -> bool:
        if row.area_id:
            return row.area_id in areas
        # A part of a device is where the device is (Home Assistant 2026.8).
        parent = getattr(device, "parent_device_id", None)
        whole = devices.async_get(parent) if parent else None
        return any(part and part.area_id in areas for part in (device, whole))

    for row in er.async_get(hass).entities.values():
        kind = row.device_class or row.original_device_class
        device = devices.async_get(row.device_id) if row.device_id else None
        if (
            row.disabled_by
            or row.hidden_by
            or row.entity_category
            or (device and (DOMAIN, hello.id) in device.identifiers)
            or of_inverter(row)  # only where somebody puts it
            or not _draws(hello, row.domain, kind)
        ):
            continue
        yield row, kind, has_room(row, device)


@callback
def home_page(hass: HomeAssistant, hello: Hello) -> Page:
    """The clock and what has a room, in the panel's own sizes, wide cards first.

    Empty while nothing has a room: the panel then shows everything rather than an
    empty wall.
    """
    found: list[tuple[int, str]] = []
    placed = False
    for row, kind, has_room in _drawn(hass, hello):
        if has_room:
            placed = placed or not of_panel(row)
        elif row.domain != "alarm_control_panel" and not (
            row.domain == "binary_sensor" and kind in ALWAYS
        ):
            continue
        found.append((_late(row.domain, kind), row.entity_id))
    if not placed:
        return []
    # The app fills columns from the top, four to a screen. A narrow card among the wide
    # ones moves those by one column, and the edge of the screen then cuts them.
    found.sort(key=lambda item: (item[0], _tile(item[1])["w"] == 1))
    page = [{"id": "clock", "w": 2, "h": 2}]
    if HOUSE in (hello.widgets or ()) and any(
        name.split(".", 1)[0] in _COUNTED for _, name in found
    ):
        page.append({"id": HOUSE, "w": 2, "h": 1})
    return page + [_tile(name) for _, name in found]


@callback
def room_counts(hass: HomeAssistant, hello: Hello) -> tuple[int, int]:
    """How many things the panel can show have a room, and how many still wait."""
    rooms = [has_room for row, _, has_room in _drawn(hass, hello) if not of_panel(row)]
    return sum(rooms), len(rooms) - sum(rooms)


@callback
def house_rule(hass: HomeAssistant) -> HomeRule:
    """The rule of the house, loaded with the integration."""
    return hass.data[_RULE]


@callback
def is_automatic(
    hass: HomeAssistant, entry: LumioConfigEntry, layout: dict[str, Any]
) -> bool:
    """Is the Home page in this layout the one written here?"""
    page = layout.get("pages", {}).get(HOME)
    return bool(page) and hass.data[_RULE].wrote(entry.entry_id, page)


class _HomePage:
    """The Home page of one panel, kept while nobody else has arranged it."""

    def __init__(self, hass: HomeAssistant, entry: LumioConfigEntry) -> None:
        self._hass, self._entry = hass, entry
        self._rule = hass.data[_RULE]
        self._coordinator = entry.runtime_data.coordinator
        self._lock = asyncio.Lock()
        self._seen: tuple[bool, int | None] | None = None
        self._asked = 0  # since the panel last had what was wanted
        self._debouncer = Debouncer(
            hass,
            _LOGGER,
            cooldown=COOLDOWN,
            immediate=False,
            function=self._push,
            background=True,
        )

    @callback
    def follow(self) -> None:
        hass, unload = self._hass, self._entry.async_on_unload
        self._update()
        unload(self._debouncer.async_shutdown)
        unload(self._coordinator.async_add_listener(self._update))
        unload(async_dispatcher_connect(hass, _SIGNAL, self._refresh))
        for event in (
            er.EVENT_ENTITY_REGISTRY_UPDATED,
            dr.EVENT_DEVICE_REGISTRY_UPDATED,
            ar.EVENT_AREA_REGISTRY_UPDATED,
        ):
            unload(hass.bus.async_listen(event, self._registry_changed))

    @callback
    def _registry_changed(self, _event: Event[Any]) -> None:
        self._debouncer.async_schedule_call()

    @callback
    def _refresh(self) -> None:
        self._asked = 0
        self._entry.async_create_background_task(
            self._hass, self._push(), "Lumio home page"
        )

    @callback
    def _update(self) -> None:
        """A new connection, or the layout has changed there."""
        available = self._coordinator.available
        layout = self._coordinator.data.get("layout_config") or {}
        now = (available, layout.get("revision"))
        if now == self._seen:
            return
        self._seen = now
        if available:
            self._debouncer.async_schedule_call()
        else:
            self._asked = 0

    def _wanted(self, hello: Hello, pages: dict[str, Page]) -> Page:
        if self._rule.everything:
            return []
        others = sum(len(tiles) for key, tiles in pages.items() if key != HOME)
        room = max(0, min(PAGE_TILES, ALL_TILES - others))
        return home_page(self._hass, hello)[:room]

    async def _push(self) -> None:
        async with self._lock:
            client, rule, entry_id = (
                self._entry.runtime_data.client,
                self._rule,
                self._entry.entry_id,
            )
            hello, layout = client.hello, self._coordinator.data.get("layout_config")
            if not (self._coordinator.available and hello and layout):
                return
            pages = layout.get("pages", {})
            page: Page = pages.get(HOME, [])
            if page and not rule.wrote(entry_id, page):
                await rule.async_note(entry_id)
                return
            wanted = self._wanted(hello, pages)
            if page == wanted:
                self._asked = 0
                await rule.async_note(entry_id, wanted)
                return
            if self._asked >= UNCONFIRMED:
                return
            self._asked += 1
            # Before it is sent: a page nobody remembers writing would be taken for
            # the user's own. The panel may refuse it and keep the one before.
            await rule.async_note(entry_id, page, wanted)
            args = {
                "version": 2,
                "revision": layout["revision"],
                "pages": {HOME: wanted},
            }
            try:
                await client.command("set_layout", args)
            except LinkCommandError as err:
                _LOGGER.debug("Home page not delivered: %s", err)


@callback
def attach(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    _HomePage(hass, entry).follow()


@websocket_command({vol.Required("type"): f"{DOMAIN}/home_rule/get"})
@callback
def websocket_get(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    connection.send_result(msg["id"], {"all": hass.data[_RULE].everything})


@websocket_command(
    {vol.Required("type"): f"{DOMAIN}/home_rule/set", vol.Required("all"): bool}
)
@require_admin
@async_response
async def websocket_set(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    await hass.data[_RULE].async_allow_all(msg["all"])
    connection.send_result(msg["id"], {"all": msg["all"]})


async def async_setup(hass: HomeAssistant) -> None:
    """Load the rule, once for all panels."""
    rule = hass.data[_RULE] = HomeRule(hass)
    await rule.async_load()
    websocket_api.async_register_command(hass, websocket_get)
    websocket_api.async_register_command(hass, websocket_set)
