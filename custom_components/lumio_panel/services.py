# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Panel actions. Credentials enter only via the administrative options flow."""

import logging
from datetime import datetime
from importlib import import_module
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.auth.permissions.const import POLICY_CONTROL
from homeassistant.components.update import DATA_COMPONENT
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import (
    Context,
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
)
from homeassistant.exceptions import HomeAssistantError, Unauthorized
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.util import dt as dt_util

from . import card_look, card_tap, restart, screensaver, wallpaper
from .analytics import DATA_KEY as ANALYTICS
from .analytics import FEEDBACK_KINDS
from .client import LinkCommandError
from .const import DOMAIN
from .credentials import async_check_caller
from .entries import of_panel, panel_entries
from .protocol import (
    CAP_SAVER,
    CAP_SAVER_CLOCK,
    LAYOUT_V3,
    MAX_REASON,
    TTS_MODES,
    VOICE_SESSION,
)
from .saver_config import CLOCK_STYLES, MAX_IMAGES
from .templates import STORE_KEY, TemplateCatalog
from .update import LumioUpdateEntity
from .voice_readers import MAX_ID as MAX_READER_ID

if TYPE_CHECKING:
    from .coordinator import LumioConfigEntry

_LOGGER = logging.getLogger(__name__)
_MAX_IGNORED = 32  # layout-v3.md §4
EVENT_LAYOUT_IGNORED = f"{DOMAIN}_layout_ignored"


def _epoch(value: datetime) -> int:
    """Seconds since 1970; without a zone it is the time of the house."""
    return int(dt_util.as_utc(value).timestamp())


ACTIONS: dict[str, tuple[str, dict[vol.Marker, Any]]] = {
    "speak": (
        "speak",
        {vol.Required("message"): str, vol.Optional("language"): vol.In(("vi", "en"))},
    ),
    "set_edit_visible": ("edit_visible", {vol.Required("visible"): bool}),
    "set_settings_visible": (
        "settings_visible",
        {vol.Required("visible"): bool, vol.Optional("escape", default=True): bool},
    ),
    "set_kiosk": (
        "kiosk",
        {
            vol.Required("enabled"): bool,
            vol.Optional("minutes"): vol.All(int, vol.Range(min=1, max=60)),
        },
    ),
    "reset_pin": ("reset_pin", {}),
    # PLAN-050 B11 (C-012); the Link validator checks tiles like the panel does.
    "set_simple_mode": (
        "simple_mode",
        {vol.Required("enabled"): bool, vol.Optional("tiles"): [str]},
    ),
    # C-046: a page on the panel that takes no touches while somebody works.
    "set_maintenance": (
        "maintenance",
        {
            vol.Required("enabled"): bool,
            vol.Optional("reason"): vol.All(
                str, vol.Strip, vol.Length(min=1, max=MAX_REASON)
            ),
            vol.Optional("until"): vol.All(cv.datetime, _epoch),
        },
    ),
    "set_layout": ("set_layout", {vol.Required("layout"): dict}),
    # C-053: which cards open full screen when touched; the Link validator checks both.
    "set_card_tap": (
        card_tap.COMMAND,
        {vol.Optional("groups"): dict, vol.Optional("cards"): dict},
    ),
    # C-073: what is on single cards, their names and colours.
    "set_card_look": (card_look.COMMAND, {vol.Required("cards"): dict}),
    restart.COMMAND: (restart.COMMAND, {}),
    "set_channel": (
        "set_channel",
        {vol.Required("channel"): vol.In(("stable", "beta"))},
    ),
}
# Commands that come with a cap of another name.
_COMMAND_CAPS = {
    card_tap.COMMAND: card_tap.CAP,
    card_look.COMMAND: card_look.CAP,
    card_look.DRAW: card_look.CAP,
}
# Commands whose answers have words of their own.
_COMMAND_ERRORS = {restart.COMMAND: restart.ERRORS}
_PANEL_USER = "panel_user_id"
SECURITY = "security"  # entry.data: {"alarm_code": str} set by an admin in options
VOICE_SCHEMA = vol.Schema(
    {
        vol.Optional("device_id"): str,
        vol.Optional("api_key"): vol.All(str, vol.Length(min=20, max=200)),
        vol.Optional("name"): vol.All(str, vol.Length(min=1, max=40)),
        vol.Optional("rules"): vol.All(str, vol.Length(min=1, max=4000)),
        vol.Optional("language"): vol.In(("vi", "en")),
        vol.Optional("reset"): bool,
        vol.Optional("tts"): vol.In(TTS_MODES),
        vol.Optional("tts_mode"): vol.In(TTS_MODES),
        vol.Optional("tts_voice"): vol.All(str, vol.Length(max=64)),
        vol.Optional("reader"): vol.All(str, vol.Length(min=1, max=MAX_READER_ID)),
        vol.Optional("offline_voice"): vol.All(str, vol.Length(max=64)),
        vol.Optional("live"): vol.Schema(
            {
                vol.Optional("on"): bool,
                vol.Optional("voice"): vol.Any(None, vol.All(str, vol.Length(max=40))),
            }
        ),
        vol.Optional("wake_word"): vol.Schema(
            {
                vol.Optional("enabled"): bool,
                vol.Optional("id"): vol.Any(
                    None, vol.All(str, vol.Length(min=1, max=64))
                ),
            }
        ),
        vol.Optional("session"): vol.Schema(
            {
                vol.Optional(key): (
                    bool if kind is bool else vol.All(int, vol.Range(min=low, max=high))
                )
                for key, (kind, low, high, _) in VOICE_SESSION.items()
            }
        ),
    }
)
_PUBLIC_ERRORS = {
    "unsupported",
    "unknown_command",
    "invalid_args",
    "stale_revision",
    "insecure_transport",
    "busy",
    "backup_missing",
    "backup_failed",
    "not_authenticated",
    "disconnected",
    "timeout",
    "wifi_declined",
    "wifi_timeout",
}


