# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Read panel sensors from the authenticated Link snapshot."""

from datetime import datetime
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
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import LumioConfigEntry, LumioCoordinator
from .entity import LumioControlEntity, LumioEntity, discover_controls
from .protocol import POWER_MODES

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
BATTERY = SensorEntityDescription(
    key="battery",
    device_class=SensorDeviceClass.BATTERY,
    native_unit_of_measurement=PERCENTAGE,
    state_class=SensorStateClass.MEASUREMENT,
)
# C-013 (PLAN-050 B24): created once the panel reports the key.
POWER = (
    SensorEntityDescription(
        key="power_mode",
        device_class=SensorDeviceClass.ENUM,
        options=list(POWER_MODES),
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SensorEntityDescription(
        key="voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        suggested_display_precision=2,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        # mV moves with every battery broadcast: one recorder row per change.
        entity_registry_enabled_default=False,
    ),
)
_STATE_KEY = {"voltage": "voltage_mv"}


PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LumioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    discover_controls(
        entry, async_add_entities, LumioSSID, {"wifi_ssid": ("set_wifi", "wifi_ssid")}
    )
    coordinator = entry.runtime_data.coordinator
    known_zones: set[str] = set()

    @callback
    def discover_zones() -> None:
        entities: list[LumioTemperature] = []
        for zone in coordinator.data.get("thermal_zones", []):
            if zone["name"] not in known_zones:
                known_zones.add(zone["name"])
                entities.append(LumioTemperature(coordinator, zone))
        if entities:
            async_add_entities(entities)

    discover_zones()
    entry.async_on_unload(coordinator.async_add_listener(discover_zones))
    async_add_entities(LumioSensor(coordinator, desc) for desc in SENSORS)
    pending = {desc.key: desc for desc in (BATTERY, *POWER)}

    @callback
    def discover_reported() -> None:
        """Battery appears with its first reading, power keys once reported."""
        found = [
            desc
            for key, desc in pending.items()
            if coordinator.data.get(_STATE_KEY.get(key, key)) is not None
        ]
        for desc in found:
            del pending[desc.key]
        if found:
            async_add_entities(LumioSensor(coordinator, desc) for desc in found)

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
    def available(self) -> bool:
        # A wall_dummy or no_battery panel reports no real percentage (C-013).
        if self.entity_description.key == "battery":
            mode = self.coordinator.data.get("power_mode", "battery")
            return super().available and mode == "battery"
        return super().available

    @property
    def native_value(self) -> str | int | float | datetime | None:
        state = self.coordinator.data
        key = self.entity_description.key
        if key == "wifi_signal":
            return state.get("wifi_rssi")
        if key == "voltage":
            millivolts = state.get("voltage_mv")
            return None if millivolts is None else millivolts / 1000
        value = state.get(key)
        if key == "boot_time" and value is not None:
            try:
                stamp = datetime.fromisoformat(value)
            except ValueError:
                return None
            return stamp if stamp.tzinfo is not None else None
        return value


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
    # Read every 30 s per zone; binary_sensor overheated stays on for alerts.
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator: LumioCoordinator, zone: dict[str, Any]) -> None:
        self.zone_name = zone["name"]
        super().__init__(coordinator, f"temperature_{self.zone_name}")
        self._attr_translation_key = "zone_temperature"
        self._attr_translation_placeholders = {
            "zone": self.zone_name,
            "type": zone["type"],
        }

    @property
    def native_value(self) -> float | None:
        return next(
            (
                z["celsius"]
                for z in self.coordinator.data.get("thermal_zones", [])
                if z["name"] == self.zone_name
            ),
            None,
        )

    @property
    def available(self) -> bool:
        return super().available and self.native_value is not None
