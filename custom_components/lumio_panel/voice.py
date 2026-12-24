# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Lumio voice assistant: a Gemini agent and an Assist pipeline (PLAN-038).

The Google AI Studio key lives only in the Google Gemini config entry. Lumio keeps
the assistant name, rules and the ids it created. Nothing here logs the key.
A Gemini entry the user made is only ever read; Lumio changes the one it created.
"""

import asyncio
import logging
from collections.abc import AsyncIterator, Mapping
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
    SOURCE_REAUTH,
    SOURCE_USER,
    ConfigEntry,
    ConfigEntryState,
    ConfigSubentry,
)
from homeassistant.core import Context, HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import language as language_util

from .client import LinkCommandError
from .const import DOMAIN
from .manifest_store import valid_offline_voice
from .protocol import VOICE_SESSION, valid_voice_session, valid_wake_word

if TYPE_CHECKING:
    from homeassistant.components.assist_pipeline.pipeline import (
        Pipeline,
        PipelineEvent,
    )

    from .coordinator import LumioConfigEntry

_LOGGER = logging.getLogger(__name__)
GEMINI = "google_generative_ai_conversation"
VOICE = "voice"  # Lumio entry data: name, rules, language, ids created by Lumio.
_USERS_AGENT = "users_agent"  # in VOICE: the agent is the user's, never changed
LANGUAGES = {"vi": "vi-VN", "en": "en-US"}
TTS_CHOICES = ("fast", "natural")
# Measured on HA 2026.11.3 (Leader, 29/11): Gemini TTS 3.5-4.6 s per sentence,
# Google Translate 0.2-0.8 s. Fast is the default.
_FAST_TTS = "google_translate"
# PLAN-075 b3: a local Wyoming TTS (Piper) speaks first when it has the language;
# wyoming-piper >= 2.0.0 (or 1.6.0 with --streaming) streams sentence by sentence.
_LOCAL_TTS = "wyoming"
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
    for entity_id in _registered(hass, "tts", _LOCAL_TTS):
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
            raise _fail("invalid_settings")
        voice["offline_voice"] = offline_voice or None

    gemini = await _gemini_with_key(hass, voice, api_key)
    voice["gemini_entry_id"] = gemini.entry_id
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
        "recommended": True,
        "thinking_level": "minimal",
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
    """Pipeline wake word fields: the default wake_word engine (openWakeWord)."""
    entity: str | None = None
    if wake["enabled"] and wake["id"]:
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
        "wake_word": {k: status["wake_word"][k] for k in ("enabled", "id")},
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


def _run_entry(
    hass: HomeAssistant, user: User, msg: dict[str, Any]
) -> LumioConfigEntry | None:
    """The panel's own entry, or the one an admin names by device id."""
    if "device_id" in msg and user.is_admin:
        services = import_module(".services", __package__)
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
async def websocket_voice_run(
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
    if pipeline is None:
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

    async def stt_stream() -> AsyncIterator[bytes]:
        while chunk := await queue.get():
            yield chunk

    handler_id, unregister = connection.async_register_binary_handler(
        lambda _hass, _conn, data: queue.put_nowait(data)
    )

    @callback
    def on_event(event: PipelineEvent) -> None:
        if str(event.type) == "run-start" and isinstance(event.data, dict):
            # Same place the panel reads it from assist_pipeline/run.
            event.data.setdefault("runner_data", {}).update(
                stt_binary_handler_id=handler_id, timeout=msg["timeout"]
            )
        connection.send_event(msg["id"], event)

    silence = session_settings(voice)["end_silence_ms"] / 1000
    # BUG-1205-179: HA's "tắt hết đèn" uses the room of the device that heard it;
    # without the panel's device HA has no room and the sentence goes to the LLM.
    device = (
        dr.async_get(hass).async_get_device_by_identifier(
            (DOMAIN, entry.unique_id), entry.entry_id
        )
        if entry and entry.unique_id
        else None
    )
    connection.send_result(msg["id"])
    task = hass.async_create_task(
        assist.async_pipeline_from_audio_stream(
            hass,
            context=connection.context(msg),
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
        )
    )
    connection.subscriptions[msg["id"]] = task.cancel
    try:
        async with asyncio.timeout(msg["timeout"]):
            await task
    except TimeoutError:
        connection.send_event(msg["id"], {"type": "error", "data": {"code": "timeout"}})
    except asyncio.CancelledError:
        pass  # The panel unsubscribed.
    except Exception:  # noqa: BLE001 -- report instead of dropping the socket
        _LOGGER.exception("Lumio voice run failed")
        connection.send_event(
            msg["id"], {"type": "error", "data": {"code": "voice_run_failed"}}
        )
    finally:
        unregister()


@callback
def async_register_websocket(hass: HomeAssistant) -> None:

    websocket_api.async_register_command(hass, websocket_voice_run)
