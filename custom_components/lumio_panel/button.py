# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Panel actions exposed as Home Assistant buttons."""

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import LumioConfigEntry, LumioCoordinator
from .entity import LumioEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LumioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities(
        LumioButton(entry.runtime_data.coordinator, key)
        for key in ("wake", "restart_app", "reboot")
    )


class LumioButton(LumioEntity, ButtonEntity):
    def __init__(self, coordinator: LumioCoordinator, key: str) -> None:
        super().__init__(coordinator, key)
        self._command = key
        if key == "reboot":
            self._attr_device_class = ButtonDeviceClass.RESTART

    async def async_press(self) -> None:
        await self.async_command(self._command, {})
