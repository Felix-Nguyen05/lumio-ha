# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Lumio voice assistant: a Gemini agent and an Assist pipeline (PLAN-038).

The Google AI Studio key lives only in the Google Gemini config entry. Lumio keeps
the assistant name, rules and the ids it created. Nothing here logs the key.
A Gemini entry the user made is only ever read; Lumio changes the one it created.
"""

import asyncio
import logging
import math
import time
from collections import deque
from collections.abc import AsyncIterable, AsyncIterator, Callable, Coroutine, Mapping
from contextvars import ContextVar
from functools import partial
from http import HTTPStatus
from importlib import import_module
from types import MappingProxyType, ModuleType
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.auth.models import User
from homeassistant.components import websocket_api
from homeassistant.components.websocket_api.connection import ActiveConnection
from homeassistant.components.websocket_api.decorators import (
    async_response,
    websocket_command,
)
from homeassistant.config_entries import (
    SIGNAL_CONFIG_ENTRY_CHANGED,
    SOURCE_REAUTH,
    SOURCE_USER,
    ConfigEntry,
    ConfigEntryChange,
    ConfigEntryState,
    ConfigSubentry,
)
from homeassistant.core import Context, Event, HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util import language as language_util
from homeassistant.util.hass_dict import HassKey

from . import voice_guard
from .client import LinkCommandError
from .const import DOMAIN
from .manifest_store import valid_offline_voice
from .protocol import VOICE_SESSION, valid_voice_session, valid_wake_word

if TYPE_CHECKING:
    from homeassistant.components.assist_pipeline.pipeline import (
        Pipeline,
        PipelineEvent,
    )
    from homeassistant.components.stt import SpeechMetadata, SpeechResult

    from .coordinator import LumioConfigEntry

_LOGGER = logging.getLogger(__name__)
GEMINI = "google_generative_ai_conversation"
VOICE = "voice"  # Lumio entry data: name, rules, language, ids created by Lumio.
_USERS_AGENT = "users_agent"  # in VOICE: the agent is the user's, never changed
# Every agent Lumio writes has these; HA's own page drops the second one on Save.
_LUMIOS = {"recommended": True, "thinking_level": "minimal"}
_TTS_WRITTEN = "tts_written"  # in VOICE: the pipeline's voice as Lumio last set it
LANGUAGES = {"vi": "vi-VN", "en": "en-US"}
TTS_CHOICES = ("fast", "natural")
# Measured on HA 2026.11.3 (Leader, 29/11): Gemini TTS 3.5-4.6 s per sentence,
# Google Translate 0.2-0.8 s. Fast is the default.
_FAST_TTS = "google_translate"
# PLAN-075 b3: a local Wyoming TTS (Piper) speaks first when it has the language;
# wyoming-piper >= 2.0.0 (or 1.6.0 with --streaming) streams sentence by sentence.
_WYOMING = "wyoming"
# PLAN-075 b7: optional streaming STT from HA's google_cloud integration, off by
# default; its model (latest_short) is set in that integration's options.
_CLOUD_STT = "google_cloud"
_FALLBACK = {
    "vi": {
        "name": "Lumio",
        "rules": (
            "Bạn là {name}, trợ lý nhà thông minh trên bảng điều khiển Lumio. "
            "Trả lời bằng tiếng Việt, ngắn gọn, thân thiện. "
            "Chỉ điều khiển thiết bị khi được yêu cầu rõ ràng."
        ),
    },
    "en": {
        "name": "Lumio",
        "rules": (
            "You are {name}, the smart home assistant on a Lumio panel. "
            "Answer briefly and kindly in English. "
            "Control devices only when clearly asked."
        ),
    },
}


def _fail(key: str) -> HomeAssistantError:
    return HomeAssistantError(translation_domain=DOMAIN, translation_key=key)


async def async_defaults(hass: HomeAssistant, language: str) -> dict[str, str]:
    """HA-Automation ships `voice_defaults.default_profile(lang)` (PLAN-038)."""
    try:
        module = await hass.async_add_import_executor_job(
            import_module, ".voice_defaults", __package__
        )
    except ModuleNotFoundError as err:
        if err.name != f"{__package__}.voice_defaults":
            raise
        return _FALLBACK[language]
    profile = module.default_profile(language)
    return {"name": profile["name"], "rules": profile["prompt"]}


def _assist() -> ModuleType:
    """Public Assist pipeline API (`__all__` of assist_pipeline, 2026.9–2026.11.3)."""
    # Loaded by default_config before any panel calls; importing again is a lookup.
    return import_module("homeassistant.components.assist_pipeline")


def _pipeline(hass: HomeAssistant, pipeline_id: str | None) -> Pipeline | None:
    """The Lumio pipeline, or None when it is gone or Assist is unavailable."""
    if not pipeline_id:
        return None
    try:
        pipelines = _assist().async_get_pipelines(hass)
    except Exception:  # noqa: BLE001 -- status must never break the panel or options
        return None
    return next((p for p in pipelines if p.id == pipeline_id), None)


def _key_hint(gemini: ConfigEntry | None) -> str | None:
    key = gemini.data.get("api_key") if gemini else None
    return f"…{key[-4:]}" if isinstance(key, str) and len(key) >= 8 else None  # noqa: PLR2004


def _gemini(hass: HomeAssistant, voice: dict[str, Any]) -> ConfigEntry | None:
    entry = hass.config_entries.async_get_entry(voice.get("gemini_entry_id") or "")
    return entry if entry and entry.domain == GEMINI else None


def _created(hass: HomeAssistant) -> Store[list[str]]:
    """Ids of the Gemini entries Lumio created; outlives the panels' own entries."""
    return Store(hass, 1, f"{DOMAIN}.gemini_entries")


