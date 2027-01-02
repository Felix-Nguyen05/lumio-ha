# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Panel select entities discovered from the authenticated state."""

from collections.abc import Mapping
from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN, UNUSED_LAYOUT
from .coordinator import LumioConfigEntry
from .entity import LumioControlEntity, discover_controls
from .home_rule import is_automatic
from .protocol import (
    ACCENT_IDS,
    CAP_ACCENT,
    CAP_SAVER,
    CAP_SAVER_CLOCK,
    LAYOUT_OPTIONS,
)
from .saver_config import BACKGROUNDS, CLOCK_STYLES, PRESETS, clock_style
from .services import send_saver_patch, send_wallpaper_patch
from .wallpaper import CAP_WALLPAPER
from .wallpaper import TYPES as WALLPAPER_TYPES

_OPTIONS = {
    "theme": "themes",
    "layout": "layouts",
    "screensaver_theme": "screensaver_themes",
    "camera_mode": "camera_modes",
    "camera_light": "camera_lights",
    "camera_light_level": "camera_light_levels",
}


PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LumioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    discover_controls(
        entry,
        async_add_entities,
        LumioSelect,
        {key: ("config", key) for key in _OPTIONS},
    )
    discover_controls(
        entry,
        async_add_entities,
        LumioLayoutSelect,
        {
            key: ("set_layout", field)
            for key, field in {"layout_style": "style", **UNUSED_LAYOUT}.items()
        },
    )
    discover_controls(
        entry,
        async_add_entities,
        LumioSaverSelect,
        {
            "screensaver_preset": (CAP_SAVER, "saver_config"),
            "screensaver_background": (CAP_SAVER, "saver_config"),
        },
    )
    discover_controls(
        entry,
        async_add_entities,
        LumioSaverClockSelect,
        {"screensaver_clock": (CAP_SAVER_CLOCK, "screensaver_clocks")},
    )
    discover_controls(
        entry, async_add_entities, LumioAccentSelect, {"accent": (CAP_ACCENT, "accent")}
    )
    discover_controls(
        entry,
        async_add_entities,
        LumioWallpaperSelect,
        {"wallpaper": (CAP_WALLPAPER, "wallpaper")},
    )


class LumioSelect(LumioControlEntity, SelectEntity):
    @staticmethod
    def has_panel_state(data: Mapping[str, Any], state_key: str) -> bool:
        return state_key in data and _OPTIONS[state_key] in data

    @property
    def options(self) -> list[str]:
        options: list[str] = self.coordinator.data.get(_OPTIONS[self.state_key], [])
        return options

    @property
    def current_option(self) -> str | None:
        option: str | None = self.panel_value
        return option

    async def async_select_option(self, option: str) -> None:
        await self.async_configure(option)


class LumioLayoutSelect(LumioControlEntity, SelectEntity):
    # Read by the cards, not a control for people: no panel draws by its options.
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    # Layout snapshots can be large and change often; keep them out of history.
    _unrecorded_attributes = frozenset(
        {
            "blocks",
            "pages",
            "rail",
            "grids",
            "energy_tiles",
            "day_tiles",
            "binary_sensor_classes",
            "entity_domains",
            "sensor_classes",
            "placed_domains",
            "widgets",
            "home_auto",
            "card_tap",
            "card_look",
        }
    )

    @property
    def entity_registry_enabled_default(self) -> bool:
        return self.translation_key not in UNUSED_LAYOUT

    @staticmethod
    def has_panel_state(data: Mapping[str, Any], state_key: str) -> bool:
        return state_key in data.get("layout_config", {})

    @property
    def options(self) -> list[str]:
        return LAYOUT_OPTIONS[self.state_key]

    @property
    def current_option(self) -> str | None:
        option: str | None = self.coordinator.data.get("layout_config", {}).get(
            self.state_key
        )
        return option

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        layout = self.coordinator.data.get("layout_config")
        if self.state_key == "style" and layout:
            attrs = {"revision": layout["revision"], "blocks": layout["blocks"]}
            attrs.update(
                {k: layout[k] for k in ("pages", "rail", "grids") if k in layout}
            )
            # The card offers the fine grid only to v3 panels (layout-v3.md §2).
            hello = self.coordinator.hello
            attrs["layout_version"] = hello.layout_version
            # C-034: missing means the panel draws no energy tile.
            if hello.energy_tiles is not None:
                attrs["energy_tiles"] = hello.energy_tiles
            if hello.day_tiles is not None:  # C-049
                attrs["day_tiles"] = hello.day_tiles
            if hello.binary_sensor_classes is not None:  # C-037
                attrs["binary_sensor_classes"] = hello.binary_sensor_classes
            if hello.entity_domains is not None:  # C-043
                attrs["entity_domains"] = hello.entity_domains
            if hello.sensor_classes is not None:
                attrs["sensor_classes"] = hello.sensor_classes
            if hello.placed_domains is not None:  # C-052
                attrs["placed_domains"] = hello.placed_domains
            if hello.widgets is not None:  # C-048
                attrs["widgets"] = hello.widgets
            if "card_tap" in self.coordinator.data:  # C-053
                attrs["card_tap"] = self.coordinator.data["card_tap"]
            if "card_look" in self.coordinator.data:  # C-073
                attrs["card_look"] = self.coordinator.data["card_look"]
            if is_automatic(self.hass, self.coordinator.config_entry, layout):  # C-044
                attrs["home_auto"] = True
            return attrs
        return None

    async def async_select_option(self, option: str) -> None:
        layout = self.coordinator.data["layout_config"]
        await self.async_command(
            "set_layout", {"revision": layout["revision"], self.state_key: option}
        )


