# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Panel motion, thermal alarms and device status."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import LumioConfigEntry
from .entity import LumioControlEntity, LumioEntity, discover_controls

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LumioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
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
