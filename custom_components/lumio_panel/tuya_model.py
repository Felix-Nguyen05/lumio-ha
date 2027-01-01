# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""What a Tuya device can do, in a form that needs no cloud to read again (C-067).

`from_account` runs once, while the customer is signed in. Its result is plain JSON;
Lumio keeps it and never asks Tuya again until the customer scans once more.
"""

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

type Record = dict[str, Any]


@dataclass(slots=True)
class Point:
    """One data point: number on the wire, Tuya's standard name, type and range."""

    dp: str
    code: str
    kind: str  # Boolean, Integer, Enum, String, Json, Raw, Bitmap
    spec: dict[str, Any]
    writable: bool
    names: dict[str, str] = field(default_factory=dict)  # Enum: wire -> standard

    @property
    def scale(self) -> int:
        return 10 ** int(self.spec.get("scale") or 0)

    def read(self, raw: Any) -> Any:
        if self.kind == "Integer":
            if isinstance(raw, bool) or not isinstance(raw, int | float):
                return None
            return raw / self.scale
        if self.kind == "Enum":
            return self.names.get(str(raw), raw)
        return raw

    def write(self, value: Any) -> Any:
        if self.kind == "Integer":
            raw = round(value * self.scale)
            low, high = self.spec.get("min", raw), self.spec.get("max", raw)
            return max(low, min(high, raw))
        if self.kind == "Enum":
            return next((k for k, v in self.names.items() if v == value), value)
        return value

    @property
    def low(self) -> float:
        return float(self.spec.get("min", 0)) / self.scale

    @property
    def high(self) -> float:
        return float(self.spec.get("max", 100)) / self.scale

    @property
    def step(self) -> float:
        return float(self.spec.get("step") or 1) / self.scale

    @property
    def choices(self) -> list[str]:
        found = self.spec.get("range")
        return [str(one) for one in found] if isinstance(found, list) else []


def points(record: Record) -> dict[str, Point]:
    return {p["code"]: Point(**p) for p in record["points"]}


def _spec(values: Any) -> dict[str, Any]:
    try:
        spec = json.loads(values) if isinstance(values, str) else values
    except ValueError:
        return {}
    return spec if isinstance(spec, dict) else {}


def _listed(device: Any, answer: Mapping[str, Any]) -> list[dict[str, Any]]:
    listed = []
    for dp in answer.get("dpStatusRelationDTOS") or []:
        code = dp.get("statusCode") or dp.get("dpCode")
        if not dp.get("supportLocal") or not code or "dpId" not in dp:
            continue
        writes = device.function.get(code)
        about = device.status_range.get(code) or writes
        listed.append(
            {
                "dp": str(dp["dpId"]),
                "code": code,
                "kind": str(
                    about.type if about else dp.get("valueType") or "String"
                ).capitalize(),
                "spec": _spec(about.values if about else dp.get("valueDesc")),
                "writable": writes is not None,
                "names": {
                    wire: to["value"]
                    for wire, to in (dp.get("enumMappingMap") or {}).items()
                    if isinstance(to, dict) and isinstance(to.get("value"), str)
                },
            }
        )
    return listed


def from_account(
    devices: Iterable[Any], answers: Mapping[str, Mapping[str, Any]]
) -> list[Record]:
    """Turn what Tuya's own library returned into records to keep.

    `devices` are tuya_sharing CustomerDevice objects, `answers` the raw ones to
    /v1.0/m/life/devices/<id>/status. Tuya's library drops a whole device when one of
    its points is cloud-only; here only that point is left out.
    """
    return [
        {
            "id": device.id,
            "name": device.name or device.product_name or device.id,
            "key": getattr(device, "local_key", "") or "",
            "category": device.category,
            "product": device.product_name or "",
            "product_id": device.product_id or "",
            "hub": None,  # filled in by `attach`, from what each hub says
            "cid": (getattr(device, "node_id", None) or device.uuid)
            if device.sub
            else None,
            "points": _listed(device, answers.get(device.id) or {}),
        }
        for device in devices
    ]


