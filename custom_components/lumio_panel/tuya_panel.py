# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""C-070: the Tuya devices at home, as the Settings of a panel show and change them.

A panel has an account without administrator rights, so it asks here. It learns names,
rooms and who answers; never a local key, an address or Tuya's own id of a device. The
account is added by the same dialog as in Home Assistant, which this walks through.
"""

import asyncio
import contextlib
import hashlib
from functools import partial
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.websocket_api.decorators import (
    async_response,
    websocket_command,
)
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResultType, UnknownFlow
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import issue_registry as ir
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN
from .entries import TUYA, tuya_entries
from .own_update import caller
from .tuya_house import DEVICES, SILENT_ISSUE, TuyaHouse, radar
from .tuya_model import Record, is_hub, runs, things

if TYPE_CHECKING:
    from homeassistant.components.websocket_api.connection import ActiveConnection
    from homeassistant.config_entries import ConfigFlowResult

_SCANS: HassKey[dict[str, Scan]] = HassKey(f"{DOMAIN}_tuya_scans")
_MAX_NAME = 60


def _handle(device_id: str) -> str:
    """What a panel calls a device: it has no use for Tuya's id."""
    return hashlib.sha256(device_id.encode()).hexdigest()[:16]


def _state(hass: HomeAssistant, house: TuyaHouse, record: Record) -> str:
    if not runs(record) and not is_hub(record):
        # With things to show it is only asleep: a Wi-Fi sensor on a battery.
        return "battery" if things(record) else "unsupported"
    if house.devices[record["id"]].online:
        return "online"
    issue = SILENT_ISSUE.format(record["hub"] or record["id"])
    return "silent" if ir.async_get(hass).async_get_issue(DOMAIN, issue) else "away"


@callback
def _devices(hass: HomeAssistant) -> dict[str, Any]:
    registry, accounts, shown = dr.async_get(hass), tuya_entries(hass), []
    for entry in accounts:
        if entry.state is not ConfigEntryState.LOADED:
            continue
        house: TuyaHouse = entry.runtime_data
        for record in house.kept["devices"]:
            device = registry.async_get_device(identifiers={(DEVICES, record["id"])})
            name = (device and (device.name_by_user or device.name)) or record["name"]
            shown.append(
                {
                    "id": _handle(record["id"]),
                    "name": name,
                    "product": record["product"],
                    "hub": is_hub(record),
                    "state": _state(hass, house, record),
                    "area": device.area_id if device else None,
                    # Home Assistant knows a device once it was met on the network.
                    "known": device is not None,
                }
            )
    areas = ar.async_get(hass).async_list_areas()
    return {
        "accounts": len(accounts),
        "broken": any(e.state is ConfigEntryState.SETUP_ERROR for e in accounts),
        "devices": sorted(shown, key=lambda one: one["name"].casefold()),
        "areas": [
            {"id": area.id, "name": area.name}
            for area in sorted(areas, key=lambda area: area.name.casefold())
        ],
    }


@callback
def _device(hass: HomeAssistant, handle: str) -> dr.DeviceEntry | None:
    registry = dr.async_get(hass)
    for entry in tuya_entries(hass):
        for device in dr.async_entries_for_config_entry(registry, entry.entry_id):
            if any(
                kind == DEVICES and _handle(one) == handle
                for kind, one in device.identifiers
            ):
                return device
    return None


