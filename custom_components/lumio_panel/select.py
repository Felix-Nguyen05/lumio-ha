# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Panel select entities discovered from the authenticated state."""

from collections.abc import Mapping
from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import LumioConfigEntry
from .entity import LumioControlEntity, discover_controls
from .protocol import LAYOUT_OPTIONS

_OPTIONS = {
    "theme": "themes",
    "layout": "layouts",
    "screensaver_theme": "screensaver_themes",
    "camera_mode": "camera_modes",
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
            "layout_style": ("set_layout", "style"),
            "layout_density": ("set_layout", "density"),
            "default_page": ("set_layout", "default_page"),
        },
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
    # Layout snapshots can be large and change often; keep them out of history.
    _unrecorded_attributes = frozenset({"blocks", "pages", "rail"})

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
            attrs.update({k: layout[k] for k in ("pages", "rail") if k in layout})
            return attrs
        return None

    async def async_select_option(self, option: str) -> None:
        layout = self.coordinator.data["layout_config"]
        await self.async_command(
            "set_layout", {"revision": layout["revision"], self.state_key: option}
        )
