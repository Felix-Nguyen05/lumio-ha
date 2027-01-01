# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""The Tuya devices of one account, run at home from stored records (C-067).

The config entry holds no more than the fact that it is an account. Names, local keys
and last known addresses are in a private Store, which no panel, log or export reads.
"""

import asyncio
import logging
from collections.abc import Callable, Iterable
from datetime import datetime, timedelta
from ipaddress import AddressValueError, IPv4Address, IPv4Interface
from typing import Any, TypedDict

from homeassistant.components import network
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryError, HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .tuya_lan import UDP_PORTS, VERSIONS, Link, TuyaError, ask_packet, read_broadcast
from .tuya_model import Record, attach, is_hub, points, runs

_LOGGER = logging.getLogger(__name__)

# Not our own domain: a device of ours is a panel, for actions and for the dashboard.
DEVICES = f"{DOMAIN}_tuya"
PLATFORMS = (
    Platform.BINARY_SENSOR,
    Platform.CLIMATE,
    Platform.COVER,
    Platform.LIGHT,
    Platform.SENSOR,
    Platform.SWITCH,
)
SILENT_ISSUE = "tuya_silent_{}"
ASK_EVERY = timedelta(minutes=1)
_RADAR = f"{DOMAIN}_tuya_radar"
_ASK_PORT = UDP_PORTS[-1]

type Heard = Callable[[str, str, str], None]  # device id, address, protocol
type TuyaConfigEntry = ConfigEntry[TuyaHouse]


class Kept(TypedDict):
    """What is stored for an account."""

    devices: list[Record]
    where: dict[str, list[str]]  # device id -> address, protocol


def store_of(hass: HomeAssistant, unique_id: str) -> Store[Kept]:
    return Store(hass, 1, f"{DOMAIN}.{unique_id}", private=True, atomic_writes=True)


class _Ear(asyncio.DatagramProtocol):
    def __init__(self, heard: Callable[[bytes, str], None]) -> None:
        self._heard = heard

    def datagram_received(self, data: bytes, addr: tuple[str | Any, int]) -> None:
        self._heard(data, str(addr[0]))


class Radar:
    """Hears Tuya devices say where they are: one for all accounts and dialogs."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._listeners: list[Heard] = []
        self._open: dict[int, asyncio.DatagramTransport] = {}
        self._lock = asyncio.Lock()

    async def async_listen(self, heard: Heard) -> CALLBACK_TYPE:
        async with self._lock:
            self._listeners.append(heard)
            for port in UDP_PORTS:
                if port in self._open:
                    continue
                try:
                    # Other integrations listen on these ports too, and may go on.
                    found, _ = await self._hass.loop.create_datagram_endpoint(
                        lambda: _Ear(self._took),
                        local_addr=("0.0.0.0", port),  # noqa: S104 -- a broadcast
                        allow_broadcast=True,
                        reuse_port=True,
                    )
                except (OSError, ValueError) as err:
                    _LOGGER.warning("Cannot listen for Tuya on port %s: %s", port, err)
                    continue
                self._open[port] = found

        @callback
        def stop() -> None:
            self._listeners.remove(heard)
            if not self._listeners:
                while self._open:
                    self._open.popitem()[1].close()

        return stop

    @callback
    def _took(self, packet: bytes, sender: str) -> None:
        if (said := read_broadcast(packet)) is None:
            return
        host = sender
        try:
            # A relay between two networks sends in its own name.
            told = IPv4Address(said.get("ip") or "")
            host = str(told) if told.is_private else sender
        except AddressValueError:
            pass
        for heard in tuple(self._listeners):
            heard(str(said["gwId"]), host, str(said.get("version")))

    async def async_ask(self) -> None:
        """Newer devices only speak up when somebody asks."""
        if (sender := self._open.get(_ASK_PORT)) is None:
            return
        for adapter in await network.async_get_adapters(self._hass):
            if not adapter["enabled"]:
                continue
            for ip in adapter["ipv4"]:
                mine = IPv4Interface(f"{ip['address']}/{ip['network_prefix']}")
                to = (str(mine.network.broadcast_address), _ASK_PORT)
                try:
                    sender.sendto(ask_packet(str(mine.ip)), to)
                except OSError as err:
                    _LOGGER.debug("Cannot ask for Tuya on %s: %s", mine, err)


@callback
def radar(hass: HomeAssistant) -> Radar:
    found: Radar = hass.data.setdefault(_RADAR, Radar(hass))
    return found