async def _owned(hass: HomeAssistant, gemini: ConfigEntry) -> bool:
    """Whether Lumio created this Gemini entry. If not noted, it is the user's."""
    return gemini.entry_id in (await _created(hass).async_load() or ())


def _agents(hass: HomeAssistant) -> Store[list[str]]:
    """Ids of the agents Lumio added to Gemini entries; outlives the panels' entries."""
    return Store(hass, 1, f"{DOMAIN}.gemini_agents")


async def async_note_agents(hass: HomeAssistant) -> None:
    """Note Lumio's agents before a panel can be removed or paired again (H-275).

    Up to 0.5.16 a panel's entry named the agent Lumio had added, always its own. It
    never told who made the Gemini entry around it, so that entry is not claimed.
    """
    store = _agents(hass)
    known = await store.async_load() or []
    voices = [
        entry.data.get(VOICE, {}) for entry in hass.config_entries.async_entries(DOMAIN)
    ]
    found = [
        agent
        for voice in voices
        if not voice.get(_USERS_AGENT) and (agent := voice.get("subentry_id"))
    ]
    noted = list(dict.fromkeys([*known, *found]))
    if noted != known:
        await store.async_save(noted)


async def _left_agent(
    hass: HomeAssistant, entry: LumioConfigEntry, gemini: ConfigEntry
) -> ConfigSubentry | None:
    """An agent Lumio added here for a panel that is gone, so no panel uses it now.

    One that somebody has changed in Home Assistant since then is the user's.
    """
    used = {
        other.data.get(VOICE, {}).get("subentry_id")
        for other in hass.config_entries.async_entries(DOMAIN)
        if other is not entry
    }
    noted = await _agents(hass).async_load() or ()
    return next(
        (
            gemini.subentries[a]
            for a in noted
            if a in gemini.subentries
            and a not in used
            and _LUMIOS.items() <= gemini.subentries[a].data.items()
        ),
        None,
    )


async def _gemini_with_key(
    hass: HomeAssistant, voice: dict[str, Any], api_key: str | None
) -> ConfigEntry:
    """Find, create or rekey a Gemini entry; only one Lumio created is rekeyed."""
    current = _gemini(hass, voice)
    if api_key is None:
        if current is None:
            raise _fail("voice_no_key")
        return current
    if current is not None and current.data.get("api_key") == api_key:
        return current
    if current is not None and await _owned(hass, current):
        old = current.data
        hass.config_entries.async_update_entry(
            current, data={**old, "api_key": api_key}
        )
        await hass.config_entries.async_reload(current.entry_id)
        if current.state is ConfigEntryState.LOADED:
            return current
        # HA asks to sign in again only for a refused key, not for Google's own errors.
        refused = any(current.async_get_active_flows(hass, {SOURCE_REAUTH}))
        # Every panel shares this entry: put the old key back. The reload also ends that
        # sign-in request, unless the old key is refused as well.
        hass.config_entries.async_update_entry(current, data=old)
        await hass.config_entries.async_reload(current.entry_id)
        raise _fail("voice_invalid_key" if refused else "voice_cannot_connect")
    flow = hass.config_entries.flow
    result = await flow.async_init(GEMINI, context={"source": SOURCE_USER})
    result = await flow.async_configure(result["flow_id"], {"api_key": api_key})
    if result["type"] is FlowResultType.CREATE_ENTRY:
        created: ConfigEntry = result["result"]
        # Saved at once: a later failure must not make this entry look like the user's.
        store = _created(hass)
        known = [
            entry_id
            for entry_id in await store.async_load() or ()
            if hass.config_entries.async_get_entry(entry_id)
        ]
        await store.async_save([*known, created.entry_id])
        return created
    if result["type"] is FlowResultType.ABORT:
        # The same key already has a Gemini entry: use it, read-only if it is not ours.
        for entry in hass.config_entries.async_entries(GEMINI):
            if entry.data.get("api_key") == api_key:
                return entry
        raise _fail("voice_cannot_connect")
    flow.async_abort(result["flow_id"])
    base = (result.get("errors") or {}).get("base")
    raise _fail(
        "voice_invalid_key" if base == "invalid_auth" else "voice_cannot_connect"
    )


def _registered(hass: HomeAssistant, domain: str, platform: str) -> list[str]:
    return [
        e.entity_id
        for e in er.async_get(hass).entities.values()
        if e.domain == domain and e.platform == platform and not e.disabled
    ]


def _local_tts(hass: HomeAssistant, language: str) -> tuple[str, str] | None:
    """A Wyoming TTS with a voice for the language, streaming ones first."""
    best: tuple[bool, str, str] | None = None
    for entity_id in _registered(hass, "tts", _WYOMING):
        try:
            helper = import_module("homeassistant.components.tts.helper")
            engine = helper.get_engine_instance(hass, entity_id)
            tags = language_util.matches(language, engine.supported_languages)
            streams = bool(engine.async_supports_streaming_input())
        except Exception:  # noqa: BLE001 -- an engine not loaded yet is skipped
            continue
        if tags and (best is None or streams > best[0]):
            best = (streams, entity_id, tags[0])
    return (best[1], best[2]) if best else None


def cloud_stt_entity(hass: HomeAssistant) -> str | None:
    """The google_cloud STT entity, when that integration is set up."""
    return next(iter(_registered(hass, "stt", _CLOUD_STT)), None)


