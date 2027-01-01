# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""A notice in Repairs while Home Assistant runs a version with known holes.

The same version stands in HaSafety.java, for a panel without this integration, and in
the support skill (lha/checks.py); tests/test_ha_safety.py keeps the three together.
"""

from awesomeversion import AwesomeVersion
from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir

from .const import DOMAIN

SAFE = "2026.12.2"
ISSUE = "home_assistant_holes"
MORE = (
    "https://www.home-assistant.io/blog/2026/12/11/"
    "critical-security-update-in-home-assistant-2026-12-2/"
)


@callback
def async_setup(hass: HomeAssistant) -> None:
    """Once per start: another version of Home Assistant needs a restart anyway."""
    if AwesomeVersion(HA_VERSION) >= SAFE:
        ir.async_delete_issue(hass, DOMAIN, ISSUE)
        return
    ir.async_create_issue(
        hass,
        DOMAIN,
        ISSUE,
        is_fixable=False,
        severity=ir.IssueSeverity.ERROR,
        learn_more_url=MORE,
        translation_key=ISSUE,
        translation_placeholders={"version": HA_VERSION, "safe": SAFE},
    )
