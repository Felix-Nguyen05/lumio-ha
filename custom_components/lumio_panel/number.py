# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Panel number entities discovered from the authenticated state."""

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .coordinator import LumioConfigEntry, LumioCoordinator
from .entity import LumioControlEntity, discover_controls
from .protocol import CAMERA_FPS

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LumioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    discover_controls(
        entry,
        async_add_entities,
        LumioNumber,
        {
            "screensaver_delay": ("config", "idle_s"),
            "volume": ("config", "volume"),
            "camera_fps": ("config", "camera_fps"),
        },
    )


class LumioNumber(LumioControlEntity, NumberEntity):
    _attr_mode = NumberMode.SLIDER

    def __init__(
        self,
        coordinator: LumioCoordinator,
        key: str,
        capability: str | None,
        state_key: str,
    ) -> None:
        super().__init__(coordinator, key, capability, state_key)
        if state_key == "idle_s":
            self._attr_native_min_value = self._attr_native_step = 15
            self._attr_native_max_value = 3600
            self._attr_native_unit_of_measurement = UnitOfTime.SECONDS
        elif state_key == "camera_fps":
            self._attr_native_min_value, self._attr_native_max_value = CAMERA_FPS
            self._attr_native_step = 1
        else:
            self._attr_native_min_value = 0
            self._attr_native_max_value = 100
            self._attr_native_step = 1
            self._attr_native_unit_of_measurement = PERCENTAGE

    @property
    def native_value(self) -> float | None:
        value: float | None = self.panel_value
        return value

    async def async_set_native_value(self, value: float) -> None:
        step = self.native_step
        assert step is not None  # __init__ sets a step for every key
        if value % step != 0:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="invalid_args"
            )
        await self.async_configure(int(value))