CAP_SIMPLE_MODE = "simple_mode"


def simple_mode_signal(entry_id: str) -> str:
    """Dispatcher signal carrying the `enabled` HA last sent (C-012)."""
    return f"{DOMAIN}_simple_mode_{entry_id}"


def fail(key: str) -> HomeAssistantError:
    return HomeAssistantError(translation_domain=DOMAIN, translation_key=key)


def panel_caps(entry: LumioConfigEntry) -> frozenset[str]:
    """Caps of a panel past its Link handshake (hello is set by then)."""
    hello = entry.runtime_data.client.hello
    assert hello is not None
    caps: frozenset[str] = hello.caps
    return caps


def require_command(entry: LumioConfigEntry, cmd: str) -> None:
    if (
        entry.state is not ConfigEntryState.LOADED
        or not entry.runtime_data.coordinator.available
    ):
        raise fail("not_loaded")
    if _COMMAND_CAPS.get(cmd, cmd) not in panel_caps(entry):
        raise fail(_COMMAND_ERRORS.get(cmd, {}).get("unsupported", "unsupported"))


async def send_control(entry: LumioConfigEntry, cmd: str, args: dict[str, Any]) -> Any:
    require_command(entry, cmd)
    hello = entry.runtime_data.client.hello
    if (
        cmd == "set_layout"
        and args.get("version") == LAYOUT_V3
        and hello is not None
        and hello.layout_version < LAYOUT_V3
    ):
        # Never downgrade a v3 layout silently (layout-v3.md §2).
        raise fail("layout_v3_unsupported")
    if (
        cmd == "settings_visible"
        and "settings_escape" not in entry.runtime_data.coordinator.data
    ):
        # Older panels allow the local gesture and accept only the visible field.
        if args.get("escape", True) is False:
            raise fail("unsupported")
        args = {"visible": args["visible"]}
    try:
        if cmd == "set_wifi":
            await entry.runtime_data.coordinator.async_set_wifi(args)
            return None
        return await entry.runtime_data.client.command(cmd, args)
    except LinkCommandError as err:
        raise fail(
            _COMMAND_ERRORS.get(cmd, {}).get(err.code)
            or (err.code if err.code in _PUBLIC_ERRORS else "command_failed")
        ) from None


