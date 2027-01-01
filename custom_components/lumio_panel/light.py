# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Screen backlight control over Lumio Link."""

from typing import Any

from homeassistant.components.light import ATTR_BRIGHTNESS, LightEntity
from homeassistant.components.light.const import ColorMode
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import LumioConfigEntry
from .entity import LumioEntity
from .entries import is_tuya

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LumioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    if is_tuya(entry):
        entry.runtime_data.async_add("light", async_add_entities)
        return
    async_add_entities([LumioBacklight(entry.runtime_data.coordinator, "backlight")])


class LumioBacklight(LumioEntity, LightEntity):
    _attr_color_mode = ColorMode.BRIGHTNESS
    _attr_supported_color_modes = {ColorMode.BRIGHTNESS}

    @property
    def is_on(self) -> bool | None:
        screen = self.coordinator.data.get("screen")
        return screen != "off" if screen is not None else None

    @property
    def brightness(self) -> int | None:
        return self.coordinator.data.get("brightness")

    async def async_turn_on(self, **kwargs: Any) -> None:
        args: dict[str, Any] = {"on": True}
        if ATTR_BRIGHTNESS in kwargs:
            args["brightness"] = kwargs[ATTR_BRIGHTNESS]
        await self.async_command("screen", args)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.async_command("screen", {"on": False})
