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
import re
import secrets
import time
import unicodedata
from collections import deque
from collections.abc import AsyncIterable, AsyncIterator, Callable, Coroutine, Mapping
from contextlib import suppress
from contextvars import ContextVar
from functools import partial, wraps
from http import HTTPStatus
from importlib import import_module
from types import MappingProxyType, ModuleType
from typing import TYPE_CHECKING, Any, Concatenate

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
    OperationNotAllowed,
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

from . import voice_guard, voice_readers
from .client import LinkCommandError
from .const import DOMAIN
from .entries import panel_entries
from .manifest_store import valid_offline_voice
from .protocol import (
    CAP_LIVE,
    CAP_VOICE_TURN_ON,
    MAX_WAKE_WORDS,
    VOICE_SESSION,
    valid_live,
    valid_voice_session,
    valid_wake_word,
)
from .voice_pause import open_pause

if TYPE_CHECKING:
    from homeassistant.components.assist_pipeline.pipeline import (
        Pipeline,
        PipelineEvent,
    )
    from homeassistant.components.stt import SpeechMetadata, SpeechResult

    from .assist_satellite import LumioAssistant
    from .coordinator import LumioConfigEntry

_LOGGER = logging.getLogger(__name__)
GEMINI = "google_generative_ai_conversation"
_ASSIST = "assist_pipeline"
_SAVING: HassKey[dict[str, asyncio.Lock]] = HassKey(f"{DOMAIN}_voice_saving")
# By entry id: the entity that shows what the assistant of a panel is doing (C-066).
SATELLITES: HassKey[dict[str, LumioAssistant]] = HassKey(f"{DOMAIN}_assistants")
_SATELLITE = "assist_satellite"
VOICE = "voice"  # Lumio entry data: name, rules, language, ids created by Lumio.
_USERS_AGENT = "users_agent"  # in VOICE: the agent is the user's, never changed
# Every agent Lumio writes has these; HA's own page drops the second one on Save.
_LUMIOS = {"recommended": True, "thinking_level": "minimal"}
TURN_ON = "turn_on"  # in VOICE: the last yes to the assistant on this panel, C-045
# in VOICE: engine, language and voice picked from the list (C-054); none for a voice of
# the Gemini entry, which is tts_mode natural + tts_voice, nor for the automatic one
_PICKED = "reader"
_PHRASE = "wake_phrase"  # in VOICE: id and name of the phrase typed for this panel
# Two words or more: a short phrase goes off at every other sentence.
_LONG_ENOUGH = "(?=[a-z0-9_]{8,40}$)[a-z0-9]+(_[a-z0-9]+)+"
_TYPING = "alkove"  # the Wyoming service that listens for whatever it is asked for
_TTS_WRITTEN = "tts_written"  # in VOICE: the pipeline's voice as Lumio last set it
_STT_WRITTEN = "stt_written"  # and its listener
_TTS_FIELDS = ("tts_engine", "tts_language", "tts_voice")
_STT_FIELDS = ("stt_engine", "stt_language")
_PIPELINE_NAME = "Lumio · "  # how the name of every pipeline Lumio makes begins
LANGUAGES = {"vi": "vi-VN", "en": "en-US"}
TTS_CHOICES = ("fast", "natural")
# Measured on HA 2026.11.3 (Leader, 29/11): Gemini TTS 3.5-4.6 s per sentence,
# Google Translate 0.2-0.8 s. Fast is the default.
_FAST_TTS = "google_translate"
# PLAN-075 b3: a local Wyoming TTS (Piper) speaks first when it has the language;
# wyoming-piper >= 2.0.0 (or 1.6.0 with --streaming) streams sentence by sentence.
_WYOMING = "wyoming"
# Named by its id, see local_tts. Another voice can be picked in the Assist pipeline.
_LOCAL_VOICES = {"vi": "vi_VN-vais1000-medium", "en": "en_US-lessac-medium"}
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


def key_hint(gemini: ConfigEntry | None) -> str | None:
    key = gemini.data.get("api_key") if gemini else None
    return f"…{key[-4:]}" if isinstance(key, str) and len(key) >= 8 else None  # noqa: PLR2004


def _gemini(hass: HomeAssistant, voice: dict[str, Any]) -> ConfigEntry | None:
    entry = hass.config_entries.async_get_entry(voice.get("gemini_entry_id") or "")
    return entry if entry and entry.domain == GEMINI else None


def assistant_key(hass: HomeAssistant, voice: dict[str, Any]) -> str | None:
    """The key this assistant uses, for the line of live.py."""
    gemini = _gemini(hass, voice)
    return gemini.data.get("api_key") if gemini else None


def assistant_agent(hass: HomeAssistant, voice: dict[str, Any]) -> Mapping[str, Any]:
    """Its rules and what it may use, as the Gemini integration keeps them."""
    gemini = _gemini(hass, voice)
    agent = gemini and gemini.subentries.get(voice.get("subentry_id") or "")
    return agent.data if agent else {}


@callback
def gemini_reader(hass: HomeAssistant, voice: dict[str, Any]) -> str | None:
    """The engine of this key that reads aloud, for listening to its voices."""
    gemini = _gemini(hass, voice)
    return _entity(hass, "tts", _subentry(gemini, "tts")) if gemini else None


