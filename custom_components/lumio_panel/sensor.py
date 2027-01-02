# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Read panel sensors from the authenticated Link snapshot."""

from datetime import datetime
from functools import partial
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
    UnitOfElectricPotential,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import inverter_entities, panel_battery, self_test
from .const import DOMAIN
from .coordinator import LumioConfigEntry, LumioCoordinator
from .entity import (
    LumioControlEntity,
    LumioEntity,
    discover_controls,
    follow_state,
    panel_time,
)
from .entries import is_tuya

SENSORS = (
    SensorEntityDescription(
        key="screen",
        device_class=SensorDeviceClass.ENUM,
        options=["on", "screensaver", "off"],
    ),
    SensorEntityDescription(
        key="wifi_signal",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="boot_time",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)
# C-013: every panel counts as running on direct power, whatever an older one reports.
DIRECT_POWER = "no_battery"
# Created once the panel reports the key.
REPORTED = (
    SensorEntityDescription(
        key="power_mode",
        device_class=SensorDeviceClass.ENUM,
        options=[DIRECT_POWER],
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SensorEntityDescription(
        key="voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        suggested_display_precision=2,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        # mV moves with every power broadcast: one recorder row per change.
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="update_checked_at",  # C-022b
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SensorEntityDescription(
        key=self_test.STATE,  # C-062
        device_class=SensorDeviceClass.ENUM,
        options=[*self_test.MARKS, self_test.NEVER],
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)
# C-074: there while the panel shows its own battery.
BATTERY = (
    SensorEntityDescription(
        key=panel_battery.LEVEL,
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SensorEntityDescription(
        key=panel_battery.CHARGE,
        device_class=SensorDeviceClass.ENUM,
        options=list(panel_battery.STATES),
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)
_STATE_KEY = {"voltage": "voltage_mv", "wifi_signal": "wifi_rssi"}
# C-013: what a sensor of the panel measures, by driver type. The same names on all
# four boards. Any other zone keeps its driver name and starts disabled.
ZONES = {
    "mtktscpu": "temperature_soc",
    "mtktsbattery": "temperature_case",  # the NTC on the battery pads
    "mtktsap": "temperature_board",
    "mtktspmic": "temperature_power_chip",
    "mtktswmt": "temperature_wifi_chip",
}
CASE_OPEN = -20  # what the kernel reads when no NTC is connected


PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LumioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    if is_tuya(entry):
        entry.runtime_data.async_add("sensor", async_add_entities)
        return
    discover_controls(
        entry, async_add_entities, LumioSSID, {"wifi_ssid": ("set_wifi", "wifi_ssid")}
    )
    coordinator = entry.runtime_data.coordinator
    # Registered by versions that still had battery entities.
    registry = er.async_get(hass)
    for key in ("battery", "temperature_battery"):
        unique_id = f"{coordinator.hello.id}_{key}"
        if old := registry.async_get_entity_id("sensor", DOMAIN, unique_id):
            registry.async_remove(old)
    known_zones = {"battery"}  # sent by panels before 0.5.8, not wanted

    @callback
    def adopt(zone: dict[str, Any], key: str) -> None:
        """Up to 0.6.0 every zone was named after its driver and started disabled."""
        unique_id = f"{coordinator.hello.id}_temperature_{zone['name']}"
        old = registry.async_get_entity_id("sensor", DOMAIN, unique_id)
        if old is None:
            return
        new_id = f"{coordinator.hello.id}_{key}"
        if (
            registry.entities[old].disabled_by is er.RegistryEntryDisabler.INTEGRATION
            or registry.async_get_entity_id("sensor", DOMAIN, new_id)
        ):
            registry.async_remove(old)
        else:  # somebody uses it: same entity, same history
            registry.async_update_entity(old, new_unique_id=new_id)

    @callback
    def discover_zones() -> None:
        entities: list[LumioTemperature] = []
        for zone in coordinator.data.get("thermal_zones", []):
            key = ZONES.get(zone["type"].lower())
            if key == "temperature_case" and zone["celsius"] <= CASE_OPEN:
                continue  # until something is connected
            if (key or zone["name"]) in known_zones:
                continue
            known_zones.add(key or zone["name"])
            if key:
                adopt(zone, key)
            entities.append(LumioTemperature(coordinator, zone, key))
        if entities:
            async_add_entities(entities)

    discover_zones()
    entry.async_on_unload(coordinator.async_add_listener(discover_zones))
    async_add_entities(LumioSensor(coordinator, desc) for desc in SENSORS)
    inverter_entities.async_setup_sensors(entry, async_add_entities)  # C-068
    follow_state(
        entry,
        async_add_entities,
        "sensor",
        panel_battery.STATE,
        {desc.key: partial(LumioBattery, coordinator, desc) for desc in BATTERY},
    )
    pending = {desc.key: desc for desc in REPORTED}

    @callback
    def discover_reported() -> None:
        found = [
            desc
            for key, desc in pending.items()
            if _STATE_KEY.get(key, key) in coordinator.data
        ]
        for desc in found:
            del pending[desc.key]
        if found:
            async_add_entities(
                (LumioSelfTest if desc.key == self_test.STATE else LumioSensor)(
                    coordinator, desc
                )
                for desc in found
            )

    discover_reported()
    if pending:
        entry.async_on_unload(coordinator.async_add_listener(discover_reported))


class LumioSensor(LumioEntity, SensorEntity):
    def __init__(
        self, coordinator: LumioCoordinator, description: SensorEntityDescription
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.key != "screen":
            return None
        # Only expose the non-entity capabilities and display metadata the card needs.
        client = self.coordinator.client
        attributes: dict[str, Any] = {
            "link_transport": "tls" if client.tls else "app_encryption",
            "panel_actions": sorted(
                self.coordinator.hello.caps
                & {
                    "speak",
                    "set_wifi",
                    "set_pin",
                    "notify_v2",
                    "show_page",
                    "backup_now",
                    "restore_backup",
                }
            ),
        }
        if "settings_escape" in self.coordinator.data:
            attributes["settings_escape_supported"] = True
        if self.coordinator.wifi_status:
            attributes["wifi_status"] = self.coordinator.wifi_status
        return attributes

    @property
    def native_value(self) -> str | int | float | datetime | None:
        state = self.coordinator.data
        key = self.entity_description.key
        value = state.get(_STATE_KEY.get(key, key))
        if key == "voltage":
            return None if value is None else value / 1000
        if key == "power_mode":
            return DIRECT_POWER if key in state else None
        if key == "update_checked_at":
            return panel_time(value or 0)
        if key == "boot_time" and value is not None:
            try:
                stamp = datetime.fromisoformat(value)
            except ValueError:
                return None
            return stamp if stamp.tzinfo is not None else None
        return value


class LumioBattery(LumioSensor):
    """C-074: how full the battery of the panel is, and what it is doing."""

    @property
    def available(self) -> bool:
        return (
            super().available
            and self.coordinator.data.get(panel_battery.STATE) is not None
        )

    @property
    def native_value(self) -> str | int | None:
        if self.entity_description.key == panel_battery.LEVEL:
            return panel_battery.level(self.coordinator.data)
        return panel_battery.charge(self.coordinator.data)


class LumioSelfTest(LumioSensor):
    """C-062: how the last test on the panel went, with every part of it."""

    @property
    def _last(self) -> dict[str, Any] | None:
        last: dict[str, Any] | None = self.coordinator.data.get(self_test.STATE)
        return last

    @property
    def native_value(self) -> str | None:
        if self_test.STATE not in self.coordinator.data:
            return None
        return self._last["result"] if self._last else self_test.NEVER

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        return self._last and {
            "tested_at": panel_time(self._last["at"]),
            "seconds": self._last["took"],
            "parts": self._last["parts"],
        }


class LumioSSID(LumioControlEntity, SensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self) -> str | None:
        ssid: str | None = self.panel_value
        return ssid


class LumioTemperature(LumioEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, coordinator: LumioCoordinator, zone: dict[str, Any], key: str | None
    ) -> None:
        super().__init__(coordinator, key or f"temperature_{zone['name']}")
        # The number of a zone can change with the ROM, what it measures cannot.
        self._zone = ("type", zone["type"]) if key else ("name", zone["name"])
        if key is None:
            self._attr_entity_registry_enabled_default = False
            self._attr_translation_key = "zone_temperature"
            self._attr_translation_placeholders = {
                "zone": zone["name"],
                "type": zone["type"],
            }

    @property
    def native_value(self) -> float | None:
        field, value = self._zone
        celsius = next(
            (
                zone["celsius"]
                for zone in self.coordinator.data.get("thermal_zones", [])
                if zone[field] == value
            ),
            None,
        )
        if self.translation_key == "temperature_case" and celsius is not None:
            return celsius if celsius > CASE_OPEN else None
        return celsius

    @property
    def available(self) -> bool:
        return super().available and self.native_value is not None