def _layout_ignored(call: ServiceCall, result: Any) -> ServiceResponse:
    """Keys a v3 panel skipped (layout-v3.md §4): logged, fired and returned."""
    raw = result.get("ignored") if isinstance(result, dict) else None
    ignored = (
        list(dict.fromkeys(i for i in raw if isinstance(i, str)))[:_MAX_IGNORED]
        if isinstance(raw, list)
        else []
    )
    if ignored:
        _LOGGER.info("Panel ignored layout keys: %s", ", ".join(ignored))
        call.hass.bus.async_fire(
            EVENT_LAYOUT_IGNORED,
            {"device_id": call.data["device_id"], "ignored": ignored},
        )
    return {"ignored": ignored}


async def _speak_via_tts(
    call: ServiceCall, entry: LumioConfigEntry, args: dict[str, Any]
) -> bool:
    """C-016: panels without free-text speech get HA TTS played as an announcement.

    Returns False when the panel speaks itself or the normal path should report
    the error (not loaded, or no `media_play` either).
    """
    if entry.state is not ConfigEntryState.LOADED:
        return False
    caps = panel_caps(entry)
    if "speak" in caps or "media_play" not in caps:
        return False
    hass = call.hass
    speaker = er.async_get(hass).async_get_entity_id(
        "media_player", DOMAIN, f"{entry.unique_id}_speaker"
    )
    if speaker is None:
        return False
    if "tts" not in hass.config.components:
        raise fail("tts_unavailable")
    from homeassistant.components import tts  # noqa: PLC0415 -- only when used

    try:
        media_id = tts.generate_media_source_id(
            hass, args["message"], language=args.get("lang", "vi")
        )
    except HomeAssistantError:
        raise fail("tts_unavailable") from None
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
        context=call.context,
    )
    return True


def entry_for_device(hass: HomeAssistant, device_id: str) -> LumioConfigEntry:
    """Loaded or not, the Lumio config entry behind a device-registry id."""
    device = dr.async_get(hass).async_get(device_id)
    if device is not None:
        entry = hass.config_entries.async_get_entry(device.config_entry_id)
        if (
            entry
            and entry.domain == DOMAIN
            and (DOMAIN, entry.unique_id) in device.identifiers
        ):
            return entry
    raise fail("device_not_found")


async def check_control(
    hass: HomeAssistant, context: Context, device_id: str, action: str
) -> LumioConfigEntry:
    """The panel's entry, for a caller who may use this action on it."""
    if context.user_id:
        user = await hass.auth.async_get_user(context.user_id)
        entities = er.async_entries_for_device(er.async_get(hass), device_id)
        if user is None or not any(
            of_panel(entity)
            and user.permissions.check_entity(entity.entity_id, POLICY_CONTROL)
            for entity in entities
        ):
            raise Unauthorized(context=context)
    entry = entry_for_device(hass, device_id)
    await async_check_caller(hass, context, entry, action)
    return entry


async def _caller_entry(call: ServiceCall) -> LumioConfigEntry:
    """The panel's own entry (its HA user), or the admin's `device_id` entry."""
    hass = call.hass
    user = None
    if call.context.user_id:
        user = await hass.auth.async_get_user(call.context.user_id)
    entry: LumioConfigEntry | None
    if "device_id" in call.data:
        entry = entry_for_device(hass, call.data["device_id"])
    else:
        # A panel calls with its own HA token; its system user names the entry.
        entry = next(
            (
                e
                for e in panel_entries(hass)
                if user and e.data.get(_PANEL_USER) == user.id
            ),
            None,
        )
        if entry is None:
            raise fail("device_not_found")
    if user is not None and not (
        user.is_admin or entry.data.get(_PANEL_USER) == user.id
    ):
        raise Unauthorized(context=call.context)
    return entry


