# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Panel motion, thermal alarms and device status."""

from functools import partial

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import inverter_entities, panel_battery
from .coordinator import LumioConfigEntry
from .entity import LumioControlEntity, LumioEntity, discover_controls, follow_state
from .entries import is_tuya

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LumioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    if is_tuya(entry):
        entry.runtime_data.async_add("binary_sensor", async_add_entities)
        return
    discover_controls(
        entry,
        async_add_entities,
        LumioStatus,
        {
            "settings_visible": ("settings_visible", "settings_visible"),
            "settings_escape": ("settings_visible", "settings_escape"),
            "pin_set": ("set_pin", "pin_set"),
            "pin_reset_pending": ("reset_pin", "pin_reset_pending"),
            "kiosk_locked": ("kiosk", "kiosk"),
        },
    )
    async_add_entities([LumioMotion(entry.runtime_data.coordinator, "motion")])
    discover_controls(
        entry, async_add_entities, LumioOverheated, {"overheated": (None, "overheated")}
    )
    inverter_entities.async_setup_binary_sensors(entry, async_add_entities)  # C-068
    key = panel_battery.CHARGING
    follow_state(
        entry,
        async_add_entities,
        "binary_sensor",
        panel_battery.STATE,
        {key: partial(LumioCharging, entry.runtime_data.coordinator, key)},
    )


class LumioMotion(LumioEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.MOTION

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.get("motion")


class LumioStatus(LumioControlEntity, BinarySensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def is_on(self) -> bool | None:
        if self.state_key == "kiosk":
            return {"locked": True, "temporary_exit": False}.get(self.panel_value)
        on: bool | None = self.panel_value
        return on


class LumioOverheated(LumioStatus):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM


class LumioCharging(LumioEntity, BinarySensorEntity):
    """C-074: off while plugged in with a full battery, too."""

    _attr_device_class = BinarySensorDeviceClass.BATTERY_CHARGING
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def available(self) -> bool:
        return (
            super().available
            and self.coordinator.data.get(panel_battery.STATE) is not None
        )

    @property
    def is_on(self) -> bool | None:
        return panel_battery.charging(self.coordinator.data)
