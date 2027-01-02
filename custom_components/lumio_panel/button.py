# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Panel actions exposed as Home Assistant buttons."""

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import restart, screenshot
from .const import DOMAIN
from .coordinator import LumioConfigEntry, LumioCoordinator
from .credentials import async_revoke_panel
from .entity import LumioEntity, discover_cap

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LumioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        [
            *(
                LumioButton(coordinator, key)
                for key in ("wake", "restart_app", "reboot")
            ),
            LumioRevokeButton(coordinator, "revoke_access"),
        ]
    )
    discover_cap(
        entry,
        screenshot.COMMAND,
        lambda: async_add_entities([LumioScreenshotButton(coordinator)]),
    )


class LumioScreenshotButton(LumioEntity, ButtonEntity):
    """C-063: takes one picture of the screen; image.py shows it."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: LumioCoordinator) -> None:
        super().__init__(coordinator, screenshot.COMMAND)

    async def async_press(self) -> None:
        shot = screenshot.read(
            await self.async_command(
                screenshot.COMMAND, {}, errors={"busy": "screenshot_busy"}
            )
        )
        if shot is None:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="command_failed"
            )
        self.coordinator.screenshot = shot
        self.coordinator.async_update_listeners()


class LumioRevokeButton(LumioEntity, ButtonEntity):
    """B23 "Revoke panel access": works even when the panel is offline."""

    _attr_entity_category = EntityCategory.CONFIG

    @property
    def available(self) -> bool:
        return True

    async def async_press(self) -> None:
        await self.async_check_caller()
        await async_revoke_panel(
            self.hass, self.coordinator.config_entry, self.coordinator.client
        )


class LumioButton(LumioEntity, ButtonEntity):
    def __init__(self, coordinator: LumioCoordinator, key: str) -> None:
        super().__init__(coordinator, key)
        self._command = key
        if key != "wake":  # what interrupts the panel stays away from daily controls
            self._attr_entity_category = EntityCategory.CONFIG
        if key == restart.COMMAND:
            self._attr_device_class = ButtonDeviceClass.RESTART

    @property
    def available(self) -> bool:
        """C-075: an app before 1.2.2 cannot restart the whole panel."""
        return super().available and (
            self._command != restart.COMMAND
            or restart.COMMAND in self.coordinator.hello.caps
        )

    async def async_press(self) -> None:
        errors = restart.ERRORS if self._command == restart.COMMAND else None
        await self.async_command(self._command, {}, errors=errors)
