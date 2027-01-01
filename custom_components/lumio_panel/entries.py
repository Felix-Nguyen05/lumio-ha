# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Which config entries and entities of this integration belong to a panel.

An entry is a panel on the wall, or a Tuya account whose devices Lumio runs at home
(C-067). Everything written for panels asks here, never `async_entries(DOMAIN)`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    # Type-only: __init__.py imports this module, and the simulator has no HA.
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_registry import RegistryEntry

from .const import DOMAIN

KIND = "kind"
TUYA = "tuya"  # also the translation key of its entities, which the frontend can see


def is_tuya(entry: ConfigEntry[Any]) -> bool:
    return entry.data.get(KIND) == TUYA


def panel_entries(
    hass: HomeAssistant,
    include_ignore: bool = True,
    include_disabled: bool = True,
    *,
    loaded: bool = False,
) -> list[ConfigEntry[Any]]:
    entries = hass.config_entries
    found = (
        entries.async_loaded_entries(DOMAIN)
        if loaded
        else entries.async_entries(DOMAIN, include_ignore, include_disabled)
    )
    return [entry for entry in found if not is_tuya(entry)]


def tuya_entries(hass: HomeAssistant) -> list[ConfigEntry[Any]]:
    return [e for e in hass.config_entries.async_entries(DOMAIN) if is_tuya(e)]


def of_panel(row: RegistryEntry) -> bool:
    """This entity is part of a panel, not a thing in the house the panel shows."""
    return row.platform == DOMAIN and row.translation_key != TUYA


def of_inverter(row: RegistryEntry) -> bool:
    """A number of the inverter a panel reads (C-068): shown where somebody puts it."""
    return of_panel(row) and (row.translation_key or "").startswith("inverter_")
