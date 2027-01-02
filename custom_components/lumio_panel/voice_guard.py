# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Opening locks, doors, gates and roller doors by voice (PLAN-101 V9, C-038).

Off until an HA admin turns it on for a panel and picks the devices. Closing and
locking always work. A gate that opens with a switch, button, scene, script or
automation counts once an admin marks it as a door for that panel (H-347).

HA has no veto for a service call, so the services that can open something are
registered again around HA's own, with public `hass.services` calls only: Assist
sentences, LLM tools, scripts, scenes and automations all end there, whatever words
or names led to it. Calls that are not voice go straight on to HA's own.
"""

import hashlib
import json
from contextvars import ContextVar
from dataclasses import dataclass, field
from importlib import import_module
from typing import TYPE_CHECKING, Any
from weakref import WeakSet

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.homeassistant import async_should_expose
from homeassistant.components.websocket_api.connection import ActiveConnection
from homeassistant.components.websocket_api.decorators import (
    require_admin,
    websocket_command,
)
from homeassistant.const import (
    ATTR_DEVICE_CLASS,
    ATTR_ENTITY_ID,
    ATTR_GROUP_ENTITIES,
    ENTITY_MATCH_ALL,
    EVENT_SERVICE_REGISTERED,
)
from homeassistant.core import (
    Context,
    CoreState,
    Event,
    HassJobType,
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    callback,
)
from homeassistant.core_config import DATA_CUSTOMIZE
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import chat_session
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.service import async_extract_entity_ids
from homeassistant.util.limited_size_dict import LimitedSizeDict

from .const import DOMAIN
from .credentials import is_panel_account
from .entries import panel_entries

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from homeassistant.config_entries import ConfigEntry

# In entry.data: {"enabled": bool, "entities": [ref], "marked": [ref]}, a ref being the
# registry id, or the entity id without one. The registry id keeps the choice on the
# same lock when entity ids are swapped. "replaced": True as well after the panel was
# swapped, which turned it off, until an admin turns it on or says to leave it off.
VOICE_UNLOCK = "voice_unlock"
_DATA = f"{DOMAIN}_voice_guard"
_OPENING = {
    "lock": frozenset({"unlock", "open"}),
    "cover": frozenset(
        {
            "open_cover",
            "set_cover_position",
            "toggle",
            "open_cover_tilt",
            "set_cover_tilt_position",
            "toggle_cover_tilt",
        }
    ),
    "automation": frozenset({"trigger"}),
    "button": frozenset({"press"}),
    "input_boolean": frozenset({"turn_on", "toggle"}),
    "input_button": frozenset({"press"}),
    "scene": frozenset({"turn_on"}),
    "script": frozenset({"turn_on", "toggle"}),  # and script.<name>, see _is_own
    "switch": frozenset({"turn_on", "toggle"}),
}
_DOORS = ("lock", "cover")
# These open something only when an admin marked them as a door.
_MARK_DOMAINS = sorted(_OPENING.keys() - set(_DOORS))
# Everything else is a way in, also a cover that does not say what it is.
_HARMLESS_COVERS = frozenset({"awning", "blind", "curtain", "damper", "shade"})
_POSITIONS = (
    ("position", "current_position"),
    ("tilt_position", "current_tilt_position"),
)
_AUTOMATION_TRIGGERED = "automation_triggered"
# shortcut: only this many voice turns and the automations they started are
# remembered; raise it if a script waits through more turns before it opens.
_REMEMBERED = 1000
# Another door of the same sentence may have opened: do not say that nothing did.
_REFUSED = {
    "vi": "Có khóa, cửa hoặc cổng tôi không được mở bằng giọng nói. "
    "Muốn mở, hãy chạm trên màn hình.",
    "en": "There is a lock, door or gate I may not open by voice. "
    "To open it, please touch the screen.",
}
# The assistant may open the doors of a refused group one by one.
_OPENED_TOO = {
    "vi": "Có cửa đã mở. Có lệnh mở khác tôi không được làm bằng giọng nói, "
    "hãy xem trên màn hình.",
    "en": "A door has opened. Another opening is not allowed by voice. "
    "Please check the screen.",
}
# They open nothing themselves: the calls they make are checked, and count.
_RELAYS = frozenset({"script", "automation", "scene"})


@dataclass(eq=False, slots=True)
class VoiceRun:
    """One voice turn of a panel."""

    entry_id: str
    active: bool = True
    refused: bool = False
    opened: bool = False
    tts_token: str | None = None
    quota: bool = False  # Google refused a request of this turn: 429
    stt_tries: int = 0  # H-353, for the diagnostics: requests to Gemini's STT
    stt_winner: int = 0  # and which of them gave the text
    stt_early: float = 0  # and how long before the end of the sentence that one left
    stt_refused: set[int] = field(default_factory=set)  # and which got a 429
    call: dict[str, Any] | None = None  # C-059: what the panel is to do after it


@dataclass(slots=True)
class _Guard:
    """Voice turns by context id, and the wrappers around HA's services."""

    runs: LimitedSizeDict[str, VoiceRun]
    wrappers: WeakSet[Callable[..., Any]]


