# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Install the assistant's ears and voice for the user, once they said yes (C-045).

openWakeWord and Piper are Home Assistant's own apps from its official store. Lumio
ships neither them nor their models: it asks the Supervisor for them, as the store page
would, and confirms the Wyoming service they announce. Without a Supervisor there is no
store, and the user runs the two services themselves.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from enum import StrEnum
from importlib import import_module
from typing import TYPE_CHECKING, Any
from urllib.parse import urlparse

from homeassistant.config_entries import (
    SIGNAL_CONFIG_ENTRY_CHANGED,
    SOURCE_USER,
    ConfigEntry,
    ConfigEntryChange,
    ConfigEntryState,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResultType, UnknownFlow
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.hassio import is_hassio
from homeassistant.helpers.start import async_at_started
from homeassistant.util.hass_dict import HassKey

from . import voice
from .const import DOMAIN
from .voice_defaults import LOCAL_TTS_VOICE, suggest_local_voice

if TYPE_CHECKING:
    from homeassistant.components.hassio import AddonManager

    from .coordinator import LumioConfigEntry

_LOGGER = logging.getLogger(__name__)
_WYOMING = "wyoming"
_PAUSE = 3.0
# The app announces itself once it answers. Not heard from by then: ask it directly.
_ANNOUNCE = 30.0
# Piper answers only after it has downloaded its voice, about 60 MB.
_CONNECT = 900.0
WAKE_ISSUE = "wake_word_engine_missing"
_WAKE_DOCS = (
    "https://github.com/Felix-Nguyen05/lumio-ha/blob/main/docs/voice-local.md#wake-word"
)


class Outcome(StrEnum):
    READY = "ready"
    MANUAL = "manual"  # no Supervisor here, so no app store
    UNAVAILABLE = "unavailable"  # the store has no such app for this computer
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class App:
    name: str
    slug: str
    port: int


WAKE = App("openWakeWord", "core_openwakeword", 10400)
SPEECH = App("Piper", "core_piper", 10200)
# Piper starts with an English voice, and Home Assistant offers only the languages of
# the voices it has. Set on an app Lumio installs, never on one that was there before.
_VOICES = {"vi": LOCAL_TTS_VOICE}
_JOBS: HassKey[dict[str, asyncio.Task[Outcome]]] = HassKey(f"{DOMAIN}_voice_apps")


async def async_ready(hass: HomeAssistant, app: App, language: str) -> bool:
    """Whether Assist can use what this app brings, whoever set it up."""
    if app is WAKE:
        return bool(await voice.async_wake_words(hass))
    return voice.local_tts(hass, language) is not None


@callback
def running(hass: HomeAssistant, app: App) -> bool:
    """Whether Lumio is still installing or connecting this app."""
    job = hass.data.get(_JOBS, {}).get(app.slug)
    return job is not None and not job.done()


@callback
def outcome(hass: HomeAssistant, app: App) -> Outcome | None:
    """How the last try ended; None when there was none, or it still runs."""
    job = hass.data.get(_JOBS, {}).get(app.slug)
    if job is None or not job.done() or job.cancelled():
        return None
    return job.result()


@callback
def async_install(hass: HomeAssistant, app: App, language: str) -> asyncio.Task[Any]:
    """Start the installation, or join the one that runs. It outlives the dialog."""
    jobs = hass.data.setdefault(_JOBS, {})
    if not running(hass, app):
        jobs[app.slug] = hass.async_create_background_task(
            _async_install(hass, app, language), f"Lumio sets up {app.name}"
        )
    return jobs[app.slug]


async def _async_install(hass: HomeAssistant, app: App, language: str) -> Outcome:
    try:
        result = await _async_run(hass, app, language)
    except HomeAssistantError as err:  # AddonError: the Supervisor's own words
        _LOGGER.warning("Could not set up the %s app: %s", app.name, err)
        result = Outcome.FAILED
    except Exception:
        _LOGGER.exception("Unexpected error while setting up the %s app", app.name)
        result = Outcome.FAILED
    async_check_issue(hass)
    if any(voice.VOICE in e.data for e in hass.config_entries.async_entries(DOMAIN)):
        suggest_local_voice(hass)
    return result


async def _async_run(hass: HomeAssistant, app: App, language: str) -> Outcome:
    if await async_ready(hass, app, language):
        return Outcome.READY
    if not is_hassio(hass):
        return Outcome.MANUAL
    # Only where there is a Supervisor; its client library is not needed elsewhere.
    hassio = await hass.async_add_import_executor_job(
        import_module, "homeassistant.components.hassio"
    )
    state = hassio.AddonState
    manager = hassio.AddonManager(hass, _LOGGER, app.name, app.slug)
    info = await manager.async_get_addon_info()
    if info.state is state.NOT_INSTALLED:
        if not info.available:
            return Outcome.UNAVAILABLE
        await manager.async_install_addon()
        info = await manager.async_get_addon_info()  # now with its own options
        if app is SPEECH and (chosen := _VOICES.get(language)):
            await manager.async_set_addon_options({**info.options, "voice": chosen})
    if info.state is not state.RUNNING:
        await manager.async_start_addon()
    if await _async_connect(
        hass, app, manager, lambda: async_ready(hass, app, language)
    ):
        return Outcome.READY
    return Outcome.FAILED


async def _async_connect(
    hass: HomeAssistant,
    app: App,
    manager: AddonManager,
    ready: Callable[[], Awaitable[bool]],
) -> bool:
    """Take the Wyoming service the app offers into Home Assistant."""
    start = hass.loop.time()
    while (waited := hass.loop.time() - start) < _CONNECT:
        connected = await _async_confirm(hass, app)
        if not connected and waited >= _ANNOUNCE:
            connected = await _async_ask(hass, app, manager)
        if await ready():
            return True
        if connected and waited >= _ANNOUNCE:
            # It answers, but has no such voice: an app the user set up that way.
            return False
        await asyncio.sleep(_PAUSE)
    return False


async def _async_confirm(hass: HomeAssistant, app: App) -> bool:
    """Say yes to the app's own announcement, as Settings › Devices would."""
    flows = hass.config_entries.flow
    for found in flows.async_progress_by_handler(_WYOMING):
        # Set by Home Assistant's Wyoming flow for an app the Supervisor announced.
        page = str(found["context"].get("configuration_url", ""))
        if not page.endswith(f"/{app.slug}/info"):
            continue
        try:
            result = await flows.async_configure(found["flow_id"], {})
        except UnknownFlow:  # the user was faster
            return False
        # A form again: the app does not answer yet.
        return result["type"] is FlowResultType.CREATE_ENTRY
    return False


async def _async_ask(hass: HomeAssistant, app: App, manager: AddonManager) -> bool:
    """Connect to the app without an announcement, e.g. after it was ignored once."""
    info = await manager.async_get_addon_info()
    host, port = info.hostname, app.port
    try:
        uri = urlparse((await manager.async_get_addon_discovery_info())["uri"])
        host, port = uri.hostname or host, uri.port or port
    except HomeAssistantError, KeyError, ValueError:
        pass  # nothing announced: its host name and usual port are right
    if not host:
        return False
    for entry in hass.config_entries.async_entries(_WYOMING, include_ignore=False):
        if (entry.data.get(CONF_HOST), entry.data.get(CONF_PORT)) == (host, port):
            if entry.state is ConfigEntryState.SETUP_RETRY:
                await hass.config_entries.async_reload(entry.entry_id)
            return entry.state is ConfigEntryState.LOADED
    flows = hass.config_entries.flow
    result = await flows.async_init(
        _WYOMING,
        context={"source": SOURCE_USER},
        data={CONF_HOST: host, CONF_PORT: port},
    )
    if result["type"] is FlowResultType.FORM:  # it does not answer yet
        flows.async_abort(result["flow_id"])
    return result["type"] is FlowResultType.CREATE_ENTRY


@callback
def async_check_issue(hass: HomeAssistant) -> None:
    """Say it once for the house when a wake word is on and nothing can hear it."""
    wanted = any(
        voice.wake_word_settings(entry.data.get(voice.VOICE, {}))["enabled"]
        for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False)
    )
    # One that is only not running now was set up by the user, who knows about it.
    there = voice.wake_engine(hass) or any(
        row.domain == "wake_word" for row in er.async_get(hass).entities.values()
    )
    if not wanted or there or running(hass, WAKE):
        ir.async_delete_issue(hass, DOMAIN, WAKE_ISSUE)
        return
    store = is_hassio(hass)
    ir.async_create_issue(
        hass,
        DOMAIN,
        WAKE_ISSUE,
        is_fixable=store,
        is_persistent=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key=WAKE_ISSUE if store else f"{WAKE_ISSUE}_manual",
        learn_more_url=_WAKE_DOCS,
    )


@callback
def async_track_issue(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """Check after start, and when a Wyoming service or a panel's settings change."""

    @callback
    def check(_hass: HomeAssistant | None = None) -> None:
        async_check_issue(hass)

    @callback
    def changed(_change: ConfigEntryChange, other: ConfigEntry) -> None:
        if hass.is_running and other.domain in (DOMAIN, _WYOMING):
            check()

    entry.async_on_unload(async_at_started(hass, check))
    entry.async_on_unload(
        async_dispatcher_connect(hass, SIGNAL_CONFIG_ENTRY_CHANGED, changed)
    )