async def configure_voice(call: ServiceCall) -> ServiceResponse:
    """Panel or admin: set up the Gemini assistant, or read its status."""
    hass = call.hass
    entry = await _caller_entry(call)
    if "api_key" in call.data and call.context.user_id:
        # The key decides whose Google account hears the home: not the panel's call.
        user = await hass.auth.async_get_user(call.context.user_id)
        if user is None or not user.is_admin:
            raise Unauthorized(context=call.context)
    voice = await hass.async_add_import_executor_job(
        import_module, ".voice", __package__
    )
    fields = {k: v for k, v in call.data.items() if k != "device_id"}
    result: ServiceResponse
    if not fields:
        result = voice.async_status(hass, entry)
    elif fields.keys() == {"live"}:
        result = await voice.async_set_live(hass, entry, fields["live"])
    else:
        result = await voice.async_configure(hass, entry, **fields)
    words = await voice.async_wake_list(hass, entry.data.get(voice.VOICE, {}))
    return {**result, "wake_words": words}


async def alarm_disarm(call: ServiceCall) -> None:
    """Q6 (PLAN-042): the panel disarms after its own admin PIN check.

    Alarms that need a code use the HA alarm code an admin stored in Lumio
    options. Whoever holds the panel token can therefore disarm: the panel
    must ask for the Lumio admin PIN first.
    """
    hass = call.hass
    entry = await _caller_entry(call)
    entity_id = call.data["entity_id"]
    state = hass.states.get(entity_id)
    if state is None or state.domain != "alarm_control_panel":
        raise fail("invalid_args")
    data = {"entity_id": entity_id}
    if state.attributes.get("code_format"):
        code = (entry.data.get(SECURITY) or {}).get("alarm_code")
        if not code:
            raise fail("alarm_code_missing")
        data["code"] = code
    await hass.services.async_call(
        "alarm_control_panel",
        "alarm_disarm",
        data,
        blocking=True,
        context=call.context,
    )


async def end_voice_session(call: ServiceCall) -> None:
    """Close the open voice session on one panel, or on every panel."""
    hass = call.hass
    if "device_id" in call.data:
        entries = [entry_for_device(hass, call.data["device_id"])]
    else:
        entries = panel_entries(hass, loaded=True)
    for entry in entries:
        client = (
            entry.runtime_data.client
            if entry.state is ConfigEntryState.LOADED
            else None
        )
        if client and client.hello and "voice_end" in client.hello.caps:
            try:
                await client.command("voice_end", {})
            except LinkCommandError:
                continue  # Offline panels have no session to end.


def _loaded(entry: LumioConfigEntry | None) -> LumioConfigEntry | None:
    return entry if entry and entry.state is ConfigEntryState.LOADED else None


async def send_feedback(call: ServiceCall) -> ServiceResponse:
    """PLAN-048: the user's own report; sent now or kept in the outbox."""
    hass = call.hass
    entry = None
    if "device_id" in call.data:
        entry = _loaded(entry_for_device(hass, call.data["device_id"]))
    sent = await hass.data[ANALYTICS].async_feedback(
        entry,
        text=call.data["text"],
        kind=call.data["kind"],
        include_logs=call.data["include_logs"],
        rating=call.data.get("rating"),
    )
    return {"sent": sent}


async def delete_analytics_data(call: ServiceCall) -> None:
    """One panel: wipe here and on it. No device: also the server and the identity."""
    hass = call.hass
    if "device_id" in call.data:
        entries = [entry_for_device(hass, call.data["device_id"])]
    else:
        entries = panel_entries(hass)
    await hass.data[ANALYTICS].async_delete(
        [e for e in entries if e.unique_id], "device_id" not in call.data
    )


