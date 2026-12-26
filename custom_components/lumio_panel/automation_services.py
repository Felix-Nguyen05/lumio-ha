# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Automation actions: rich notifications and HA-triggered backup (PLAN-035)."""

import asyncio
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.components import persistent_notification
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
)
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.util import dt as dt_util

from .const import DOMAIN, RESTORED, RESTORED_FROM, RESTORED_TITLE
from .http import backup_path, backup_time, swap_backup
from .services import (
    check_control,
    entry_for_device,
    fail,
    panel_caps,
    send_control,
)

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
    return isinstance(panel_id, str) and backup_path(hass, panel_id).is_file()


async def _swap_backup(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    try:
        found = await hass.async_add_executor_job(
            swap_backup, hass, entry.data["device_id"]
        )
    except OSError as err:
        raise fail("backup_failed") from err
    if not found:
        raise fail("backup_previous_missing")


def _restored_text(
    hass: HomeAssistant, name: str, saved: int | None
) -> tuple[str, str]:
    """Message and title."""
    lang = "vi" if (hass.config.language or "").startswith("vi") else "en"
    if saved is None:
        return RESTORED[lang].format(name=name), RESTORED_TITLE[lang]
    when = dt_util.as_local(dt_util.utc_from_timestamp(saved))
    return RESTORED_FROM[lang].format(name=name, time=when), RESTORED_TITLE[lang]


async def _restore(hass: HomeAssistant, entry: LumioConfigEntry) -> Any:
    """Restore the last backup and say so once the panel answers that it has."""
    saved = await hass.async_add_executor_job(
        backup_time, hass, entry.data["device_id"]
    )
    message, title = _restored_text(hass, entry.title, saved)
    result = await send_control(entry, "restore_backup", {})
    persistent_notification.async_create(
        hass, message, title, f"lumio_restored_{entry.entry_id}"
    )
    return result


async def async_setup(hass: HomeAssistant) -> None:
    restoring: set[str] = set()

    async def restore_previous(entry: LumioConfigEntry) -> Any:
        if entry.entry_id in restoring:  # it would swap back under the first call
            raise fail("busy")
        restoring.add(entry.entry_id)
        try:
            await _swap_backup(hass, entry)
            try:
                return await _restore(hass, entry)
            except BaseException:
                # As it was, so that trying again asks for the same backup.
                await _swap_backup(hass, entry)
                raise
        finally:
            restoring.discard(entry.entry_id)

    async def notify(call: ServiceCall) -> None:
        critical = call.data["priority"] == "critical"
        entry = await check_control(
            hass,
            call.context,
            call.data["device_id"],
            "notify_critical" if critical else call.service,
        )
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
        if call.data.get("previous"):
            # Runs to its end: a script stopped halfway must not leave them swapped.
            result = await asyncio.shield(
                hass.async_create_task(restore_previous(entry))
            )
        elif cmd == "restore_backup":
            result = await _restore(hass, entry)
        else:
            result = await send_control(entry, cmd, {})
        return result if isinstance(result, dict) else {}

    async def show_camera(call: ServiceCall) -> None:
        entry = await check_control(
            hass, call.context, call.data["device_id"], call.service
        )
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
    for name, fields in (
        ("backup_config", device),
        ("restore_config", {**device, vol.Optional("previous"): cv.boolean}),
    ):
        async_register_admin_service(
            hass,
            DOMAIN,
            name,
            backup,
            vol.Schema(fields),
            supports_response=SupportsResponse.OPTIONAL,
        )
