# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Discover, pair and reauthenticate a single Lumio Panel."""

import logging
import re
from collections.abc import Mapping
from functools import partial
from time import monotonic
from types import ModuleType
from typing import Any, cast

import voluptuous as vol
from aiohttp import ClientError
from homeassistant import config_entries
from homeassistant.components.http.const import KEY_HASS_USER
from homeassistant.config_entries import (
    SOURCE_REAUTH,
    ConfigEntry,
    ConfigEntryState,
    ConfigFlowResult,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import SectionConfig, section
from homeassistant.exceptions import HomeAssistantError, Unauthorized
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.http import current_request
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
from homeassistant.helpers.translation import async_get_translations

from . import (
    backup_store,
    camera_stills,
    camera_stream,
    camera_transcode,
    energy,
    energy_roles,
    panel_room,
    screensaver,
    wallpaper,
)
from .client import (
    FingerprintMismatch,
    LinkAuthError,
    LinkConnectionError,
    LinkPairError,
    LumioLinkClient,
)
from .const import (
    ADD_DASHBOARD_URL,
    API_KEY_URL,
    CONF_CHANNEL,
    CONF_GITHUB_TOKEN,
    DEFAULT_PORT,
    DOMAIN,
    HELP,
    PICTURES_SEEN,
    PICTURES_URL,
    PICTURES_WAITING,
    RESTORE_WAITING,
    ROLLBACK_ISSUE,
    ROMS_TOLD,
)
from .credentials import async_revoke
from .entries import is_tuya, panel_entries
from .firmware import valid_token
from .frontend_setup import async_hint_dashboard, async_serve
from .http import move_backup
from .manifest_store import voice_packs
from .protocol import CAP_LIVE, ENERGY_GROUPS, VOICE_SESSION
from .services import SECURITY, send_control
from .setup_flow import START, VOICE_ERRORS, WAKE_WORD, SetupSteps
from .tuya_flow import TuyaSteps
from .voice_guard import VOICE_UNLOCK
from .voice_readers import AUTO, SAME, stars
from .voice_readers import options as voice_options

_LOGGER = logging.getLogger(__name__)
_ENDPOINT = vol.Schema(
    {vol.Required("host"): str, vol.Required("port", default=DEFAULT_PORT): cv.port}
)
_SECRET = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
_ATTEMPT_LIMIT = 5
_SESSION_STEPS = {"end_silence_ms": 50, "session_idle_s": 10}
_SESSION_SHOWN = {"end_silence_ms", "chime"}  # the others only once changed
_MORE = "more"
_FOLDED: SectionConfig = {"collapsed": True}
_ATTEMPT_WINDOW = 30


def _dropdown(options: dict[str, str], *, custom: bool = False) -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(
            options=[SelectOptionDict(value=v, label=t) for v, t in options.items()],
            custom_value=custom,
            mode=SelectSelectorMode.DROPDOWN,
        )
    )


def _allow_attempt(hass: HomeAssistant, device_id: str | None) -> bool:
    """Share a short attempt budget across user, discovery and reauth flows."""
    attempts = hass.data.setdefault(f"{DOMAIN}.pair_attempts", {})
    now = monotonic()
    for key, (deadline, _) in list(attempts.items()):
        if deadline <= now:
            del attempts[key]
    deadline, count = attempts.get(device_id, (now + _ATTEMPT_WINDOW, 0))
    if count >= _ATTEMPT_LIMIT:
        return False
    attempts[device_id] = (deadline, count + 1)
    return True


# credentials.py: delivery markers and the B23 revoked flag.
_DELIVERY_KEYS = (
    "panel_api_token_id",
    "panel_api_url",
    "panel_revoked",
    "panel_home_told",
)


def _move_identity(hass: HomeAssistant, entry: ConfigEntry, new_id: str) -> None:
    """Point the old entry's device and entities at the panel's new Link id."""
    old_id = entry.unique_id
    assert old_id is not None  # Lumio entries always carry the Link id
    registry = er.async_get(hass)
    for item in er.async_entries_for_config_entry(registry, entry.entry_id):
        if item.unique_id.startswith(f"{old_id}_"):
            registry.async_update_entity(
                item.entity_id,
                new_unique_id=new_id + item.unique_id.removeprefix(old_id),
            )
    devices = dr.async_get(hass)
    device = devices.async_get_device_by_identifier((DOMAIN, old_id), entry.entry_id)
    if device is not None:
        devices.async_update_device(device.id, new_identifiers={(DOMAIN, new_id)})


