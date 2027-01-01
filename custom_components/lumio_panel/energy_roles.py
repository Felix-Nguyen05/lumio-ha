# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Which sensors feed the panel's energy tiles, and today's kWh per hour (C-033).

The panel reads the watts itself. The sensors come from Home Assistant's Energy
dashboard, or from the owner's own set, which is one for the whole house.
"""

from __future__ import annotations

import asyncio
import logging
import math
import re
import unicodedata
from collections import Counter
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.const import (
    ATTR_UNIT_OF_MEASUREMENT,
    PERCENTAGE,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    SUN_EVENT_SUNRISE,
    SUN_EVENT_SUNSET,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfPower,
)
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HassJob,
    HomeAssistant,
    callback,
)
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.dispatcher import (
    async_dispatcher_connect,
    async_dispatcher_send,
)
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_utc_time_change,
)
from homeassistant.helpers.storage import Store
from homeassistant.helpers.sun import get_astral_event_next
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey
from homeassistant.util.unit_conversion import PowerConverter

from .client import LinkCommandError
from .const import DOMAIN
from .energy import async_changes
from .entries import panel_entries
from .protocol import ENERGY_GROUPS, MAX_ENERGY_NAME, valid_sensor_id

if TYPE_CHECKING:
    from .coordinator import LumioConfigEntry

_LOGGER = logging.getLogger(__name__)
CAP_ENERGY_ROLES = "energy_roles"
CONF_SOURCE = "source"
CONF_OWN = "own"
DASHBOARD, MANUAL = "dashboard", "manual"
# The owner's set, by the unit each field takes.
POWER_FIELDS = ("solar_power", "grid_power", "battery_power", "home_power")
ENERGY_FIELDS = (
    "solar_energy",
    "grid_import",
    "grid_export",
    "battery_charge",
    "battery_discharge",
    "home_energy",
)
SOC_FIELD = "battery_soc"
VOLT_FIELD, AMP_FIELD = "battery_voltage", "battery_current"
# Of the storage battery, and for a tile the owner arranged only. They also apply with
# the Energy dashboard, which has no place for them.
METER_FIELDS = (VOLT_FIELD, AMP_FIELD)
MULTIPLE_FIELDS = ("solar_power", "solar_energy")
POWER_UNITS: tuple[str, ...] = (
    UnitOfPower.WATT,
    UnitOfPower.KILO_WATT,
    UnitOfPower.MEGA_WATT,
)
ENERGY_UNITS: tuple[str, ...] = (
    UnitOfEnergy.WATT_HOUR,
    UnitOfEnergy.KILO_WATT_HOUR,
    UnitOfEnergy.MEGA_WATT_HOUR,
)
VOLT_UNITS: tuple[str, ...] = (
    UnitOfElectricPotential.VOLT,
    UnitOfElectricPotential.MILLIVOLT,
)
AMP_UNITS: tuple[str, ...] = (
    UnitOfElectricCurrent.AMPERE,
    UnitOfElectricCurrent.MILLIAMPERE,
)
UNITS: dict[str, tuple[str, ...]] = {
    **dict.fromkeys(POWER_FIELDS, POWER_UNITS),
    **dict.fromkeys(ENERGY_FIELDS, ENERGY_UNITS),
    SOC_FIELD: (PERCENTAGE,),
    VOLT_FIELD: VOLT_UNITS,
    AMP_FIELD: AMP_UNITS,
}
_UNIT_ERRORS = {
    POWER_UNITS: "energy_power_unit",
    ENERGY_UNITS: "energy_energy_unit",
    (PERCENTAGE,): "energy_soc_unit",
    VOLT_UNITS: "energy_voltage_unit",
    AMP_UNITS: "energy_current_unit",
}


def _word_set(words: str) -> frozenset[str]:
    return frozenset(words.split())


# Words in the name of a voltage or current sensor. One of the battery has one of these,
# or its device does.
_BATTERY_WORDS = _word_set(
    "accu akku acquy aku batt battery batteries batterie bateria bat bms pin storage "
    "pack powerwall"
)
_BATTERY_DEVICE = re.compile(r"batt|bms|akku|accu|powerwall|pylontech|ac quy|pin luu")
# Not the battery as it is now: a setting, a limit, a part of it, something else. Whole
# words only, or "min" would also throw out "terminal".
_OTHER_WORDS = _word_set(
    "absorb absorption alarm allowed back backup bulk bus cell cells charge charging "
    "cutoff cut delta diff difference discharge discharging end eps equalization "
    "equalize equalizing fault float floating gen generator grid high highest home "
    "input limit limits load low lower lowest mains max maximum min minimum module "
    "mppt nominal off output over panel phase protection pv rated rating recovery "
    "reconnect restart return set setting setpoint shutdown solar start stop "
    "string target threshold under upper warning average instant "
    # Vietnamese: to set, limit, charge, discharge, grid, and "pin mặt trời", a panel
    "cai dat gioi han sac xa luoi troi tam"
)
# All else the name may say when only the device tells that it is the battery.
_PLAIN_WORDS = _word_set("voltage current total dc dien ap dong tong")
REGISTRY_COOLDOWN = 10
SEND_AGAIN = (2, 10, 30)  # seconds after each try the panel did not confirm
PUSH_MINUTE = 2  # the recorder writes the finished hour ten seconds after it ends
# The panel writes "to the grid" from 20 W on. This reminder waits for more, and for
# longer, so that a clamp meter reading a little below zero does not cause it.
EXPORT_WATTS = 100
EXPORT_SECONDS = 600
EXPORT_ISSUE = "grid_export_not_declared"
_HOUR = 3600
# Inverters start this long after sunrise and stop this long before sunset, at most:
# the same as LOW_SUN in the panel's EnergyModel.
LOW_SUN = timedelta(minutes=45)
MAX_KWH = 1e6  # the panel takes more than this for a missing number
_FLOWS = {
    "solar": ("solar",),
    "grid": ("buy", "sell"),
    "battery": ("charge", "discharge"),
}
# From storage version 2 on (Home Assistant dev, 2027.1) a source is named by resource
# and type. Its other keys that Lumio reads stayed the same.
_NEW_TYPES = {
    "production": "solar",
    "meter": "grid",
    "storage": "battery",
    "home": "home",
}
_OTHER_RESOURCES = ("gas", "water", "heat")
# The battery's own view, so "from" the grid or sun is a charge. Home Assistant 2026.12
# measures a battery either in total or per direction.
_CHARGE = ("stat_energy_to", "stat_energy_from_grid", "stat_energy_from_solar")
_DISCHARGE = ("stat_energy_from", "stat_energy_to_home", "stat_energy_to_grid")
_SET: HassKey[dict[str, Any]] = HassKey(f"{DOMAIN}_energy_roles")
_EXPORT: HassKey[_ExportWatch] = HassKey(f"{DOMAIN}_grid_export")
_UNREAD: HassKey[bool] = HassKey(f"{DOMAIN}_energy_unread")  # warned already
_TOO_MANY: HassKey[set[str]] = HassKey(f"{DOMAIN}_energy_too_many")  # the same
_STORE_KEY = f"{DOMAIN}.energy_roles"
_STORE: HassKey[Store[dict[str, Any]]] = HassKey(f"{DOMAIN}_energy_roles_store")
_SIGNAL = f"{DOMAIN}_energy_roles"  # the Energy dashboard or the owner's set changed

type Flows = dict[str, float | None]


@dataclass(slots=True)
class _Roles:
    """The C-033 lists, and the kWh statistics behind each flow.

    None stands for a source without a kWh sensor: its flow is unknown, not zero.
    """

    args: dict[str, Any] = field(default_factory=dict)
    kwh: dict[str, list[str | None]] = field(default_factory=dict)


def _item(name: object, power: str | None, **extra: object) -> dict[str, Any]:
    label = str(name or "").strip()[:MAX_ENERGY_NAME]
    item = {"name": label, "w": power, **extra}
    return {key: value for key, value in item.items() if value}


def _name(hass: HomeAssistant, entity_id: str | None) -> str | None:
    state = hass.states.get(entity_id) if entity_id else None
    return state.name if state else None


def _devices(
    registry: er.EntityRegistry, source: Mapping[str, Any], keys: str
) -> set[str]:
    """The devices behind the statistics of a source whose keys start like this."""
    entries = [
        registry.async_get(value)
        for key, value in source.items()
        if key.startswith(keys) and value
    ]
    return {entry.device_id for entry in entries if entry and entry.device_id}


def _power_of(registry: er.EntityRegistry, device_id: str) -> set[str]:
    return {
        entry.entity_id
        for entry in er.async_entries_for_device(registry, device_id)
        if entry.domain == "sensor"
        and (entry.device_class or entry.original_device_class) == "power"
    }


def _power_sensors(
    hass: HomeAssistant, sources: list[Mapping[str, Any]]
) -> list[str | None]:
    """The power sensor of each source; without one, the only one of its meter."""
    registry = er.async_get(hass)
    known: list[str | None] = []
    guessed: list[str | None] = []
    for source in sources:
        rate = source.get("stat_rate")
        known.append(rate if valid_sensor_id(rate) else None)
        found: set[str] = set()
        if not rate:
            devices = _devices(registry, source, "stat_energy_")
            found = set().union(*(_power_of(registry, device) for device in devices))
        guessed.append(found.pop() if len(found) == 1 else None)
    # A guess that fits two sources is the power of neither.
    uses = Counter([*known, *guessed])
    return [
        rate or (guess if uses[guess] == 1 else None)
        for rate, guess in zip(known, guessed, strict=True)
    ]


def _words(text: str) -> list[str]:
    """Lower case, without accents; "batteryVoltage_2" is battery, voltage."""
    plain = unicodedata.normalize("NFKD", text.replace("đ", "d").replace("Đ", "D"))
    plain = "".join(char for char in plain if not unicodedata.combining(char))
    return re.findall(r"[a-z]+", re.sub(r"(?<=[a-z])(?=[A-Z])", " ", plain).lower())


def _surplus(
    entry: er.RegistryEntry, device: dr.DeviceEntry | None, kind: str
) -> int | None:
    """Words in its name beyond battery voltage or current; None = something else."""
    about = [device.name_by_user, device.name, device.model] if device else []
    known = [words for text in about if text and (words := _words(text))]
    names = [entry.name, entry.original_name, entry.translation_key]
    if not any(names):
        names = [entry.entity_id.partition(".")[2]]
    said = [_without(known, _words(name)) for name in names if name]
    every = {word for words in said for word in words}
    if every & _OTHER_WORDS:
        return None
    if not every & _BATTERY_WORDS:
        device_words = " ".join(word for words in known for word in words)
        if (
            not _BATTERY_DEVICE.search(device_words)
            or "inverter" in device_words
            or not every <= _PLAIN_WORDS
        ):
            return None
    return min(
        len([word for word in words if word not in ("battery", "pin", kind)])
        for words in said
    )


def _without(known: list[list[str]], words: list[str]) -> list[str]:
    """The name without that of its device: "Low Voltage Pack" is not a limit."""
    for own in known:
        if len(words) > len(own) and words[: len(own)] == own:
            return words[len(own) :]
    return words


def _meter_of(
    hass: HomeAssistant, source: Mapping[str, Any], kind: str, units: tuple[str, ...]
) -> str | None:
    """The voltage or current sensor of the battery behind these statistics.

    The plainest name on its device wins; when two are as plain, none does.
    """
    registry, devices = er.async_get(hass), dr.async_get(hass)
    for key in ("stat_rate", "stat_energy_", "stat_soc"):
        for device_id in sorted(_devices(registry, source, key)):
            device = devices.async_get(device_id)
            found: dict[int, list[str]] = {}
            for entry in er.async_entries_for_device(registry, device_id):
                if (
                    entry.domain != "sensor"
                    or (entry.device_class or entry.original_device_class) != kind
                    or (entry.capabilities or {}).get("state_class") != "measurement"
                    or entry.unit_of_measurement not in units
                ):
                    continue
                surplus = _surplus(entry, device, kind)
                if surplus is not None:
                    found.setdefault(surplus, []).append(entry.entity_id)
            if found:
                best = found[min(found)]
                return best[0] if len(best) == 1 else None
    return None


def _add_meters(
    hass: HomeAssistant,
    items: list[dict[str, Any]],
    sources: list[Mapping[str, Any]],
    own: Mapping[str, Any],
) -> None:
    """Voltage and current of each battery: as the owner chose, else from its device."""
    for key, field_name, kind, units in (
        ("volt", VOLT_FIELD, "voltage", VOLT_UNITS),
        ("amp", AMP_FIELD, "current", AMP_UNITS),
    ):
        if chosen := own.get(field_name):
            found: list[str | None] = [chosen] * len(items)
        else:
            found = [_meter_of(hass, source, kind, units) for source in sources]
            # Side by side they have one voltage. A current found twice is that of one
            # of them or of both, nobody knows; the panel divides the power then.
            if key == "amp":
                uses = Counter(found)
                found = [sensor if uses[sensor] == 1 else None for sensor in found]
        for item, sensor in zip(items, found, strict=True):
            if sensor:
                item[key] = sensor


def _by_meter(grid: list[tuple[dict[str, Any], set[str]]]) -> list[dict[str, Any]]:
    """One item per grid meter.

    A meter with several tariffs is one source per tariff, but measures one power, and
    Home Assistant takes a power sensor only once: the others belong to that source.
    The devices are those of one meter. One with more power sensors can be two meters,
    and then the watts of a source without a sensor are really missing.
    """
    measured = [(item, devices) for item, devices in grid if "w" in item]
    items = []
    for item, devices in grid:
        same = (found for found, own in measured if own & devices)
        if "w" not in item and (meant := next(same, None)) is not None:
            meant.update({key: True for key in ("buy", "sell") if key in item})
        else:
            items.append(item)
    return items


def _limit(hass: HomeAssistant, roles: _Roles) -> None:
    """Too many of a kind become one source without a sensor.

    They are still in the house: neither the panel nor the sums of the day may take what
    is missing for zero.
    """
    for group, most in ENERGY_GROUPS.items():
        items = roles.args.get(group, [])
        if len(items) <= most:
            continue
        warned = hass.data.setdefault(_TOO_MANY, set())
        if group not in warned:
            warned.add(group)
            _LOGGER.warning(
                "The Energy dashboard has more than %s %s sources; the panel shows no "
                "numbers for them",
                most,
                group,
            )
        flags = {key: any(item.get(key) for item in items) for key in ("buy", "sell")}
        roles.args[group] = [_item(None, None, **flags)]
        roles.kwh.update({flow: [None] for flow in _FLOWS[group]})


def _from_dashboard(hass: HomeAssistant, prefs: Iterable[Mapping[str, Any]]) -> _Roles:
    sources = [s for s in prefs if s.get("type") in (*_FLOWS, "home")]
    roles = _Roles()
    grid: list[tuple[dict[str, Any], set[str]]] = []
    batteries: list[Mapping[str, Any]] = []

    def add(group: str, item: dict[str, Any]) -> None:
        roles.args.setdefault(group, []).append(item)

    def meter(flow: str, statistics: list[str | None]) -> None:
        roles.kwh.setdefault(flow, []).extend(statistics)

    for source, power in zip(sources, _power_sensors(hass, sources), strict=True):
        name = source.get("name")
        if source["type"] == "solar":
            made = source.get("stat_energy_from")
            add("solar", _item(name or _name(hass, made), power))
            meter("solar", [made])
        elif source["type"] == "grid":
            bought, sold = source.get("stat_energy_from"), source.get("stat_energy_to")
            buy = bool(bought or not sold)  # only a meter for selling: no buying here
            registry = er.async_get(hass)
            devices = {
                device
                for device in _devices(registry, source, "stat_")
                if len(_power_of(registry, device)) <= 1
            }
            grid.append((_item(name, power, buy=buy, sell=bool(sold)), devices))
            if buy:
                meter("buy", [bought])
            if sold:
                meter("sell", [sold])
        elif source["type"] == "battery":
            soc = source.get("stat_soc")
            soc = soc if valid_sensor_id(soc) else None
            add("battery", _item(name or _name(hass, power), power, soc=soc))
            batteries.append({**source, "stat_rate": power})
            for flow, keys in (("charge", _CHARGE), ("discharge", _DISCHARGE)):
                meter(flow, [source[key] for key in keys if source.get(key)] or [None])
        else:
            if power:
                roles.args["home"] = {"w": power}
            if used := source.get("stat_energy_to"):
                roles.kwh["home"] = [used]
    if grid:
        roles.args["grid"] = _by_meter(grid)
    if batteries:
        _add_meters(hass, roles.args["battery"], batteries, own_sensors(hass))
    _limit(hass, roles)
    return roles


def _from_own(hass: HomeAssistant, own: Mapping[str, Any]) -> _Roles:
    roles = _Roles()
    power, energy = own.get("solar_power") or [], own.get("solar_energy") or []
    if power or energy:
        roles.args["solar"] = [_item(_name(hass, sensor), sensor) for sensor in power]
        if not power:
            roles.args["solar"] = [
                _item(_name(hass, sensor), None) for sensor in energy
            ]
        roles.kwh["solar"] = [*energy] or [None]

    grid, bought = own.get("grid_power"), own.get("grid_import")
    sold = own.get("grid_export")
    sells = bool(sold or own.get("grid_sells"))
    if grid or bought or sells:
        invert = bool(grid and own.get("grid_invert"))
        roles.args["grid"] = [_item(None, grid, neg=invert, buy=True, sell=sells)]
        roles.kwh["buy"] = [bought]
        if sells:
            roles.kwh["sell"] = [sold]

    battery, soc = own.get("battery_power"), own.get(SOC_FIELD)
    charge, discharge = own.get("battery_charge"), own.get("battery_discharge")
    if any((battery, soc, charge, discharge, *map(own.get, METER_FIELDS))):
        invert = bool(battery and own.get("battery_invert"))
        name = _name(hass, battery)
        items = roles.args["battery"] = [_item(name, battery, neg=invert, soc=soc)]
        source = {
            "stat_rate": battery,
            "stat_energy_to": charge,
            "stat_energy_from": discharge,
            "stat_soc": soc,
        }
        _add_meters(hass, items, [source], own)
        roles.kwh.update(charge=[charge], discharge=[discharge])

    if home := own.get("home_power"):
        roles.args["home"] = {"w": home}
    if used := own.get("home_energy"):
        roles.kwh["home"] = [used]
    return roles


def _home(flows: Flows) -> float | None:
    """What the house used: its own meter, else what came in minus what went out."""
    if "home" in flows:
        return flows["home"]
    known = {flow: value for flow, value in flows.items() if value is not None}
    if len(known) < len(flows):
        return None
    came = sum(known.get(flow, 0) for flow in ("solar", "buy", "discharge"))
    went = sum(known.get(flow, 0) for flow in ("sell", "charge"))
    return max(0.0, round(came - went, 3))


def _total(values: Collection[float | None]) -> float | None:
    """The sum, unknown as soon as one part is, or when no meter can have said it."""
    known = [value for value in values if value is not None]
    total = round(sum(known), 3)
    if not known or len(known) < len(values) or not 0 <= total <= MAX_KWH:
        return None
    return total


def _dark(hass: HomeAssistant, ts: float) -> bool:
    """Inverters may sleep for the whole hour that starts here: no sun, or a low one.

    Unknown without `sun`.
    """
    if hass.states.get("sun.sun") is None:
        return False
    start = dt_util.utc_from_timestamp(ts)
    wake = get_astral_event_next(hass, SUN_EVENT_SUNRISE, start - LOW_SUN) + LOW_SUN
    sleep = get_astral_event_next(hass, SUN_EVENT_SUNSET, start + LOW_SUN) - LOW_SUN
    return wake.timestamp() >= ts + _HOUR and wake < sleep


async def _async_day(
    hass: HomeAssistant, roles: _Roles, now: datetime
) -> dict[str, Any]:
    """Today in the HA time zone, up to the last finished hour of the recorder."""
    today = dt_util.start_of_local_day(now)
    # Statistics start on UTC hours, also where the local clock is half an hour off.
    first = math.ceil(today.timestamp() / _HOUR) * _HOUR
    # An hour that just ended has no row yet; it is not a meter that went silent.
    written = now.timestamp() - PUSH_MINUTE * 60
    hours = range(first, int(written // _HOUR) * _HOUR, _HOUR)
    clock = [dt_util.as_local(dt_util.utc_from_timestamp(ts)).hour for ts in hours]
    ids = {stat for stats in roles.kwh.values() for stat in stats if stat}
    # From yesterday on, to find the last row before a gap.
    start = first - 24 * _HOUR
    rows = await async_changes(
        hass, ids, dt_util.utc_from_timestamp(start), now, "hour"
    )
    changes = {
        stat: {row["start"]: row.get("change") for row in stat_rows}
        for stat, stat_rows in rows.items()
    }

    def asleep(flow: str, ts: int) -> bool:
        """Inverters switch off at night, and with them the sensor: that is 0 kWh."""
        return flow == "solar" and _dark(hass, ts)

    def hour(flow: str, stat: str | None, ts: int) -> float | None:
        if stat is None:
            return None
        known = changes.get(stat, {})
        if ts not in known:
            return 0.0 if asleep(flow, ts) else None
        # The recorder adds what the meter counted during a gap to the first hour
        # after it, so that hour is only right if nothing was made meanwhile.
        before = ts - _HOUR
        while before not in known and before >= start and asleep(flow, before):
            before -= _HOUR
        return known[ts] if before in known else None

    def whole_day(flow: str, stat: str | None) -> float | None:
        if stat is None:
            return None
        known = changes.get(stat, {})
        found = [ts for ts in hours if ts in known]
        silent = [ts for ts in hours if not found or ts > found[-1]]
        if not all(asleep(flow, ts) for ts in silent):
            return None  # lost since then: not the whole day so far
        if not found:  # just after midnight, or before the inverter wakes up
            return 0.0
        # After a gap over midnight the first row also holds what yesterday used. A gap
        # later in the day is in the row after it, so the sum is right again.
        if hour(flow, stat, found[0]) is None:
            return None
        return _total([known[ts] for ts in found])

    def by_clock(values: list[float | None]) -> list[float | None]:
        slots: list[list[float | None]] = [[] for _ in range(24)]
        for slot, value in zip(clock, values, strict=True):
            slots[slot].append(value)  # two in the hour that a time change repeats
        return [_total(slot) for slot in slots]

    flows: list[Flows] = [
        {
            flow: _total([hour(flow, stat, ts) for stat in stats])
            for flow, stats in roles.kwh.items()
        }
        for ts in hours
    ]
    totals: Flows = {
        flow: _total([whole_day(flow, stat) for stat in stats])
        for flow, stats in roles.kwh.items()
    }
    day: dict[str, Any] = {
        "date": today.date().isoformat(),
        "until": clock[-1] + 1 if clock else 0,
    }
    if "solar" in roles.args:
        day["solar"] = by_clock([flow["solar"] for flow in flows])
    day["sum"] = {
        flow: totals[flow]
        for flow, stats in roles.kwh.items()
        if flow != "home" and any(stats)
    }
    # Sun alone does not tell what the house used.
    if (
        "home" in roles.kwh
        or "buy" in roles.kwh
        or "sell" in roles.kwh
        or (roles.kwh.keys() >= {"solar", "charge"})
    ):
        day["home"] = by_clock([_home(flow) for flow in flows])
        day["sum"]["home"] = _home(totals)
    return day


async def _async_prefs(hass: HomeAssistant) -> list[Mapping[str, Any]]:
    """Sources of the Energy dashboard, always read with `.get`: the API is internal."""
    if "energy" not in hass.config.components:
        return []
    # Imported on use: energy is only an after-dependency.
    from homeassistant.components.energy.data import (  # noqa: PLC0415
        async_get_manager,
    )

    prefs: Mapping[str, Any] = (await async_get_manager(hass)).data or {}
    sources: list[Mapping[str, Any]]
    if "sources" in prefs:
        sources = [{**source, "type": _old_type(source)} for source in prefs["sources"]]
    else:
        sources = prefs.get("energy_sources") or []
    known = {*_FLOWS, "home", *_OTHER_RESOURCES}
    unread = any(source.get("type") not in known for source in sources)
    if prefs and not prefs.keys() & {"sources", "energy_sources"}:
        unread = True
    if unread and not hass.data.get(_UNREAD):
        hass.data[_UNREAD] = True
        _LOGGER.warning(
            "This version of Home Assistant stores the Energy dashboard in a way Lumio "
            "cannot fully read; choose the energy sensors yourself in the panel options"
        )
    return sources


def _old_type(source: Mapping[str, Any]) -> str | None:
    """The type a source had before it was named by resource and type."""
    if source.get("resource") != "electricity":
        return "gas"  # or water, heat, whatever comes: not electricity
    return _NEW_TYPES.get(str(source.get("type")))


async def _async_roles(hass: HomeAssistant) -> _Roles:
    if stored_source(hass) == MANUAL:
        return _from_own(hass, own_sensors(hass))
    return _from_dashboard(hass, await _async_prefs(hass))


async def async_args(
    hass: HomeAssistant, now: datetime | None = None
) -> dict[str, Any]:
    """C-033 arguments without `updated`."""
    roles = await _async_roles(hass)
    return await async_with_day(hass, {"v": 1, **roles.args}, roles.kwh, now)


async def async_with_day(
    hass: HomeAssistant,
    args: dict[str, Any],
    kwh: dict[str, list[str | None]],
    now: datetime | None = None,
) -> dict[str, Any]:
    """`args` with today's kWh, where a sensor measures them. kwh: as in _Roles."""
    measured = any(stat for stats in kwh.values() for stat in stats)
    if measured and "recorder" in hass.config.components:
        now = dt_util.as_local(now or dt_util.now())
        args["day"] = await _async_day(hass, _Roles(args, kwh), now)
    return args