class TuyaDevice:
    """One device as Home Assistant sees it, over its own link or that of its hub."""

    def __init__(self, record: Record) -> None:
        self.record = record
        self.id: str = record["id"]
        self.points = points(record)
        self._by_dp = {point.dp: point for point in self.points.values()}
        self.values: dict[str, Any] = {}
        self.link: Link | None = None
        self.listeners: set[Callable[[], None]] = set()

    @property
    def info(self) -> dr.DeviceInfo:
        record = self.record
        found = dr.DeviceInfo(
            identifiers={(DEVICES, self.id)},
            name=record["name"],
            manufacturer="Tuya",
            model=record["product"] or None,
            model_id=record["product_id"] or None,
        )
        if record["hub"]:
            found["via_device"] = (DEVICES, record["hub"])
        return found

    @property
    def online(self) -> bool:
        return self.link is not None and self.link.online

    @callback
    def told(self) -> None:
        for listener in tuple(self.listeners):
            listener()

    @callback
    def heard(self, dps: dict[str, Any]) -> None:
        for dp, raw in dps.items():
            if point := self._by_dp.get(str(dp)):
                self.values[point.code] = point.read(raw)
        self.told()

    async def send(self, values: dict[str, Any]) -> None:
        raw = {self.points[c].dp: self.points[c].write(v) for c, v in values.items()}
        try:
            if self.link is None:
                raise TuyaError("no address yet")
            await self.link.set(raw, self.record["cid"])
        except TuyaError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="tuya_unreachable",
                translation_placeholders={"name": self.record["name"]},
            ) from err