def attach(records: Iterable[Record], hub_id: str, cids: Iterable[str]) -> None:
    """Hang sub-devices under the hub that says it carries them."""
    told = set(cids)
    for record in records:
        if record["cid"] in told:
            record["hub"] = hub_id


def is_hub(record: Record) -> bool:
    return record["cid"] is None and record["category"].startswith("wg")


# Codes come from Tuya's standard instruction set. The same code means the same thing
# in every category, so one short table covers most of a house.
_LIGHTS: tuple[tuple[str, tuple[str, ...], tuple[str, ...], tuple[str, ...]], ...] = (
    (
        "switch_led",
        ("bright_value_v2", "bright_value"),
        ("temp_value_v2", "temp_value"),
        ("colour_data_v2", "colour_data"),
    ),
    ("switch_led_1", ("bright_value_1",), (), ()),
    ("switch_led_2", ("bright_value_2",), (), ()),
    ("switch_led_3", ("bright_value_3",), (), ()),
    ("light", ("bright_value",), ("temp_value",), ()),
)
_SWITCHES = (
    "switch",
    *(f"switch_{n}" for n in range(1, 9)),
    *(f"switch_usb{n}" for n in range(1, 7)),
)
_COVERS = (
    ("control", "percent_control", "percent_state"),
    ("control_2", "percent_control_2", "percent_state_2"),
    ("control_3", "percent_control_3", "percent_state_3"),
)
_GATES = (
    ("switch_1", "doorcontact_state"),
    ("switch_2", "doorcontact_state_2"),
    ("switch_3", "doorcontact_state_3"),
)
_COVER_KINDS = {"cl", "clkg", "jdcljqr"}
_GATE = "ckmkzq"
_FAN_LAMPS = {"fs", "fsd"}
_OUTLETS = {"cz", "pc", "wkcz"}
_CLIMATES = {"kt", "ktkzq", "wk", "qn", "wkf"}
# Not ours to run: door locks, cameras, robots that move about, remote controls.
_LEFT_OUT = {
    *("ms", "mk", "jtmspro", "jtmsbh", "bxx", "gyms", "hotelms", "ms_category"),
    *("photolock", "videolock", "videolock_1w_1", "lock_alarm", "sp", "dghsxj"),
    *("sd", "gcj", "wnykq", "infrared_ac", "infrared_tv"),
}
# A main breaker stays on its own page: "all off" in a room must not reach it.
_BREAKERS = {"dlq", "zndb"}


@dataclass(frozen=True, slots=True)
class Reading:
    device_class: str
    unit: str
    total: bool = False
    diagnostic: bool = False


SENSORS = {
    "va_temperature": Reading("temperature", "°C"),
    "temp_current": Reading("temperature", "°C"),
    "va_humidity": Reading("humidity", "%"),
    "humidity_value": Reading("humidity", "%"),
    "co2_value": Reading("carbon_dioxide", "ppm"),
    "pm25_value": Reading("pm25", "µg/m³"),
    "bright_value": Reading("illuminance", "lx"),  # category ldcg only
    "cur_power": Reading("power", "W"),
    "cur_voltage": Reading("voltage", "V", diagnostic=True),
    "cur_current": Reading("current", "mA", diagnostic=True),
    "forward_energy_total": Reading("energy", "kWh", total=True),
    "total_forward_energy": Reading("energy", "kWh", total=True),
    "battery_percentage": Reading("battery", "%", diagnostic=True),
    "va_battery": Reading("battery", "%", diagnostic=True),
}
_LIGHT_METER = "ldcg"
_BATTERIES = ("battery_percentage", "va_battery", "battery_state", "battery_value")


@dataclass(frozen=True, slots=True)
class Sign:
    device_class: str
    on: tuple[Any, ...]
    diagnostic: bool = False