def set_sums(day: dict[str, Any], known: Mapping[str, float]) -> None:
    """Newer sums than the statistics have, and what the house used by them."""
    day["sum"] |= {flow: round(value, 3) for flow, value in known.items()}
    flows = {flow: value for flow, value in day["sum"].items() if flow != "home"}
    day["sum"]["home"] = _home(flows)


def _watts(hass: HomeAssistant, item: Mapping[str, Any]) -> float | None:
    """What the panel reads for this item: in W, positive when buying."""
    state = hass.states.get(item["w"])
    unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) if state else None
    if state is None or unit not in POWER_UNITS:
        return None
    try:
        watts = PowerConverter.convert(float(state.state), unit, UnitOfPower.WATT)
    except ValueError:  # unavailable, unknown
        return None
    return -watts if item.get("neg") else watts


class _ExportWatch:
    """Reminds the owner of a home that pushes power out but is not set to sell.

    Home Assistant then has no number for what left, so today's home use is too high.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._grid: list[dict[str, Any]] = []
        self._stop: CALLBACK_TYPE | None = None
        self._timer: CALLBACK_TYPE | None = None

    async def async_refresh(self) -> None:
        """Follow the grid sensors as assigned now; the same ones keep their count."""
        hass = self.hass
        if stored_source(hass) == DASHBOARD and "energy" not in hass.config.components:
            return  # not loaded this time: nothing the owner changed
        grid = (await _async_roles(hass)).args.get("grid", [])
        if any(item.get("sell") or not item.get("w") for item in grid):
            grid = []
        if grid != self._grid:
            if self._stop:
                self._stop()
                self._stop = None
                ir.async_delete_issue(hass, DOMAIN, EXPORT_ISSUE)
            self._cancel()
            self._grid = grid
            if grid:
                self._stop = async_track_state_change_event(
                    hass, [item["w"] for item in grid], self._check
                )
        if not grid:
            ir.async_delete_issue(hass, DOMAIN, EXPORT_ISSUE)
        self._check()

    @callback
    def _cancel(self) -> None:
        if self._timer:
            self._timer()
            self._timer = None

    @callback
    def _check(self, _event: Event[EventStateChangedData] | None = None) -> None:
        watts = [_watts(self.hass, item) for item in self._grid]
        known = [value for value in watts if value is not None]
        if len(known) < len(watts) or sum(known) >= -EXPORT_WATTS:
            self._cancel()
        elif self._timer is None:
            self._timer = async_call_later(
                self.hass,
                EXPORT_SECONDS,
                HassJob(self._exported, cancel_on_shutdown=True),
            )

    @callback
    def _exported(self, _now: datetime) -> None:
        self._timer = None
        entries = panel_entries(self.hass, loaded=True)
        if any(_supported(entry) for entry in entries):
            # One the owner chose to ignore stays ignored.
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                EXPORT_ISSUE,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=EXPORT_ISSUE,
            )


def _store(hass: HomeAssistant) -> Store[dict[str, Any]]:
    # One for all, so that two saves in a row are written in that order.
    return hass.data.setdefault(_STORE, Store(hass, 1, _STORE_KEY))


async def async_setup(hass: HomeAssistant) -> None:
    """Load the owner's set and follow the Energy dashboard, once for all panels."""
    hass.data[_SET] = await _store(hass).async_load() or {}
    export = hass.data[_EXPORT] = _ExportWatch(hass)
    async_dispatcher_connect(hass, _SIGNAL, export.async_refresh)

    @callback
    def renamed(event: Event[er.EventEntityRegistryUpdatedData]) -> None:
        """The statistics move to the new name too."""
        data: Mapping[str, Any] = event.data
        names = {data["old_entity_id"]: data["entity_id"]}
        own = {
            key: [names.get(sensor, sensor) for sensor in value]
            if isinstance(value, list)
            else names.get(value, value)
            for key, value in own_sensors(hass).items()
        }
        if own != own_sensors(hass):
            hass.async_create_task(async_save(hass, stored_source(hass), own))

    hass.bus.async_listen(
        er.EVENT_ENTITY_REGISTRY_UPDATED,
        renamed,
        event_filter=callback(lambda data: "old_entity_id" in data),
    )
    if "energy" not in hass.config.components:
        return

    async def dashboard_changed() -> None:
        async_dispatcher_send(hass, _SIGNAL)

    try:
        from homeassistant.components.energy.data import (  # noqa: PLC0415
            async_get_manager,
        )

        # There is no way to stop listening, so this must not be done per entry.
        (await async_get_manager(hass)).async_listen_updates(dashboard_changed)
    except Exception:  # internal API: Lumio must still start without it
        _LOGGER.exception("Cannot follow the Energy dashboard; it is read every hour")