_RUN: ContextVar[VoiceRun | None] = ContextVar("lumio_voice_run", default=None)


@callback
def async_start_run(
    hass: HomeAssistant, entry: ConfigEntry, context: Context
) -> VoiceRun:
    """Mark what this task starts, and later this context does, as voice.

    The caller sets `active` to False when the turn ends. Tasks started in it may
    live on, e.g. a device connection: what they do later is not voice. Late script
    steps still carry the context.
    """
    run = VoiceRun(entry.entry_id)
    hass.data[_DATA].runs[context.id] = run
    _RUN.set(run)
    return run


@callback
def current_run() -> VoiceRun | None:
    """The voice turn this code runs in."""
    return _RUN.get()


@callback
def _find_run(hass: HomeAssistant, context: Context) -> VoiceRun | None:
    """The voice turn behind a context, also through scripts and automations."""
    runs = hass.data[_DATA].runs
    run = _RUN.get()
    if run is None or not run.active:
        run = runs.get(context.id) or runs.get(context.parent_id)
    if run is None and context.user_id and chat_session.current_session.get():
        # The panel runs HA's own pipeline (`assist_pipeline/run`): its touches
        # have the same user, but no conversation around them.
        run = next(
            (
                VoiceRun(entry.entry_id, active=False)
                for entry in panel_entries(hass)
                if entry.data.get("panel_user_id") == context.user_id
            ),
            None,
        )
    if run is not None:
        runs[context.id] = run
    return run


async def _find_orphan(hass: HomeAssistant, context: Context) -> VoiceRun | None:
    """A panel being removed: HA drops its entry a moment before its token."""
    if not context.user_id or not chat_session.current_session.get():
        return None
    user = await hass.auth.async_get_user(context.user_id)
    # No entry, so nothing was chosen: it opens nothing.
    return VoiceRun("") if user is None or is_panel_account(user) else None


@callback
def _is_guarded(hass: HomeAssistant, entity_id: str) -> bool:
    domain = entity_id.partition(".")[0]
    if domain != "cover":
        return domain == "lock"
    # As HA itself: customize.yaml wins, and is not in the registry. The registry has
    # the type an admin just set, also while the cover is unavailable.
    customize = hass.data.get(DATA_CUSTOMIZE)
    custom = customize.get(entity_id) if customize else {}
    if ATTR_DEVICE_CLASS in custom:
        kind = custom[ATTR_DEVICE_CLASS]
    elif entry := er.async_get(hass).async_get(entity_id):
        kind = entry.device_class or entry.original_device_class
    else:
        state = hass.states.get(entity_id)
        kind = state.attributes.get(ATTR_DEVICE_CLASS) if state else None
    return kind not in _HARMLESS_COVERS


def _settings(entry: ConfigEntry | None) -> dict[str, Any]:
    """The saved choice; damaged data opens nothing.

    `marked` is None when nobody can tell what was marked: then everything counts.
    """
    saved = entry.data.get(VOICE_UNLOCK, {}) if entry else None
    if not isinstance(saved, dict):
        saved = {"marked": None}
    refs = {
        key: value
        if isinstance(value := saved.get(key, []), list)
        and all(isinstance(ref, str) for ref in value)
        else None
        for key in ("entities", "marked")
    }
    return {
        "enabled": saved.get("enabled") is True and None not in refs.values(),
        "entities": refs["entities"] or [],
        "marked": refs["marked"],
        **({"replaced": True} if saved.get("replaced") is True else {}),
    }


def _resolve(hass: HomeAssistant, refs: Iterable[str] | None) -> set[str]:
    registry = er.async_get(hass)
    found = (er.async_resolve_entity_id(registry, ref) for ref in refs or ())
    return {entity_id for entity_id in found if entity_id}


