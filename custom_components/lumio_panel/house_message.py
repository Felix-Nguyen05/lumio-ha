# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""A line of text from one panel, or from the dashboard, to the others (C-050).

Panels never talk to each other: one asks Home Assistant with its own account, and what
that account may do decides who gets the text. Who it is from is read off the account,
never taken from the caller. The text is neither stored nor logged.
"""

import asyncio
import unicodedata
from collections import deque
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.websocket_api.decorators import (
    async_response,
    websocket_command,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import HomeAssistantError, Unauthorized
from homeassistant.util.hass_dict import HassKey

from . import panel_room
from .const import DOMAIN
from .entries import panel_entries
from .protocol import CAP_MESSAGE, MAX_MESSAGE, MAX_SENDER
from .services import check_control, panel_caps, send_control

if TYPE_CHECKING:
    from homeassistant.auth.models import User
    from homeassistant.components.websocket_api.connection import ActiveConnection

    from .coordinator import LumioConfigEntry

MOST = 10  # messages of one account in WINDOW, whoever they are for
WINDOW = 60.0  # s
MAX_TARGETS = 32
_GONE = ("not_loaded", "disconnected")  # what services.py says of a panel not there
_TITLE = {"vi": "Tin nhắn từ {name}", "en": "Message from {name}"}  # for older panels
_SENT: HassKey[dict[str, deque[float]]] = HassKey(f"{DOMAIN}_messages")


def one_line(value: Any) -> str:
    """The text as it goes out; what is only space or control characters is none."""
    if not isinstance(value, str):
        raise vol.Invalid("expected a text")
    text = "".join(
        c for c in " ".join(value.split()) if unicodedata.category(c) != "Cc"
    )
    if not 0 < len(text) <= MAX_MESSAGE:
        raise vol.Invalid(f"expected 1 to {MAX_MESSAGE} characters")
    return text


def _there(entry: LumioConfigEntry) -> bool:
    return (
        entry.state is ConfigEntryState.LOADED
        and entry.runtime_data.coordinator.available
    )


def others(hass: HomeAssistant, user: User | None) -> dict[str, LumioConfigEntry]:
    """Device id -> panel, without the one this account belongs to."""
    return {
        device.id: entry
        for entry in panel_entries(hass, include_ignore=False)
        if (user is None or entry.data.get("panel_user_id") != user.id)
        and (device := panel_room.device_of(hass, entry))
    }


def sender(hass: HomeAssistant, user: User | None) -> tuple[str, str | None]:
    """Who the text is from, and the panel to answer to if it came from one."""
    if user is None:  # an automation
        return "Home Assistant", None
    for entry in panel_entries(hass, include_ignore=False):
        if entry.data.get("panel_user_id") == user.id:
            device = panel_room.device_of(hass, entry)
            name = panel_room.full_names(hass)[entry.entry_id]
            return name[:MAX_SENDER], device.id if device else None
    return (user.name or "").strip()[:MAX_SENDER] or "Home Assistant", None


async def may_write(hass: HomeAssistant, context: Context, device_id: str) -> bool:
    try:
        await check_control(hass, context, device_id, "message")
    except HomeAssistantError:  # Unauthorized is one, too
        return False
    return True


def too_many(hass: HomeAssistant, user: User) -> bool:
    now = hass.loop.time()
    sent = hass.data[_SENT].setdefault(user.id, deque(maxlen=MOST))
    if len(sent) == MOST and now - sent[0] < WINDOW:
        return True
    sent.append(now)
    return False


async def deliver(
    hass: HomeAssistant, context: Context, device_id: str, args: dict[str, str]
) -> str:
    try:
        entry = await check_control(hass, context, device_id, "message")
    except Unauthorized:
        return "denied"
    except HomeAssistantError:
        return "failed"
    if not _there(entry):
        return "offline"
    cmd = CAP_MESSAGE
    if CAP_MESSAGE not in panel_caps(entry):
        language = "vi" if hass.config.language.startswith("vi") else "en"
        title = _TITLE[language].format(name=args["from"])
        cmd, args = "notify", {"message": args["text"], "title": title}
    try:
        await send_control(entry, cmd, args)
    except HomeAssistantError as err:
        return "offline" if err.translation_key in _GONE else "failed"
    return "sent"


@websocket_command({vol.Required("type"): f"{DOMAIN}/message/panels"})
@async_response
async def _ws_panels(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """The panels this account may write to."""
    context, names = connection.context(msg), panel_room.full_names(hass)
    panels = [
        {
            "device_id": device_id,
            "name": names[entry.entry_id],
            "available": _there(entry),
        }
        for device_id, entry in others(hass, connection.user).items()
        if await may_write(hass, context, device_id)
    ]
    panels.sort(key=lambda panel: str(panel["name"]).casefold())
    connection.send_result(
        msg["id"], {"me": sender(hass, connection.user)[0], "panels": panels}
    )


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/message/send",
        vol.Required("to"): vol.Any(
            "all",
            vol.All([str], vol.Length(min=1, max=MAX_TARGETS), vol.Unique()),
        ),
        vol.Required("text"): one_line,
    }
)
@async_response
async def _ws_send(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """How it went for each panel; "sent" is not yet "read"."""
    user, context = connection.user, connection.context(msg)
    if msg["to"] == "all":
        to = [i for i in others(hass, user) if await may_write(hass, context, i)]
    else:
        to = msg["to"]
    if too_many(hass, user):
        connection.send_error(msg["id"], "rate_limited", "Too many messages")
        return
    name, device_id = sender(hass, user)
    args = {"text": msg["text"], "from": name}
    if device_id:
        args["from_device"] = device_id
    went = await asyncio.gather(*(deliver(hass, context, i, args) for i in to))
    connection.send_result(msg["id"], {"results": dict(zip(to, went, strict=True))})


async def async_setup(hass: HomeAssistant) -> None:
    hass.data[_SENT] = {}
    websocket_api.async_register_command(hass, _ws_panels)
    websocket_api.async_register_command(hass, _ws_send)