# --- PLAN-052 screensaver (C-019). Panel is the source of truth; HA only patches.
_SAVER_ERRORS = {
    "disconnected": "panel_offline",
    "stale_revision": "saver_stale",
    "invalid_args": "invalid_args",
    "storage_full": "storage_full",
    "busy": "busy",
    "unsupported": "unsupported",
    "timeout": "timeout",
}
_MEDIA_PREFIX = "media-source://media_source/"


def saver_state(entry: LumioConfigEntry) -> dict[str, Any]:
    """The current saver_config, or the C-019 action error."""
    if (
        entry.state is not ConfigEntryState.LOADED
        or not entry.runtime_data.coordinator.available
    ):
        raise fail("panel_offline")
    config = entry.runtime_data.coordinator.data.get("saver_config")
    if CAP_SAVER not in panel_caps(entry) or config is None:
        raise fail("unsupported")
    return dict(config)


async def send_saver_patch(entry: LumioConfigEntry, patch: dict[str, Any]) -> int:
    """Send one C-019 patch; returns the panel's revision afterwards."""
    if "clock" in patch and CAP_SAVER_CLOCK not in panel_caps(entry):
        raise fail("unsupported")  # a 0.4.x panel refuses the unknown key (C-019 1.1)
    try:
        result = await entry.runtime_data.client.command(
            "set_saver_config", {"config": patch}
        )
    except LinkCommandError as err:
        raise fail(_SAVER_ERRORS.get(err.code, "command_failed")) from None
    revision = result.get("revision") if isinstance(result, dict) else None
    return revision if type(revision) is int else patch["revision"]


async def set_screensaver(call: ServiceCall) -> ServiceResponse:
    entry = entry_for_device(call.hass, call.data["device_id"])
    config = saver_state(entry)
    patch = dict(call.data["config"])
    if "clock_style" in call.data:
        patch["clock"] = {"style": call.data["clock_style"]}
    # Automations rarely know the revision: use the one HA holds now.
    patch.setdefault("revision", config["revision"])
    return {"revision": await send_saver_patch(entry, patch)}


async def _media_bytes(hass: HomeAssistant, media_content_id: str) -> bytes:
    if not media_content_id.startswith(_MEDIA_PREFIX):
        raise fail("invalid_args")  # local media only, never an outside URL
    from homeassistant.components import media_source  # noqa: PLC0415

    try:
        play = await media_source.async_resolve_media(hass, media_content_id, None)
    except HomeAssistantError, AssertionError:  # no MIME type: HA asserts (BUG-51)
        raise fail("not_found") from None
    # `path` is set by the local source only (research/saver-custom.md).
    path = getattr(play, "path", None)
    if path is None:
        raise fail("not_found")
    try:
        return await hass.async_add_executor_job(
            screensaver.read_media, path, list(hass.config.media_dirs.values())
        )
    except screensaver.ImageError as err:
        raise fail(err.code) from None


def _with_image(config: dict[str, Any], image: str, use: str | None) -> dict[str, Any]:
    background = config["background"]
    images = list(background["images"])
    if image not in images:
        if len(images) >= MAX_IMAGES:
            raise fail("library_full")
        images.append(image)
    patch: dict[str, Any] = {"revision": config["revision"]}
    new_background: dict[str, Any] = {"images": images}
    if use is not None:
        new_background["type"] = use
        if use == "image":
            new_background["image"] = image
        if config["layout"] == "stack":  # a photo background needs another layout
            patch["layout"] = "split"
    patch["background"] = new_background
    return patch


async def add_screensaver_image(call: ServiceCall) -> ServiceResponse:
    hass = call.hass
    entry = entry_for_device(hass, call.data["device_id"])
    config = saver_state(entry)
    if not entry.unique_id:
        raise fail("not_found")
    data = await _media_bytes(hass, call.data["media_content_id"])
    try:
        image = await hass.async_add_executor_job(
            screensaver.add, hass, entry, "saver_config", data
        )
    except screensaver.ImageError as err:
        raise fail(err.code) from None
    patch = _with_image(config, image, call.data.get("use"))
    return {"id": image, "revision": await send_saver_patch(entry, patch)}