@callback
def _members(hass: HomeAssistant, entity_id: str) -> set[str]:
    """What a group moves, of its own kind: a helper, or one of Zigbee or MQTT."""
    domain, state = entity_id.partition(".")[0], hass.states.get(entity_id)
    if state is None:
        return set()
    values = [
        state.attributes.get(key) for key in (ATTR_ENTITY_ID, ATTR_GROUP_ENTITIES)
    ]
    return {
        member
        for value in values
        # Any integration may set these: take what is a list of names.
        if isinstance(value, (str, list, tuple, set, frozenset))
        for member in ([value] if isinstance(value, str) else value)
        # A scene has the attribute too, for what it sets one by one.
        if isinstance(member, str)
        and member != entity_id
        and member.startswith(f"{domain}.")
    }


def _with_members(hass: HomeAssistant, entity_ids: Iterable[str]) -> list[str]:
    """Also the groups in groups; the list grows while it is read."""
    found = list(entity_ids)
    for entity_id in found:
        found += _members(hass, entity_id) - set(found)
    return found


@callback
def _doors(
    hass: HomeAssistant, entity_id: str, marked: set[str], seen: tuple[str, ...] = ()
) -> set[str]:
    """The doors that open with an entity: itself, or those in the group that it is."""
    if entity_id in seen:
        return set()
    doors: set[str] = set()
    for member in _members(hass, entity_id):
        doors |= _doors(hass, member, marked, (*seen, entity_id))
    if not doors and (entity_id in marked or _is_guarded(hass, entity_id)):
        doors = {entity_id}
    return doors


def _allowed(hass: HomeAssistant, config: dict[str, Any]) -> set[str]:
    """The chosen devices, without the groups of two doors: those never open."""
    marked = _resolve(hass, config["marked"])
    return {
        entity_id
        for entity_id in _resolve(hass, config["entities"])
        if len(_doors(hass, entity_id, marked)) <= 1
    }


def _lost(hass: HomeAssistant, refs: Iterable[str] | None) -> list[str]:
    """The refs that are out of the registry for now."""
    return [ref for ref in refs or () if not _resolve(hass, [ref])]


def _rev(entry: ConfigEntry) -> str:
    """Another one whenever the saved choice is, also when it is damaged."""
    saved = json.dumps(entry.data.get(VOICE_UNLOCK, {}), sort_keys=True)
    return hashlib.sha256(saved.encode()).hexdigest()[:16]


def _refs(hass: HomeAssistant, entity_ids: Iterable[str]) -> list[str]:
    registry = er.async_get(hass)
    return [
        known.id if (known := registry.async_get(entity_id)) else entity_id
        for entity_id in sorted(entity_ids)
    ]


def _is_own(domain: str, name: str) -> bool:
    """The service `script.<name>` that each script has besides the shared ones."""
    return domain == "script" and name not in {
        *_OPENING["script"],
        "turn_off",
        "reload",
    }


async def _targets(call: ServiceCall) -> set[str]:
    """What the call acts on, with what is in the groups."""
    hass, domain = call.hass, call.domain
    if _is_own(domain, call.service):
        # Named after the script's unique id, whatever its entity is called now.
        # The data are the script's own variables, not a target.
        entity_id = er.async_get(hass).async_get_entity_id(domain, domain, call.service)
        return {entity_id or f"{domain}.{call.service}"}
    if call.data.get(ATTR_ENTITY_ID) == ENTITY_MATCH_ALL:
        # HA's own extraction drops "all".
        found = hass.states.async_entity_ids(domain)
    else:
        found = await async_extract_entity_ids(call)
    # A ZHA or MQTT group moves its members without a service call for each.
    return {
        entity_id
        for entity_id in _with_members(hass, found)
        if entity_id.startswith(f"{domain}.")
    }


@callback
def _closes(hass: HomeAssistant, entity_id: str, call: ServiceCall) -> bool:
    """A new position that is closed, or no further open than it is now."""
    state = hass.states.get(entity_id)
    # Many report the position only when they stop: until then it may be an old one.
    moving = state is not None and state.state in ("opening", "closing")
    for wanted, current in _POSITIONS:
        if wanted in call.data:
            now = state.attributes.get(current) if state else None
            return call.data[wanted] == 0 or (
                not moving and now is not None and call.data[wanted] <= now
            )
    return False


