# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""The last picture of what the panel shows, taken with its button (C-063)."""

from typing import Any

from homeassistant.components.image import ImageEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import screenshot
from .coordinator import LumioConfigEntry, LumioCoordinator
from .entity import LumioEntity, discover_cap

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LumioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data.coordinator
    discover_cap(
        entry,
        screenshot.COMMAND,
        lambda: async_add_entities([LumioScreenPicture(hass, coordinator)]),
    )


class LumioScreenPicture(LumioEntity, ImageEntity):
    """In memory only: gone with the entry, or when Home Assistant restarts."""

    _attr_content_type = "image/jpeg"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, hass: HomeAssistant, coordinator: LumioCoordinator) -> None:
        LumioEntity.__init__(self, coordinator, "screen_picture")
        ImageEntity.__init__(self, hass)

    @property
    def available(self) -> bool:
        """A panel that hangs or has gone leaves its last picture to look at."""
        return self.coordinator.screenshot is not None or super().available

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        shot = self.coordinator.screenshot
        return None if shot is None else {"masked": shot.masked}

    @callback
    def _handle_coordinator_update(self) -> None:
        shot = self.coordinator.screenshot
        self._attr_image_last_updated = None if shot is None else shot.taken
        super()._handle_coordinator_update()

    async def async_image(self) -> bytes | None:
        shot = self.coordinator.screenshot
        return None if shot is None else shot.jpeg