@callback
def stored_source(hass: HomeAssistant) -> str:
    source: str = hass.data[_SET].get(CONF_SOURCE, DASHBOARD)
    return source


@callback
def own_sensors(hass: HomeAssistant) -> dict[str, Any]:
    """The owner's set, kept while the Energy dashboard is in use."""
    own: dict[str, Any] = hass.data[_SET].get(CONF_OWN, {})
    return own


async def async_save(
    hass: HomeAssistant, source: str, own: dict[str, Any] | None = None
) -> None:
    """Applies to every panel at once; without `own` the saved set stays as it is."""
    kept = own_sensors(hass) if own is None else own
    stored = hass.data[_SET] = {CONF_SOURCE: source, CONF_OWN: kept}
    async_dispatcher_send(hass, _SIGNAL)
    await _store(hass).async_save(stored)


async def async_meters(hass: HomeAssistant) -> dict[str, str] | None:
    """What voltage and current of the battery now come from; None = no battery."""
    battery = (await _async_roles(hass)).args.get("battery")
    if not battery:
        return None

    def now(key: str) -> str:
        sensors = dict.fromkeys(item.get(key) for item in battery)
        return ", ".join(reading(hass, sensor) for sensor in sensors if sensor) or "—"

    return {"volt_now": now("volt"), "amp_now": now("amp")}