def _error(err: BaseException) -> str:
    if isinstance(err, LinkPairError):
        return str(err)
    if isinstance(err, LinkAuthError):
        return "invalid_auth"
    if isinstance(err, (LinkConnectionError, ValueError)):
        return "unsupported_api" if str(err) == "unsupported_api" else "cannot_connect"
    # Keep the stack without including exception text derived from peer data.
    _LOGGER.exception(
        "Unexpected Lumio Link error",
        exc_info=(RuntimeError, RuntimeError("Unexpected failure"), err.__traceback__),
    )
    return "unknown"


class LumioConfigFlow(TuyaSteps, domain=DOMAIN):
    VERSION = 1
    MINOR_VERSION = 3

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> LumioOptionsFlow:
        return LumioOptionsFlow()

    @classmethod
    @callback
    def async_supports_options_flow(cls, config_entry: ConfigEntry) -> bool:
        return not is_tuya(config_entry)

    def _endpoint(
        self, host: str, port: int, tls: bool, device_id: str | None = None
    ) -> None:
        self._address = {"host": host, "port": port, "tls": tls}
        self._client = LumioLinkClient(
            async_get_clientsession(self.hass),
            host,
            port,
            None,
            tls=tls,
        )
        self._client.device_id = device_id
        self._client.client_name = f"Home Assistant {self.hass.config.location_name}"

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is None and panel_entries(self.hass, include_ignore=False):
            return await self.async_step_add()
        errors = {}
        # Discovery flows keep the endpoint in extra context keys (set below).
        discovered: dict[str, dict[str, Any]] = {
            ctx["unique_id"]: ctx
            for flow in self._async_in_progress(match_context={"source": "zeroconf"})
            if "panel_address" in (ctx := cast("dict[str, Any]", flow["context"]))
        }
        inputs = user_input or {}
        selected = inputs.get("lumio_id") or inputs.get("panel")
        if isinstance(selected, str) and selected in discovered:
            ctx = discovered[selected]
            self._endpoint(**ctx["panel_address"], device_id=selected)
            self._client.fingerprint = ctx["panel_fingerprint"]
            self._name = ctx["title_placeholders"]["name"]
            # Keep the discovery available if the user cancels. HA dismisses it
            # when either flow successfully creates the entry.
            await self.async_set_unique_id(selected, raise_on_progress=False)
            self._abort_if_unique_id_configured()
            if inputs.get("lumio_secret") and self._client.tls:
                return await self._credentials(
                    "pair", {"code": inputs["lumio_secret"]}, secret_kind="qr"
                )
            return await self.async_step_pair()
        if inputs.get("host") and not selected:
            try:
                self._endpoint(
                    inputs["host"].strip(), inputs.get("port", DEFAULT_PORT), True
                )
                hello, _ = await self._client.probe()
            except Exception as err:
                errors["base"] = _error(err)
            else:
                await self.async_set_unique_id(hello.id)
                self._abort_if_unique_id_configured()
                self._name = hello.name
                return await self.async_step_pair()
        elif selected or "host" in inputs:
            errors["base"] = "cannot_connect"
        schema = _ENDPOINT
        if discovered:
            choices = {
                key: f"{ctx['title_placeholders']['name']} ({key})"
                for key, ctx in discovered.items()
            }
            schema = vol.Schema(
                {
                    vol.Optional("panel"): vol.In(choices),
                    vol.Optional("host"): str,
                    vol.Optional("port", default=DEFAULT_PORT): cv.port,
                }
            )
        await async_serve(self.hass)
        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            description_placeholders=HELP,
            errors=errors,
        )

    async def async_step_zeroconf(
        self, discovery_info: ZeroconfServiceInfo
    ) -> ConfigFlowResult:
        props = discovery_info.properties
        device_id, tls = props.get("id"), props.get("tls")
        if not isinstance(device_id, str) or not re.fullmatch(
            "[a-z0-9]{8,32}", device_id
        ):
            return self.async_abort(reason="cannot_connect")
        host, port = discovery_info.host, discovery_info.port or DEFAULT_PORT
        entry = await self.async_set_unique_id(device_id)
        address = {"host": host, "port": port}
        failed = entry is not None and entry.state is ConfigEntryState.SETUP_ERROR
        if failed and self.hass.config_entries.async_update_entry(
            entry, data={**entry.data, **address}
        ):
            # Core leaves an entry in error alone. Its error was about whoever
            # answered at the old address, and so is a question for a new pairing.
            for flow in entry.async_get_active_flows(self.hass, {SOURCE_REAUTH}):
                self.hass.config_entries.flow.async_abort(flow["flow_id"])
            self.hass.config_entries.async_schedule_reload(entry.entry_id)
        self._abort_if_unique_id_configured(updates=address)
        if tls not in ("0", "1"):
            return self.async_abort(reason="cannot_connect")
        self._name = props.get("name") or device_id
        try:
            self._endpoint(host, port, tls == "1", device_id)
            if self._client.tls:
                hello, _ = await self._client.probe()
                self._name = hello.name
        except Exception as err:
            return self.async_abort(reason=_error(err))
        self.context["title_placeholders"] = {"name": self._name}
        context = cast("dict[str, Any]", self.context)
        context["panel_address"] = self._address
        context["panel_fingerprint"] = self._client.fingerprint
        return await self.async_step_pair()

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Move a paired panel to a new address. The pinned identity must match."""
        entry = self._get_reconfigure_entry()
        if is_tuya(entry):
            return await self.async_step_tuya()
        errors = {}
        if user_input is not None:
            data = entry.data
            host, port = user_input["host"].strip(), user_input["port"]
            tls = data["fingerprint"] is not None or data.get("tls", True)
            self._endpoint(host, port, tls, entry.unique_id)
            self._client.fingerprint = data["fingerprint"]
            try:
                if tls:
                    await self._client.probe()
                else:
                    await self._client.connect(data["token"])
            except LinkConnectionError as err:
                errors["base"] = (
                    "wrong_device"
                    if isinstance(err, FingerprintMismatch)
                    or str(err) == "wrong_device"
                    else _error(err)
                )
            except Exception as err:  # noqa: BLE001 -- mapped like other steps
                errors["base"] = _error(err)
            finally:
                await self._client.close()
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, data_updates={"host": host, "port": port}
                )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                _ENDPOINT, user_input or entry.data
            ),
            description_placeholders={"name": entry.title, **HELP},
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        self._name = entry.title
        self._endpoint(
            entry_data["host"],
            entry_data["port"],
            entry_data.get("fingerprint") is not None or entry_data.get("tls", True),
            entry.unique_id,
        )
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        return await self._credentials("reauth_confirm", user_input)

    def _create(self, name: str, data: dict[str, Any]) -> ConfigFlowResult:
        return self.async_create_entry(
            title=name,
            data=data,
            description="default",
            description_placeholders={"dashboards_url": ADD_DASHBOARD_URL},
        )

    async def async_on_create_entry(self, result: ConfigFlowResult) -> ConfigFlowResult:
        """Go on with the questions that make everything work, in the same dialog."""
        if is_tuya(result["result"]):
            return result
        try:
            setup = await self.hass.config_entries.options.async_init(
                result["result"].entry_id,
                context={"source": START},
            )
        except Exception:
            # The panel is paired either way, and "Quick setup" is in its options.
            _LOGGER.exception("Could not open the quick setup")
        else:
            result["next_flow"] = (
                config_entries.FlowType.OPTIONS_FLOW,
                setup["flow_id"],
            )
        return result

    def _replaceable(self) -> list[ConfigEntry]:
        """Offline Lumio entries a re-flashed panel (new Link id) may take over."""
        return [
            entry
            for entry in panel_entries(self.hass, include_ignore=False)
            if entry.unique_id != self.unique_id
            and not (
                entry.state is ConfigEntryState.LOADED
                and entry.runtime_data.coordinator.available
            )
        ]

    async def async_step_replace(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """D5: a re-flashed panel keeps the old entry, entity ids and settings."""
        name, data = self._paired
        old = {entry.entry_id: entry for entry in self._replaceable()}
        if user_input is not None:
            entry = old.get(user_input["replace"])
            if entry is None:
                return self._create(name, data)
            assert self.unique_id is not None  # set while pairing
            old_id = entry.unique_id
            _move_identity(self.hass, entry, self.unique_id)
            # That ROM went back on the old panel; the block list was in its data.
            ir.async_delete_issue(
                self.hass, DOMAIN, ROLLBACK_ISSUE.format(entry.entry_id)
            )
            if old_id:
                await self.hass.async_add_executor_job(
                    move_backup, self.hass, old_id, self.unique_id
                )
                for root in (
                    screensaver.store_root(self.hass),
                    wallpaper.store_root(self.hass),  # LM-2612-0304
                ):
                    await self.hass.async_add_executor_job(
                        screensaver.move_panel, root, old_id, self.unique_id
                    )
                await self.hass.async_add_executor_job(
                    backup_store.move,
                    backup_store.store_root(self.hass),
                    old_id,
                    self.unique_id,
                )
            # The re-flashed panel lost its HA token: revoke it and send a new one.
            await async_revoke(self.hass, entry)
            # The new panel has not heard of any ROM either.
            gone = (*_DELIVERY_KEYS, ROMS_TOLD, PICTURES_SEEN)
            kept = {k: v for k, v in entry.data.items() if k not in gone}
            kept[PICTURES_WAITING] = screensaver.waiting(entry.data)
            kept.pop(RESTORE_WAITING, None)
            if user_input["restore"] and (ref := await self._last_copy()):
                kept[RESTORE_WAITING] = ref  # C-060
            if voice := kept.get("voice"):
                # A yes to the microphone was for the panel that is gone (C-045).
                kept["voice"] = {k: v for k, v in voice.items() if k != "turn_on"}
            reason, doors = "panel_replaced", kept.get(VOICE_UNLOCK)
            if isinstance(doors, dict) and doors.get("enabled") is True:
                # It may hang somewhere else, even outside: an admin turns it on again.
                kept[VOICE_UNLOCK] = {**doors, "enabled": False, "replaced": True}
                reason = "panel_replaced_voice"
            return self.async_update_reload_and_abort(
                entry,
                unique_id=self.unique_id,
                title=name,
                data={**kept, **data},
                reason=reason,
            )
        host = data.get("host")
        ordered = sorted(old.values(), key=lambda e: e.data.get("host") != host)
        # HA's page fills no placeholder in an option it translates by itself.
        labels = await async_get_translations(
            self.hass, self.hass.config.language, "selector", {DOMAIN}
        )
        new = labels[f"component.{DOMAIN}.selector.replace.options.new"]
        # As the owner named it: the one that broke may be one of several.
        names = panel_room.full_names(self.hass)
        options = [SelectOptionDict(value="new", label=new.format(name=name))] + [
            SelectOptionDict(
                value=e.entry_id, label=f"{names[e.entry_id]} ({e.data.get('host')})"
            )
            for e in ordered
        ]
        return self.async_show_form(
            step_id="replace",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        "replace",
                        default=ordered[0].entry_id
                        if ordered[0].data.get("host") == host
                        # H-360: the owner has to choose. With no default at all
                        # HA's page selects the first line, the new panel.
                        else "",
                    ): SelectSelector(
                        SelectSelectorConfig(
                            options=options, mode=SelectSelectorMode.LIST
                        )
                    ),
                    vol.Required("restore", default=True): BooleanSelector(),
                }
            ),
            description_placeholders={"name": name},
        )

    async def _last_copy(self) -> dict[str, str] | None:
        """Names the newest copy of the panel that was paired."""
        assert self.unique_id is not None  # set while pairing
        found = await self.hass.async_add_executor_job(
            partial(
                backup_store.newest,
                backup_store.store_root(self.hass),
                self.unique_id,
                settled=True,
            )
        )
        return found[0]._asdict() if found else None

    async def async_step_pair(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        return await self._credentials("pair", user_input)

    async def _credentials(
        self,
        step: str,
        user_input: dict[str, Any] | None,
        *,
        secret_kind: str = "code",
    ) -> ConfigFlowResult:
        errors = {}
        field = "code" if self._client.tls else "token"
        if user_input is not None:
            try:
                if self._client.tls:
                    if not _allow_attempt(self.hass, self._client.device_id):
                        raise LinkPairError("rate_limited")
                    token = await self._client.pair(
                        user_input[field], secret_kind=secret_kind
                    )
                    self.hass.data[f"{DOMAIN}.pair_attempts"].pop(
                        self._client.device_id, None
                    )
                else:
                    token = user_input[field]
                    await self._client.connect(token)
            except Exception as err:
                # H-361: another panel, or this one flashed again: a new id and
                # certificate. It was not sent the code; only a new pairing can help.
                errors["base"] = (
                    "panel_reflashed"
                    if step == "reauth_confirm"
                    and (
                        isinstance(err, FingerprintMismatch)
                        or str(err) == "wrong_device"
                    )
                    else _error(err)
                )
            finally:
                await self._client.close()
            if not errors:
                hello = self._client.hello
                assert hello is not None  # pair/connect completed the handshake
                data = {
                    **self._address,
                    "fingerprint": self._client.fingerprint,
                    "device_id": hello.id,
                    "token": token,
                }
                if step == "reauth_confirm":
                    await async_revoke(self.hass, self._get_reauth_entry())
                    return self.async_update_reload_and_abort(
                        self._get_reauth_entry(),
                        data_updates={**data, "panel_revoked": False},
                        title=hello.name,
                    )
                self._abort_if_unique_id_configured()
                self._paired = (hello.name, data)
                if self._replaceable():
                    return await self.async_step_replace()
                await async_hint_dashboard(self.hass)
                return self._create(hello.name, data)
        await async_serve(self.hass)
        return self.async_show_form(
            step_id=step,
            data_schema=vol.Schema({vol.Required(field): _SECRET}),
            description_placeholders={"name": self._name, **HELP},
            errors=errors,
        )


class LumioOptionsFlow(SetupSteps):
    _battery: set[str]
    _battery_meters = False  # the two fields of the battery are in the form
    _own: dict[str, Any]

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if self.source == START or self._take_over():  # right after pairing
            return await self.async_step_setup()
        menu = [
            "setup",
            "firmware",
            "assistant",
            "security",
            "electricity",
        ]
        if self.config_entry.state is ConfigEntryState.LOADED:
            caps = self.config_entry.runtime_data.client.hello.caps
            steps = (
                "energy_roles",
                "camera_stills",
                "camera_stream",
                "set_wifi",
                "set_pin",
            )
            menu.extend(step for step in steps if step in caps)
        return self.async_show_menu(
            step_id="init",
            menu_options=menu,
            description_placeholders={"dashboards_url": ADD_DASHBOARD_URL},
        )

    async def async_step_assistant(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The whole Gemini voice assistant on one page (PLAN-038, PLAN-039).

        What people change comes first. The rest is folded away, and a setting that
        does nothing here is not shown: it keeps its value.
        """
        voice = await self._module("voice")
        status = voice.async_status(self.hass, self.config_entry)
        first, more, shown = await self._assistant_fields(voice, status)
        errors = {}
        if user_input is not None:
            fields = {**user_input, **user_input.get(_MORE, {})}
            try:
                await voice.async_configure(
                    self.hass,
                    self.config_entry,
                    api_key=fields.get("api_key") or None,
                    name=fields.get("name"),
                    rules=None if fields.get("restore_rules") else fields.get("rules"),
                    reset=fields.get("restore_rules", False),
                    language=fields.get("language"),
                    # Left alone, a voice picked on HA's own Assist page stays.
                    reader=fields["reader"]
                    if fields["reader"] != shown["reader"]
                    else None,
                    live={
                        key: None if fields[name] == AUTO else fields[name]
                        for key, name in (("on", "live"), ("voice", "live_voice"))
                        if name in fields and fields[name] != shown[name]
                    },
                    # A field that was shown and is now empty clears the setting.
                    offline_voice=fields.get("offline_voice", "")
                    if "offline_voice" in more
                    else None,
                    cloud_stt=fields.get("cloud_stt"),
                    session={
                        key: int(fields[key]) if spec[0] is int else fields[key]
                        for key, spec in VOICE_SESSION.items()
                        if key in fields
                    },
                    wake_word={
                        "enabled": fields["wake_word"],
                        "id": fields.get("wake_word_id") or shown["wake_word_id"],
                    },
                    # The user turns the phrase on for this panel: it follows.
                    turn_on=fields["wake_word"] and not shown["wake_word"],
                )
            except HomeAssistantError as err:
                errors["base"] = VOICE_ERRORS.get(err.translation_key, "unknown")
            else:
                return self.async_abort(reason="assistant_saved")
        # Without a key the next thing to do is to get one.
        picture = "voice-use" if status["key_hint"] else "voice-key"
        return self.async_show_form(
            step_id="assistant",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema(
                    {**first, vol.Required(_MORE): section(vol.Schema(more), _FOLDED)}
                ),
                user_input or {**shown, _MORE: shown},
            ),
            errors=errors,
            description_placeholders={
                "key_url": API_KEY_URL,
                "key_hint": status["key_hint"] or "—",
                "picture": f"{PICTURES_URL}/{picture}",
            },
        )

    async def _assistant_fields(
        self, voice: ModuleType, status: dict[str, Any]
    ) -> tuple[dict[vol.Marker, Any], dict[vol.Marker, Any], dict[str, Any]]:
        """Fields of the page, fields of its folded part, and the values they show."""
        wake, session = status["wake_word"], status["session"]
        stored = self.config_entry.data.get(voice.VOICE, {})
        words = dict(await voice.async_wake_words(self.hass, stored))
        word = wake["id"] or (
            WAKE_WORD if WAKE_WORD in words else next(iter(words), None)
        )
        shown = {
            **session,
            "wake_word": wake["enabled"],
            "wake_word_id": word,
            "reader": (status["reader"] or {}).get("id") or AUTO,
            "language": status["language"] or self._language,
            "live": status["live"]["on"],
            "live_voice": status["live"]["voice"] or AUTO,
            "cloud_stt": status.get("cloud_stt", False),
            **{
                key: status[key]
                for key in ("name", "rules", "offline_voice")
                if status.get(key)
            },
        }
        first: dict[vol.Marker, Any] = {}
        more: dict[vol.Marker, Any] = {}
        (more if status["key_hint"] else first)[vol.Optional("api_key")] = _SECRET
        first[vol.Required("wake_word")] = BooleanSelector()
        if words:
            assert word is not None
            words.setdefault(word, voice.phrase(word))  # chosen on another engine
            first[vol.Required("wake_word_id")] = _dropdown(
                words, custom=voice.typing_engine(self.hass) is not None
            )
        first[vol.Required("follow_up")] = BooleanSelector()
        readers = voice_options(
            self.hass,
            voice.spoken(self.hass, self.config_entry),
            int(self._language == "en"),
            voice.quickest(self.hass, self.config_entry)[1],
            voice.engines(self.hass, self.config_entry),
        )
        # One whose engine is still loading, or gone, is there by its name alone.
        readers.setdefault(shown["reader"], (status["reader"] or {}).get("name", ""))
        first[vol.Required("reader")] = _dropdown(readers)
        runtime = getattr(self.config_entry, "runtime_data", None)
        if runtime and CAP_LIVE in runtime.client.hello.caps:  # C-076
            first[vol.Required("live")] = BooleanSelector()
            english = self._language == "en"
            same = voice.live_voice(self.hass, stored, own=False)
            first[vol.Required("live_voice")] = _dropdown(
                {AUTO: SAME[english].format(name=same)}
                | {
                    one["id"]: f"{one['name']} · {one['about']}"
                    for one in stars(int(english))
                }
            )
        first[vol.Optional("name")] = vol.All(str, vol.Length(min=1, max=40))
        first[vol.Required("language")] = SelectSelector(
            SelectSelectorConfig(
                options=["vi", "en"],
                translation_key="voice_language",
                mode=SelectSelectorMode.LIST,
            )
        )
        more[vol.Optional("rules")] = TextSelector(TextSelectorConfig(multiline=True))
        more[vol.Optional("restore_rules", default=False)] = BooleanSelector()
        store = getattr(runtime, "voice_firmware", None)
        packs = {
            pack["package"]: f"{pack['package']} {pack['versionName']}"
            for pack in voice_packs(store.latest_manifest() if store else None)
        }
        if packs or "offline_voice" in shown:
            more[vol.Optional("offline_voice")] = _dropdown(packs, custom=True)
        if voice.cloud_stt_entity(self.hass):
            # PLAN-075 b7: Google Cloud STT, only once HA has that integration.
            more[vol.Required("cloud_stt")] = BooleanSelector()
        for key, (kind, low, high, default) in VOICE_SESSION.items():
            if key == "follow_up" or (
                key not in _SESSION_SHOWN and session[key] == default
            ):
                continue
            if kind is bool:
                more[vol.Required(key)] = BooleanSelector()
                continue
            assert low is not None and high is not None  # int settings have bounds
            more[vol.Required(key)] = NumberSelector(
                NumberSelectorConfig(
                    min=low,
                    max=high,
                    step=_SESSION_STEPS.get(key, 1),
                    mode=NumberSelectorMode.SLIDER,
                )
            )
        return first, more, shown

    async def async_step_security(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """PLAN-042 Q6: HA alarm code the panel may use after its admin PIN."""
        if user_input is not None:
            security = dict(self.config_entry.data.get(SECURITY) or {})
            if user_input.get("clear_alarm_code"):
                security.pop("alarm_code", None)
            elif user_input.get("alarm_code"):
                security["alarm_code"] = user_input["alarm_code"]
            self.hass.config_entries.async_update_entry(
                self.config_entry,
                data={**self.config_entry.data, SECURITY: security},
            )
            return self.async_abort(reason="security_saved")
        stored = bool((self.config_entry.data.get(SECURITY) or {}).get("alarm_code"))
        return self.async_show_form(
            step_id="security",
            data_schema=vol.Schema(
                {
                    vol.Optional("alarm_code"): _SECRET,
                    vol.Optional("clear_alarm_code", default=False): bool,
                }
            ),
            description_placeholders={"stored": "✓" if stored else "—"},
        )

    async def async_step_set_wifi(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        schema = vol.Schema(
            {
                vol.Required("ssid"): str,
                vol.Required("security", default="wpa"): vol.In(("wpa", "open", "wep")),
                vol.Optional("password"): _SECRET,
                vol.Optional("hidden", default=False): bool,
            }
        )
        return await self._control_form("set_wifi", schema, user_input)

    async def async_step_set_pin(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        return await self._control_form(
            "set_pin", vol.Schema({vol.Required("pin"): _SECRET}), user_input
        )

    async def _control_form(
        self, cmd: str, schema: vol.Schema, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        request = current_request.get()
        if request is not None and not request[KEY_HASS_USER].is_admin:
            raise Unauthorized()
        # translation_key may be None for errors raised outside send_control.
        errors: dict[str, Any] = {}
        if user_input is not None:
            args = dict(user_input)
            if cmd == "set_wifi" and not args.get("password"):
                args.pop("password", None)
            try:
                await send_control(self.config_entry, cmd, args)
            except HomeAssistantError as err:
                errors["base"] = err.translation_key
            else:
                return self.async_abort(reason=f"{cmd}_complete")
        return self.async_show_form(
            step_id=cmd,
            data_schema=schema,
            description_placeholders=HELP,
            errors=errors,
        )

    async def async_step_electricity(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """PLAN-050 B17: energy sensor and editable EVN residential tiers."""
        errors: dict[str, str] = {}
        stored = dict(self.config_entry.options.get(energy.CONF_ELECTRICITY) or {})
        if user_input is not None:
            try:
                energy.parse_tiers(user_input[energy.CONF_TIERS])
            except ValueError:
                errors[energy.CONF_TIERS] = "invalid_tiers"
            else:
                options = dict(self.config_entry.options)
                if user_input.get(energy.CONF_ENTITY):
                    options[energy.CONF_ELECTRICITY] = {
                        energy.CONF_ENTITY: user_input[energy.CONF_ENTITY],
                        energy.CONF_TIERS: user_input[energy.CONF_TIERS],
                        energy.CONF_VAT: user_input[energy.CONF_VAT],
                    }
                else:
                    options.pop(energy.CONF_ELECTRICITY, None)
                return self.async_create_entry(title="", data=options)
        defaults = {
            energy.CONF_TIERS: energy.format_tiers(energy.DEFAULT_TIERS),
            energy.CONF_VAT: energy.default_vat(),
            **stored,
        }
        schema = vol.Schema(
            {
                vol.Optional(energy.CONF_ENTITY): EntitySelector(
                    EntitySelectorConfig(domain="sensor", device_class="energy")
                ),
                vol.Required(energy.CONF_TIERS): TextSelector(),
                vol.Required(energy.CONF_VAT): NumberSelector(
                    NumberSelectorConfig(
                        min=0, max=20, step=0.5, mode=NumberSelectorMode.BOX
                    )
                ),
            }
        )
        return self.async_show_form(
            step_id="electricity",
            description_placeholders=HELP,
            data_schema=self.add_suggested_values_to_schema(
                schema, user_input or defaults
            ),
            errors=errors,
        )

    async def async_step_energy_roles(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """C-033: where the energy tiles get their data, for the whole house."""
        field = energy_roles.CONF_SOURCE
        errors: dict[str, str] = {}
        name = ""
        own = energy_roles.own_sensors(self.hass)
        if user_input is not None:
            meters = energy_roles.METER_FIELDS if self._battery_meters else ()
            # Left empty, a field is not there: then it is no longer chosen.
            own = {key: value for key, value in own.items() if key not in meters}
            own |= {key: user_input[key] for key in meters if user_input.get(key)}
            if user_input[field] == energy_roles.MANUAL:
                self._own = own
                return await self.async_step_energy_roles_manual()
            if problem := energy_roles.rejected(self.hass, own, meters):
                wrong, error, name = problem
                errors[wrong] = error
            else:
                await energy_roles.async_save(self.hass, user_input[field], own)
                return self.async_abort(reason="energy_roles_saved")
        source = SelectSelector(
            SelectSelectorConfig(
                options=[energy_roles.DASHBOARD, energy_roles.MANUAL],
                translation_key="energy_source",
                mode=SelectSelectorMode.LIST,
            )
        )
        stored = energy_roles.stored_source(self.hass)
        schema: dict[vol.Marker, Any] = {vol.Required(field, default=stored): source}
        # The dashboard has no place for these two; without a battery nobody needs them.
        now = None
        if stored == energy_roles.DASHBOARD:
            now = await energy_roles.async_meters(self.hass)
        self._battery_meters = now is not None
        if now is not None:
            for key in energy_roles.METER_FIELDS:
                schema[vol.Optional(key)] = self._energy_sensor(key)
        return self.async_show_form(
            step_id="energy_roles",
            data_schema=self.add_suggested_values_to_schema(vol.Schema(schema), own),
            errors=errors,
            description_placeholders={
                "entity": name,
                "volt_now": "—",
                "amp_now": "—",
                **(now or {}),
            },
        )

    @staticmethod
    def _energy_sensor(key: str) -> EntitySelector:
        units = [*energy_roles.UNITS[key]]
        return EntitySelector(
            EntitySelectorConfig(
                filter={"domain": "sensor", "unit_of_measurement": units},
                multiple=key in energy_roles.MULTIPLE_FIELDS,
            )
        )

    async def async_step_energy_roles_manual(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        name = ""
        own = user_input
        if own is None:
            own = self._own
        elif problem := energy_roles.rejected(self.hass, own):
            field, error, name = problem
            errors[field] = error
        else:
            await energy_roles.async_save(self.hass, energy_roles.MANUAL, own)
            return self.async_abort(reason="energy_roles_saved")
        schema: dict[vol.Marker, Any] = {}
        for key in (
            "solar_power",
            "solar_energy",
            "grid_power",
            "grid_invert",
            "grid_import",
            "grid_export",
            "grid_sells",
            "battery_power",
            "battery_invert",
            "battery_soc",
            "battery_voltage",
            "battery_current",
            "battery_charge",
            "battery_discharge",
            "home_power",
            "home_energy",
        ):
            schema[vol.Optional(key)] = (
                self._energy_sensor(key)
                if key in energy_roles.UNITS
                else BooleanSelector()
            )
        meters: dict[str, str] = {}
        if energy_roles.stored_source(self.hass) == energy_roles.MANUAL:
            meters = await energy_roles.async_meters(self.hass) or {}
        return self.async_show_form(
            step_id="energy_roles_manual",
            data_schema=self.add_suggested_values_to_schema(vol.Schema(schema), own),
            errors=errors,
            description_placeholders={
                "grid_now": energy_roles.reading(self.hass, own.get("grid_power")),
                "battery_now": energy_roles.reading(
                    self.hass, own.get("battery_power")
                ),
                "volt_now": "—",
                "amp_now": "—",
                **meters,
                "entity": name,
                "max": str(ENERGY_GROUPS["solar"]),
            },
        )

    async def async_step_camera_stills(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """C-028: cameras whose tiles only load a picture when tapped."""
        options = self.config_entry.options
        if user_input is not None:
            changes = camera_stills.changed(
                self.hass,
                self._battery,  # as offered, not as of now
                options,
                user_input.get(camera_stills.CONF_CAMERAS, []),
            )
            return self.async_create_entry(
                title="", data={**options, camera_stills.CONF_CAMERA_STILLS: changes}
            )
        self._battery = camera_stills.battery_cameras(self.hass)
        schema = vol.Schema(
            {
                vol.Optional(camera_stills.CONF_CAMERAS): EntitySelector(
                    EntitySelectorConfig(domain="camera", multiple=True)
                )
            }
        )
        offered = sorted(camera_stills.picked(self._battery, options))
        return self.async_show_form(
            step_id="camera_stills",
            data_schema=self.add_suggested_values_to_schema(
                schema, {camera_stills.CONF_CAMERAS: offered}
            ),
        )

    async def async_step_camera_stream(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """C-029: videos converted at once, one number for the whole house."""
        field = camera_stream.CONF_LIMIT
        if user_input is not None:
            await camera_stream.async_set_limit(self.hass, int(user_input[field]))
            return self.async_abort(reason="camera_stream_saved")
        return self.async_show_form(
            step_id="camera_stream",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        field, default=camera_stream.limit(self.hass)
                    ): NumberSelector(
                        NumberSelectorConfig(
                            min=0,
                            max=camera_transcode.MAX_LIMIT,
                            step=1,
                            mode=NumberSelectorMode.BOX,
                        )
                    )
                }
            ),
        )

    async def async_step_firmware(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            data = {CONF_CHANNEL: user_input[CONF_CHANNEL]}
            token = user_input.get(CONF_GITHUB_TOKEN, "").strip()
            if token:
                try:
                    if await valid_token(self.hass, token):
                        data[CONF_GITHUB_TOKEN] = token
                    else:
                        errors["base"] = "invalid_auth"
                except ClientError, TimeoutError:
                    errors["base"] = "cannot_connect"
            if not errors:
                # Keep other steps' options (electricity); a blank token drops it.
                kept = {
                    key: value
                    for key, value in self.config_entry.options.items()
                    if key not in (CONF_CHANNEL, CONF_GITHUB_TOKEN)
                }
                return self.async_create_entry(title="", data={**kept, **data})
        channel = (user_input or self.config_entry.options).get(CONF_CHANNEL, "stable")
        return self.async_show_form(
            step_id="firmware",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_CHANNEL, default=channel): vol.In(
                        ("stable", "beta")
                    ),
                    vol.Optional(CONF_GITHUB_TOKEN): _SECRET,
                }
            ),
            errors=errors,
        )
