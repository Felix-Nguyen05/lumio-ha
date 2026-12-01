# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Device conditions on the panel's own sensors (PLAN-035)."""

import voluptuous as vol
from homeassistant.const import CONF_CONDITION, CONF_DEVICE_ID, CONF_DOMAIN, CONF_TYPE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import condition
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.condition import ConditionCheckerType
from homeassistant.helpers.typing import ConfigType, TemplateVarsType

from .const import DOMAIN
from .device_trigger import panel_entity

# Condition type -> (platform, entity key, state that makes it true).
SENSORS = {
    "is_presence": ("binary_sensor", "motion", "on"),
    "is_screensaver": ("sensor", "screen", "screensaver"),
    "is_kiosk_locked": ("binary_sensor", "kiosk_locked", "on"),
    "is_overheated": ("binary_sensor", "overheated", "on"),
}

CONDITION_SCHEMA = cv.DEVICE_CONDITION_BASE_SCHEMA.extend(
    {vol.Required(CONF_TYPE): vol.In(SENSORS)}
)


def _entity(hass: HomeAssistant, device_id: str, kind: str) -> str | None:
    platform, key, _ = SENSORS[kind]
    return panel_entity(hass, device_id, platform, key)


async def async_get_conditions(
    hass: HomeAssistant, device_id: str
) -> list[dict[str, str]]:
    return [
        {
            CONF_CONDITION: "device",
            CONF_DOMAIN: DOMAIN,
            CONF_DEVICE_ID: device_id,
            CONF_TYPE: kind,
        }
        for kind in SENSORS
        if _entity(hass, device_id, kind)
    ]


def async_condition_from_config(
    hass: HomeAssistant, config: ConfigType
) -> ConditionCheckerType:
    device_id, kind = config[CONF_DEVICE_ID], config[CONF_TYPE]
    expected = SENSORS[kind][2]

    def test(hass: HomeAssistant, variables: TemplateVarsType = None) -> bool:
        # Resolved per check: the sensor may appear after a panel firmware update.
        entity_id = _entity(hass, device_id, kind)
        return bool(entity_id) and condition.state(hass, entity_id, expected)

    return test