def rejected(
    hass: HomeAssistant, own: Mapping[str, Any], fields: Collection[str] = UNITS
) -> tuple[str, str, str] | None:
    """The first field that cannot be saved: (field, error, name of the sensor)."""
    if fields is UNITS and not any(own.get(key) for key in UNITS):
        return "base", "energy_nothing", ""
    for key in fields:
        units = UNITS[key]
        chosen = own.get(key) or []
        sensors = [chosen] if isinstance(chosen, str) else chosen
        if len(sensors) > ENERGY_GROUPS["solar"]:
            return key, "energy_too_many", ""
        for sensor in sensors:
            state = hass.states.get(sensor)
            unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) if state else None
            if unit not in units:
                return key, _UNIT_ERRORS[units], state.name if state else sensor
    return None


def reading(hass: HomeAssistant, sensor: str | None) -> str:
    """What the saved sensor says now, for the owner to check its direction.

    With its name: the form does not follow another choice before it is saved.
    """
    state = hass.states.get(sensor) if sensor else None
    if state is None:
        return "—"
    if state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
        return f"— ({state.name})"
    unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT, "")
    return f"{state.state} {unit}".rstrip() + f" ({state.name})"


def _supported(entry: LumioConfigEntry) -> bool:
    hello = entry.runtime_data.client.hello
    return hello is not None and CAP_ENERGY_ROLES in hello.caps


