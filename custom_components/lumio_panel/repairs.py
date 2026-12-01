# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""PLAN-048: a panel problem repair whose fix is sending the user's report."""

from typing import Any, cast

import voluptuous as vol
from homeassistant.components.repairs import RepairsFlow
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig

from .analytics import DATA_KEY

_MAX_TEXT = 2000
type _IssueData = dict[str, str | int | float | None]


class FeedbackRepairFlow(RepairsFlow):
    def __init__(self, data: _IssueData | None) -> None:
        self.data: _IssueData = data or {}

    async def async_step_init(
        self, user_input: dict[str, str] | None = None
    ) -> FlowResult:
        return await self.async_step_confirm()

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        # Issue data is what analytics.problem() stored: strings or None.
        entry = self.hass.config_entries.async_get_entry(
            cast(str, self.data.get("entry_id"))
        )
        if user_input is not None:
            loaded = entry is not None and entry.state is ConfigEntryState.LOADED
            await self.hass.data[DATA_KEY].async_feedback(
                entry if loaded else None,
                text=user_input.get("description", ""),
                kind="bug",
                include_logs=user_input["include_logs"],
                crash_id=cast(str | None, self.data.get("crash_id")),
                problem=cast(str | None, self.data.get("kind")),
            )
            # Sent or queued in the outbox, the user's part is done either way.
            return self.async_create_entry(data={})
        return self.async_show_form(
            step_id="confirm",
            data_schema=vol.Schema(
                {
                    vol.Optional("description", default=""): vol.All(
                        TextSelector(TextSelectorConfig(multiline=True)),
                        vol.Length(max=_MAX_TEXT),
                    ),
                    vol.Required("include_logs", default=False): bool,
                }
            ),
            description_placeholders={
                "name": entry.title if entry else "Lumio",
                "problem": cast(str, self.data.get("kind") or ""),
            },
        )


async def async_create_fix_flow(
    hass: HomeAssistant, issue_id: str, data: _IssueData | None
) -> RepairsFlow:

    return FeedbackRepairFlow(data)
