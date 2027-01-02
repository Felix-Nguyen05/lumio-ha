# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""The questions right after pairing: answer them and everything works (C-045).

They are steps of the options flow, so the panel is already saved when the first one
shows, closing the dialog loses nothing, and "Quick setup" in the options asks again.
"""

import asyncio
import logging
from importlib import import_module
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.components.homeassistant.exposed_entities import async_should_expose
from homeassistant.config_entries import ConfigFlowResult, OptionsFlowWithReload
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.hassio import is_hassio
from homeassistant.helpers.selector import (
    AreaSelector,
    BooleanSelector,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util

from . import home_rule, panel_room
from .const import (
    ADD_DASHBOARD_URL,
    API_KEY_URL,
    DOMAIN,
    HELP,
    PICTURES_URL,
    RESTORE_WAITING,
)
from .entries import of_panel
from .protocol import CAP_VOICE_TURN_ON

if TYPE_CHECKING:
    from types import ModuleType

    from .protocol import Hello
    from .voice_apps import App, Outcome

_LOGGER = logging.getLogger(__name__)
_SECRET = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
# Keyed by HomeAssistantError.translation_key, which may be None.
VOICE_ERRORS: dict[str | None, str] = {
    "voice_no_key": "api_key_required",
    "voice_invalid_key": "invalid_api_key",
    "voice_cannot_connect": "cannot_connect_ai",
    "voice_not_ready": "assistant_not_ready",
    "voice_gemini_read_only": "gemini_read_only",
    "voice_gemini_no_agent": "gemini_no_agent",
    "invalid_args": "invalid_settings",
    "voice_wake_short": "wake_short",
    "voice_wake_typed": "wake_typed",
}
# Said by the user (31/12/2026). openWakeWord hears this one too when it does not know
# the id it is asked for.
WAKE_WORD = "okay_nabu"
# How long the dialog waits for the apps; they go on without it.
_SHOWN = 300.0
START = "pairing"  # flow source: open at the first question instead of the menu


class SetupSteps(OptionsFlowWithReload):
    """Room, then assistant, then a list of what works and what is missing."""

    _jobs: tuple[asyncio.Task[Outcome], ...] = ()
    _names = ""
    _wait: asyncio.Task[Any] | None = None
    _said = ""
    _missing: tuple[App, ...] = ()  # what "Install what is missing" installs
    _copies: dict[str, tuple[Any, dict[str, Any]]] = {}  # noqa: RUF012 -- replaced, never changed

    @property
    def _hello(self) -> Hello | None:
        """The panel as it is connected now."""
        runtime = getattr(self.config_entry, "runtime_data", None)
        if runtime is None or not runtime.coordinator.available:
            return None
        hello: Hello | None = runtime.client.hello
        return hello

    @callback
    def _take_over(self) -> bool:
        """Whether the questions after pairing still wait, in a flow nobody sees.

        Home Assistant's frontend (seen in 2026.12) does not open the flow it is told
        to go on with: it starts a new one for the same entry.
        """
        flows = self.hass.config_entries.options
        waiting = [
            flow["flow_id"]
            for flow in flows.async_progress_by_handler(self.handler)
            if flow["context"].get("source") == START and flow["step_id"] == "setup"
        ]
        for flow_id in waiting:
            flows.async_abort(flow_id)
        return bool(waiting)

    async def _module(self, name: str) -> ModuleType:
        return await self.hass.async_add_import_executor_job(
            import_module, f".{name}", __package__
        )

    async def async_step_setup(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Where the panel hangs, and what goes on its home page."""
        rule = home_rule.house_rule(self.hass)
        if user_input is not None:
            if area_id := user_input.get("area"):
                panel_room.async_set(self.hass, self.config_entry, area_id)
            if user_input["everything"] is not rule.everything:
                await rule.async_allow_all(user_input["everything"])
            return await self.async_step_setup_restore()
        hello = self._hello
        placed, waiting = (
            home_rule.room_counts(self.hass, hello) if hello else (None, None)
        )
        area = vol.Optional(
            "area",
            description={
                "suggested_value": panel_room.suggested(self.hass, self.config_entry)
            },
        )
        return self.async_show_form(
            step_id="setup",
            data_schema=vol.Schema(
                {
                    area: AreaSelector(),
                    vol.Required(
                        "everything", default=rule.everything
                    ): BooleanSelector(),
                }
            ),
            description_placeholders={
                "name": self.config_entry.title,
                "placed": "–" if placed is None else str(placed),
                "waiting": "–" if waiting is None else str(waiting),
                **HELP,
            },
            last_step=False,
        )

    async def async_step_setup_restore(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """C-060: a panel may stand in for one that is gone, or come from elsewhere."""
        backups = (await self._module("backup_panel")).backups(self.hass)
        if user_input is None:
            copies = await backups.async_candidates(self.config_entry)
            self._copies = {"/".join(ref): (ref, about) for ref, about in copies}
        if user_input is None and self._copies and self._hello:
            first, (_, about) = next(iter(self._copies.items()))
            options = [SelectOptionDict(value="new", label=await self._text("start"))]
            for key, (_, copy) in self._copies.items():
                when = dt_util.as_local(dt_util.utc_from_timestamp(copy["at"]))
                label = await self._text(
                    "copy",
                    name=copy["name"] or "Lumio",
                    time=f"{when:%H:%M %d/%m/%Y}" if copy["at"] else "–",
                    cards=str(copy["cards"]),
                )
                options.append(SelectOptionDict(value=key, label=label))
            # A file somebody brought is there for this.
            default = first if about["imported"] else "new"
            select = SelectSelectorConfig(options=options, mode=SelectSelectorMode.LIST)
            return self.async_show_form(
                step_id="setup_restore",
                data_schema=vol.Schema(
                    {vol.Required("copy", default=default): SelectSelector(select)}
                ),
                last_step=False,
            )
        if user_input and user_input["copy"] in self._copies:
            backups.async_wait(self.config_entry, self._copies[user_input["copy"]][0])
        hello = self._hello
        if hello and "voice_config" not in hello.caps:  # an app without assistant
            return await self.async_step_setup_done()
        return await self.async_step_setup_assistant()

    async def async_step_setup_assistant(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The assistant opens a microphone, so it is a question of its own."""
        return self.async_show_menu(
            step_id="setup_assistant",
            menu_options=["setup_voice", "setup_done"],
            description_placeholders={
                "key_url": API_KEY_URL,
                "picture": f"{PICTURES_URL}/voice-use",
            },
        )

    async def async_step_setup_voice(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        voice, apps = await self._module("voice"), await self._module("voice_apps")
        status = voice.async_status(self.hass, self.config_entry)
        known = voice.known_gemini(self.hass, self.config_entry)
        errors = {}
        if user_input is not None:
            language, listen = user_input["language"], user_input["wake_word"]
            key = user_input.get("api_key", "").strip()
            try:
                await voice.async_configure(
                    self.hass,
                    self.config_entry,
                    api_key=key or (known and known.data["api_key"]) or None,
                    language=language,
                    wake_word={
                        "enabled": listen,
                        "id": status["wake_word"]["id"] or WAKE_WORD,
                    },
                    turn_on=True,
                )
            except HomeAssistantError as err:
                errors["base"] = VOICE_ERRORS.get(err.translation_key, "unknown")
            else:
                wanted = [apps.WAKE] if listen else []
                if user_input.get("local_voice"):
                    wanted.append(apps.SPEECH)
                return await self._start(apps, wanted, language)
        schema: dict[vol.Marker, Any] = {vol.Optional("api_key"): _SECRET}
        schema[vol.Required("language")] = SelectSelector(
            SelectSelectorConfig(
                options=["vi", "en"],
                translation_key="voice_language",
                mode=SelectSelectorMode.LIST,
            )
        )
        schema[vol.Required("wake_word")] = BooleanSelector()
        language = status["language"] or self._language
        if is_hassio(self.hass) and not await apps.async_ready(
            self.hass, apps.SPEECH, language
        ):
            schema[vol.Required("local_voice")] = BooleanSelector()
        return self.async_show_form(
            step_id="setup_voice",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema(schema),
                user_input
                or {
                    "language": language,
                    # Off until the user turns it on: the microphone stays open for it.
                    "wake_word": status["wake_word"]["enabled"],
                    "local_voice": True,
                },
            ),
            description_placeholders={
                "key_url": API_KEY_URL,
                "key_hint": voice.key_hint(known) or await self._text("no_key"),
                "picture": f"{PICTURES_URL}/voice-key",
            },
            errors=errors,
            last_step=False,
        )

    async def _start(
        self, apps: ModuleType, wanted: list[App], language: str
    ) -> ConfigFlowResult:
        self._jobs = tuple(
            apps.async_install(self.hass, app, language) for app in wanted
        )
        self._names = ", ".join(app.name for app in wanted)
        if all(job.done() for job in self._jobs):
            return await self.async_step_setup_done()
        return self._work()

    async def async_step_setup_work(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Shown while the apps are installed. Closing the dialog stops nothing."""
        return self._work()

    @callback
    def _work(self) -> ConfigFlowResult:
        if self._wait is None:
            self._wait = self.hass.async_create_task(
                asyncio.wait(self._jobs, timeout=_SHOWN)
            )
        if not self._wait.done():
            return self.async_show_progress(
                step_id="setup_work",
                progress_action="setup_work",
                description_placeholders={"apps": self._names},
                progress_task=self._wait,
            )
        self._wait = None
        return self.async_show_progress_done(next_step_id="setup_done")

    async def async_step_setup_retry(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Install the apps the list says are not there."""
        apps, voice = await self._module("voice_apps"), await self._module("voice")
        status = voice.async_status(self.hass, self.config_entry)
        return await self._start(
            apps, list(self._missing), status["language"] or self._language
        )

    async def async_step_setup_refresh(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        return await self.async_step_setup_done()

    async def async_step_setup_test(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask the assistant something and let the panel say the answer."""
        voice = await self._module("voice")
        try:
            answer = await voice.async_try(self.hass, self.config_entry)
        except HomeAssistantError as err:
            key = err.translation_key or ""
            known = ("voice_test_no_answer", "voice_test_no_sound")
            self._said = await self._text(key if key in known else known[0])
        else:
            self._said = await self._text("voice_test_ok", answer=answer)
        return await self.async_step_setup_done()

    async def async_step_setup_done(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """What works, what does not and why, and a button to try it."""
        self._missing = ()
        voice, apps = await self._module("voice"), await self._module("voice_apps")
        if self._jobs:
            # The listeners in voice.py do this too, a moment later than this list.
            await voice.async_refresh_engines(self.hass, self.config_entry)
        status = voice.async_status(self.hass, self.config_entry)
        lines = [*self._panel_lines(), *await self._voice_lines(voice, apps, status)]
        report = [f"- {await self._text(key, **values)}" for key, values in lines]
        report.append(f"- {await self._text('dashboard', url=ADD_DASHBOARD_URL)}")
        menu = []
        hello = self._hello
        if status["configured"] and hello and "media_play" in hello.caps:
            menu.append("setup_test")
        if not status["configured"] and not (
            hello and "voice_config" not in hello.caps
        ):
            menu.append("setup_voice")
        if self._missing:
            menu.append("setup_retry")
        if any(apps.running(self.hass, app) for app in (apps.WAKE, apps.SPEECH)):
            menu.append("setup_refresh")
        menu.append("setup_finish")
        said, self._said = self._said, ""
        return self.async_show_menu(
            step_id="setup_done",
            menu_options=menu,
            description_placeholders={
                "report": "\n".join(report),
                "test": f"\n\n{said}" if said else "",
            },
        )

    async def async_step_setup_finish(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        # Nothing here is an option: each answer was saved when it was given.
        return self.async_create_entry(data=dict(self.config_entry.options))

    @property
    def _language(self) -> str:
        return "vi" if (self.hass.config.language or "").startswith("vi") else "en"

    async def _text(self, key: str, **values: str) -> str:
        """A line of the list. Home Assistant translates no placeholder by itself."""
        texts = await async_get_translations(
            self.hass, self.hass.config.language, "selector", {DOMAIN}
        )
        return texts[f"component.{DOMAIN}.selector.setup_report.options.{key}"].format(
            **values
        )

    @callback
    def _panel_lines(self) -> list[tuple[str, dict[str, str]]]:
        lines: list[tuple[str, dict[str, str]]] = []
        hello = self._hello
        lines.append(("panel_on" if hello else "panel_off", {}))
        if found := panel_room.room(self.hass, self.config_entry):
            lines.append(("room", {"room": found.name}))
        else:
            lines.append(("room_none", {}))
        if RESTORE_WAITING in self.config_entry.data:
            lines.append(("restoring", {}))
        if hello:
            placed, waiting = home_rule.room_counts(self.hass, hello)
            counts = {"placed": str(placed), "waiting": str(waiting)}
            if home_rule.house_rule(self.hass).everything or not placed:
                counts["all"] = str(placed + waiting)
                lines.append(("devices_all", counts))
            else:
                lines.append(("devices_wait" if waiting else "devices", counts))
        return lines

    async def _voice_lines(
        self, voice: ModuleType, apps: ModuleType, status: dict[str, Any]
    ) -> list[tuple[str, dict[str, str]]]:
        hello = self._hello
        if hello and "voice_config" not in hello.caps:
            return []
        if not status["configured"]:
            return [("assistant_none", {})]
        # An app before C-045 has to be switched on by hand.
        by_hand = hello is not None and CAP_VOICE_TURN_ON not in hello.caps
        lines: list[tuple[str, dict[str, str]]] = [
            ("assistant_by_hand" if by_hand else "assistant", {})
        ]
        if not any(
            async_should_expose(self.hass, "conversation", row.entity_id)
            for row in er.async_get(self.hass).entities.values()
            if not of_panel(row)
        ):
            lines.append(("exposed_none", {}))
        wake = status["wake_word"]
        if not wake["enabled"]:
            lines.append(("wake_off", {}))
        elif wake["entity"] and voice.wake_engine(self.hass):
            words = dict(
                await voice.async_wake_words(
                    self.hass, self.config_entry.data.get(voice.VOICE, {})
                )
            )
            phrase = words.get(wake["id"]) or "Okay Nabu"
            lines.append(("wake", {"phrase": phrase}))
        else:
            lines.append((f"wake_{self._state(apps, apps.WAKE)}", {}))
        if status["tts_mode"] == "fast":
            if voice.local_tts(self.hass, status["language"]):
                lines.append(("speech", {}))
            else:
                lines.append((f"speech_{self._state(apps, apps.SPEECH)}", {}))
        return lines

    @callback
    def _state(self, apps: ModuleType, app: App) -> str:
        """busy, manual, unavailable or failed; a failed one can be installed."""
        if apps.running(self.hass, app):
            return "busy"
        ended = apps.outcome(self.hass, app)
        if ended is None or ended is apps.Outcome.READY:
            # Nothing tried since the start, or what was ready is gone again.
            ended = apps.Outcome.FAILED if is_hassio(self.hass) else apps.Outcome.MANUAL
        if ended is apps.Outcome.FAILED:
            self._missing = (*self._missing, app)
        return str(ended)