async def _check(call: ServiceCall, run: VoiceRun) -> bool:
    """Refuse the whole call when voice may not open one of its targets.

    Also when it would open more than one door at once, e.g. all of an area.
    True: the call itself opens a door.
    """
    hass = call.hass
    config = _settings(hass.config_entries.async_get_entry(run.entry_id))
    marked = _resolve(hass, config["marked"])
    doors = await _targets(call)
    if call.domain in _DOORS:
        doors = {
            entity_id
            for entity_id in doors
            if _is_guarded(hass, entity_id) and not _closes(hass, entity_id, call)
        }
    elif config["marked"] is not None:
        doors &= marked
    refused = doors
    # A group and the door in it are one door.
    moved = {door for each in doors for door in _doors(hass, each, marked)}
    if config["enabled"] and len(moved & doors) <= 1:
        refused = doors - _allowed(hass, config)
    if refused:
        run.refused = True
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="voice_unlock_refused",
            translation_placeholders={"entity": ", ".join(sorted(refused))},
        )
    return bool(doors) and call.domain not in _RELAYS


@callback
def _wrap(hass: HomeAssistant, domain: str, name: str) -> None:
    """Put the check in front of a registered opening service, once."""
    if name not in _OPENING.get(domain, ()) and not _is_own(domain, name):
        return
    wrappers = hass.data[_DATA].wrappers
    service = hass.services.async_services_for_domain(domain).get(name)
    if service is None or service.job.target in wrappers:
        return
    kind = service.job.job_type
    target: Any = service.job.target

    async def guarded(call: ServiceCall) -> ServiceResponse:
        run = _find_run(hass, call.context) or await _find_orphan(hass, call.context)
        opens = run is not None and await _check(call, run)
        # As HA runs a service itself: same task, same answer.
        response: ServiceResponse
        if kind is HassJobType.Coroutinefunction:
            response = await target(call)
        elif kind is HassJobType.Callback:
            response = target(call)
        else:
            response = await hass.async_add_executor_job(target, call)
        if run is not None and opens:
            run.opened = True
        return response

    wrappers.add(guarded)
    hass.services.async_register(
        domain,
        name,
        guarded,
        schema=service.schema,
        supports_response=service.supports_response,
        description_placeholders=service.description_placeholders,
    )


@callback
def async_setup(hass: HomeAssistant) -> None:
    """Guard the opening services, now and whenever HA registers them (again)."""
    hass.data[_DATA] = _Guard(LimitedSizeDict(size_limit=_REMEMBERED), WeakSet())

    @callback
    def registered(event: Event) -> None:
        _wrap(hass, event.data["domain"], event.data["service"])

    @callback
    def automation_started(event: Event) -> None:
        # Its context only knows its parent; note it so its own children are found.
        _find_run(hass, event.context)

    hass.bus.async_listen(EVENT_SERVICE_REGISTERED, registered)
    hass.bus.async_listen(_AUTOMATION_TRIGGERED, automation_started)
    for domain in _OPENING:
        for name in hass.services.async_services_for_domain(domain):
            _wrap(hass, domain, name)
    websocket_api.async_register_command(hass, websocket_get)
    websocket_api.async_register_command(hass, websocket_set)


def refusal(run: VoiceRun, language: str) -> str:
    """What to say after a run that was refused."""
    return (_OPENED_TOO if run.opened else _REFUSED)[
        "vi" if language.startswith("vi") else "en"
    ]


@callback
def say_refusal(
    hass: HomeAssistant, run: VoiceRun, kind: str, data: dict[str, Any], language: str
) -> None:
    """Show and speak "touch the screen" instead of HA's general error."""
    text = refusal(run, language)
    if kind == "intent-end":
        data["intent_output"]["response"]["speech"] = {
            "plain": {"speech": text, "extra_data": None}
        }
        try:
            tts = import_module("homeassistant.components.tts")
            # The first message of a stream wins, so the pipeline's own is skipped.
            if run.tts_token and (stream := tts.async_get_stream(hass, run.tts_token)):
                stream.async_set_message(text)
        except Exception:  # noqa: BLE001 -- the door stays shut; HA's error is spoken
            return
    elif kind == "tts-start":
        data["tts_input"] = text


