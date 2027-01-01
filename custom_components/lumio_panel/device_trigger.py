# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Device triggers for the panel (PLAN-035).

Event types map to bus event lumio_panel_<type>; presence and screensaver follow the
panel's existing `motion` binary sensor and `screen` sensor, so every panel has them.
"""

import voluptuous as vol
from homeassistant.components.device_automation import DEVICE_TRIGGER_BASE_SCHEMA
from homeassistant.components.device_automation.exceptions import (
    InvalidDeviceAutomationConfig,
)
from homeassistant.components.homeassistant.triggers import event as event_trigger
from homeassistant.components.homeassistant.triggers import state as state_trigger
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import (
    CONF_DEVICE_ID,
    CONF_DOMAIN,
    CONF_ENTITY_ID,
    CONF_EVENT_DATA,
    CONF_PLATFORM,
    CONF_TYPE,
)
from homeassistant.core import CALLBACK_TYPE, HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.trigger import TriggerActionType, TriggerInfo
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN

CAP_EVENTS = "panel_events_v2"
# Events every paired panel already sends.
LEGACY_TYPES = ("pin_failed", "overheat", "update_installed", "update_rolled_back")
V2_TYPES = ("card_tapped", "scene_activated", "unlock_held", "page_changed")
# type -> (platform, entity key, state options for the HA state trigger)
STATE_TYPES: dict[str, tuple[str, str, dict[str, str]]] = {
    "presence_detected": ("binary_sensor", "motion", {state_trigger.CONF_TO: "on"}),
    "presence_cleared": (
        "binary_sensor",
        "motion",
        {state_trigger.CONF_FROM: "on", state_trigger.CONF_TO: "off"},
    ),
    "screensaver_started": ("sensor", "screen", {state_trigger.CONF_TO: "screensaver"}),
    "screensaver_stopped": (
        "sensor",
        "screen",
        {state_trigger.CONF_FROM: "screensaver"},
    ),
}
# Optional event_data filter offered per trigger type.
FILTERS = {
    "card_tapped": "entity_id",
    "scene_activated": "entity_id",
    "unlock_held": "entity_id",
    "page_changed": "page",
}

TRIGGER_SCHEMA = DEVICE_TRIGGER_BASE_SCHEMA.extend(
    {
        vol.Required(CONF_TYPE): vol.In(LEGACY_TYPES + V2_TYPES + tuple(STATE_TYPES)),
        vol.Optional("entity_id"): str,
        vol.Optional("page"): str,
    }
)


def link_id(hass: HomeAssistant, device_id: str) -> str | None:
    """Panel Link id (the `device_id` the coordinator puts on bus events), or None."""
    device = dr.async_get(hass).async_get(device_id)
    if device is None:
        return None
    return next(
        (value for domain, value in device.identifiers if domain == DOMAIN), None
    )


def panel_entity(
    hass: HomeAssistant, device_id: str, platform: str, key: str
) -> str | None:
    panel = link_id(hass, device_id)
    return panel and er.async_get(hass).async_get_entity_id(
        platform, DOMAIN, f"{panel}_{key}"
    )


def loaded_caps(hass: HomeAssistant, device_id: str) -> frozenset[str]:
    if link_id(hass, device_id) is None:  # a Tuya device (C-067) is no panel
        return frozenset()
    device = dr.async_get(hass).async_get(device_id)
    # HA 2026.8+: one config entry per device (`config_entries` goes in 2027.8).
    entry = device and hass.config_entries.async_get_entry(device.config_entry_id)
    if entry and entry.domain == DOMAIN and entry.state is ConfigEntryState.LOADED:
        caps: frozenset[str] = entry.runtime_data.client.hello.caps
        return caps
    return frozenset()


async def async_get_triggers(
    hass: HomeAssistant, device_id: str
) -> list[dict[str, str]]:
    if link_id(hass, device_id) is None:  # Tuya (C-067), inverter (C-068)
        return []
    types = [*LEGACY_TYPES]
    if CAP_EVENTS in loaded_caps(hass, device_id):
        types += V2_TYPES
    types += [
        kind
        for kind, (platform, key, _) in STATE_TYPES.items()
        if panel_entity(hass, device_id, platform, key)
    ]
    return [
        {
            CONF_PLATFORM: "device",
            CONF_DOMAIN: DOMAIN,
            CONF_DEVICE_ID: device_id,
            CONF_TYPE: kind,
        }
        for kind in types
    ]


async def async_get_trigger_capabilities(
    hass: HomeAssistant, config: ConfigType
) -> dict[str, vol.Schema]:
    key = FILTERS.get(config[CONF_TYPE])
    return {"extra_fields": vol.Schema({vol.Optional(key): str})} if key else {}


async def async_attach_trigger(
    hass: HomeAssistant,
    config: ConfigType,
    action: TriggerActionType,
    trigger_info: TriggerInfo,
) -> CALLBACK_TYPE:
    kind = config[CONF_TYPE]
    if kind in STATE_TYPES:
        platform, key, states = STATE_TYPES[kind]
        entity_id = panel_entity(hass, config[CONF_DEVICE_ID], platform, key)
        if not entity_id:
            raise InvalidDeviceAutomationConfig(f"Panel has no {platform}.{key}")
        state_config = await state_trigger.async_validate_trigger_config(
            hass,
            {
                CONF_PLATFORM: "state",
                CONF_ENTITY_ID: [entity_id],
                **states,
            },
        )
        return await state_trigger.async_attach_trigger(
            hass, state_config, action, trigger_info, platform_type="device"
        )
    data: dict[str, str | None] = {"device_id": link_id(hass, config[CONF_DEVICE_ID])}
    field = FILTERS.get(kind)
    if field and config.get(field):
        data[field] = config[field]
    event_config = event_trigger.TRIGGER_SCHEMA(
        {
            CONF_PLATFORM: "event",
            event_trigger.CONF_EVENT_TYPE: f"{DOMAIN}_{kind}",
            CONF_EVENT_DATA: data,
        }
    )
    return await event_trigger.async_attach_trigger(
        hass, event_config, action, trigger_info, platform_type="device"
    )