@callback
def known_gemini(hass: HomeAssistant, entry: LumioConfigEntry) -> ConfigEntry | None:
    """The key a new panel can use without asking again: its own, another panel's, or
    one the user has set up in the Google Gemini integration."""
    panels = [entry, *panel_entries(hass, include_ignore=False)]
    found = [_gemini(hass, panel.data.get(VOICE, {})) for panel in panels]
    found += hass.config_entries.async_entries(GEMINI, False, False)
    return next((item for item in found if item and item.data.get("api_key")), None)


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
    voices = [entry.data.get(VOICE, {}) for entry in panel_entries(hass)]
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
        for other in panel_entries(hass)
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


def local_tts(hass: HomeAssistant, language: str) -> tuple[str, str, str | None] | None:
    """A Wyoming TTS with a voice for the language, streaming ones first.

    The voice is named: Piper offers every language and, unless asked for a voice, reads
    all of them with the one in its own options, which is English when just installed.
    """
    best: tuple[bool, str, str, str | None] | None = None
    for entity_id in _registered(hass, "tts", _WYOMING):
        try:
            helper = import_module("homeassistant.components.tts.helper")
            engine = helper.get_engine_instance(hass, entity_id)
            tags = language_util.matches(language, engine.supported_languages)
            streams = bool(engine.async_supports_streaming_input())
            offered = engine.async_get_supported_voices(tags[0]) if tags else None
        except Exception:  # noqa: BLE001 -- an engine not loaded yet is skipped
            continue
        if tags and (best is None or streams > best[0]):
            names = [item.voice_id for item in offered or ()]
            liked = _LOCAL_VOICES.get(language)
            name = liked if liked in names else next(iter(names), None)
            best = (streams, entity_id, tags[0], name)
    return best[1:] if best else None


def cloud_stt_entity(hass: HomeAssistant) -> str | None:
    """The google_cloud STT entity, when that integration is set up."""
    return next(iter(_registered(hass, "stt", _CLOUD_STT)), None)


def _tts(
    hass: HomeAssistant, gemini: ConfigEntry, choice: str, language: str
) -> tuple[str | None, str, str | None]:
    """Engine, language and voice of the choice: Piper, then Translate, then Gemini."""
    if choice == "fast":
        if local := local_tts(hass, language):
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
            return fast, language, None  # Google Translate takes "vi"/"en".
    return _entity(hass, "tts", _subentry(gemini, "tts")), LANGUAGES[language], None


def _picked(
    hass: HomeAssistant, voice: dict[str, Any], language: str
) -> tuple[str, str, str | None] | None:
    """The voice picked from the list while it is there; otherwise it is forgotten."""
    picked = voice.get(_PICKED)
    if picked and voice_readers.usable(hass, picked[0]):
        engine, tag, name = picked
        if re.split(r"[-_]", tag)[0].lower() == language:
            return engine, tag, name
        # The assistant speaks another language now: the same voice, where it can.
        reader = voice_readers.find(hass, f"{engine}|{name or ''}", language)
        if reader is not None:
            voice[_PICKED] = [engine, reader.language, name]
            return engine, reader.language, name
    voice.pop(_PICKED, None)
    return None


def _pick(
    hass: HomeAssistant,
    gemini: ConfigEntry,
    voice: dict[str, Any],
    reader_id: str,
) -> None:
    """Note the voice the user picked from the list."""
    voice.pop(_PICKED, None)
    voice["tts_mode"] = "fast"
    if reader_id == voice_readers.AUTO:
        return
    reader = voice_readers.find(hass, reader_id, voice["language"])
    if reader is None:
        raise _fail("voice_reader_gone")
    if reader.engine == _entity(hass, "tts", _subentry(gemini, "tts")):
        voice |= {"tts_mode": "natural", "tts_voice": reader.voice}
    else:
        voice[_PICKED] = [reader.engine, reader.language, reader.voice]


def spoken(hass: HomeAssistant, entry: LumioConfigEntry) -> str:
    """The language of the assistant of this panel."""
    return entry.data.get(VOICE, {}).get("language") or (
        "vi" if hass.config.language.startswith("vi") else "en"
    )


def quickest(hass: HomeAssistant, entry: LumioConfigEntry) -> tuple[str, str]:
    """Id and name of the voice Lumio takes when it is left to choose."""
    gemini = _gemini(hass, entry.data.get(VOICE, {}))
    if gemini is None:
        return "", ""
    language = spoken(hass, entry)
    engine, _, name = _tts(hass, gemini, "fast", language)
    return voice_readers.named(hass, engine, name, language)


def engines(hass: HomeAssistant, entry: LumioConfigEntry) -> set[str]:
    """The reading engine of this assistant now, and the one of its own Google key."""
    voice = entry.data.get(VOICE, {})
    gemini = _gemini(hass, voice)
    pipeline = _pipeline(hass, voice.get("pipeline_id"))
    own = _entity(hass, "tts", _subentry(gemini, "tts")) if gemini else None
    return {e for e in (own, pipeline and pipeline.tts_engine) if e}