BINARIES = {
    "doorcontact_state": Sign("door", (True,)),
    "switch": Sign("door", (True,)),  # category mcs only
    "pir": Sign("motion", ("pir",)),
    "presence_state": Sign(
        "occupancy", ("presence", "small_move", "large_move", "peaceful")
    ),
    "watersensor_state": Sign("moisture", ("alarm", "1")),
    "smoke_sensor_state": Sign("smoke", ("alarm", "1")),
    "smoke_sensor_status": Sign("smoke", ("alarm",)),
    "gas_sensor_state": Sign("gas", ("alarm", "1")),
    "gas_sensor_status": Sign("gas", ("alarm",)),
    "co_state": Sign("carbon_monoxide", ("alarm", "1")),
    "co_status": Sign("carbon_monoxide", ("alarm",)),
    "temper_alarm": Sign("tamper", (True,), diagnostic=True),
}
_CONTACT = "mcs"


@dataclass(frozen=True, slots=True)
class Thing:
    """One entity: its platform, its main data point, and who else takes part."""

    platform: str
    code: str
    roles: dict[str, str] = field(default_factory=dict)
    outlet: bool = False
    config: bool = False


def _roles(have: Mapping[str, Point], **wanted: Iterable[str]) -> dict[str, str]:
    """The first code the device has for each role it can fill."""
    found = {
        role: next((code for code in codes if code in have), None)
        for role, codes in wanted.items()
    }
    return {role: code for role, code in found.items() if code}


def _controls(record: Record, have: Mapping[str, Point]) -> list[Thing]:
    kind, found = record["category"], []
    if kind in _CLIMATES and "temp_set" in have:
        roles = _roles(
            have,
            power=("switch", "switch_1"),
            now=("temp_current",),
            mode=("mode",),
            fan=("fan_speed_enum", "windspeed"),
        )
        found.append(Thing("climate", "temp_set", roles))
    for code, bright, temp, color in _LIGHTS:
        if code in have and (code != "light" or kind in _FAN_LAMPS):
            roles = _roles(
                have, bright=bright, temp=temp, color=color, mode=("work_mode",)
            )
            found.append(Thing("light", code, roles))
    if kind in _COVER_KINDS:
        found += [
            Thing("cover", code, _roles(have, target=(target,), state=(state, target)))
            for code, target, state in _COVERS
            if code in have
        ]
    if kind == _GATE:
        found += [
            Thing("cover", code, _roles(have, contact=(contact,)))
            for code, contact in _GATES
            if code in have
        ]
    return found


def things(record: Record) -> list[Thing]:
    """Everything of a device that is worth showing."""
    kind = record["category"]
    if kind in _LEFT_OUT:
        return []
    have = points(record)
    found = _controls(record, have)
    used = {code for thing in found for code in (thing.code, *thing.roles.values())}
    found += [
        Thing("switch", code, outlet=kind in _OUTLETS, config=kind in _BREAKERS)
        for code in _SWITCHES
        if code in have and code not in used and have[code].writable
    ]
    used |= {thing.code for thing in found}
    found += [
        Thing("sensor", code)
        for code in SENSORS
        if code in have
        and code not in used
        and have[code].kind == "Integer"
        and (code != "bright_value" or kind == _LIGHT_METER)
    ]
    found += [
        Thing("binary_sensor", code)
        for code in BINARIES
        if code in have and code not in used and (code != "switch" or kind == _CONTACT)
    ]
    return found


def sleeps(record: Record) -> bool:
    """A Wi-Fi sensor on a battery: off the network but for a second now and then."""
    return (
        record["cid"] is None
        and any(point["code"] in _BATTERIES for point in record["points"])
        and all(
            thing.platform in {"sensor", "binary_sensor"} for thing in things(record)
        )
    )


def runs(record: Record) -> bool:
    """Whether Lumio has anything to show for this device and a way to reach it."""
    return bool(things(record)) and not sleeps(record)