class TuyaHouse:
    """All devices of an account: who is where, one link each, and their entities."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: TuyaConfigEntry,
        kept: Kept,
        build: Callable[[TuyaDevice, str], list[Entity]],
    ) -> None:
        assert entry.unique_id is not None  # set while scanning
        self.hass, self.entry, self.kept = hass, entry, kept
        self._store = store_of(hass, entry.unique_id)
        self._build = build
        self._adders: dict[str, AddConfigEntryEntitiesCallback] = {}
        self._shown: dict[str, TuyaDevice] = {}
        self.devices = {
            record["id"]: TuyaDevice(record)
            for record in kept["devices"]
            if runs(record) or is_hub(record)
        }

    # ---- entities ----

    @callback
    def async_add(self, platform: str, add: AddConfigEntryEntitiesCallback) -> None:
        self._adders[platform] = add
        for device in self._shown.values():
            add(self._build(device, platform))

    @callback
    def _show(self, devices: Iterable[TuyaDevice]) -> None:
        """Entities of a device wait until it was met on the network once."""
        registry = dr.async_get(self.hass)
        for device in devices:
            if device.id in self._shown or not runs(device.record):
                continue
            hub = self.devices.get(device.record["hub"] or "")
            for one in (hub, device):  # the hub first: its parts point at it
                if one:
                    registry.async_get_or_create(
                        config_entry_id=self.entry.entry_id, **one.info
                    )
            self._shown[device.id] = device
            for platform, add in self._adders.items():
                add(self._build(device, platform))

    # ---- who is where ----

    def _kids(self, hub_id: str) -> list[TuyaDevice]:
        return [one for one in self.devices.values() if one.record["hub"] == hub_id]

    @callback
    def _connect(self, device: TuyaDevice) -> None:
        host, version = self.kept["where"][device.id]
        link = device.link = Link(
            host,
            device.id,
            device.record["key"],
            version,
            hub=is_hub(device.record),
            on_values=lambda cid, dps: self._values(device, cid, dps),
            on_online=lambda online: self._online(device, online),
            on_silent=lambda: self._silent(device),
            spawn=lambda job, name: self.entry.async_create_background_task(
                self.hass, job, name
            ),
        )
        self._carry(link, device)
        link.start()

    @callback
    def _carry(self, link: Link, device: TuyaDevice) -> None:
        kids = self._kids(device.id)
        link.cids = tuple(kid.record["cid"] for kid in kids)
        for kid in kids:
            kid.link = link
        self._show((device, *kids))

    @callback
    def _values(self, device: TuyaDevice, cid: str | None, dps: dict[str, Any]) -> None:
        if cid is None:
            device.heard(dps)
            return
        for kid in self._kids(device.id):
            if kid.record["cid"] == cid:
                kid.heard(dps)

    @callback
    def _online(self, device: TuyaDevice, online: bool) -> None:
        if online:
            ir.async_delete_issue(self.hass, DOMAIN, SILENT_ISSUE.format(device.id))
            if is_hub(device.record):
                self.entry.async_create_background_task(
                    self.hass, self._adopt(device), f"Lumio Tuya hub {device.id}"
                )
        for one in (device, *self._kids(device.id)):
            one.told()

    @callback
    def _silent(self, device: TuyaDevice) -> None:
        """It takes the connection and says nothing: another key, or another client."""
        if device.id not in self._shown and not self._kids(device.id):
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            SILENT_ISSUE.format(device.id),
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="tuya_silent",
            translation_placeholders={"name": device.record["name"]},
        )

    async def _adopt(self, hub: TuyaDevice) -> None:
        """The account names the parts of a hub, but not which hub has them."""
        records, link = self.kept["devices"], hub.link
        lost = [r["cid"] for r in records if r["cid"] and not r["hub"]]
        if not lost or link is None:
            return
        try:
            cids = await link.children()
        except TuyaError:
            hubs = [one for one in records if is_hub(one) and one["key"]]
            cids = lost if len(hubs) == 1 else []
        if not set(cids) & set(lost):
            return
        attach((r for r in records if not r["hub"]), hub.id, cids)
        self._carry(link, hub)
        await self._store.async_save(self.kept)
        try:
            await link.query()
        except TuyaError as err:
            _LOGGER.debug("Tuya hub %s: %s", hub.id, err)

    @callback
    def _heard(self, device_id: str, host: str, version: str) -> None:
        device = self.devices.get(device_id)
        if device is None or device.record["cid"] or version not in VERSIONS:
            return
        if device.online:
            return  # anyone at home can shout; one that answers stays where it is
        where = self.kept["where"]
        if where.get(device_id) != [host, version]:
            where[device_id] = [host, version]
            self._store.async_delay_save(lambda: self.kept, 1)
        if device.link is None:
            self._connect(device)
        else:
            device.link.seen(host, version)

    def diagnostics(self) -> dict[str, Any]:
        """What kind of devices these are; no name, id, key or address."""
        return {
            "kind": "tuya",
            "devices": [
                {
                    "category": record["category"],
                    "product_id": record["product_id"],
                    "part_of_hub": record["cid"] is not None,
                    "hub_known": record["hub"] is not None,
                    "protocol": self.kept["where"].get(record["id"], [None, None])[1],
                    "online": (found := self.devices.get(record["id"])) is not None
                    and found.online,
                    "points": [
                        [p["dp"], p["code"], p["kind"]] for p in record["points"]
                    ],
                }
                for record in self.kept["devices"]
            ],
        }

    # ---- start and stop ----

    async def async_start(self) -> None:
        registry = dr.async_get(self.hass)
        known = {(DEVICES, device_id) for device_id in self.devices}
        for old in dr.async_entries_for_config_entry(registry, self.entry.entry_id):
            if not old.identifiers & known:
                registry.async_remove_device(old.id)
        for device in self.devices.values():
            if device.record["cid"] is None and device.id in self.kept["where"]:
                self._connect(device)
        ears = radar(self.hass)
        self.entry.async_on_unload(await ears.async_listen(self._heard))

        async def ask(_now: datetime | None = None) -> None:
            if any(
                device.record["cid"] is None and not device.online
                for device in self.devices.values()
            ):
                await ears.async_ask()

        self.entry.async_on_unload(
            async_track_time_interval(
                self.hass, ask, ASK_EVERY, cancel_on_shutdown=True
            )
        )
        await ask()

    async def async_stop(self) -> None:
        links = {device.link for device in self.devices.values() if device.link}
        await asyncio.gather(*(link.stop() for link in links))
        await self._store.async_save(self.kept)  # nothing may be written after this
        for device_id in self.devices:
            ir.async_delete_issue(self.hass, DOMAIN, SILENT_ISSUE.format(device_id))

    async def async_replace(self, kept: Kept) -> None:
        """Another scan: what is saved from now on must not bring the old keys back."""
        self.kept = kept
        await self._store.async_save(kept)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TuyaConfigEntry,
    build: Callable[[TuyaDevice, str], list[Entity]],
) -> bool:
    assert entry.unique_id is not None
    if (kept := await store_of(hass, entry.unique_id).async_load()) is None:
        raise ConfigEntryError(translation_domain=DOMAIN, translation_key="tuya_lost")
    entry.runtime_data = TuyaHouse(hass, entry, kept, build)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await entry.runtime_data.async_start()
    return True


async def async_unload_entry(hass: HomeAssistant, entry: TuyaConfigEntry) -> bool:
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    await entry.runtime_data.async_stop()
    return True


async def async_remove_entry(hass: HomeAssistant, entry: TuyaConfigEntry) -> None:
    if entry.unique_id:
        await store_of(hass, entry.unique_id).async_remove()


async def async_keep(hass: HomeAssistant, unique_id: str, kept: Kept) -> None:
    """Keep what a scan brought, ahead of the entry that will read it."""
    entry = hass.config_entries.async_entry_for_domain_unique_id(DOMAIN, unique_id)
    if entry is not None and entry.state is ConfigEntryState.LOADED:
        await entry.runtime_data.async_replace(kept)
        return
    await store_of(hass, unique_id).async_save(kept)


async def async_found(
    hass: HomeAssistant, wanted: set[str], seconds: float
) -> dict[str, list[str]]:
    """Which of these devices are on the network now, for the setup dialog."""
    where: dict[str, list[str]] = {}
    everyone = asyncio.Event()

    @callback
    def heard(device_id: str, host: str, version: str) -> None:
        if device_id in wanted:
            where[device_id] = [host, version]
            if where.keys() >= wanted:
                everyone.set()

    ears = radar(hass)
    stop = await ears.async_listen(heard)
    try:
        async with asyncio.timeout(seconds):
            while not everyone.is_set():
                await ears.async_ask()
                try:
                    await asyncio.wait_for(everyone.wait(), 3)
                except TimeoutError:
                    continue
    except TimeoutError:
        pass
    finally:
        stop()
    return where