def _reader_now(
    hass: HomeAssistant, voice: Mapping[str, Any], pipeline: Pipeline | None
) -> dict[str, str] | None:
    """What the pipeline reads with, whoever set it: here or on HA's Assist page."""
    if pipeline is None:
        return None
    reader_id, name = voice_readers.named(
        hass, pipeline.tts_engine, pipeline.tts_voice, voice.get("language") or "vi"
    )
    if (
        (voice.get("tts_mode") or voice.get("tts", "fast")) == "fast"
        and not voice.get(_PICKED)
        and _lumios_tts(hass, voice, pipeline)
    ):
        reader_id = voice_readers.AUTO
    return {"id": reader_id, "name": name}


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
    if not _lumios_tts(hass, voice, pipeline):
        return
    if (picked := voice.get(_PICKED)) and voice_readers.usable(hass, picked[0]):
        return
    engine = er.async_get(hass).async_get(pipeline.tts_engine or "")
    language = voice["language"]
    found: tuple[str | None, str, str | None] | None = None
    # Its integration was removed, or a picked one turned off; one loading is known.
    if engine is None or picked:
        found = _tts(hass, gemini, choice, language)
    elif engine.platform != _WYOMING:
        found = local_tts(hass, language)
    if found is None or found[0] is None:
        return
    settings: dict[str, Any] = {
        "tts_engine": found[0],
        "tts_language": found[1],
        "tts_voice": found[2],
    }
    await _assist().async_update_pipeline(hass, pipeline, **settings)
    voice = {**entry.data[VOICE], _TTS_WRITTEN: list(settings.values())}
    voice.pop(_PICKED, None)
    hass.config_entries.async_update_entry(entry, data={**entry.data, VOICE: voice})