class LumioSaverSelect(LumioControlEntity, SelectEntity):
    """PLAN-052 C-019: preset and background type of the panel's screensaver."""

    # The full config rides on the preset entity; keep it out of history.
    _unrecorded_attributes = frozenset(
        {
            "revision",
            "layout",
            "background",
            "blocks",
            "sensors",
            "brightness",
            "night",
            "clock",
        }
    )

    @property
    def _config(self) -> dict[str, Any]:
        config: dict[str, Any] = self.coordinator.data["saver_config"]
        return config

    @property
    def options(self) -> list[str]:
        return list(PRESETS if self._key == "screensaver_preset" else BACKGROUNDS)

    @property
    def _key(self) -> str:
        return self.translation_key or ""

    @property
    def current_option(self) -> str | None:
        config = self.coordinator.data.get("saver_config")
        if not config:
            return None
        if self._key == "screensaver_preset":
            option: str = config["preset"]
        else:
            option = config["background"]["type"]
        return option

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        config = self.coordinator.data.get("saver_config")
        if self._key != "screensaver_preset" or not config:
            return None
        keys = (
            "revision",
            "layout",
            "background",
            "blocks",
            "sensors",
            "brightness",
            "night",
        )
        attrs = {k: config[k] for k in keys}
        if "clock" in config:  # C-019 1.1: the card drafts the face with the rest
            attrs["clock"] = config["clock"]
        return attrs

    async def async_select_option(self, option: str) -> None:
        await self.async_check_caller()
        config = self._config
        patch: dict[str, Any] = {"revision": config["revision"]}
        if self._key == "screensaver_preset":
            if option == "custom":
                raise HomeAssistantError(
                    translation_domain=DOMAIN, translation_key="invalid_args"
                )
            patch["preset"] = option
        else:
            background = config["background"]
            if option in ("image", "album") and not background["images"]:
                raise HomeAssistantError(
                    translation_domain=DOMAIN, translation_key="invalid_args"
                )
            new: dict[str, Any] = {"type": option}
            if option == "image" and background["image"] is None:
                new["image"] = background["images"][0]
            patch["background"] = new
            # C-019 §1.2: a scene background needs stack, every other type does not.
            if option == "scene":
                patch["layout"] = "stack"
            elif config["layout"] == "stack":
                patch["layout"] = "split"
        await send_saver_patch(self.coordinator.config_entry, patch)


class LumioSaverClockSelect(LumioControlEntity, SelectEntity):
    """PLAN-063 C-019 1.1: clock face of the screensaver (panels with saver_clock)."""

    @staticmethod
    def has_panel_state(data: Mapping[str, Any], state_key: str) -> bool:
        return state_key in data and "saver_config" in data

    @property
    def options(self) -> list[str]:
        # Faces this HA can name; a newer panel's extra face is left out.
        clocks = self.coordinator.data.get("screensaver_clocks", [])
        return [style for style in CLOCK_STYLES if style in clocks]

    @property
    def current_option(self) -> str | None:
        config = self.coordinator.data.get("saver_config")
        return clock_style(config) if config else None

    async def async_select_option(self, option: str) -> None:
        await self.async_check_caller()
        config = self.coordinator.data["saver_config"]
        patch = {"revision": config["revision"], "clock": {"style": option}}
        await send_saver_patch(self.coordinator.config_entry, patch)


class LumioAccentSelect(LumioControlEntity, SelectEntity):
    """PLAN-056 C-020: theme colour; picking a base colour resets shade/tone."""

    _attr_options = list(ACCENT_IDS)
    _unrecorded_attributes = frozenset({"color", "second", "on_accent"})

    @property
    def current_option(self) -> str | None:
        accent = self.coordinator.data.get("accent")
        return accent["id"] if accent else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        # The room card (T5) uses the panel's colours as they are.
        accent = self.coordinator.data.get("accent")
        if not accent:
            return None
        return {k: accent[k] for k in ("color", "second", "on_accent")}

    async def async_select_option(self, option: str) -> None:
        await self.async_command("set_accent", {"id": option})


class LumioWallpaperSelect(LumioControlEntity, SelectEntity):
    """LM-2612-0304: home wallpaper type; automations switch it per page or time."""

    _attr_options = list(WALLPAPER_TYPES)
    _unrecorded_attributes = frozenset({"image", "images"})

    @property
    def current_option(self) -> str | None:
        state = self.coordinator.data.get("wallpaper")
        return state["type"] if state else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        state = self.coordinator.data.get("wallpaper")
        if not state:
            return None
        return {k: state[k] for k in ("color", "image", "images")}

    async def async_select_option(self, option: str) -> None:
        await self.async_check_caller()
        state = self.coordinator.data["wallpaper"]
        patch: dict[str, Any] = {"type": option}
        if option in ("image", "album") and not state["images"]:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="invalid_args"
            )
        if option == "image" and state["image"] is None:
            patch["image"] = state["images"][0]
        await send_wallpaper_patch(self.coordinator.config_entry, patch)