def _may(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> bool:
    if caller(hass, connection.user) is not None:
        return True
    connection.send_error(msg["id"], "unauthorized", "Not a Lumio panel")
    return False


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/tuya/devices",
        vol.Optional("look", default=False): bool,
    }
)
@async_response
async def _ws_devices(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Who is there. look: also call for those that are not; they answer later."""
    if not _may(hass, connection, msg):
        return
    if msg["look"]:
        await radar(hass).async_ask()
    connection.send_result(msg["id"], _devices(hass))


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/tuya/change",
        vol.Required("device"): str,
        vol.Optional("name"): vol.All(str, vol.Length(max=_MAX_NAME)),
        vol.Optional("area"): vol.Any(None, str),
    }
)
@callback
def _ws_change(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Another name or room. An empty name: the one it has in the Tuya app."""
    if not _may(hass, connection, msg):
        return
    area = msg.get("area")
    if (device := _device(hass, msg["device"])) is None or (
        area and ar.async_get(hass).async_get_area(area) is None
    ):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Not there")
        return
    change: dict[str, Any] = {}
    if "name" in msg:
        change["name_by_user"] = msg["name"].strip() or None
    if "area" in msg:
        change["area_id"] = area or None
    dr.async_get(hass).async_update_device(device.id, **change)
    connection.send_result(msg["id"], _devices(hass))


# ---- the account ----


def _told(result: ConfigFlowResult) -> dict[str, Any]:
    """Where the dialog is, in words for a panel."""
    kind, step = result["type"], result.get("step_id")
    problem = (result.get("errors") or {}).get("base")
    if kind is FlowResultType.CREATE_ENTRY or result.get("reason") == "tuya_read_again":
        return {"step": "done"}
    if kind is FlowResultType.ABORT:
        problem = result["reason"]
    if kind is FlowResultType.SHOW_PROGRESS:
        return {"step": "reading"}
    if step == "tuya_scan" and (schema := result["data_schema"]):
        code = next(iter(schema.schema.values())).config["data"]
        waits = problem in (None, "tuya_not_scanned")
        return {"step": "code", "code": code, "problem": None if waits else problem}
    if step == "tuya_found":
        found = result["description_placeholders"] or {}
        parts = ("ready", "missing", "others")
        return {
            "step": "found",
            **{part: int(found[part]) for part in parts},
            **{f"{part}_names": found[f"{part}_names"] for part in parts},
        }
    return {"step": "failed", "problem": problem or "tuya_refused"}


class Scan:
    """The dialog one panel is walking through."""

    def __init__(self, hass: HomeAssistant, user_id: str) -> None:
        self._flows = hass.config_entries.flow
        self._lock = asyncio.Lock()
        self._step = ""
        self.user_id = user_id
        self.id = ""

    async def async_begin(self, user_code: str) -> dict[str, Any]:
        result = await self._flows.async_init(DOMAIN, context={"source": SOURCE_USER})
        self.id = result["flow_id"]
        if result["type"] is FlowResultType.MENU:
            await self._flows.async_configure(self.id, {"next_step_id": TUYA})
            result = await self._flows.async_configure(
                self.id, {"user_code": user_code}
            )
        return self._at(result)

    async def async_go_on(self, confirm: bool) -> dict[str, Any]:
        """Has the phone confirmed, is the account read; `confirm`: take them in."""
        async with self._lock:
            submits = self._step == "code" or (self._step == "found" and confirm)
            return self._at(
                await self._flows.async_configure(self.id, {} if submits else None)
            )

    def _at(self, result: ConfigFlowResult) -> dict[str, Any]:
        told = _told(result)
        self._step = told["step"]
        if self._step == "failed":
            self.stop()
        return {"scan": self.id, **told}

    @callback
    def stop(self) -> None:
        with contextlib.suppress(UnknownFlow):  # it may have ended by itself
            self._flows.async_abort(self.id)


@callback
def _stop(hass: HomeAssistant, scan: Scan) -> None:
    hass.data[_SCANS].pop(scan.id, None)
    scan.stop()


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/tuya/scan",
        vol.Required("user_code"): vol.All(str, vol.Length(min=1, max=64)),
    }
)
@async_response
async def _ws_scan(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Begin: the answer has the code to scan. It ends with the connection."""
    if not _may(hass, connection, msg):
        return
    scans = hass.data[_SCANS]
    for old in [one for one in scans.values() if one.user_id == connection.user.id]:
        _stop(hass, old)
    scan = Scan(hass, connection.user.id)
    told = await scan.async_begin(msg["user_code"])
    scans[scan.id] = scan
    connection.subscriptions[msg["id"]] = partial(_stop, hass, scan)
    connection.send_result(msg["id"], told)


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/tuya/scan/next",
        vol.Required("scan"): str,
        vol.Optional("confirm", default=False): bool,
    }
)
@async_response
async def _ws_next(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    scan = hass.data[_SCANS].get(msg["scan"])
    if scan is None or scan.user_id != connection.user.id:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "No such scan")
        return
    try:
        told = await scan.async_go_on(msg["confirm"])
    except UnknownFlow:
        _stop(hass, scan)
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "It has ended")
        return
    if told["step"] in ("done", "failed"):
        _stop(hass, scan)
    connection.send_result(msg["id"], told)


@websocket_command(
    {vol.Required("type"): f"{DOMAIN}/tuya/scan/stop", vol.Required("scan"): str}
)
@callback
def _ws_stop(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    scan = hass.data[_SCANS].get(msg["scan"])
    if scan is not None and scan.user_id == connection.user.id:
        _stop(hass, scan)
    connection.send_result(msg["id"])


@callback
def async_setup(hass: HomeAssistant) -> None:
    hass.data[_SCANS] = {}
    for command in (_ws_devices, _ws_change, _ws_scan, _ws_next, _ws_stop):
        websocket_api.async_register_command(hass, command)