async def async_refresh_wake(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """Give a wake word that is turned on the engine that was added later (H-343)."""
    voice = entry.data.get(VOICE, {})
    if not await async_wake_words(hass, voice):  # none, or none that is running
        return
    wake = wake_word_settings(voice)
    pipeline = _pipeline(hass, voice.get("pipeline_id"))
    if not wake["enabled"] or pipeline is None or pipeline.wake_word_entity:
        return
    await _assist().async_update_pipeline(
        hass, pipeline, **await _wake_pipeline(hass, voice)
    )
    # The panel stopped trying at `wake_word_not_configured` until settings change.
    await async_push(hass, entry)


async def async_refresh_engines(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """Use a voice and a wake word engine that came after the assistant was saved."""
    await async_refresh_tts(hass, entry)
    await async_refresh_wake(hass, entry)


_TRY_TIMEOUT = 25
_TRY = {
    "vi": "Chào bạn. Hãy giới thiệu mình bằng một câu ngắn.",
    "en": "Hello. Introduce yourself in one short sentence.",
}


async def async_try(hass: HomeAssistant, entry: LumioConfigEntry) -> str:
    """One question to the assistant, its answer from the panel's own speaker."""
    status = async_status(hass, entry)
    pipeline = _pipeline(hass, status["pipeline_id"])
    speaker = er.async_get(hass).async_get_entity_id(
        "media_player", DOMAIN, f"{entry.unique_id}_speaker"
    )
    if pipeline is None or not status["conversation_agent"]:
        raise _fail("voice_test_no_answer")
    try:
        conversation = import_module("homeassistant.components.conversation")
        async with asyncio.timeout(_TRY_TIMEOUT):
            result = await conversation.async_converse(
                hass,
                _TRY[status["language"]],
                None,
                Context(),
                language=status["language"],
                agent_id=status["conversation_agent"],
            )
        answer = result.response.speech["plain"]["speech"].strip()
        failed = result.response.error_code is not None
    except Exception:  # noqa: BLE001 -- whatever Google or the agent answers
        _LOGGER.debug("The assistant did not answer the test", exc_info=True)
        raise _fail("voice_test_no_answer") from None
    if failed or not answer:
        raise _fail("voice_test_no_answer")
    try:
        tts = import_module("homeassistant.components.tts")
        media_id = tts.generate_media_source_id(
            hass,
            answer,
            engine=pipeline.tts_engine,
            language=pipeline.tts_language,
            options={"voice": pipeline.tts_voice} if pipeline.tts_voice else None,
        )
        async with asyncio.timeout(_TRY_TIMEOUT):
            await hass.services.async_call(
                "media_player",
                "play_media",
                {
                    "entity_id": speaker,
                    "media_content_id": media_id,
                    "media_content_type": "music",
                    "announce": True,
                },
                blocking=True,
            )
    except Exception:  # noqa: BLE001 -- the engine, the panel or its speaker
        _LOGGER.debug("The panel did not play the test", exc_info=True)
        raise _fail("voice_test_no_sound") from None
    return answer


def _pipeline_tts(pipeline: Pipeline) -> list[str | None]:
    return [getattr(pipeline, key) for key in _TTS_FIELDS]


def _lumios_tts(
    hass: HomeAssistant, voice: Mapping[str, Any], pipeline: Pipeline
) -> bool:
    """Whether the pipeline still has the reading voice Lumio wrote last."""
    if (written := voice.get(_TTS_WRITTEN)) is not None:
        return bool(written == _pipeline_tts(pipeline))
    # Up to 0.5.19 nothing was noted: only the two fallbacks can be Lumio's.
    engine = er.async_get(hass).async_get(pipeline.tts_engine or "")
    return (
        engine is not None
        and engine.platform in (_FAST_TTS, GEMINI)
        and not pipeline.tts_voice
    )


def _lumios_stt(
    hass: HomeAssistant, voice: Mapping[str, Any], pipeline: Pipeline
) -> bool:
    if (written := voice.get(_STT_WRITTEN)) is not None:
        return bool(written == [getattr(pipeline, key) for key in _STT_FIELDS])
    # Up to 0.6.0 nothing was noted: Lumio only ever wrote one of these two.
    engine = er.async_get(hass).async_get(pipeline.stt_engine or "")
    return engine is None or engine.platform in (GEMINI, _CLOUD_STT)


def _users_engines(
    hass: HomeAssistant,
    pipeline: Pipeline,
    stored: Mapping[str, Any],
    voice: Mapping[str, Any],
    *,
    reader: bool,
) -> dict[str, Any]:
    """What the user picked for this pipeline on Home Assistant's own Assist page.

    It stays when Lumio saves something else. Changing the setting in Lumio that picks
    the same thing, or removing the engine, puts Lumio's choice back. reader: a voice
    was picked in Lumio just now.
    """

    stored = {**stored, "tts_mode": stored.get("tts_mode") or stored.get("tts", "fast")}

    def same(*keys: str) -> bool:
        return all(
            (stored.get(key) or None) == (voice.get(key) or None) for key in keys
        )

    def there(engine: str | None) -> bool:
        return engine is not None and (
            "." not in engine  # a provider that is no entity
            or er.async_get(hass).async_get(engine) is not None
            or hass.states.get(engine) is not None
        )

    kept: dict[str, Any] = {"prefer_local_intents": pipeline.prefer_local_intents}
    if (
        same("language", "cloud_stt")
        and there(pipeline.stt_engine)
        and not _lumios_stt(hass, stored, pipeline)
    ):
        kept |= {key: getattr(pipeline, key) for key in _STT_FIELDS}
    if (
        not reader
        and same("language", "tts_mode", "tts_voice", _PICKED)
        and there(pipeline.tts_engine)
        and not _lumios_tts(hass, stored, pipeline)
    ):
        kept |= {key: getattr(pipeline, key) for key in _TTS_FIELDS}
    return kept


@callback
def async_track_engines(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """Check the voice and the wake word engine after start, when a Wyoming service
    (Piper, openWakeWord) loads and when a voice is removed."""

    async def check() -> None:
        await async_refresh_engines(hass, entry)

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


def _one_at_a_time[**P, R](
    save: Callable[
        Concatenate[HomeAssistant, LumioConfigEntry, P], Coroutine[Any, Any, R]
    ],
) -> Callable[Concatenate[HomeAssistant, LumioConfigEntry, P], Coroutine[Any, Any, R]]:
    """A save reads what is stored, waits, then writes all of it back: two at once for a
    panel, such as two switches tapped there in a row, would lose the first one."""

    @wraps(save)
    async def wait(
        hass: HomeAssistant,
        entry: LumioConfigEntry,
        /,
        *args: P.args,
        **kwargs: P.kwargs,
    ) -> R:
        locks = hass.data.setdefault(_SAVING, {})
        async with locks.setdefault(entry.entry_id, asyncio.Lock()):
            return await save(hass, entry, *args, **kwargs)

    return wait


@_one_at_a_time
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
    reader: str | None = None,
    session: dict[str, Any] | None = None,
    wake_word: dict[str, Any] | None = None,
    offline_voice: str | None = None,
    cloud_stt: bool | None = None,
    live: dict[str, Any] | None = None,
    turn_on: bool = False,
) -> dict[str, Any]:
    """Apply panel or options-flow settings and return `async_status`.

    `reader` is an id from the list of voices (C-054). `tts_mode`, its PLAN-038 name
    `tts` and `tts_voice` are the older way to say it. An empty `tts_voice` or
    `offline_voice` clears it. `turn_on`: the user has just asked, in this very step,
    for the assistant on this panel; its own switches follow (C-045). So they do when a
    key is entered, on whichever page.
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
    if any(voice.get(key) != stored.get(key) for key in ("tts_mode", "tts_voice")):
        voice.pop(_PICKED, None)
    if cloud_stt is not None:
        voice["cloud_stt"] = cloud_stt
    # Only what differs, so that a later, better default reaches this panel too.
    voice["session"] = {
        key: value for key, value in merged.items() if value != VOICE_SESSION[key][3]
    }
    if live:
        voice["live"] = _merged_live(voice, live)
    wake = await _take_wake(hass, voice, wake_word)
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
    if reader:
        _pick(hass, gemini, voice, reader)
    reads: tuple[str | None, str, str | None] | None
    reads = _picked(hass, voice, language)
    if reads is None:
        engine, tts_language, voice_id = _tts(hass, gemini, voice["tts_mode"], language)
        if engine == _entity(hass, "tts", _subentry(gemini, "tts")):
            # A Gemini voice only means something to the Gemini engine.
            voice_id = voice.get("tts_voice")
        reads = engine, tts_language, voice_id
    settings: dict[str, Any] = {
        "conversation_engine": conversation,
        "conversation_language": language,
        "language": language,
        "name": f"{_PIPELINE_NAME}{voice['name']}",
        # Google Cloud STT only when chosen and still set up; else Gemini's.
        "stt_engine": (voice.get("cloud_stt") and cloud_stt_entity(hass))
        or _entity(hass, "stt", _subentry(gemini, "stt")),
        "stt_language": tag,
        **dict(zip(_TTS_FIELDS, reads, strict=True)),
        **await _wake_pipeline(hass, voice),
        "prefer_local_intents": True,
    }
    written = {key: settings[key] for key in (*_STT_FIELDS, *_TTS_FIELDS)}
    pipeline = _pipeline(hass, voice.get("pipeline_id"))
    if pipeline is not None:
        settings |= _users_engines(hass, pipeline, stored, voice, reader=bool(reader))
    else:
        pipeline = _left_pipeline(hass, entry, conversation)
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
    if turn_on or api_key:
        # A new id each time: the panel acts on it once, so what is switched off on the
        # panel afterwards stays off.
        voice[TURN_ON] = {"id": secrets.token_hex(8), "listen": wake["enabled"]}
    # What Lumio would have it, also where the user's own choice was kept.
    voice[_STT_WRITTEN] = [written[key] for key in _STT_FIELDS]
    voice[_TTS_WRITTEN] = [written[key] for key in _TTS_FIELDS]
    hass.config_entries.async_update_entry(entry, data={**entry.data, VOICE: voice})
    await async_push(hass, entry)
    await async_add_satellite(hass, entry)
    return async_status(hass, entry)


async def async_add_satellite(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """The entity of the assistant (C-066), from the moment the assistant is set up.

    Not one of the platforms every panel has: it brings in Home Assistant's voice
    pipeline, and a home where that does not load must still have its panel.
    """
    panel = entry.runtime_data
    if not entry.data.get(VOICE) or _SATELLITE in panel.platforms:
        return
    try:
        await hass.config_entries.async_forward_entry_setups(entry, [_SATELLITE])
    except ImportError, OperationNotAllowed:
        _LOGGER.debug("No entity for the assistant", exc_info=True)
        return
    panel.platforms = (*panel.platforms, _SATELLITE)


def _other_pipelines(hass: HomeAssistant, entry: LumioConfigEntry) -> set[str | None]:
    return {
        other.data.get(VOICE, {}).get("pipeline_id")
        for other in panel_entries(hass)
        if other.entry_id != entry.entry_id
    }


def _left_pipeline(
    hass: HomeAssistant, entry: LumioConfigEntry, conversation: str
) -> Pipeline | None:
    """The pipeline of a panel that is gone, for the same agent: paired again, a panel
    goes on with it and the list on Home Assistant's Assist page does not grow."""
    used = _other_pipelines(hass, entry)
    try:
        pipelines = _assist().async_get_pipelines(hass)
    except Exception:  # noqa: BLE001 -- Assist API drift: a new one is made then
        return None
    return next(
        (
            pipeline
            for pipeline in pipelines
            if pipeline.name.startswith(_PIPELINE_NAME)
            and pipeline.conversation_engine == conversation
            and pipeline.id not in used
        ),
        None,
    )


async def async_remove_pipeline(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """The panel is removed: so is the pipeline Lumio made for it.

    Not one that is Home Assistant's preferred pipeline, that another panel uses or that
    was renamed. The agent stays: it holds the rules for when the panel is paired again.
    """
    pipeline = _pipeline(hass, entry.data.get(VOICE, {}).get("pipeline_id"))
    if (
        pipeline is None
        or not pipeline.name.startswith(_PIPELINE_NAME)
        or pipeline.id in _other_pipelines(hass, entry)
    ):
        return
    try:
        # There is no public function for this. The same in HA 2026.9.4 and 2026.11.3.
        store = hass.data[_ASSIST].pipeline_store
        if store.async_get_preferred_item() != pipeline.id:
            await store.async_delete_item(pipeline.id)
    except Exception:  # noqa: BLE001 -- it then stays in the list, as it used to
        _LOGGER.debug("Could not remove a Lumio Assist pipeline", exc_info=True)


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


def _merged_live(voice: dict[str, Any], live: Mapping[str, Any]) -> dict[str, Any]:
    merged = {**live_settings(voice), **live}
    # Every place that turns it on says first what it means. The switch entity cannot,
    # and asks `agreed` before.
    merged["agreed"] = merged["agreed"] or merged["on"] is True
    if not valid_live(merged):
        raise _fail("invalid_args")
    return merged


async def async_set_live(
    hass: HomeAssistant, entry: LumioConfigEntry, live: Mapping[str, Any]
) -> dict[str, Any]:
    """Change only C-076, which the pipeline has no part in. A talk that is on ends."""
    voice = dict(entry.data.get(VOICE, {}))
    voice["live"] = merged = _merged_live(voice, live)
    if merged["on"] and not assistant_key(hass, voice):
        raise _fail("voice_no_key")
    hass.config_entries.async_update_entry(entry, data={**entry.data, VOICE: voice})
    await async_push(hass, entry)
    return async_status(hass, entry)


async def _take_wake(
    hass: HomeAssistant, voice: dict[str, Any], wake_word: dict[str, Any] | None
) -> dict[str, Any]:
    """Note the wake word: one of the list by its id, or a phrase as it was typed."""
    before = wake_word_settings(voice)
    voice["wake_word"] = wake = {**before, **(wake_word or {})}
    if not valid_wake_word(wake):
        raise _fail("invalid_args")
    said = wake["id"]
    words = dict(await async_wake_words(hass)) if said != before["id"] else {}
    if said is None or said == before["id"] or said in words:
        return wake
    typed = _typed(said)
    if same := next((w for w, name in words.items() if _typed(name) == typed), None):
        wake["id"] = same
    elif typing_engine(hass):
        if re.fullmatch(_LONG_ENOUGH, typed) is None:
            raise _fail("voice_wake_short")
        wake["id"] = typed
        name = " ".join(said.split())
        voice[_PHRASE] = {"id": typed, "name": name[:1].upper() + name[1:]}
    elif re.search(r"[^\w.-]", said):  # not an id, and there is nothing that takes it
        raise _fail("voice_wake_typed")
    return wake


def wake_word_settings(voice: dict[str, Any]) -> dict[str, Any]:
    """C-007 wake word choice; off until the user turns it on."""
    return {"enabled": False, "id": None, **(voice.get("wake_word") or {})}


@callback
def wake_engine(hass: HomeAssistant) -> str | None:
    """The engine Assist uses for wake words, None when there is none."""
    try:
        module = import_module("homeassistant.components.wake_word")
        engine: str | None = module.async_default_entity(hass)
    except Exception:  # noqa: BLE001 -- no engine installed
        return None
    return engine


async def _wake_lists(hass: HomeAssistant) -> dict[str, list[tuple[str, str]]]:
    """(id, name) of the words of every engine, Home Assistant's default one first."""
    lists: dict[str, list[tuple[str, str]]] = {}
    try:
        wake_word = import_module("homeassistant.components.wake_word")
        engines = dict.fromkeys(
            (
                wake_word.async_default_entity(hass),
                *sorted(hass.states.async_entity_ids("wake_word")),
            )
        )
    except Exception:  # noqa: BLE001 -- no engine installed
        return {}
    for engine in filter(None, engines):
        try:
            entity = wake_word.async_get_wake_word_detection_entity(hass, engine)
            words = await entity.get_supported_wake_words() if entity else []
            lists[engine] = [(w.id, phrase(w.name)) for w in words]
        except Exception:  # noqa: BLE001 -- the other engines still have theirs
            _LOGGER.debug("No words from %s", engine, exc_info=True)
    return {engine: words for engine, words in lists.items() if words}


@callback
def typing_engine(hass: HomeAssistant) -> str | None:
    """The engine that listens for whatever is typed, where there is one: Alkove."""
    try:
        wake_word = import_module("homeassistant.components.wake_word")
        return next(
            (
                engine
                for engine in sorted(hass.states.async_entity_ids("wake_word"))
                if (
                    entity := wake_word.async_get_wake_word_detection_entity(
                        hass, engine
                    )
                )
                and entity.name == _TYPING
            ),
            None,
        )
    except Exception:  # noqa: BLE001 -- no engine installed
        return None


def _typed(text: str) -> str:
    """What a typed phrase is called at the engine: `xin_chao_lumio`. It reads English
    letters, so the marks of Vietnamese go."""
    bare = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return "_".join(re.findall("[a-z0-9]+", re.sub("[\u0300-\u036f]", "", bare)))


@callback
def _phrase_of(hass: HomeAssistant, voice: Mapping[str, Any]) -> dict[str, str]:
    """{id: name} of the phrase typed for this panel, while there is who hears it."""
    typed = voice.get(_PHRASE)
    if not typed or typing_engine(hass) is None:
        return {}
    return {typed["id"]: typed["name"]}


async def _wake_pipeline(
    hass: HomeAssistant, voice: Mapping[str, Any]
) -> dict[str, Any]:
    """Pipeline wake word fields: the engine that has this word, else the default one.

    Without a chosen word the id stays None: HA then uses the engine's own default.
    """
    wake = wake_word_settings(voice)
    if not wake["enabled"]:
        return {"wake_word_entity": None, "wake_word_id": None}
    lists = await _wake_lists(hass)
    entity = next((e for e, words in lists.items() if wake["id"] in dict(words)), None)
    if entity is None and wake["id"] in _phrase_of(hass, voice):
        entity = typing_engine(hass)
    entity = entity or wake_engine(hass)
    return {
        "wake_word_entity": entity,
        "wake_word_id": wake["id"] if entity else None,
    }


async def async_wake_words(
    hass: HomeAssistant, voice: Mapping[str, Any] | None = None
) -> list[tuple[str, str]]:
    """(id, name) of the words of all engines; empty when there is none. With the
    settings of a panel, first the phrase somebody typed for it."""
    words = _phrase_of(hass, voice or {})
    for found in (await _wake_lists(hass)).values():
        words |= {word: name for word, name in found if word not in words}
    return list(words.items())


async def async_wake_list(
    hass: HomeAssistant, voice: Mapping[str, Any]
) -> list[dict[str, str]]:
    """The phrases to choose from, as the panel gets them."""
    return [
        {"id": word, "name": name} for word, name in await async_wake_words(hass, voice)
    ][:MAX_WAKE_WORDS]


def phrase(name: str) -> str:
    """What to say for a wake word: "Okay Nabu" for `okay_nabu` or `ok_nabu_v0.1`."""
    said = re.sub(r"[ _]v\d[\d.]*$", "", name).replace("_", " ").strip().title()
    return re.sub("^Ok ", "Okay ", said)


# Defaults up to 0.6.0, changed since.
_OLD_SESSION = {"follow_up_window_s": 6, "max_turns": 5}


def live_settings(voice: Mapping[str, Any]) -> dict[str, Any]:
    """C-076, Gemini Live: off until somebody turns it on; no voice: `live_voice`."""
    return {"on": False, "voice": None, "agreed": False, **(voice.get("live") or {})}


def live_voice(
    hass: HomeAssistant, voice: Mapping[str, Any], *, own: bool = True
) -> str:
    """Who speaks in Gemini Live: the voice picked for it, else the one nearest to what
    the assistant reads with, so that one choice does for both."""
    if own and (picked := live_settings(voice)["voice"]):
        return str(picked)
    pipeline = _pipeline(hass, voice.get("pipeline_id"))
    if pipeline is None:
        return voice_readers.STAR
    language = voice.get("language") or "vi"
    reader_id, _name = voice_readers.named(
        hass, pipeline.tts_engine, pipeline.tts_voice, language
    )
    return voice_readers.nearest(voice_readers.find(hass, reader_id, language))


def session_settings(voice: dict[str, Any]) -> dict[str, Any]:
    """Stored session settings over the PLAN-039 defaults."""
    stored = voice.get("session") or {}
    if stored.keys() == VOICE_SESSION.keys():
        # Up to 0.6.0 every key was stored, chosen by the user or not.
        stored = {k: v for k, v in stored.items() if _OLD_SESSION.get(k) != v}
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
        # The panel's page shows and edits these same values (C-006).
        **{
            key: status[key]
            for key in ("name", "rules", "language", "reader")
            if status[key]
        },
        "wake_words": await async_wake_list(hass, entry.data.get(VOICE, {})),
    }
    if CAP_LIVE in client.hello.caps:
        args["live"] = status["live"]
    asked = entry.data.get(VOICE, {}).get(TURN_ON)
    if asked and status["configured"] and CAP_VOICE_TURN_ON in client.hello.caps:
        args[TURN_ON] = asked
    try:
        await client.command("voice_config", args)
    except LinkCommandError as err:
        _LOGGER.debug("Panel did not take voice_config: %s", err.code)


_EMPTY_STATUS = dict.fromkeys(
    (
        "name",
        "rules",
        "language",
        "tts",
        "tts_mode",
        "tts_voice",
        "reader",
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
            "live": live_settings({}),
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
        "reader": _reader_now(hass, voice, pipeline),
        "offline_voice": voice.get("offline_voice"),
        "cloud_stt": bool(voice.get("cloud_stt")),
        "session": session_settings(voice),
        "live": live_settings(voice),
        "wake_word": {
            **wake_word_settings(voice),
            "entity": getattr(pipeline, "wake_word_entity", None),
        },
        "key_hint": key_hint(gemini),
        "pipeline_id": pipeline_id,
        "conversation_agent": _entity(hass, "conversation", agent),
    }


_RUN_TIMEOUT = 300
# H-353: Google sometimes never answers a listening request; a second one does.
_STT_AGAIN = 3.0
_ANY_MODEL = "models/gemini-flash-latest"  # only asked for, to reach Google
_EARLY_TRIES = 3  # requests before the end of one sentence, for one with many pauses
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


async def _transcribe(  # noqa: PLR0912, PLR0915 -- one sentence, all its requests
    process: Callable[..., Coroutine[Any, Any, SpeechResult]],
    metadata: SpeechMetadata,
    stream: AsyncIterable[bytes],
) -> SpeechResult:
    """Send the sentence to Gemini as soon as it seems over, and again when it is slow.

    The first text of the whole sentence wins. HA sees one call and one result, so what
    was said is carried out once.
    """
    run = voice_guard.current_run()
    if run is None or not run.active:
        return await process(metadata, stream)
    stt = import_module("homeassistant.components.stt")
    audio = bytearray()
    every: list[asyncio.Task[SpeechResult | None]] = []
    sent: dict[int, asyncio.Task[SpeechResult | None]] = {}  # with the whole sentence

    async def attempt(number: int, sound: bytes) -> SpeechResult | None:
        async def whole() -> AsyncIterator[bytes]:
            yield sound

        _ATTEMPT.set(number)
        try:
            return await process(metadata, whole())
        except Exception as err:  # noqa: BLE001 -- a TimeoutError would end HA's run
            _LOGGER.warning("Gemini speech-to-text failed: %s", type(err).__name__)
            return None

    def send() -> float:
        run.stt_tries += 1
        task = asyncio.create_task(attempt(run.stt_tries, bytes(audio)))
        sent[run.stt_tries] = task
        every.append(task)
        return time.monotonic()

    def drop() -> None:
        for task in sent.values():
            task.cancel()
        sent.clear()

    def text(number: int) -> SpeechResult | None:
        task = sent[number]
        result = task.result() if task.done() and not task.cancelled() else None
        if result is None or result.result != stt.SpeechResultState.SUCCESS:
            return None
        return result if (result.text or "").strip() else None

    def quota_left() -> bool:
        return time.monotonic() - _QUOTA_WATCH.refused_at >= _QUOTA_PAUSE

    try:
        listener = open_pause()
        pause, begin = 0, 0.0
        async for chunk in stream:
            audio += chunk
            heard = listener.hear(chunk) if listener else 0
            if heard == pause:
                continue
            drop()  # The sentence goes on, or it went on and stopped again.
            pause = heard
            if 0 < pause <= _EARLY_TRIES and quota_left():
                begin = send()
        end = time.monotonic()
        early = next(iter(sent), 0)
        failed = early and sent[early].done() and not text(early)
        if failed and early not in run.stt_refused:  # a 429 would come again
            drop()
        if not sent:
            early, begin = 0, send()

        # The first one stays: a slow but working network needs its answer.
        _, pending = await asyncio.wait(
            sent.values(), timeout=max(0, begin + _STT_AGAIN - time.monotonic())
        )
        if pending and quota_left():
            _LOGGER.warning(
                "No text from Gemini after %s s, sending the %s bytes once more",
                _STT_AGAIN,
                len(audio),
            )
            send()
            pending.add(every[-1])
        while True:
            for number in sent:
                if result := text(number):
                    run.stt_winner = number
                    run.stt_early = end - begin if number == early else 0
                    run.quota = False  # only the other request was refused
                    return result
            if not pending:
                nothing = stt.SpeechResult(None, stt.SpeechResultState.ERROR)
                results = [task.result() for task in sent.values()]
                return next(filter(None, results), nothing)
            _, pending = await asyncio.wait(
                pending, return_when=asyncio.FIRST_COMPLETED
            )
    finally:
        for task in every:
            task.cancel()
        await asyncio.gather(*every, return_exceptions=True)


async def _reach_google(hass: HomeAssistant, voice: dict[str, Any]) -> None:
    """Open the connection to Google while the user still speaks.

    Its client closes it 15 s after a turn, so without this every first sentence waits
    for a new one.
    """
    client: Any = getattr(_gemini(hass, voice), "runtime_data", None)
    with suppress(Exception):  # the connection counts, not what it answers
        await client.aio.models.get(
            model=_ANY_MODEL, config={"http_options": {"timeout": 5000}}
        )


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


def run_entry(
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
        (e for e in panel_entries(hass) if e.data.get("panel_user_id") == user.id),
        None,
    )


def _failed_answer(kind: str, data: Any) -> bool:
    return (
        kind == "intent-end"
        and data["intent_output"]["response"]["response_type"] == "error"
    )


@callback
def _tell_satellite(
    hass: HomeAssistant, entry: LumioConfigEntry, event: PipelineEvent | None
) -> None:
    """C-066: the entity only follows, and what goes wrong there stays there."""
    if satellite := hass.data.get(SATELLITES, {}).get(entry.entry_id):
        try:
            satellite.async_follow(event)
        except Exception:  # noqa: BLE001
            _LOGGER.debug("The assistant entity missed an event", exc_info=True)


@callback
def show_assistant(hass: HomeAssistant, entry: LumioConfigEntry, state: str) -> None:
    """C-066 in a conversation of live.py, which has no pipeline to follow."""
    if satellite := hass.data.get(SATELLITES, {}).get(entry.entry_id):
        satellite.async_show(state)


@websocket_command(
    {
        vol.Required("type"): "lumio_panel/voice_run",
        vol.Optional("conversation_id"): vol.Any(str, None),
        vol.Optional("device_id"): str,
        vol.Optional("sample_rate", default=16000): 16000,
        vol.Optional("start_stage", default="stt"): vol.In(("stt", "wake_word")),
        vol.Optional("end_stage", default="tts"): vol.In(("wake_word", "tts")),
        vol.Optional("timeout", default=_RUN_TIMEOUT): vol.All(
            vol.Coerce(float), vol.Range(min=1, max=3600)
        ),
    }
)
@async_response
async def websocket_voice_run(  # noqa: PLR0912, PLR0915 -- one turn, start to end
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """`assist_pipeline/run` (stt → tts) on the Lumio pipeline with its own
    end-of-speech silence (C-006b). Events are the same; PCM 16 kHz binary.

    With `end_stage: wake_word` it only waits to be called (C-076): the panel then has
    `run-end`, and goes on live with the microphone as it is.
    """
    try:
        entry = run_entry(hass, connection.user, msg)
    except HomeAssistantError:
        entry = None
    voice = entry.data.get(VOICE, {}) if entry else {}
    pipeline = _pipeline(hass, voice.get("pipeline_id"))
    if entry is None or pipeline is None:
        connection.send_error(msg["id"], "not_configured", "Lumio voice is not set up")
        return
    wake = msg["start_stage"] == "wake_word"
    only_wake = wake and msg["end_stage"] == "wake_word"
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
    def reach_google() -> None:
        entry.async_create_background_task(
            hass, _reach_google(hass, voice), "Lumio voice connection"
        )

    @callback
    def on_event(event: PipelineEvent) -> None:
        if limit.expired():
            return  # HA's run-end would look like a finished turn to the panel.
        kind = str(event.type)
        if only_wake and kind == "stt-start":
            # Home Assistant knows no end here. By now it has made sure that no other
            # device was called with the same words.
            task.cancel()
            connection.send_event(msg["id"], {"type": "run-end", "data": None})
            return
        _tell_satellite(hass, entry, event)
        if kind == "stt-vad-end":
            listened()
        elif kind == "intent-end" or (
            kind == "intent-progress" and (event.data or {}).get("tts_start_streaming")
        ):
            limit.reschedule(end)  # The answer is there: never cut it while it speaks.
        elif kind == "wake_word-end" and not only_wake:
            reach_google()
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
        if kind == "intent-end" and run.call:
            # C-059: only this connection hears it, and the panel itself calls.
            connection.send_event(msg["id"], {"type": "lumio-call", "data": run.call})
            run.call = None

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
    satellite = hass.data.get(SATELLITES, {}).get(entry.entry_id)
    context = connection.context(msg)
    # C-038: whatever this turn starts may not open a door unless allowed.
    run = voice_guard.async_start_run(hass, entry, context)
    connection.send_result(msg["id"])
    _hedge_stt(hass, getattr(pipeline, "stt_engine", None))
    if not wake:
        reach_google()
    # In the background: a panel waits for its wake word without end, and Home Assistant
    # ends its own start only when every other task is done.
    task = hass.async_create_background_task(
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
            satellite_id=satellite.entity_id if satellite else None,
            audio_settings=assist.AudioSettings(silence_seconds=silence),
            start_stage=assist.PipelineStage(msg["start_stage"]),
            # Listen until the wake word; the panel restarts after each run.
            wake_word_settings=assist.WakeWordSettings(timeout=None) if wake else None,
        ),
        "Lumio voice run",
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
        _tell_satellite(hass, entry, None)
        if not wake or "stt-vad-end" in turn:  # else it only waited to be called
            turn["ended"] = round(hass.loop.time() - begin, 2)
            if run.stt_tries:
                turn["stt_tries"] = run.stt_tries
            if run.stt_winner:
                turn["stt_winner"] = run.stt_winner
            if run.stt_early:
                turn["stt_early"] = round(run.stt_early, 2)
            if run.stt_refused:
                turn["stt_refused"] = sorted(run.stt_refused)
            async_turns(hass, entry.entry_id).append({"result": "ok"} | turn)


@callback
def async_register_websocket(hass: HomeAssistant) -> None:
    # Loggers take the same handler once, however often this runs.
    logging.getLogger(f"homeassistant.components.{GEMINI}").addHandler(_QUOTA_WATCH)
    websocket_api.async_register_command(hass, websocket_voice_run)
    voice_readers.async_register_websocket(hass)
