# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Repairs with a fix: send a problem report (PLAN-048), pick the VAT rate."""

from typing import Any, cast

import voluptuous as vol
from homeassistant.components.repairs import RepairsFlow
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig

from . import energy, voice_apps
from .analytics import DATA_KEY
from .const import DOMAIN
from .voice_defaults import LOCAL_VOICE_ISSUE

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


class VatRepairFlow(RepairsFlow):
    """The reduced VAT ended: one answer for every entry that saved it, disabled too."""

    async def async_step_init(
        self, user_input: dict[str, str] | None = None
    ) -> FlowResult:
        return self.async_show_menu(step_id="init", menu_options=["change", "keep"])

    async def async_step_change(
        self, user_input: dict[str, str] | None = None
    ) -> FlowResult:
        for entry in energy.entries_on_cut_vat(self.hass, include_disabled=True):
            stored = {
                **entry.options[energy.CONF_ELECTRICITY],
                energy.CONF_VAT: energy.FULL_VAT,
            }
            self.hass.config_entries.async_update_entry(
                entry, options={**entry.options, energy.CONF_ELECTRICITY: stored}
            )
            if entry.state is ConfigEntryState.LOADED:  # do not wait for the hour
                entry.async_create_background_task(
                    self.hass,
                    energy.async_push(self.hass, entry),
                    "Lumio energy summary",
                )
        return self.async_create_entry(data={})

    async def async_step_keep(
        self, user_input: dict[str, str] | None = None
    ) -> FlowResult:
        for entry in energy.entries_on_cut_vat(self.hass, include_disabled=True):
            self.hass.config_entries.async_update_entry(
                entry, options={**entry.options, energy.CONF_VAT_KEPT: True}
            )
        return self.async_create_entry(data={})


class VoiceAppRepairFlow(RepairsFlow):
    """Install the app the assistant misses; it goes on after the dialog (C-045)."""

    def __init__(self, app: voice_apps.App) -> None:
        self._app = app

    async def async_step_init(
        self, user_input: dict[str, str] | None = None
    ) -> FlowResult:
        return await self.async_step_confirm()

    async def async_step_confirm(
        self, user_input: dict[str, str] | None = None
    ) -> FlowResult:
        if user_input is None:
            return self.async_show_form(step_id="confirm", data_schema=vol.Schema({}))
        panels = self.hass.config_entries.async_entries(DOMAIN)
        languages = {panel.data.get("voice", {}).get("language") for panel in panels}
        # A failure brings the repair back.
        voice_apps.async_install(
            self.hass, self._app, "vi" if "vi" in languages else "en"
        )
        return self.async_create_entry(data={})


async def async_create_fix_flow(
    hass: HomeAssistant, issue_id: str, data: _IssueData | None
) -> RepairsFlow:
    if issue_id == energy.VAT_ISSUE:
        return VatRepairFlow()
    if issue_id == voice_apps.WAKE_ISSUE:
        return VoiceAppRepairFlow(voice_apps.WAKE)
    if issue_id == LOCAL_VOICE_ISSUE:
        return VoiceAppRepairFlow(voice_apps.SPEECH)
    return FeedbackRepairFlow(data)
