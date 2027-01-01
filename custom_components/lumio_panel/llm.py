# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""What an assistant like Gemini may do with the panels (C-066).

Home Assistant loads this file by its name, only where it has the `llm` integration.
Before that it offered every intent to the assistant by itself.
"""

from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.components.llm import LLMTools
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import llm

from . import house_broadcast
from .const import DOMAIN
from .entries import panel_entries

if TYPE_CHECKING:
    from homeassistant.helpers.llm import LLMContext, ToolInput

_PROMPT = (
    f"To tell something to the people at home, use {DOMAIN}__broadcast. It reaches the "
    "Lumio panels and every other voice assistant at home."
)


class BroadcastTool(llm.Tool):
    name = f"{DOMAIN}__broadcast"
    title = "Tell everybody at home"
    integration = DOMAIN
    description = (
        "Shows a short message in large letters on the other Lumio panels at home and "
        "reads it aloud there. Write it as the user would say it to them. Give a room "
        "only if the user names one."
    )
    parameters = vol.Schema(
        {
            vol.Required("message"): cv.string,
            vol.Optional("room", description="Name of the room"): cv.string,
        }
    )

    async def async_call(
        self, hass: HomeAssistant, tool_input: ToolInput, llm_context: LLMContext
    ) -> Any:
        args = self.parameters(tool_input.tool_args)
        went = await house_broadcast.async_tell(
            hass,
            llm_context.context,
            args["message"],
            room=args.get("room") or None,
            heard=llm_context.device_id,
        )
        data = {"told": went.told, "offline": went.missed}
        result = getattr(llm, "ToolResult", None)  # since 2026.12
        return result(data=data) if result else data


@callback
def async_get_tools(
    hass: HomeAssistant, llm_context: LLMContext, api_id: str
) -> LLMTools | None:
    if api_id != llm.LLM_API_ASSIST or not panel_entries(hass, loaded=True):
        return None
    return LLMTools(tools=[BroadcastTool()], prompt=_PROMPT)
