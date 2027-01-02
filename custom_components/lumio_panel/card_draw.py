# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""One card, drawn by its panel for whoever changes it in Home Assistant (C-073)."""

from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.websocket_api.decorators import (
    async_response,
    require_admin,
    websocket_command,
)
from homeassistant.core import HomeAssistant, callback

from . import card_look
from .const import DOMAIN
from .services import entry_for_device, fail, send_control

if TYPE_CHECKING:
    from homeassistant.components.websocket_api.connection import ActiveConnection


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/{card_look.DRAW}",
        vol.Required("device_id"): str,
        vol.Required("card"): dict,
    }
)
@require_admin
@async_response
async def _ws_draw_card(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Nothing is kept: neither on the panel nor here."""
    if not card_look.check_draw(msg["card"]):
        raise fail("invalid_args")
    entry = entry_for_device(hass, msg["device_id"])
    answer = await send_control(entry, card_look.DRAW, msg["card"])
    drawing = card_look.read_drawing(answer)
    if drawing is None:
        raise fail("command_failed")
    connection.send_result(msg["id"], drawing)


@callback
def async_setup(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, _ws_draw_card)
