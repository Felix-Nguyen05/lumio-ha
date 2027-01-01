# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""What the solar tile of one panel has to show, for whoever arranges it here (C-072).

The panel works with the sensors of the house (C-033), or with the inverter it reads by
itself (C-068). Then it adds up its own numbers; the same is done here.
"""

from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.websocket_api.decorators import (
    async_response,
    require_admin,
    websocket_command,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from . import energy_roles, inverter
from .const import DOMAIN
from .services import entry_for_device

if TYPE_CHECKING:
    from homeassistant.components.websocket_api.connection import ActiveConnection

    from .coordinator import LumioConfigEntry

# The names the panel gives to what it adds up (InverterSum); no entity has one.
_PV, _GRID, _BATTERY = "inverter.pv_", "inverter.grid", "inverter.battery"
_SOC, _VOLT = "inverter.soc", "inverter.volt"
_DAY = {
    "solar": "solar_today",
    "buy": "bought_today",
    "sell": "sold_today",
    "charge": "charged_today",
    "discharge": "discharged_today",
}


def _sum(values: list[float | None]) -> float | None:
    """Never a sum that lacks one without saying so."""
    known = [value for value in values if value is not None]
    return sum(known) if known and len(known) == len(values) else None


def _level(stored: list[dict[str, Any]]) -> float | None:
    """By capacity where every battery tells its own, else the mean without empty ones.

    Inverters that share one battery may leave its level to the first of them.
    """
    levels = [data.get("battery_level") for data in stored]
    total = _sum(levels)
    if total is None:
        return None
    sizes = [data.get("battery_capacity") or 0 for data in stored]
    if all(size > 0 for size in sizes):
        weighed = (level * size for level, size in zip(levels, sizes, strict=True))
        return round(sum(weighed) / sum(sizes))
    return round(total / max(1, sum(level > 0 for level in levels)))


def _voltage(stored: list[dict[str, Any]]) -> float | None:
    """The mean, and none when they are far apart."""
    volts = [data.get("battery_voltage") for data in stored]
    total = _sum(volts)
    if total is None or max(volts) - min(volts) > max(volts) * 0.1:
        return None
    return total / len(volts)


async def _direct(
    hass: HomeAssistant, entry: LumioConfigEntry, units: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    registry = er.async_get(hass)

    @callback
    def sensor(unit: str, key: str) -> str | None:
        unique_id = f"{entry.unique_id}_inverter_{unit}_{key}"
        return registry.async_get_entity_id("sensor", DOMAIN, unique_id)

    data: dict[str, dict[str, Any]] = {i: u.get("data", {}) for i, u in units.items()}
    # One that is silent now still has its battery.
    stored = [
        i for i in units if "battery_level" in data[i] or sensor(i, "battery_level")
    ]
    batteries = [data[i] for i in stored]
    args: dict[str, Any] = {
        "v": 1,
        "solar": [{"w": _PV + i, "name": unit["name"]} for i, unit in units.items()],
        "grid": [{"w": _GRID, "buy": True, "sell": True}],
    }
    values = {_PV + i: data[i].get("solar_power") for i in units}
    values[_GRID] = _sum([one.get("grid_power") for one in data.values()])
    if stored:
        args["battery"] = [{"w": _BATTERY, "soc": _SOC, "volt": _VOLT}]
        values[_BATTERY] = _sum([one.get("battery_power") for one in batteries])
        values[_SOC] = _level(batteries)
        values[_VOLT] = _voltage(batteries)

    flows = {
        flow: stored if flow in ("charge", "discharge") else list(units)
        for flow in _DAY
    }
    kwh = {
        flow: [sensor(i, _DAY[flow]) for i in of] for flow, of in flows.items() if of
    }
    args = await energy_roles.async_with_day(hass, args, kwh)
    if day := args.get("day"):  # the meters of now are ahead of the statistics
        now = {f: _sum([data[i].get(_DAY[f]) for i in flows[f]]) for f in kwh}
        energy_roles.set_sums(
            day, {flow: value for flow, value in now.items() if value is not None}
        )
    return {"source": "panel", "roles": args, "values": values}


@websocket_command(
    {vol.Required("type"): f"{DOMAIN}/energy_card", vol.Required("device_id"): str}
)
@require_admin
@async_response
async def _ws_energy_card(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Source "home": the sensors are entities, and the browser has their states."""
    entry = entry_for_device(hass, msg["device_id"])
    runtime = getattr(entry, "runtime_data", None)
    units = inverter.units(runtime.coordinator.data or {}) if runtime else {}
    if units:
        result = await _direct(hass, entry, units)
    else:
        result = {"source": "home", "roles": await energy_roles.async_args(hass)}
    connection.send_result(msg["id"], result)


@callback
def async_setup(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, _ws_energy_card)
