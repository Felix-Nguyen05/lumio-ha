# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Lamps, switches, curtains, air conditioners and sensors of a Tuya house (C-067).

How a data point is to be read (which way a curtain counts, which kelvin a lamp has)
follows Home Assistant's own Tuya integration, so a home sees the same values in both.
"""

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.components.climate import (
    ATTR_HVAC_MODE,
    ATTR_TEMPERATURE,
    ClimateEntity,
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.components.cover import (
    ATTR_POSITION,
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_HS_COLOR,
    ColorMode,
    LightEntity,
)
from homeassistant.components.sensor import (
    DEVICE_CLASS_UNITS,
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
from homeassistant.const import EntityCategory, UnitOfTemperature
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.util.color import brightness_to_value, value_to_brightness

from .entries import TUYA
from .tuya_house import DEVICES, TuyaDevice
from .tuya_model import BINARIES, SENSORS, Thing, things

WARM, COLD = 2000, 6500  # Tuya sends 0 to 1000 and never says what the lamp can do
_V1, _V2 = 14, 12  # characters of a colour: rrggbb hhhh ss vv, or hhhh ssss vvvv
_FULL = 1000
_UNITS = {"℃": "°C", "℉": "°F", "KW": "kW", "ug/m3": "µg/m³", "μg/m³": "µg/m³"}
_MODES = {
    "auto": HVACMode.HEAT_COOL,
    "cold": HVACMode.COOL,
    "cool": HVACMode.COOL,
    "hot": HVACMode.HEAT,
    "heat": HVACMode.HEAT,
    "wet": HVACMode.DRY,
    "dry": HVACMode.DRY,
    "wind": HVACMode.FAN_ONLY,
    "fan": HVACMode.FAN_ONLY,
}
# What a device without a list of modes does when it is on.
_ONLY_MODE = {"kt": HVACMode.COOL, "ktkzq": HVACMode.COOL, "wk": HVACMode.HEAT_COOL}


class TuyaEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = TUYA  # by this the dashboard knows it is not of a panel

    def __init__(self, device: TuyaDevice, thing: Thing, alone: bool) -> None:
        self.device, self.thing = device, thing
        self.point = device.points[thing.code]
        self._attr_unique_id = f"{TUYA}_{device.id}_{thing.code}"
        self._attr_device_info = DeviceInfo(identifiers={(DEVICES, device.id)})
        if thing.config:
            self._attr_entity_category = EntityCategory.CONFIG
        self.name_it(alone)

    def name_it(self, alone: bool) -> None:
        tail = self.thing.code.rsplit("_", 1)[-1]
        if alone:
            self._attr_name = None  # it is the device
        elif tail.startswith("usb"):
            self._attr_name = f"USB {tail[3:]}"
        else:
            self._attr_name = tail if tail.isdecimal() else "0"

    @property
    def available(self) -> bool:
        return self.device.online

    @property
    def value(self) -> Any:
        return self.device.values.get(self.thing.code)

    def get(self, role: str) -> Any:
        """What the data point in this role says, None without one."""
        code = self.thing.roles.get(role)
        return self.device.values.get(code) if code else None

    async def send(self, **roles: Any) -> None:
        """Write by role; `main` is the data point of the entity itself."""
        codes = {"main": self.thing.code, **self.thing.roles}
        await self.device.send({codes[role]: value for role, value in roles.items()})

    async def async_added_to_hass(self) -> None:
        self.device.listeners.add(self.async_write_ha_state)
        self.async_on_remove(
            lambda: self.device.listeners.discard(self.async_write_ha_state)
        )


class TuyaLight(TuyaEntity, LightEntity):
    _attr_min_color_temp_kelvin = WARM
    _attr_max_color_temp_kelvin = COLD

    def __init__(self, device: TuyaDevice, thing: Thing, alone: bool) -> None:
        super().__init__(device, thing, alone)
        modes = set()
        if "temp" in thing.roles:
            modes.add(ColorMode.COLOR_TEMP)
        if "color" in thing.roles:
            modes.add(ColorMode.HS)
        plain = ColorMode.BRIGHTNESS if "bright" in thing.roles else ColorMode.ONOFF
        self._attr_supported_color_modes = modes or {plain}
        self._white = ColorMode.COLOR_TEMP if "temp" in thing.roles else plain

    @property
    def _colored(self) -> bool:
        roles = self.thing.roles
        return "color" in roles and (
            "mode" not in roles or self.get("mode") == "colour"
        )

    @property
    def color_mode(self) -> ColorMode:
        assert self._attr_supported_color_modes is not None
        if self._colored or self._white not in self._attr_supported_color_modes:
            return ColorMode.HS
        return self._white

    @property
    def is_on(self) -> bool | None:
        value = self.value
        return None if value is None else bool(value)

    def _color(self) -> tuple[int, float, float] | None:
        """Hue in degrees, saturation and brightness in thousandths."""
        raw = self.get("color")
        try:
            if isinstance(raw, str) and len(raw) == _V2:
                return int(raw[:4], 16), int(raw[4:8], 16), int(raw[8:], 16)
            if isinstance(raw, str) and len(raw) == _V1:
                share = _FULL / 255
                sat, level = int(raw[10:12], 16), int(raw[12:], 16)
                return int(raw[6:10], 16), sat * share, level * share
        except ValueError:
            pass
        return None

    def _sealed(self, hue: float, sat: float, level: float) -> str:
        """A colour the way this lamp writes it; sat in percent, level up to 255."""
        raw, code = self.get("color"), self.thing.roles["color"]
        old = len(raw) == _V1 if isinstance(raw, str) else not code.endswith("_v2")
        if not old:
            return f"{round(hue):04x}{round(sat * 10):04x}{round(level / 0.255):04x}"
        from homeassistant.util.color import color_hsv_to_RGB  # noqa: PLC0415

        red, green, blue = color_hsv_to_RGB(hue, sat, level / 2.55)
        return (
            f"{red:02x}{green:02x}{blue:02x}{round(hue):04x}"
            f"{round(sat * 2.55):02x}{round(level):02x}"
        )

    @property
    def brightness(self) -> int | None:
        if self._colored:
            color = self._color()
            return round(color[2] * 0.255) if color else None
        if (now := self.get("bright")) is None:
            return None
        bright = self.device.points[self.thing.roles["bright"]]
        return value_to_brightness((bright.low, bright.high), now)

    @property
    def color_temp_kelvin(self) -> int | None:
        if (now := self.get("temp")) is None:
            return None
        temp = self.device.points[self.thing.roles["temp"]]
        share = (now - temp.low) / ((temp.high - temp.low) or 1)
        return round(1e6 / (1e6 / WARM + share * (1e6 / COLD - 1e6 / WARM)))

    @property
    def hs_color(self) -> tuple[float, float] | None:
        if not self._colored:
            return (0, 0) if self.color_mode is ColorMode.HS else None
        color = self._color()
        return (color[0], color[1] / 10) if color else None

    async def async_turn_on(self, **want: Any) -> None:
        roles, level = self.thing.roles, want.get(ATTR_BRIGHTNESS)
        send: dict[str, Any] = {"main": True}
        kelvin, hs = want.get(ATTR_COLOR_TEMP_KELVIN), want.get(ATTR_HS_COLOR)
        if hs or (level and self._colored and not kelvin):
            hue, sat = hs or self.hs_color or (0, 0)
            send["color"] = self._sealed(hue, sat, level or self.brightness or 255)
            if "mode" in roles:
                send["mode"] = "colour"
        else:
            if kelvin and "temp" in roles:
                temp = self.device.points[roles["temp"]]
                mired = 1e6 / min(max(kelvin, WARM), COLD)
                share = (1e6 / WARM - mired) / (1e6 / WARM - 1e6 / COLD)
                send["temp"] = temp.low + share * (temp.high - temp.low)
                if "mode" in roles:
                    send["mode"] = "white"
            if level and "bright" in roles:
                bright = self.device.points[roles["bright"]]
                send["bright"] = brightness_to_value((bright.low, bright.high), level)
        await self.send(**send)

    async def async_turn_off(self, **_: Any) -> None:
        await self.send(main=False)


class TuyaSwitch(TuyaEntity, SwitchEntity):
    def __init__(self, device: TuyaDevice, thing: Thing, alone: bool) -> None:
        super().__init__(device, thing, alone)
        self._attr_device_class = (
            SwitchDeviceClass.OUTLET if thing.outlet else SwitchDeviceClass.SWITCH
        )

    @property
    def is_on(self) -> bool | None:
        value = self.value
        return None if value is None else bool(value)

    async def async_turn_on(self, **_: Any) -> None:
        await self.send(main=True)

    async def async_turn_off(self, **_: Any) -> None:
        await self.send(main=False)


class TuyaCurtain(TuyaEntity, CoverEntity):
    """Tuya counts how far a curtain is closed, Home Assistant how far it is open."""

    _attr_device_class = CoverDeviceClass.CURTAIN

    def __init__(self, device: TuyaDevice, thing: Thing, alone: bool) -> None:
        super().__init__(device, thing, alone)
        can = CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE
        if "stop" in self.point.choices:
            can |= CoverEntityFeature.STOP
        if "target" in thing.roles:
            can |= CoverEntityFeature.SET_POSITION
        self._attr_supported_features = can

    @property
    def current_cover_position(self) -> int | None:
        now = self.get("state")
        return None if now is None else 100 - round(now)

    @property
    def is_closed(self) -> bool | None:
        now = self.current_cover_position
        return None if now is None else now == 0

    async def async_open_cover(self, **_: Any) -> None:
        await self.send(main="open")

    async def async_close_cover(self, **_: Any) -> None:
        await self.send(main="close")

    async def async_stop_cover(self, **_: Any) -> None:
        await self.send(main="stop")

    async def async_set_cover_position(self, **want: Any) -> None:
        await self.send(target=100 - want[ATTR_POSITION])


class TuyaGate(TuyaEntity, CoverEntity):
    """A garage door opener. As a switch it would go along with "all off"."""

    _attr_device_class = CoverDeviceClass.GARAGE
    _attr_supported_features = CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE

    @property
    def is_closed(self) -> bool | None:
        opened = self.get("contact")
        return None if opened is None else not opened

    async def async_open_cover(self, **_: Any) -> None:
        await self.send(main=True)

    async def async_close_cover(self, **_: Any) -> None:
        await self.send(main=False)


class TuyaClimate(TuyaEntity, ClimateEntity):
    def __init__(self, device: TuyaDevice, thing: Thing, alone: bool) -> None:
        super().__init__(device, thing, alone)
        roles, point = thing.roles, self.point
        self._attr_temperature_unit = (
            UnitOfTemperature.FAHRENHEIT
            if _UNITS.get(point.spec.get("unit", "")) == "°F"
            else UnitOfTemperature.CELSIUS
        )
        self._attr_min_temp, self._attr_max_temp = point.low, point.high
        self._attr_target_temperature_step = point.step
        known = device.points[roles["mode"]].choices if "mode" in roles else []
        self._modes = {mode: _MODES[mode] for mode in known if mode in _MODES}
        only = _ONLY_MODE.get(device.record["category"], HVACMode.HEAT)
        self._on_modes = [*dict.fromkeys(self._modes.values())] or [only]
        can = ClimateEntityFeature.TARGET_TEMPERATURE
        if "power" in roles:
            can |= ClimateEntityFeature.TURN_ON | ClimateEntityFeature.TURN_OFF
            self._attr_hvac_modes = [HVACMode.OFF, *self._on_modes]
        else:
            self._attr_hvac_modes = self._on_modes
        if "fan" in roles and (fans := device.points[roles["fan"]].choices):
            self._attr_fan_modes = fans
            can |= ClimateEntityFeature.FAN_MODE
        self._attr_supported_features = can

    @property
    def target_temperature(self) -> float | None:
        value: float | None = self.value
        return value

    @property
    def current_temperature(self) -> float | None:
        now: float | None = self.get("now")
        return now

    @property
    def fan_mode(self) -> str | None:
        now = self.get("fan")
        return None if now is None else str(now)

    @property
    def hvac_mode(self) -> HVACMode | None:
        if "power" in self.thing.roles:
            if (on := self.get("power")) is None:
                return None
            if not on:
                return HVACMode.OFF
        return self._modes.get(self.get("mode"), self._on_modes[0])

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        send: dict[str, Any] = {}
        if "power" in self.thing.roles:
            send["power"] = hvac_mode != HVACMode.OFF
        if name := next((k for k, v in self._modes.items() if v == hvac_mode), None):
            send["mode"] = name
        if send:
            await self.send(**send)

    async def async_turn_on(self) -> None:
        await self.send(power=True)

    async def async_turn_off(self) -> None:
        await self.send(power=False)

    async def async_set_temperature(self, **want: Any) -> None:
        if mode := want.get(ATTR_HVAC_MODE):
            await self.async_set_hvac_mode(mode)
        if (degrees := want.get(ATTR_TEMPERATURE)) is not None:
            await self.send(main=degrees)

    async def async_set_fan_mode(self, fan_mode: str) -> None:
        await self.send(fan=fan_mode)


class TuyaSensor(TuyaEntity, SensorEntity):
    def __init__(self, device: TuyaDevice, thing: Thing, alone: bool) -> None:
        super().__init__(device, thing, alone)
        about = SENSORS[thing.code]
        kind = self._attr_device_class = SensorDeviceClass(about.device_class)
        told = self.point.spec.get("unit") or ""
        unit = _UNITS.get(told, told)
        known = DEVICE_CLASS_UNITS.get(kind, set())
        self._attr_native_unit_of_measurement = unit if unit in known else about.unit
        self._attr_state_class = (
            SensorStateClass.TOTAL_INCREASING
            if about.total
            else SensorStateClass.MEASUREMENT
        )
        if about.diagnostic:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    def name_it(self, alone: bool) -> None:
        """Home Assistant names it after its class, in the language of the home."""

    @property
    def native_value(self) -> float | None:
        value: float | None = self.value
        return value


class TuyaSign(TuyaEntity, BinarySensorEntity):
    def __init__(self, device: TuyaDevice, thing: Thing, alone: bool) -> None:
        super().__init__(device, thing, alone)
        about = BINARIES[thing.code]
        self._attr_device_class = BinarySensorDeviceClass(about.device_class)
        self._on = about.on
        if about.diagnostic:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    def name_it(self, alone: bool) -> None:
        """Home Assistant names it after its class, in the language of the home."""

    @property
    def is_on(self) -> bool | None:
        value = self.value
        return None if value is None else value in self._on


_CLASSES: dict[str, type[TuyaEntity]] = {
    "binary_sensor": TuyaSign,
    "climate": TuyaClimate,
    "cover": TuyaCurtain,
    "light": TuyaLight,
    "sensor": TuyaSensor,
    "switch": TuyaSwitch,
}


def _class(device: TuyaDevice, thing: Thing) -> type[TuyaEntity]:
    if thing.platform == "cover" and device.points[thing.code].kind == "Boolean":
        return TuyaGate
    return _CLASSES[thing.platform]


def build(device: TuyaDevice, platform: str) -> list[Entity]:
    """The entities one platform has of a device."""
    mine = [thing for thing in things(device.record) if thing.platform == platform]
    return [_class(device, thing)(device, thing, len(mine) == 1) for thing in mine]
