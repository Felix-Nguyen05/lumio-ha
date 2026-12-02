# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Automation actions: rich notifications and HA-triggered backup (PLAN-035)."""

from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.auth.permissions.const import POLICY_CONTROL
from homeassistant.core import (
    Context,
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
)
from homeassistant.exceptions import Unauthorized
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.service import async_register_admin_service

from .const import DOMAIN
from .services import entry_for_device, fail, panel_caps, send_control

if TYPE_CHECKING:
    from .coordinator import LumioConfigEntry

CAP_NOTIFY = "notify_v2"
MESSAGE_TEXT = vol.All(cv.string, vol.Length(min=1, max=500))
TITLE_TEXT = vol.All(cv.string, vol.Length(min=1, max=80))
NOTIFY_FIELDS: dict[vol.Marker, Any] = {
    vol.Required("message"): MESSAGE_TEXT,
    vol.Optional("title"): TITLE_TEXT,
    vol.Optional("priority", default="normal"): vol.In(
        ("normal", "critical", "silent")
    ),
    vol.Optional("tag"): vol.All(cv.string, vol.Match(r"^[a-z0-9_.-]{1,64}$")),
}


async def check_control(hass: HomeAssistant, context: Context, device_id: str) -> None:
    """Non-admin callers must control one of the panel's entities (as `speak`)."""
    if not context.user_id:
        return
    user = await hass.auth.async_get_user(context.user_id)
    entities = er.async_entries_for_device(er.async_get(hass), device_id)
    if user is None or not any(
        entity.platform == DOMAIN
        and user.permissions.check_entity(entity.entity_id, POLICY_CONTROL)
        for entity in entities
    ):
        raise Unauthorized(context=context)


def notify_args(entry: LumioConfigEntry, data: Mapping[str, Any]) -> dict[str, Any]:
    """Link `notify` args; older panels get plain text and lose the dedupe tag."""
    args = {key: data[key] for key in ("message", "title") if key in data}
    if CAP_NOTIFY in panel_caps(entry):
        args["priority"] = data.get("priority", "normal")
        if "tag" in data:
            args["tag"] = data["tag"]
    elif data.get("priority") == "critical":
        # Critical must never degrade to quiet; "silent" may show as normal.
        raise fail("critical_unsupported")
    return args


async def async_send_notification(
    entry: LumioConfigEntry, data: Mapping[str, Any]
) -> None:
    await send_control(entry, "notify", notify_args(entry, data))


def _backup_exists(hass: HomeAssistant, entry: LumioConfigEntry) -> bool:
    panel_id = entry.data.get("device_id")
    return (
        isinstance(panel_id, str)
        and Path(hass.config.path(DOMAIN, "backups", f"{panel_id}.json")).is_file()
    )


async def async_setup(hass: HomeAssistant) -> None:
    async def notify(call: ServiceCall) -> None:
        await check_control(hass, call.context, call.data["device_id"])
        entry = entry_for_device(hass, call.data["device_id"])
        await async_send_notification(entry, call.data)

    async def backup(call: ServiceCall) -> ServiceResponse:
        entry = entry_for_device(hass, call.data["device_id"])
        cmd = "backup_now" if call.service == "backup_config" else "restore_backup"
        if cmd not in panel_caps(entry):
            raise fail("backup_unsupported")
        if call.service == "restore_config" and not await hass.async_add_executor_job(
            _backup_exists, hass, entry
        ):
            raise fail("backup_missing")
        result = await send_control(entry, cmd, {})
        return result if isinstance(result, dict) else {}

    async def show_camera(call: ServiceCall) -> None:
        await check_control(hass, call.context, call.data["device_id"])
        entry = entry_for_device(hass, call.data["device_id"])
        await send_control(entry, "show_camera", {"entity_id": call.data["entity_id"]})

    device: dict[vol.Marker, Any] = {vol.Required("device_id"): str}
    hass.services.async_register(
        DOMAIN, "send_notification", notify, vol.Schema({**device, **NOTIFY_FIELDS})
    )
    hass.services.async_register(
        DOMAIN,
        "show_camera",
        show_camera,
        # Same pattern the Link protocol accepts (C-008).
        vol.Schema(
            {**device, vol.Required("entity_id"): vol.Match(r"^camera\.[a-z0-9_]+$")}
        ),
    )
    for name in ("backup_config", "restore_config"):
        async_register_admin_service(
            hass,
            DOMAIN,
            name,
            backup,
            vol.Schema(device),
            supports_response=SupportsResponse.OPTIONAL,
        )
