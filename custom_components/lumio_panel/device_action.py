# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Device actions for the panel (PLAN-035), sent over Lumio Link like the services."""

from typing import Any

import voluptuous as vol
from homeassistant.const import CONF_DEVICE_ID, CONF_DOMAIN, CONF_TYPE
from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType, TemplateVarsType

from .automation_services import (
    MESSAGE_TEXT,
    TITLE_TEXT,
    async_send_notification,
)
from .const import DOMAIN
from .credentials import async_check_caller
from .device_trigger import link_id, loaded_caps
from .protocol import CAP_SAVER
from .saver_config import PRESETS
from .services import (
    entry_for_device,
    fail,
    panel_caps,
    saver_state,
    send_control,
    send_saver_patch,
)

MESSAGE: dict[vol.Marker, Any] = {vol.Required("message"): MESSAGE_TEXT}
TEXT = {**MESSAGE, vol.Optional("title"): TITLE_TEXT}
EXTRA: dict[str, dict[vol.Marker, Any]] = {
    "notify": TEXT,
    "notify_critical": TEXT,
    "wake": {},
    "screen_off": {},
    "show_page": {vol.Required("page"): vol.All(cv.string, vol.Length(min=1, max=64))},
    "speak": MESSAGE,
    # PLAN-052 S10: load a C-019 preset ("custom" is a label, not loadable).
    "set_screensaver_preset": {
        vol.Required("preset"): vol.In([p for p in PRESETS if p != "custom"])
    },
}
# Panel caps an action needs before it is offered.
NEEDS = {
    "notify_critical": "notify_v2",
    "show_page": "show_page",
    "speak": "speak",
    "set_screensaver_preset": CAP_SAVER,
}

ACTION_SCHEMA = vol.Any(
    *(
        cv.DEVICE_ACTION_BASE_SCHEMA.extend({vol.Required(CONF_TYPE): kind, **fields})
        for kind, fields in EXTRA.items()
    )
)


async def async_get_actions(
    hass: HomeAssistant, device_id: str
) -> list[dict[str, str]]:
    if link_id(hass, device_id) is None:  # Tuya (C-067), inverter (C-068)
        return []
    caps = loaded_caps(hass, device_id)
    return [
        {CONF_DOMAIN: DOMAIN, CONF_DEVICE_ID: device_id, CONF_TYPE: kind}
        for kind in EXTRA
        if kind not in NEEDS or NEEDS[kind] in caps
    ]


async def async_get_action_capabilities(
    hass: HomeAssistant, config: ConfigType
) -> dict[str, vol.Schema]:
    fields = EXTRA[config[CONF_TYPE]]
    return {"extra_fields": vol.Schema(fields)} if fields else {}


async def async_call_action_from_config(
    hass: HomeAssistant,
    config: ConfigType,
    variables: TemplateVarsType,
    context: Context | None,
) -> None:
    entry = entry_for_device(hass, config[CONF_DEVICE_ID])
    kind = config[CONF_TYPE]
    await async_check_caller(hass, context, entry, kind)
    if kind in ("notify", "notify_critical"):
        data: dict[str, Any] = {
            key: config[key] for key in ("message", "title") if key in config
        }
        if kind == "notify_critical":
            data["priority"] = "critical"
        await async_send_notification(entry, data)
    elif kind == "show_page":
        if "show_page" not in panel_caps(entry):
            raise fail("page_unsupported")
        await send_control(entry, "show_page", {"page": config["page"]})
    elif kind == "screen_off":
        await send_control(entry, "screen", {"on": False})
    elif kind == "speak":
        await send_control(entry, "speak", {"message": config["message"]})
    elif kind == "set_screensaver_preset":
        current = saver_state(entry)
        await send_saver_patch(
            entry, {"revision": current["revision"], "preset": config["preset"]}
        )
    else:
        await send_control(entry, "wake", {})