def _tts(
    hass: HomeAssistant, gemini: ConfigEntry, choice: str, language: str
) -> tuple[str | None, str]:
    """Engine and language for the voice choice: Piper, then Translate, then Gemini."""
    if choice == "fast":
        if local := _local_tts(hass, language):
            return local
        fast = next(
            (
                e.entity_id
                for e in er.async_get(hass).entities.values()
                if e.domain == "tts" and e.platform == _FAST_TTS and not e.disabled
            ),
            None,
        )
        if fast:
            return fast, language  # Google Translate takes "vi"/"en".
    return _entity(hass, "tts", _subentry(gemini, "tts")), LANGUAGES[language]


async def async_warmup(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """One tiny turn after start so the panel's first question is not the slow one."""
    voice = entry.data.get(VOICE, {})
    gemini = _gemini(hass, voice)
    agent = gemini.subentries.get(voice.get("subentry_id") or "") if gemini else None
    agent_id = _entity(hass, "conversation", agent)
    if agent_id is None:
        return
    try:
        conversation = import_module("homeassistant.components.conversation")
        await conversation.async_converse(
            hass,
            "OK",
            None,
            Context(),
            language=voice.get("language"),
            agent_id=agent_id,
        )
    except Exception:  # noqa: BLE001 -- warmup is best effort
        _LOGGER.debug("Lumio voice warmup failed", exc_info=True)


@callback
def async_schedule_warmup(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """Warm the Gemini agent once Home Assistant has started."""

    @callback
    def started(_hass: HomeAssistant) -> None:
        entry.async_create_background_task(
            hass, async_warmup(hass, entry), "Lumio voice warmup"
        )

    entry.async_on_unload(async_at_started(hass, started))


async def async_refresh_tts(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """Move the fast voice to Piper once it is ready, or off a voice that is gone.

    A voice other than the one Lumio wrote last is the user's choice and stays.
    """
    voice = entry.data.get(VOICE, {})
    gemini = _gemini(hass, voice)
    pipeline = _pipeline(hass, voice.get("pipeline_id"))
    choice = voice.get("tts_mode") or voice.get("tts", "fast")
    if gemini is None or pipeline is None or choice != "fast":
        return
    engine = er.async_get(hass).async_get(pipeline.tts_engine or "")
    if (written := voice.get(_TTS_WRITTEN)) is None:
        # Up to 0.5.19 nothing was noted: only the two fallbacks can be Lumio's.
        ours = (
            engine is not None
            and engine.platform in (_FAST_TTS, GEMINI)
            and not pipeline.tts_voice
        )
    else:
        ours = written == _pipeline_tts(pipeline)
    if not ours:
        return
    language = voice["language"]
    found: tuple[str | None, str] | None = None
    if engine is None:  # its integration was removed; one still loading is known
        found = _tts(hass, gemini, choice, language)
    elif engine.platform != _WYOMING:
        found = _local_tts(hass, language)
    if found is None or found[0] is None:
        return
    settings: dict[str, Any] = {
        "tts_engine": found[0],
        "tts_language": found[1],
        "tts_voice": None,
    }
    await _assist().async_update_pipeline(hass, pipeline, **settings)
    voice = {**entry.data[VOICE], _TTS_WRITTEN: list(settings.values())}
    hass.config_entries.async_update_entry(entry, data={**entry.data, VOICE: voice})


async def async_refresh_wake(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """Give a wake word that is turned on the engine that was added later (H-343)."""
    if not await async_wake_words(hass):  # none, or HA's default one is not running
        return
    voice = entry.data.get(VOICE, {})
    wake = wake_word_settings(voice)
    pipeline = _pipeline(hass, voice.get("pipeline_id"))
    if not wake["enabled"] or pipeline is None or pipeline.wake_word_entity:
        return
    await _assist().async_update_pipeline(hass, pipeline, **_wake_pipeline(hass, wake))
    # The panel stopped trying at `wake_word_not_configured` until settings change.
    await async_push(hass, entry)


def _pipeline_tts(pipeline: Pipeline) -> list[str | None]:
    return [pipeline.tts_engine, pipeline.tts_language, pipeline.tts_voice]


@callback
def async_track_engines(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """Check the voice and the wake word engine after start, when a Wyoming service
    (Piper, openWakeWord) loads and when a voice is removed."""

    async def check() -> None:
        await async_refresh_tts(hass, entry)
        await async_refresh_wake(hass, entry)

    @callback
    def refresh(_reason: HomeAssistant | Event[Any] | None = None) -> None:
        entry.async_create_background_task(hass, check(), "Lumio voice engine check")

    @callback
    def entry_changed(_change: ConfigEntryChange, changed: ConfigEntry) -> None:
        if changed.domain == _WYOMING and changed.state is ConfigEntryState.LOADED:
            refresh()

    @callback
    def voice_removed(data: er.EventEntityRegistryUpdatedData) -> bool:
        return data["action"] == "remove" and data["entity_id"].startswith("tts.")

    entry.async_on_unload(async_at_started(hass, refresh))
    entry.async_on_unload(
        async_dispatcher_connect(hass, SIGNAL_CONFIG_ENTRY_CHANGED, entry_changed)
    )
    entry.async_on_unload(
        hass.bus.async_listen(
            er.EVENT_ENTITY_REGISTRY_UPDATED, refresh, event_filter=voice_removed
        )
    )


def _subentry(
    gemini: ConfigEntry, subentry_type: str, subentry_id: str | None = None
) -> ConfigSubentry | None:
    if subentry_id is not None and subentry_id in gemini.subentries:
        return gemini.subentries[subentry_id]
    return next(
        (s for s in gemini.subentries.values() if s.subentry_type == subentry_type),
        None,
    )


def _entity(
    hass: HomeAssistant, domain: str, subentry: ConfigSubentry | None
) -> str | None:
    if subentry is None:
        return None
    return er.async_get(hass).async_get_entity_id(domain, GEMINI, subentry.subentry_id)


async def async_configure(  # noqa: PLR0912, PLR0913, PLR0915 -- every panel field
    hass: HomeAssistant,
    entry: LumioConfigEntry,
    *,
    api_key: str | None = None,
    name: str | None = None,
    rules: str | None = None,
    language: str | None = None,
    reset: bool = False,
    tts: str | None = None,
    tts_mode: str | None = None,
    tts_voice: str | None = None,
    session: dict[str, Any] | None = None,
    wake_word: dict[str, Any] | None = None,
    offline_voice: str | None = None,
    cloud_stt: bool | None = None,
) -> dict[str, Any]:
    """Apply panel or options-flow settings and return `async_status`.

    `tts` is the PLAN-038 name of `tts_mode`. An empty `tts_voice` or
    `offline_voice` clears it.
    """
    stored = entry.data.get(VOICE, {})
    voice = dict(stored)
    merged = _merged_session(voice, session)
    language = (
        language
        or voice.get("language")
        or ("vi" if hass.config.language.startswith("vi") else "en")
    )
    template = await async_defaults(hass, language)
    if reset:
        voice.pop("name", None)
        voice.pop("rules", None)
    voice["language"] = language
    voice["name"] = name or voice.get("name") or template["name"]
    voice["rules"] = rules or voice.get("rules") or template["rules"]
    # Reset restores the template text only; voice and session settings stay.
    voice["tts_mode"] = (
        tts_mode or tts or voice.pop("tts", None) or voice.get("tts_mode", "fast")
    )
    if tts_voice is not None:
        voice["tts_voice"] = tts_voice or None
    if cloud_stt is not None:
        voice["cloud_stt"] = cloud_stt
    voice["session"] = merged
    wake = voice["wake_word"] = _merged_wake(voice, wake_word)
    if offline_voice is not None:
        if offline_voice and not valid_offline_voice(offline_voice):
            raise _fail("invalid_args")
        voice["offline_voice"] = offline_voice or None

    gemini = await _gemini_with_key(hass, voice, api_key)
    voice["gemini_entry_id"] = gemini.entry_id
    if voice.get("subentry_id") not in gemini.subentries and (
        left := await _left_agent(hass, entry, gemini)
    ):
        voice |= {"subentry_id": left.subentry_id, _USERS_AGENT: False}
        if not stored:  # paired anew: keep the text this agent has
            voice["name"] = name or left.title
            old_rules = (left.data.get("prompt") or "")[:4000]
            voice["rules"] = rules or old_rules or voice["rules"]
    # Up to 0.5.16 Lumio always added an agent of its own and noted nothing. It stays
    # Lumio's after an upgrade; the entry around it may be the user's: never rekeyed.
    ours = await _owned(hass, gemini) or (
        not voice.get(_USERS_AGENT) and voice.get("subentry_id") in gemini.subentries
    )
    voice[_USERS_AGENT] = not ours
    if ours:
        agent = _upsert_agent(hass, gemini, voice)
    else:
        agent = _users_agent(gemini, voice, stored)
    voice["subentry_id"] = agent.subentry_id
    conversation = _entity(hass, "conversation", agent)
    if conversation is None and ours:
        # A new agent gets its entity when Gemini reloads.
        await hass.config_entries.async_reload(gemini.entry_id)
        conversation = _entity(hass, "conversation", agent)
    if conversation is None:
        raise _fail("voice_not_ready")
    tag = LANGUAGES[language]
    tts_engine, tts_language = _tts(hass, gemini, voice["tts_mode"], language)
    natural = tts_engine == _entity(hass, "tts", _subentry(gemini, "tts"))
    settings: dict[str, Any] = {
        "conversation_engine": conversation,
        "conversation_language": language,
        "language": language,
        "name": f"Lumio · {voice['name']}",
        # Google Cloud STT only when chosen and still set up; else Gemini's.
        "stt_engine": (voice.get("cloud_stt") and cloud_stt_entity(hass))
        or _entity(hass, "stt", _subentry(gemini, "stt")),
        "stt_language": tag,
        "tts_engine": tts_engine,
        "tts_language": tts_language,
        # A Gemini voice only means something to the Gemini engine.
        "tts_voice": voice.get("tts_voice") if natural else None,
        **_wake_pipeline(hass, wake),
        "prefer_local_intents": True,
    }
    pipeline = _pipeline(hass, voice.get("pipeline_id"))
    try:
        assist = _assist()
        if pipeline is None:
            # Only public API: create a default pipeline, then retune it below.
            pipeline = await assist.async_create_default_pipeline(
                hass,
                stt_engine_id=settings["stt_engine"] or "",
                tts_engine_id=settings["tts_engine"] or "",
                pipeline_name=settings["name"],
            )
        if pipeline is None:
            raise _fail("voice_not_ready")
        await assist.async_update_pipeline(hass, pipeline, **settings)
    except HomeAssistantError:
        raise
    except Exception:  # noqa: BLE001 -- Assist API drift must surface as not ready
        _LOGGER.exception("Could not create or update the Lumio Assist pipeline")
        raise _fail("voice_not_ready") from None
    voice["pipeline_id"] = pipeline.id
    voice[_TTS_WRITTEN] = [
        settings[key] for key in ("tts_engine", "tts_language", "tts_voice")
    ]
    hass.config_entries.async_update_entry(entry, data={**entry.data, VOICE: voice})
    await async_push(hass, entry)
    return async_status(hass, entry)


def _prompt(voice: Mapping[str, Any]) -> str:
    rules, name = voice.get("rules") or "", voice.get("name") or ""
    return rules.replace("{name}", name)


def _users_agent(
    gemini: ConfigEntry, voice: dict[str, Any], stored: Mapping[str, Any]
) -> ConfigSubentry:
    """An agent already in the user's own Gemini entry, if possible one with Assist."""
    agent = gemini.subentries.get(voice.get("subentry_id") or "") or max(
        (s for s in gemini.subentries.values() if s.subentry_type == "conversation"),
        key=lambda s: "assist" in (s.data.get("llm_hass_api") or ()),
        default=None,
    )
    if agent is None:
        raise _fail("voice_gemini_no_agent")
    if stored.get("gemini_entry_id") == gemini.entry_id and (
        # The panel trims what it sends back; HA's default prompt ends in a newline.
        _prompt(voice).strip() != _prompt(stored).strip()
    ):
        raise _fail("voice_gemini_read_only")
    if stored.get("subentry_id") != agent.subentry_id:
        # Show the instructions that really apply (4000: the limit of the action).
        voice["rules"] = (agent.data.get("prompt") or voice["rules"])[:4000]
    return agent


def _upsert_agent(
    hass: HomeAssistant,
    gemini: ConfigEntry,
    voice: dict[str, Any],
) -> ConfigSubentry:
    """Lumio's own conversation subentry, created or retuned."""
    # gemini-3.1-flash-lite (default) with minimal thinking answers fastest.
    data = {
        "prompt": _prompt(voice),
        "llm_hass_api": ["assist"],
        **_LUMIOS,
    }
    agent = gemini.subentries.get(voice.get("subentry_id") or "")
    if agent is None:
        # A dedicated agent keeps the user's own Gemini conversation untouched.
        agent = ConfigSubentry(
            data=MappingProxyType(data),
            subentry_type="conversation",
            title=voice["name"],
            unique_id=None,
        )
        hass.config_entries.async_add_subentry(gemini, agent)
    elif (
        any(agent.data.get(k) != v for k, v in data.items())
        or agent.title != voice["name"]
    ):
        hass.config_entries.async_update_subentry(
            gemini, agent, data={**agent.data, **data}, title=voice["name"]
        )
    return agent


def _merged_session(
    voice: dict[str, Any], session: dict[str, Any] | None
) -> dict[str, Any]:
    merged = {**session_settings(voice), **(session or {})}
    if not valid_voice_session(merged):
        raise _fail("invalid_args")
    return merged


def _merged_wake(
    voice: dict[str, Any], wake_word: dict[str, Any] | None
) -> dict[str, Any]:
    wake = {**wake_word_settings(voice), **(wake_word or {})}
    if not valid_wake_word(wake):
        raise _fail("invalid_args")
    return wake


def wake_word_settings(voice: dict[str, Any]) -> dict[str, Any]:
    """C-007 wake word choice; off until the user turns it on."""
    return {"enabled": False, "id": None, **(voice.get("wake_word") or {})}


def _wake_pipeline(hass: HomeAssistant, wake: dict[str, Any]) -> dict[str, Any]:
    """Pipeline wake word fields: the default wake_word engine (openWakeWord).

    Without a chosen word the id stays None: HA then uses the engine's own default.
    """
    entity: str | None = None
    if wake["enabled"]:
        try:
            entity = import_module(
                "homeassistant.components.wake_word"
            ).async_default_entity(hass)
        except Exception:  # noqa: BLE001 -- no engine installed
            entity = None
    return {
        "wake_word_entity": entity,
        "wake_word_id": wake["id"] if entity else None,
    }


async def async_wake_words(hass: HomeAssistant) -> list[tuple[str, str]]:
    """(id, name) of the default engine's wake words; empty when none."""
    try:
        wake_word = import_module("homeassistant.components.wake_word")
        entity_id = wake_word.async_default_entity(hass)
        entity = entity_id and wake_word.async_get_wake_word_detection_entity(
            hass, entity_id
        )
        words = await entity.get_supported_wake_words() if entity else []
    except Exception:  # noqa: BLE001 -- the selector falls back to free text
        return []
    return [(w.id, w.name) for w in words]


def session_settings(voice: dict[str, Any]) -> dict[str, Any]:
    """Stored session settings over the PLAN-039 defaults."""
    stored = voice.get("session") or {}
    return {key: stored.get(key, spec[3]) for key, spec in VOICE_SESSION.items()}


async def async_push(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """Send `voice_config` to a connected panel that advertises it. Best effort."""
    data = getattr(entry, "runtime_data", None)
    client = getattr(data, "client", None)
    if (
        client is None
        or client.hello is None
        or "voice_config" not in client.hello.caps
    ):
        return
    status = async_status(hass, entry)
    args = {
        "configured": status["configured"],
        "pipeline_id": status["pipeline_id"],
        "tts_mode": status["tts_mode"] or "fast",
        "session": status["session"],
        "wake_word": status["wake_word"],
        "offline_voice": status["offline_voice"],
    }
    try:
        await client.command("voice_config", args)
    except LinkCommandError as err:
        _LOGGER.debug("Panel did not take voice_config: %s", err.code)


def tts_voices(hass: HomeAssistant, entry: LumioConfigEntry) -> list[tuple[str, str]]:
    """Gemini voices for the options selector; empty when unknown."""
    voice = entry.data.get(VOICE, {})
    gemini = _gemini(hass, voice)
    engine = _entity(hass, "tts", _subentry(gemini, "tts")) if gemini else None
    if engine is None:
        return []
    try:
        helper = import_module("homeassistant.components.tts.helper")
        instance = helper.get_engine_instance(hass, engine)
        voices = instance.async_get_supported_voices(
            LANGUAGES[voice.get("language") or "vi"]
        )
    except Exception:  # noqa: BLE001 -- the selector falls back to free text
        return []
    return [(v.voice_id, v.name) for v in voices or []]


_EMPTY_STATUS = dict.fromkeys(
    (
        "name",
        "rules",
        "language",
        "tts",
        "tts_mode",
        "tts_voice",
        "offline_voice",
        "key_hint",
        "pipeline_id",
        "conversation_agent",
    )
)


def async_status(hass: HomeAssistant, entry: LumioConfigEntry) -> dict[str, Any]:
    """What the panel shows. Never the key, only its last four characters."""
    try:
        return _status(hass, entry)
    except Exception:  # noqa: BLE001 -- the options step and panel must still open
        _LOGGER.exception("Could not read the Lumio voice assistant status")
        return {
            "configured": False,
            **_EMPTY_STATUS,
            "session": session_settings({}),
            "wake_word": {**wake_word_settings({}), "entity": None},
        }


def _status(hass: HomeAssistant, entry: LumioConfigEntry) -> dict[str, Any]:
    voice = entry.data.get(VOICE, {})
    gemini = _gemini(hass, voice)
    agent = gemini.subentries.get(voice.get("subentry_id") or "") if gemini else None
    pipeline = _pipeline(hass, voice.get("pipeline_id"))
    pipeline_id = pipeline.id if pipeline else None
    return {
        "configured": bool(gemini and agent and pipeline_id),
        "name": voice.get("name"),
        "rules": voice.get("rules"),
        "language": voice.get("language"),
        "tts_mode": voice.get("tts_mode") or voice.get("tts"),
        "tts": voice.get("tts_mode") or voice.get("tts"),  # PLAN-038 name
        "tts_voice": voice.get("tts_voice"),
        "offline_voice": voice.get("offline_voice"),
        "cloud_stt": bool(voice.get("cloud_stt")),
        "session": session_settings(voice),
        "wake_word": {
            **wake_word_settings(voice),
            "entity": getattr(pipeline, "wake_word_entity", None),
        },
        "key_hint": _key_hint(gemini),
        "pipeline_id": pipeline_id,
        "conversation_agent": _entity(hass, "conversation", agent),
    }


_RUN_TIMEOUT = 300
# H-353: Google sometimes never answers a listening request; a second one does.
_STT_AGAIN = 3.0
# From the end of listening to the answer. Must stay under the panel's
# PROCESS_TIMEOUT_MS (10 s), so that our error is there first.
_ANSWER_LIMIT = 9.0
_QUOTA_PAUSE = 60  # seconds after a 429 without second requests
# H-353: the last turns of each panel, for its diagnostics. No words in them.
_TURNS: HassKey[dict[str, deque[dict[str, Any]]]] = HassKey(f"{DOMAIN}_voice_turns")
_TIMED = frozenset({"stt-vad-end", "stt-end", "intent-end", "tts-end"})
_AUDIO_LIMIT = 2 * 16000 * 60  # bytes waiting for HA: one minute of PCM 16 kHz
QUOTA_ERROR = "ai-quota-exceeded"  # H-322: older apps show their general error
_QUOTA_TEXT = {
    "vi": "Trợ lý AI đang hết lượt. Các lệnh quen thuộc trong nhà vẫn dùng được.",
    "en": "The AI assistant has run out of requests. Common home commands still work.",
}


@callback
def async_turns(hass: HomeAssistant, entry_id: str) -> deque[dict[str, Any]]:
    """Return when each step of the last turns came, in seconds, and how they ended."""
    turns = hass.data.setdefault(_TURNS, {})
    return turns.setdefault(entry_id, deque(maxlen=20))


# Which listening request this code runs in, 0 outside of one.
_ATTEMPT: ContextVar[int] = ContextVar("lumio_stt_attempt", default=0)


class _QuotaWatch(logging.Handler):
    """Notice a used-up Google quota in the voice turn it stopped.

    HA turns the cause into a general code (STT) or an English sentence (answers);
    only the log record of its Gemini integration still carries Google's error.
    """

    refused_at = -math.inf  # the last 429, also one outside a voice turn

    def emit(self, record: logging.LogRecord) -> None:
        if not isinstance(record.args, tuple):
            return
        codes = [getattr(arg, "code", None) for arg in record.args]
        if HTTPStatus.TOO_MANY_REQUESTS in codes:
            self.refused_at = time.monotonic()
            if run := voice_guard.current_run():
                run.quota = True
                if attempt := _ATTEMPT.get():
                    run.stt_refused.add(attempt)


_QUOTA_WATCH = _QuotaWatch(logging.ERROR)


async def _transcribe(
    process: Callable[..., Coroutine[Any, Any, SpeechResult]],
    metadata: SpeechMetadata,
    stream: AsyncIterable[bytes],
) -> SpeechResult:
    """Send the sentence to Gemini a second time when it is slow; the first text wins.

    HA sees one call and one result, so what was said is carried out once.
    """
    run = voice_guard.current_run()
    if run is None or not run.active:
        return await process(metadata, stream)
    stt = import_module("homeassistant.components.stt")
    audio = b"".join([chunk async for chunk in stream])

    async def whole() -> AsyncIterator[bytes]:
        yield audio

    async def attempt(number: int) -> SpeechResult | None:
        _ATTEMPT.set(number)
        try:
            return await process(metadata, whole())
        except Exception as err:  # noqa: BLE001 -- a TimeoutError would end HA's run
            _LOGGER.warning("Gemini speech-to-text failed: %s", type(err).__name__)
            return None

    tasks = [asyncio.create_task(attempt(1))]
    run.stt_tries = 1
    try:
        # The first one stays: a slow but working network needs its answer.
        _, pending = await asyncio.wait(tasks, timeout=_STT_AGAIN)
        if pending and time.monotonic() - _QUOTA_WATCH.refused_at >= _QUOTA_PAUSE:
            _LOGGER.warning(
                "No text from Gemini after %s s, sending the %s bytes once more",
                _STT_AGAIN,
                len(audio),
            )
            tasks.append(asyncio.create_task(attempt(2)))
            run.stt_tries = 2
            pending.add(tasks[1])
        while True:
            results = [
                task.result() if task.done() and not task.cancelled() else None
                for task in tasks
            ]
            for number, result in enumerate(results, 1):
                if (
                    result
                    and result.result == stt.SpeechResultState.SUCCESS
                    and (result.text or "").strip()
                ):
                    run.stt_winner = number
                    run.quota = False  # only the other request was refused
                    return result
            if not pending:
                failed = stt.SpeechResult(None, stt.SpeechResultState.ERROR)
                return next(filter(None, results), failed)
            _, pending = await asyncio.wait(
                pending, return_when=asyncio.FIRST_COMPLETED
            )
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


@callback
def _hedge_stt(hass: HomeAssistant, engine_id: str | None) -> None:
    """Put `_transcribe` around Gemini's STT, once for each entity object."""
    if engine_id not in _registered(hass, "stt", GEMINI):
        return
    # shortcut: wraps Gemini's own entity object; move to a Lumio stt platform if HA
    # stops calling this method.
    name = "async_process_audio_stream"
    try:
        stt = import_module("homeassistant.components.stt")
        entity = stt.async_get_speech_to_text_entity(hass, engine_id)
        if entity is not None and name not in vars(entity):
            setattr(entity, name, partial(_transcribe, getattr(entity, name)))
    except Exception:  # noqa: BLE001 -- without it the turn runs as HA does it
        _LOGGER.debug("Could not wrap %s", engine_id, exc_info=True)


def _run_entry(
    hass: HomeAssistant, user: User, msg: dict[str, Any]
) -> LumioConfigEntry | None:
    """The panel's own entry, or the one an admin names by device id."""
    if "device_id" in msg and user.is_admin:
        # The full name: HA takes a relative one for a module not yet read from disk.
        services = import_module(f"{__package__}.services")
        entry: LumioConfigEntry | None = services.entry_for_device(
            hass, msg["device_id"]
        )
        return entry
    return next(
        (
            e
            for e in hass.config_entries.async_entries(DOMAIN)
            if e.data.get("panel_user_id") == user.id
        ),
        None,
    )


def _failed_answer(kind: str, data: Any) -> bool:
    return (
        kind == "intent-end"
        and data["intent_output"]["response"]["response_type"] == "error"
    )


@websocket_command(
    {
        vol.Required("type"): "lumio_panel/voice_run",
        vol.Optional("conversation_id"): vol.Any(str, None),
        vol.Optional("device_id"): str,
        vol.Optional("sample_rate", default=16000): 16000,
        vol.Optional("start_stage", default="stt"): vol.In(("stt", "wake_word")),
        vol.Optional("timeout", default=_RUN_TIMEOUT): vol.All(
            vol.Coerce(float), vol.Range(min=1, max=3600)
        ),
    }
)
@async_response
async def websocket_voice_run(  # noqa: PLR0915 -- one turn, its events and its end
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """`assist_pipeline/run` (stt → tts) on the Lumio pipeline with its own
    end-of-speech silence (C-006b). Events are the same; PCM 16 kHz binary."""
    try:
        entry = _run_entry(hass, connection.user, msg)
    except HomeAssistantError:
        entry = None
    voice = entry.data.get(VOICE, {}) if entry else {}
    pipeline = _pipeline(hass, voice.get("pipeline_id"))
    if entry is None or pipeline is None:
        connection.send_error(msg["id"], "not_configured", "Lumio voice is not set up")
        return
    wake = msg["start_stage"] == "wake_word"
    if wake and not getattr(pipeline, "wake_word_entity", None):
        connection.send_error(
            msg["id"], "wake_word_not_configured", "Turn on a Lumio wake word first"
        )
        return
    assist = _assist()
    stt = import_module("homeassistant.components.stt")
    queue: asyncio.Queue[bytes] = asyncio.Queue()
    room = _AUDIO_LIMIT

    async def stt_stream() -> AsyncIterator[bytes]:
        nonlocal room
        while chunk := await queue.get():
            room += len(chunk)
            yield chunk
        listened()

    @callback
    def on_audio(_hass: HomeAssistant, _conn: ActiveConnection, data: bytes) -> None:
        nonlocal room
        if room <= 0:
            return
        room -= len(data)
        # Nobody listens any more, or far too much came: end the sentence here.
        queue.put_nowait(data if room > 0 else b"")

    handler_id, unregister = connection.async_register_binary_handler(on_audio)

    turn: dict[str, Any] = {"at": dt_util.utcnow().isoformat(timespec="seconds")}
    begin = hass.loop.time()
    quota_told = False
    end = begin + msg["timeout"]
    limit = asyncio.timeout_at(end)
    armed = False

    @callback
    def listened() -> None:
        """From here the answer has 9 s. Once: HA may report the end again later."""
        nonlocal armed
        if not armed and not limit.expired():
            armed = True
            limit.reschedule(min(end, hass.loop.time() + _ANSWER_LIMIT))

    @callback
    def fail(code: str) -> None:
        nonlocal quota_told
        turn["result"] = code
        if quota_told:
            return  # The panel has its error; the turn hung or failed after it.
        error = {"code": code}
        if code == QUOTA_ERROR:
            quota_told = True
            language = "vi" if pipeline.language.startswith("vi") else "en"
            error["message"] = _QUOTA_TEXT[language]
        connection.send_event(msg["id"], {"type": "error", "data": error})

    @callback
    def on_event(event: PipelineEvent) -> None:
        if limit.expired():
            return  # HA's run-end would look like a finished turn to the panel.
        kind = str(event.type)
        if kind == "stt-vad-end":
            listened()
        elif kind == "intent-end" or (
            kind == "intent-progress" and (event.data or {}).get("tts_start_streaming")
        ):
            limit.reschedule(end)  # The answer is there: never cut it while it speaks.
        if kind in _TIMED:
            turn[kind] = round(hass.loop.time() - begin, 2)
        elif kind == "error":
            turn["result"] = (event.data or {}).get("code")
        if kind == "run-start" and isinstance(event.data, dict):
            # Same place the panel reads it from assist_pipeline/run.
            event.data.setdefault("runner_data", {}).update(
                stt_binary_handler_id=handler_id, timeout=msg["timeout"]
            )
            run.tts_token = (event.data.get("tts_output") or {}).get("token")
        elif run.refused and isinstance(event.data, dict):
            voice_guard.say_refusal(hass, run, kind, event.data, pipeline.language)
        elif run.quota and (kind == "error" or _failed_answer(kind, event.data)):
            fail(QUOTA_ERROR)
            return
        if quota_told and kind.startswith("tts-"):
            return  # HA would read Google's English error aloud.
        connection.send_event(msg["id"], event)

    silence = session_settings(voice)["end_silence_ms"] / 1000
    # BUG-1205-179: HA's "tắt hết đèn" uses the room of the device that heard it;
    # without the panel's device HA has no room and the sentence goes to the LLM.
    device = (
        dr.async_get(hass).async_get_device_by_identifier(
            (DOMAIN, entry.unique_id), entry.entry_id
        )
        if entry.unique_id
        else None
    )
    context = connection.context(msg)
    # C-038: whatever this turn starts may not open a door unless allowed.
    run = voice_guard.async_start_run(hass, entry, context)
    connection.send_result(msg["id"])
    _hedge_stt(hass, getattr(pipeline, "stt_engine", None))
    task = hass.async_create_task(
        assist.async_pipeline_from_audio_stream(
            hass,
            context=context,
            event_callback=on_event,
            stt_metadata=stt.SpeechMetadata(
                language=pipeline.stt_language or pipeline.language,
                format=stt.AudioFormats.WAV,
                codec=stt.AudioCodecs.PCM,
                bit_rate=stt.AudioBitRates.BITRATE_16,
                sample_rate=stt.AudioSampleRates.SAMPLERATE_16000,
                channel=stt.AudioChannels.CHANNEL_MONO,
            ),
            stt_stream=stt_stream(),
            pipeline_id=pipeline.id,
            conversation_id=msg.get("conversation_id"),
            device_id=device.id if device else None,
            audio_settings=assist.AudioSettings(silence_seconds=silence),
            start_stage=assist.PipelineStage(msg["start_stage"]),
            # Listen until the wake word; the panel restarts after each run.
            wake_word_settings=assist.WakeWordSettings(timeout=None) if wake else None,
        ),
        eager_start=False,  # its events need `limit` to be running
    )
    connection.subscriptions[msg["id"]] = task.cancel
    try:
        async with limit:
            await task
        if limit.expired():  # a pipeline that ended well although it was cancelled
            raise TimeoutError
    except TimeoutError:
        # With a quota error one request was refused and the other never answered.
        fail(QUOTA_ERROR if run.quota else "timeout")
    except asyncio.CancelledError:
        turn["result"] = "cancelled"  # The panel unsubscribed.
    except Exception:  # noqa: BLE001 -- report instead of dropping the socket
        _LOGGER.exception("Lumio voice run failed")
        fail("voice_run_failed")
    finally:
        run.active = False
        unregister()
        if not wake or "stt-vad-end" in turn:  # else it only waited to be called
            turn["ended"] = round(hass.loop.time() - begin, 2)
            if run.stt_tries:
                turn["stt_tries"] = run.stt_tries
            if run.stt_winner:
                turn["stt_winner"] = run.stt_winner
            if run.stt_refused:
                turn["stt_refused"] = sorted(run.stt_refused)
            async_turns(hass, entry.entry_id).append({"result": "ok"} | turn)


@callback
def async_register_websocket(hass: HomeAssistant) -> None:
    # Loggers take the same handler once, however often this runs.
    logging.getLogger(f"homeassistant.components.{GEMINI}").addHandler(_QUOTA_WATCH)
    websocket_api.async_register_command(hass, websocket_voice_run)