@callback
def attach(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """Push on every connection, when the sensors change and after every full hour.

    Also with nothing assigned: a panel that never gets the command tells its owner to
    update Home Assistant's side.
    """
    coordinator = entry.runtime_data.coordinator
    online = False
    sent: dict[str, Any] | None = None
    lock = asyncio.Lock()  # an older answer must not arrive last

    async def push() -> None:
        nonlocal sent
        async with lock:
            if not _supported(entry):
                return
            await hass.data[_EXPORT].async_refresh()
            for wait in (*SEND_AGAIN, None):
                if not coordinator.available or not _supported(entry):
                    return
                args = await async_args(hass)
                if args == sent:
                    return
                updated = dt_util.now().isoformat(timespec="seconds")
                try:
                    await entry.runtime_data.client.command(
                        CAP_ENERGY_ROLES, {**args, "updated": updated}
                    )
                except LinkCommandError as err:
                    _LOGGER.debug("Energy sensors not delivered: %s", err)
                else:
                    sent = args
                    return
                if wait is not None:
                    await asyncio.sleep(wait)

    @callback
    def refresh(_now: datetime | None = None) -> None:
        entry.async_create_background_task(hass, push(), "Lumio energy sensors")

    @callback
    def update() -> None:
        nonlocal online, sent
        if coordinator.available and not online:
            sent = None  # the panel may have been reset
            refresh()
        online = coordinator.available

    @callback
    def relevant(data: er.EventEntityRegistryUpdatedData) -> bool:
        return data["entity_id"].startswith("sensor.") and _supported(entry)

    # A renamed or new sensor changes what the dashboard means without telling us.
    debouncer = Debouncer(
        hass,
        _LOGGER,
        cooldown=REGISTRY_COOLDOWN,
        immediate=False,
        function=push,
        background=True,
    )

    @callback
    def registry_changed(_event: Event[er.EventEntityRegistryUpdatedData]) -> None:
        debouncer.async_schedule_call()

    update()
    entry.async_on_unload(debouncer.async_shutdown)
    entry.async_on_unload(
        hass.bus.async_listen(
            er.EVENT_ENTITY_REGISTRY_UPDATED, registry_changed, event_filter=relevant
        )
    )
    entry.async_on_unload(coordinator.async_add_listener(update))
    entry.async_on_unload(async_dispatcher_connect(hass, _SIGNAL, refresh))
    entry.async_on_unload(
        async_track_utc_time_change(hass, refresh, minute=PUSH_MINUTE, second=0)
    )