async def remove_screensaver_image(call: ServiceCall) -> ServiceResponse:
    entry = entry_for_device(call.hass, call.data["device_id"])
    config = saver_state(entry)
    background = config["background"]
    image_id = call.data["image_id"]
    if image_id not in background["images"]:
        raise fail("not_found")
    images = [i for i in background["images"] if i != image_id]
    new_background: dict[str, Any] = {"images": images}
    if background["image"] == image_id:
        new_background["image"] = images[0] if images else None
    if not images and background["type"] in ("image", "album"):
        new_background["type"] = "color"  # layout is not stack for photo types
    patch = {"revision": config["revision"], "background": new_background}
    # The HA file stays until cleanup (C-019 §4 grace); DELETE removes it now.
    return {"revision": await send_saver_patch(entry, patch)}


# --- LM-2612-0304 home screen wallpaper. Panel is the source of truth; HA patches.
def wallpaper_state(entry: LumioConfigEntry) -> dict[str, Any]:
    """The panel's wallpaper state, or the action error."""
    if (
        entry.state is not ConfigEntryState.LOADED
        or not entry.runtime_data.coordinator.available
    ):
        raise fail("panel_offline")
    state = entry.runtime_data.coordinator.data.get("wallpaper")
    if wallpaper.CAP_WALLPAPER not in panel_caps(entry) or state is None:
        raise fail("unsupported")  # a panel before 0.5.6
    return dict(state)


async def send_wallpaper_patch(
    entry: LumioConfigEntry, patch: dict[str, Any]
) -> dict[str, Any]:
    """Send one set_wallpaper patch; returns the state the panel kept."""
    try:
        result = await entry.runtime_data.client.command(
            wallpaper.COMMAND, {"config": patch}
        )
    except LinkCommandError as err:
        raise fail(_SAVER_ERRORS.get(err.code, "command_failed")) from None
    state = result.get("wallpaper") if isinstance(result, dict) else None
    return state if isinstance(state, dict) else {}


async def set_wallpaper(call: ServiceCall) -> ServiceResponse:
    entry = entry_for_device(call.hass, call.data["device_id"])
    wallpaper_state(entry)
    patch = {
        k: call.data[k]
        for k in ("type", "color", "image", "blur", "dim")
        if k in call.data
    }
    return {"wallpaper": await send_wallpaper_patch(entry, patch)}


def _uploaded(root: Any, panel_id: str, image_id: str) -> bool:
    try:
        return screensaver.image_path(root, panel_id, image_id).is_file()
    except screensaver.ImageError:
        return False


async def add_wallpaper_image(call: ServiceCall) -> ServiceResponse:
    """A media-source picture, or one already POSTed to the wallpaper upload view."""
    hass = call.hass
    entry = entry_for_device(hass, call.data["device_id"])
    state = wallpaper_state(entry)
    if not entry.unique_id:
        raise fail("not_found")
    root = wallpaper.store_root(hass)
    if "image_id" in call.data:
        image = call.data["image_id"]
        if not await hass.async_add_executor_job(
            _uploaded, root, entry.unique_id, image
        ):
            raise fail("not_found")
    elif "media_content_id" in call.data:
        data = await _media_bytes(hass, call.data["media_content_id"])
        try:
            image = await hass.async_add_executor_job(
                screensaver.add, hass, entry, "wallpaper", data
            )
        except screensaver.ImageError as err:
            raise fail(err.code) from None
    else:
        raise fail("invalid_args")
    images = list(state["images"])
    if image not in images:
        if len(images) >= wallpaper.MAX_IMAGES:
            raise fail("library_full")
        images.append(image)
    patch: dict[str, Any] = {"images": images}
    use = call.data.get("use")
    if use is not None:
        patch["type"] = use
        if use == "image":
            patch["image"] = image
    return {"id": image, "wallpaper": await send_wallpaper_patch(entry, patch)}