def _panel(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    config = _settings(entry)
    # `is_running` is already true while Home Assistant starts.
    started = hass.state is CoreState.running
    marked, allowed = _resolve(hass, config["marked"]), _allowed(hass, config)
    choices = _choices(hass) | marked
    inside = {entity_id: _doors(hass, entity_id, marked) for entity_id in choices}
    needs = {
        entity_id: sorted(
            member
            for member in set(_with_members(hass, [entity_id])) - allowed
            if member in marked or _is_guarded(hass, member)
        )
        for entity_id in sorted(allowed)
    }
    return {
        "entry_id": entry.entry_id,
        "title": entry.title,
        "enabled": config["enabled"],
        "entities": sorted(allowed),
        "blocked_groups": sorted(
            key for key, doors in inside.items() if len(doors) > 1
        ),
        # Groups with a door in them: calling one a curtain would not open it.
        "door_groups": sorted(key for key, doors in inside.items() if doors - {key}),
        # What is still to be chosen before a chosen group opens.
        "group_needs": {group: doors for group, doors in needs.items() if doors},
        "marked": sorted(marked),
        "marked_lost": len(_lost(hass, config["marked"])) if started else 0,
        "marked_broken": config["marked"] is None,
        "replaced": "replaced" in config,
        "rev": _rev(entry),
    }


def _choices(hass: HomeAssistant) -> set[str]:
    return {
        entity_id
        for entity_id in hass.states.async_entity_ids(_DOORS)
        if _is_guarded(hass, entity_id)
    }


@websocket_command({vol.Required("type"): f"{DOMAIN}/voice_unlock/get"})
@require_admin
@callback
def websocket_get(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Every panel's setting and the devices that can be chosen."""
    panels = [
        _panel(hass, entry) for entry in panel_entries(hass, include_ignore=False)
    ]
    connection.send_result(
        msg["id"],
        {
            "panels": panels,
            "entities": [
                {
                    "entity_id": entity_id,
                    # Not shared with Assist: voice cannot find it, on or off.
                    "exposed": async_should_expose(hass, "conversation", entity_id),
                }
                for entity_id in sorted(
                    _choices(hass).union(*(panel["marked"] for panel in panels))
                )
            ],
            "mark_domains": _MARK_DOMAINS,
        },
    )


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/voice_unlock/set",
        vol.Required("entry_id"): str,
        vol.Optional("enabled"): bool,
        vol.Optional("entities"): [str],
        vol.Optional("marked"): [str],
        vol.Optional("forget_lost"): bool,
        vol.Optional("rev"): str,
    }
)
@require_admin
@callback
def websocket_set(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Change one panel; a key left out keeps its value."""
    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    if entry is None or entry.domain != DOMAIN:
        connection.send_error(
            msg["id"], websocket_api.ERR_NOT_FOUND, "Lumio panel not found"
        )
        return
    if "rev" in msg and msg["rev"] != _rev(entry):
        connection.send_error(
            msg["id"], "changed", "Changed in the meantime, read it again"
        )
        return
    config = _settings(entry)
    if "enabled" in msg:
        config["enabled"] = msg["enabled"]
        config.pop("replaced", None)
    # What was saved before may be gone for now; saving it again is fine.
    marked = _resolve(hass, config["marked"])
    # Only what `marked_lost` counts. Marks that cannot be read keep everything shut.
    forget = (
        msg.get("forget_lost") is True
        and config["marked"] is not None
        and hass.state is CoreState.running
    )
    wrong: set[str] = set()
    if "marked" in msg:
        wrong = (
            set(msg["marked"])
            - set(hass.states.async_entity_ids(_MARK_DOMAINS))
            - marked
        )
        marked = set(msg["marked"])
    if "marked" in msg or forget:
        # Out of the registry for now, so `get` could not show it: HA gives it the
        # same id when its integration is added again.
        gone = [] if forget else _lost(hass, config["marked"])
        config["marked"] = _refs(hass, marked) + gone
    if "marked" in msg or "entities" in msg or forget:
        chosen = {
            entity_id
            for entity_id in _resolve(hass, config["entities"])
            if entity_id in marked or entity_id.partition(".")[0] in _DOORS
        }
        if "entities" in msg:
            wrong |= set(msg["entities"]) - _choices(hass) - marked - chosen
            wrong |= {
                entity_id
                for entity_id in msg["entities"]
                if len(_doors(hass, entity_id, marked)) > 1
            }
            chosen = set(msg["entities"])
        config["entities"] = _refs(hass, chosen)
    if wrong:
        connection.send_error(
            msg["id"],
            "invalid_entity",
            f"Not one lock, door or gate: {', '.join(sorted(wrong))}",
        )
        return
    hass.config_entries.async_update_entry(
        entry, data={**entry.data, VOICE_UNLOCK: config}
    )
    connection.send_result(msg["id"], _panel(hass, entry))
