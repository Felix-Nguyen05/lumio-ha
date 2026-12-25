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
from .protocol import ACCENT_RANGE, CAMERA_FPS, CAP_ACCENT, CAP_SAVER
from .services import send_saver_patch, send_wallpaper_patch
from .wallpaper import CAP_WALLPAPER, MAX_BLUR, MAX_DIM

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
    discover_controls(
        entry,
        async_add_entities,
        LumioSaverInterval,
        {"screensaver_photo_interval": (CAP_SAVER, "saver_config")},
    )
    discover_controls(
        entry,
        async_add_entities,
        LumioAccentLevel,
        {
            "accent_shade": (CAP_ACCENT, "accent"),
            "accent_tone": (CAP_ACCENT, "accent"),
        },
    )
    discover_controls(
        entry,
        async_add_entities,
        LumioWallpaperLevel,
        {
            "wallpaper_blur": (CAP_WALLPAPER, "wallpaper"),
            "wallpaper_dim": (CAP_WALLPAPER, "wallpaper"),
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


class LumioSaverInterval(LumioControlEntity, NumberEntity):
    """PLAN-052 C-019: seconds per photo in album mode."""

    _attr_mode = NumberMode.BOX
    _attr_native_min_value = 10
    _attr_native_max_value = 3600
    _attr_native_step = 1
    _attr_native_unit_of_measurement = UnitOfTime.SECONDS

    @property
    def native_value(self) -> float | None:
        config = self.coordinator.data.get("saver_config")
        return config["background"]["interval_s"] if config else None

    async def async_set_native_value(self, value: float) -> None:
        if value != int(value):
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="invalid_args"
            )
        await self.async_check_caller()
        config = self.coordinator.data["saver_config"]
        await send_saver_patch(
            self.coordinator.config_entry,
            {"revision": config["revision"], "background": {"interval_s": int(value)}},
        )


class LumioAccentLevel(LumioControlEntity, NumberEntity):
    """PLAN-056 C-020: shade or tone; shows what the panel kept after its rails."""

    _attr_mode = NumberMode.BOX
    _attr_native_min_value, _attr_native_max_value = ACCENT_RANGE
    _attr_native_step = 1

    @property
    def _field(self) -> str:
        return "shade" if self.translation_key == "accent_shade" else "tone"

    @property
    def native_value(self) -> float | None:
        accent = self.coordinator.data.get("accent")
        return accent[self._field] if accent else None

    async def async_set_native_value(self, value: float) -> None:
        if value != int(value):
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="invalid_args"
            )
        accent = self.coordinator.data["accent"]
        args = {"id": accent["id"], "shade": accent["shade"], "tone": accent["tone"]}
        args[self._field] = int(value)
        await self.async_command("set_accent", args)


class LumioWallpaperLevel(LumioControlEntity, NumberEntity):
    """LM-2612-0304: wallpaper blur (0-20) or dim (0-80 %)."""

    _attr_mode = NumberMode.SLIDER
    _attr_native_min_value = 0
    _attr_native_step = 1

    def __init__(
        self,
        coordinator: LumioCoordinator,
        key: str,
        capability: str | None,
        state_key: str,
    ) -> None:
        super().__init__(coordinator, key, capability, state_key)
        self._field = "blur" if key == "wallpaper_blur" else "dim"
        self._attr_native_max_value = MAX_BLUR if self._field == "blur" else MAX_DIM
        if self._field == "dim":
            self._attr_native_unit_of_measurement = PERCENTAGE

    @property
    def native_value(self) -> float | None:
        state = self.coordinator.data.get("wallpaper")
        return state[self._field] if state else None

    async def async_set_native_value(self, value: float) -> None:
        if value != int(value):
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="invalid_args"
            )
        await self.async_check_caller()
        await send_wallpaper_patch(
            self.coordinator.config_entry, {self._field: int(value)}
        )