async def remove_wallpaper_image(call: ServiceCall) -> ServiceResponse:
    entry = entry_for_device(call.hass, call.data["device_id"])
    state = wallpaper_state(entry)
    image_id = call.data["image_id"]
    if image_id not in state["images"] and image_id != state["image"]:
        raise fail("not_found")
    images = [i for i in state["images"] if i != image_id]
    patch: dict[str, Any] = {"images": images}
    if state["image"] == image_id:
        patch["image"] = images[0] if images else None
    if (state["type"] == "album" and not images) or (
        state["type"] == "image" and patch.get("image", state["image"]) is None
    ):
        patch["type"] = "default"  # nothing left to show: the Settings gradient
    # The HA file goes at the next cleanup (upload grace), like the screensaver.
    return {"wallpaper": await send_wallpaper_patch(entry, patch)}


FEEDBACK_SCHEMA = vol.Schema(
    {
        vol.Optional("device_id"): str,
        vol.Required("text"): vol.All(str, vol.Length(min=1, max=2000)),
        vol.Optional("kind", default="bug"): vol.In(FEEDBACK_KINDS),
        vol.Optional("include_logs", default=False): bool,
        vol.Optional("rating"): vol.All(int, vol.Range(min=1, max=5)),
    }
)


async def _ask_core(call: ServiceCall, entity: LumioUpdateEntity) -> None:
    """Install a ROM the panel left: update.install sees nothing newer and refuses."""
    if call.context.user_id:  # what update.install checks for its caller
        user = await call.hass.auth.async_get_user(call.context.user_id)
        if user is None or not user.permissions.check_entity(
            entity.entity_id, POLICY_CONTROL
        ):
            raise Unauthorized(context=call.context, entity_id=entity.entity_id)
    await entity.async_install(None, False)


