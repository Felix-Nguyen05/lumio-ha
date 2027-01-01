# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""The inverters a panel reads by itself, each a device of its own (C-068).

Every number it gave is a sensor. The kWh ones fit the Energy dashboard. Watts have the
signs of that dashboard: the grid is positive when buying, the battery when giving.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import partial
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfFrequency,
    UnitOfPower,
    UnitOfTemperature,
)
from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import panel_room
from .const import DOMAIN
from .coordinator import LumioConfigEntry, LumioCoordinator
from .entity import LumioEntity
from .inverter import BRANDS, GOOD, STATE, STATUSES, device_identifier, units

_CONNECTED = 50  # V. What is not connected floats below this.


@dataclass(frozen=True, kw_only=True)
class _Description(SensorEntityDescription):
    """`least`: made once it says this much, since not every inverter has the part."""

    least: float | None = None


def _power(
    key: str, least: float | None = None, category: EntityCategory | None = None
) -> _Description:
    return _Description(
        key=key,
        least=least,
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_category=category,
    )


def _energy(
    key: str,
    least: float | None = None,
    state_class: SensorStateClass | None = SensorStateClass.TOTAL_INCREASING,
) -> _Description:
    return _Description(
        key=key,
        least=least,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=state_class,
        suggested_display_precision=1,
    )


def _voltage(
    key: str,
    least: float | None = None,
    category: EntityCategory | None = EntityCategory.DIAGNOSTIC,
) -> _Description:
    return _Description(
        key=key,
        least=least,
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_category=category,
    )


def _frequency(key: str, least: float | None = None) -> _Description:
    return _Description(
        key=key,
        least=least,
        device_class=SensorDeviceClass.FREQUENCY,
        native_unit_of_measurement=UnitOfFrequency.HERTZ,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        entity_category=EntityCategory.DIAGNOSTIC,
    )


def _temperature(key: str) -> _Description:
    return _Description(
        key=key,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    )


