# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Version, authorship and panel count on the System information page."""

from typing import Any

from homeassistant.components import system_health
from homeassistant.core import HomeAssistant, callback
from homeassistant.loader import async_get_integration

from .const import AUTHOR, AUTHOR_URL, DOMAIN, LICENSE
from .entries import panel_entries


@callback
def async_register(
    hass: HomeAssistant, register: system_health.SystemHealthRegistration
) -> None:
    register.async_register_info(system_health_info)


async def system_health_info(hass: HomeAssistant) -> dict[str, Any]:
    entries = panel_entries(hass, loaded=True)
    return {
        "version": str((await async_get_integration(hass, DOMAIN)).version),
        "author": AUTHOR,
        "homepage": AUTHOR_URL,
        "license": LICENSE,
        "panels": len(entries),
        "panels_online": sum(
            entry.runtime_data.coordinator.available for entry in entries
        ),
    }