async def async_setup_services(hass: HomeAssistant) -> None:
    catalog = TemplateCatalog(hass)
    await catalog.async_setup()
    hass.data[STORE_KEY] = catalog

    async def handle(call: ServiceCall) -> ServiceResponse:
        entry = entry_for_device(hass, call.data["device_id"])
        if call.service == "install_rom":
            require_command(entry, "update_check")
            entity_id = er.async_get(hass).async_get_entity_id(
                "update", DOMAIN, f"{entry.unique_id}_rom"
            )
            if entity_id is None or (state := hass.states.get(entity_id)) is None:
                raise fail("unsupported")
            if state.state == "unavailable":
                # PLAN-074 B4: online (checked above) but no known board.
                raise fail("board_unknown")
            entity = hass.data[DATA_COMPONENT].get_entity(entity_id)
            if isinstance(entity, LumioUpdateEntity) and entity.taken_back:
                await _ask_core(call, entity)
                return None
            await hass.services.async_call(
                "update",
                "install",
                {"entity_id": entity_id},
                blocking=True,
                context=call.context,
            )
            return None
        if call.service == "speak":
            await check_control(
                hass, call.context, call.data["device_id"], call.service
            )
        args = dict(call.data)
        del args["device_id"]
        if "language" in args:
            args["lang"] = args.pop("language")
        if call.service == "speak" and await _speak_via_tts(call, entry, args):
            return None
        if call.service == "set_layout":
            args = args["layout"]
        result = await send_control(entry, ACTIONS[call.service][0], args)
        if call.service == "set_simple_mode":
            async_dispatcher_send(
                hass, simple_mode_signal(entry.entry_id), args["enabled"]
            )
        return _layout_ignored(call, result) if call.service == "set_layout" else None

    async_register_admin_service(
        hass,
        DOMAIN,
        "install_rom",
        handle,
        vol.Schema({vol.Required("device_id"): str}),
    )
    for action, (_, fields) in ACTIONS.items():
        schema = vol.Schema({vol.Required("device_id"): str, **fields})
        if action == "speak":
            hass.services.async_register(DOMAIN, action, handle, schema)
        else:
            # set_layout answers with the keys a v3 panel ignored (layout-v3.md §4).
            async_register_admin_service(
                hass,
                DOMAIN,
                action,
                handle,
                schema,
                supports_response=SupportsResponse.OPTIONAL
                if action == "set_layout"
                else SupportsResponse.NONE,
            )

    hass.services.async_register(
        DOMAIN,
        "alarm_disarm",
        alarm_disarm,
        vol.Schema(
            {
                vol.Required("entity_id"): str,
                vol.Optional("device_id"): str,
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        "configure_voice",
        configure_voice,
        VOICE_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )

    async_register_admin_service(
        hass,
        DOMAIN,
        "send_feedback",
        send_feedback,
        FEEDBACK_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    async_register_admin_service(
        hass,
        DOMAIN,
        "delete_analytics_data",
        delete_analytics_data,
        vol.Schema({vol.Optional("device_id"): str}),
    )
    device = {vol.Required("device_id"): str}
    for action, handler, fields in (
        (
            "set_screensaver",
            set_screensaver,
            {
                vol.Optional("config", default=dict): dict,
                vol.Optional("clock_style"): vol.In(CLOCK_STYLES),
            },
        ),
        (
            "add_screensaver_image",
            add_screensaver_image,
            {
                # A string, or the {media_content_id, ...} dict of the media selector.
                vol.Required("media_content_id"): vol.Any(
                    vol.All(str, vol.Length(max=1024)),
                    vol.All(
                        vol.Schema(
                            {vol.Required("media_content_id"): str},
                            extra=vol.ALLOW_EXTRA,
                        ),
                        lambda v: v["media_content_id"],
                        vol.Length(max=1024),
                    ),
                ),
                vol.Optional("use"): vol.In(("image", "album")),
            },
        ),
        (
            "remove_screensaver_image",
            remove_screensaver_image,
            {vol.Required("image_id"): str},
        ),
        (
            "set_wallpaper",
            set_wallpaper,
            {
                vol.Optional("type"): vol.In(wallpaper.TYPES),
                vol.Optional("color"): vol.Match(r"^#[0-9A-Fa-f]{6}$"),
                vol.Optional("image"): vol.Any(None, str),
                vol.Optional("blur"): vol.All(
                    vol.Coerce(int), vol.Range(min=0, max=wallpaper.MAX_BLUR)
                ),
                vol.Optional("dim"): vol.All(
                    vol.Coerce(int), vol.Range(min=0, max=wallpaper.MAX_DIM)
                ),
            },
        ),
        (
            "add_wallpaper_image",
            add_wallpaper_image,
            {
                vol.Exclusive("media_content_id", "source"): vol.Any(
                    vol.All(str, vol.Length(max=1024)),
                    vol.All(
                        vol.Schema(
                            {vol.Required("media_content_id"): str},
                            extra=vol.ALLOW_EXTRA,
                        ),
                        lambda v: v["media_content_id"],
                        vol.Length(max=1024),
                    ),
                ),
                vol.Exclusive("image_id", "source"): str,
                vol.Optional("use"): vol.In(("image", "album")),
            },
        ),
        (
            "remove_wallpaper_image",
            remove_wallpaper_image,
            {vol.Required("image_id"): str},
        ),
    ):
        async_register_admin_service(
            hass,
            DOMAIN,
            action,
            handler,
            vol.Schema({**device, **fields}),
            supports_response=SupportsResponse.OPTIONAL,
        )
    async_register_admin_service(
        hass,
        DOMAIN,
        "end_voice_session",
        end_voice_session,
        vol.Schema({vol.Optional("device_id"): str}),
    )
    try:
        automation = await hass.async_add_import_executor_job(
            import_module, ".automation_services", __package__
        )
    except ModuleNotFoundError as err:
        # HA-Automation (PLAN-035) ships this module separately.
        if err.name != f"{__package__}.automation_services":
            raise
        return
    await automation.async_setup(hass)