NUMBERS = (
    _power("solar_power"),
    _power("solar_1_power"),
    _power("solar_2_power", 1),
    _power("solar_3_power", 1),
    _voltage("solar_1_voltage"),
    _voltage("solar_2_voltage", _CONNECTED),
    _voltage("solar_3_voltage", _CONNECTED),
    _energy("solar_today"),
    _energy("solar_total"),
    _power("grid_power"),
    _energy("bought_today"),
    _energy("bought_total"),
    _energy("sold_today"),
    _energy("sold_total"),
    _voltage("grid_voltage"),
    _voltage("grid_2_voltage", _CONNECTED),
    _voltage("grid_3_voltage", _CONNECTED),
    _frequency("grid_frequency"),
    _power("battery_power"),
    _Description(
        key="battery_level",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    _Description(
        key="battery_health",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    _Description(
        key="battery_capacity",
        native_unit_of_measurement="Ah",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    _voltage("battery_voltage", category=None),
    _Description(
        key="battery_current",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    _temperature("battery_temperature"),
    _energy("charged_today"),
    _energy("charged_total"),
    _energy("discharged_today"),
    _energy("discharged_total"),
    _power("home_power"),
    # Worked out from five meters that count in steps of 0.1, so they can fall by one.
    _energy("home_today", state_class=None),
    _energy("home_total", state_class=SensorStateClass.TOTAL),
    _power("backup_power", 1),
    _energy("backup_today", 0.1),
    _energy("backup_total", 0.1),
    _voltage("backup_voltage", _CONNECTED),
    _frequency("backup_frequency", 1),
    _power("inverter_power", category=EntityCategory.DIAGNOSTIC),
    _power("rectifier_power", category=EntityCategory.DIAGNOSTIC),
    _temperature("temperature"),
    _temperature("radiator_1_temperature"),
    _temperature("radiator_2_temperature"),
    _Description(key="fault", entity_category=EntityCategory.DIAGNOSTIC),
    _Description(key="warning", entity_category=EntityCategory.DIAGNOSTIC),
)
_STATUS = SensorEntityDescription(
    key="status", device_class=SensorDeviceClass.ENUM, options=list(STATUSES)
)


class _InverterEntity(LumioEntity):
    def __init__(self, coordinator: LumioCoordinator, unit: str, key: str) -> None:
        super().__init__(coordinator, f"{STATE}_{unit}_{key}")
        self._attr_translation_key = f"{STATE}_{key}"
        self._unit = unit
        self._key = key

    @property
    def device_info(self) -> DeviceInfo:
        brand = self._inverter.get("brand", "")
        info = DeviceInfo(
            identifiers={device_identifier(self.coordinator.hello.id, self._unit)},
            manufacturer=BRANDS.get(brand, brand),
        )
        if name := self._inverter.get("name", "").strip():
            info["name"] = name
        else:
            info["translation_key"] = STATE
        if panel := panel_room.device_of(self.hass, self.coordinator.config_entry):
            info["via_device_id"] = panel.id
        return info

    @property
    def _inverter(self) -> dict[str, Any]:
        return units(self.coordinator.data).get(self._unit, {})


class _Sensor(_InverterEntity, SensorEntity):
    def __init__(
        self,
        coordinator: LumioCoordinator,
        unit: str,
        description: SensorEntityDescription,
    ) -> None:
        super().__init__(coordinator, unit, description.key)
        self.entity_description = description


class LumioInverterNumber(_Sensor):
    @property
    def native_value(self) -> float | None:
        value: float | None = self._inverter.get("data", {}).get(self._key)
        return value

    @property
    def available(self) -> bool:
        return super().available and self.native_value is not None


class LumioInverterStatus(_Sensor):
    @property
    def native_value(self) -> str | None:
        status = self._inverter.get("status")
        return status if status in STATUSES else None

    @property
    def available(self) -> bool:
        return super().available and self._inverter.get("link") == GOOD


class LumioInverterLink(_InverterEntity, BinarySensorEntity):
    """Off while the inverter does not answer the panel."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: LumioCoordinator, unit: str) -> None:
        super().__init__(coordinator, unit, "link")

    @property
    def is_on(self) -> bool:
        return self._inverter.get("link") == GOOD

    @property
    def available(self) -> bool:
        return super().available and bool(self._inverter)


class LumioInverterProblem(_InverterEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: LumioCoordinator, unit: str) -> None:
        super().__init__(coordinator, unit, "problem")

    @property
    def is_on(self) -> bool:
        fault = self._inverter.get("data", {}).get("fault")
        return bool(fault) or self._inverter.get("status") == "fault"

    @property
    def available(self) -> bool:
        return super().available and self._inverter.get("link") == GOOD


def _discover(
    entry: LumioConfigEntry,
    platform: str,
    async_add_entities: AddConfigEntryEntitiesCallback,
    entities: Mapping[str, Callable[[LumioCoordinator, str], Entity]],
    wanted: Callable[[dict[str, Any], str], bool],
) -> None:
    """Add what each inverter turns out to have, once; what was deleted comes back.

    `wanted` only says what is new: an entity from before the restart needs no more than
    its number.
    """
    coordinator = entry.runtime_data.coordinator
    registry = er.async_get(coordinator.hass)
    made: set[tuple[str, str]] = set()
    seen: dict[str, dict[str, Any]] = {}

    def known(unit: str, key: str) -> bool:
        unique_id = f"{coordinator.hello.id}_{STATE}_{unit}_{key}"
        return registry.async_get_entity_id(platform, DOMAIN, unique_id) is not None

    @callback
    def look() -> None:
        nonlocal seen
        now = units(coordinator.data)
        if now == seen:
            return
        before, seen = seen, now
        new = []
        for unit, inverter in now.items():
            if (
                unit not in before
            ):  # the owner may have deleted the device in the meantime
                made.difference_update(
                    [(u, k) for u, k in made if u == unit and not known(u, k)]
                )
            elif inverter["name"] != before[unit]["name"]:
                _rename(coordinator, unit, inverter["name"])
            given = {"link", "problem", *inverter, *inverter.get("data", {})}
            new += [
                (unit, key)
                for key in entities
                if key in given
                and (unit, key) not in made
                and (wanted(inverter, key) or known(unit, key))
            ]
        made.update(new)
        if new:
            async_add_entities(entities[key](coordinator, unit) for unit, key in new)

    look()
    entry.async_on_unload(coordinator.async_add_listener(look))


@callback
def _rename(coordinator: LumioCoordinator, unit: str, name: str) -> None:
    """Given another name on the panel. The one the owner gave here stays."""
    devices = dr.async_get(coordinator.hass)
    device = devices.async_get_device_by_identifier(
        device_identifier(coordinator.hello.id, unit), coordinator.config_entry.entry_id
    )
    if device and name.strip():
        devices.async_update_device(device.id, name=name.strip())


@callback
def async_setup_sensors(
    entry: LumioConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    least = {desc.key: desc.least for desc in NUMBERS if desc.least is not None}
    _discover(
        entry,
        "sensor",
        async_add_entities,
        {
            _STATUS.key: partial(LumioInverterStatus, description=_STATUS),
            **{
                desc.key: partial(LumioInverterNumber, description=desc)
                for desc in NUMBERS
            },
        },
        lambda inverter, key: key not in least or inverter["data"][key] >= least[key],
    )


@callback
def async_setup_binary_sensors(
    entry: LumioConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    _discover(
        entry,
        "binary_sensor",
        async_add_entities,
        {"link": LumioInverterLink, "problem": LumioInverterProblem},
        lambda _inverter, _key: True,
    )
