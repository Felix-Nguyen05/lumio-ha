# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""HA bindings for an authenticated, push-only Lumio Link connection."""

import asyncio
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from . import LumioData, panel_room, voice
from .client import (
    FingerprintMismatch,
    LinkAuthError,
    LinkCommandError,
    LinkConnectionError,
    LumioLinkClient,
)
from .const import (
    DOMAIN,
    EVENT_CARD_TAPPED,
    EVENT_MEDIA_ENDED,
    EVENT_PAGE_CHANGED,
    EVENT_PIN_FAILED,
    EVENT_SCENE_ACTIVATED,
    EVENT_UNLOCK_HELD,
    EVENT_UPDATE_INSTALLED,
    EVENT_UPDATE_ROLLED_BACK,
    HELP,
    ROLLBACK_ISSUE,
    ROM_NOTICE,
    ROMS_TOLD,
)
from .credentials import async_provision, async_revoke
from .protocol import (
    ROLLBACK_REASONS,
    Hello,
    valid_crash_event,
    valid_panel_event,
    valid_rom_rollback,
    valid_thermal_zones,
)
from .screenshot import Screenshot
from .templates import STORE_KEY

_LOGGER = logging.getLogger(__name__)
type LumioConfigEntry = ConfigEntry[LumioData]
_WIFI_CONFIRM_TIMEOUT = 35
_WIFI_FIELDS = {
    "wifi_change": "status",
    "wifi_applied": "ssid",
    "wifi_reverted": "ssid_old",
}
_PANEL_EVENTS = {
    "card_tapped": EVENT_CARD_TAPPED,
    "scene_activated": EVENT_SCENE_ACTIVATED,
    "unlock_held": EVENT_UNLOCK_HELD,
    "page_changed": EVENT_PAGE_CHANGED,
}
_EVENTS = {
    "update_installed": EVENT_UPDATE_INSTALLED,
    "update_rolled_back": EVENT_UPDATE_ROLLED_BACK,
    "pin_failed": EVENT_PIN_FAILED,
    "media_ended": EVENT_MEDIA_ENDED,
}


def entry_client(hass: HomeAssistant, entry: LumioConfigEntry) -> LumioLinkClient:
    data = entry.data
    client = LumioLinkClient(
        async_get_clientsession(hass),
        data["host"],
        data["port"],
        data["fingerprint"],
        tls=data["fingerprint"] is not None or data.get("tls", True),
    )
    client.device_id = data["device_id"]
    return client


async def unpair(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    await async_revoke(hass, entry, remove_user=True)
    client = entry_client(hass, entry)
    try:
        await client.connect(entry.data["token"])
        await client.command("unpair", {})
    except LinkConnectionError, LinkAuthError, LinkCommandError:
        pass
    finally:
        await client.close()


class LumioCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Each publication carries the latest authenticated state snapshot."""

    config_entry: LumioConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: LumioConfigEntry, client: LumioLinkClient
    ) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN, config_entry=entry)
        self.client = client
        self._roms_tried: set[str] = set()  # on this connection
        self._wifi_reply: asyncio.Future[str] | None = None
        self._wifi_request_id: int | None = None
        self.wifi_status: str | None = None
        self.screenshot: Screenshot | None = None  # C-063
        self.last_update_success = False
        self._logged_unavailable = False
        self.data = {}
        client.on_state = self._state
        client.on_connection = self._connection_changed
        client.on_event = self._event
        client.on_auth_error = lambda: entry.async_start_reauth(hass)
        client.on_wrong_device = self._wrong_device

    @property
    def _issue_id(self) -> str:
        return f"wrong_device_{self.config_entry.entry_id}"

    @callback
    def _wrong_device(self) -> None:
        # Another panel answers at the stored address; reconfigure fixes it.
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            self._issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.ERROR,
            translation_key="wrong_device",
            translation_placeholders={
                "name": self.config_entry.title,
                "host": self.config_entry.data["host"],
                **HELP,
            },
        )

    @property
    def hello(self) -> Hello:
        """The panel identity; start() connects before anything reads it."""
        hello: Hello | None = self.client.hello
        assert hello is not None
        return hello

    @callback
    def _check_firmware(self) -> None:
        """A v1-only panel lacks every control; updating the app restores them."""
        issue_id = f"outdated_firmware_{self.config_entry.entry_id}"
        if "config" in self.hello.caps:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="outdated_firmware",
            translation_placeholders={
                "name": self.config_entry.title,
                "version": self.hello.sw_version,
            },
        )

    @property
    def rom_rollback(self) -> dict[str, Any] | None:
        """{code, from} of the ROM the panel took back, until it runs another one."""
        issue = ir.async_get(self.hass).async_get_issue(DOMAIN, self._rollback_id)
        return issue.data if issue else None

    @property
    def _rollback_id(self) -> str:
        return ROLLBACK_ISSUE.format(self.config_entry.entry_id)

    @callback
    def _rom_rolled_back(self, data: dict[str, Any]) -> None:
        if self._runs_another(self.data, data["from"]):
            return  # told late: the panel has moved on since
        code = data.get("code")
        if type(code) is not int or not 0 < code < 10**9:  # as Core reads it
            code = None
        reason = data.get("reason")
        known = self.rom_rollback
        if known and known["code"] != code:
            # An ignored repair stays ignored; another ROM is news again.
            ir.async_delete_issue(self.hass, DOMAIN, self._rollback_id)
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            self._rollback_id,
            data={"code": code, "from": data["from"]},
            is_fixable=False,
            is_persistent=True,  # the panel tells it once
            severity=ir.IssueSeverity.WARNING,
            translation_key="rom_rolled_back_"
            + (reason if reason in ROLLBACK_REASONS else "unknown"),
            translation_placeholders={
                "name": self.config_entry.title,
                "version": data["version"],
                "from": data["from"],
            },
        )
        self.async_update_listeners()

    @staticmethod
    def _runs_another(state: dict[str, Any], rom: str) -> bool:
        return state.get("rom_version") not in (None, "", rom)

    @callback
    def _state(self, data: dict[str, Any]) -> None:
        known = self.rom_rollback
        if known and self._runs_another(data, known["from"]):
            ir.async_delete_issue(self.hass, DOMAIN, self._rollback_id)
        self.async_set_updated_data(data)
        panel_room.async_take(self.hass, self.config_entry, data)
        found = data.get("update_found")
        if found and found["kind"] == "rom":
            self.async_tell_rom(found["version"])

    @callback
    def async_tell_rom(self, version: str) -> None:
        """C-022c: one notice on the panel for each new ROM, whoever found it."""
        issue = ir.async_get(self.hass).async_get_issue(DOMAIN, self._rollback_id)
        left = (issue.translation_placeholders or {}).get("version") if issue else None
        if (
            not self.available
            or version in (self.data.get("rom_version"), left)
            or version in self._roms_tried
            or version in self.config_entry.data.get(ROMS_TOLD, ())
        ):
            return
        self._roms_tried.add(version)
        self.config_entry.async_create_background_task(
            self.hass, self._tell_rom(version), "Lumio ROM notice"
        )

    async def _tell_rom(self, version: str) -> None:
        lang = "vi" if (self.hass.config.language or "").startswith("vi") else "en"
        title, message = ROM_NOTICE[lang]
        try:
            await self.client.command(
                "notify", {"title": title, "message": message.format(version=version)}
            )
        except LinkCommandError as err:
            _LOGGER.debug("ROM notice not shown: %s", err.code)
            return  # the next connection tries again
        entry = self.config_entry
        told = [*entry.data.get(ROMS_TOLD, ()), version]
        self.hass.config_entries.async_update_entry(
            entry, data={**entry.data, ROMS_TOLD: told}
        )

    @property
    def available(self) -> bool:
        return self.last_update_success

    @callback
    def _connection_changed(self, connected: bool) -> None:
        self.hass.data[STORE_KEY].connection_changed(self.client, connected)
        if connected:
            ir.async_delete_issue(self.hass, DOMAIN, self._issue_id)
            self._check_firmware()
            if "voice" in self.config_entry.data:
                # The panel learns the HA-side voice settings on every connection.
                self.config_entry.async_create_background_task(
                    self.hass,
                    voice.async_push(self.hass, self.config_entry),
                    "Lumio voice_config",
                )
        if connected and self._logged_unavailable:
            _LOGGER.info("Panel %s is back online", self.client.device_id)
            self._logged_unavailable = False
        elif not connected and not self._logged_unavailable:
            _LOGGER.info("Panel %s is unavailable", self.client.device_id)
            self._logged_unavailable = True
        # A full snapshot marks the coordinator available on every new connection.
        if not connected:
            if self._wifi_reply is not None and not self._wifi_reply.done():
                self._wifi_reply.set_result("disconnected")
            if self.wifi_status == "pending":
                self.wifi_status = None
            self._roms_tried.clear()
            self.last_update_success = False
            self.async_update_listeners()

    @callback
    def _event(self, name: str, data: dict[str, Any]) -> None:  # noqa: PLR0912 -- one branch per Link event
        if name in _WIFI_FIELDS:
            field = _WIFI_FIELDS[name]
            value = data.get(field)
            if not isinstance(value, str):
                return
            if name == "wifi_change":
                if value not in ("confirmed", "declined", "timeout"):
                    return
                request_id = data.get("request_id")
                if (
                    type(request_id) is int
                    and request_id == self._wifi_request_id
                    and self._wifi_reply is not None
                    and not self._wifi_reply.done()
                ):
                    self._wifi_reply.set_result(value)
            elif name in ("wifi_applied", "wifi_reverted"):
                self.wifi_status = name
                self.async_update_listeners()
            self.hass.bus.async_fire(
                f"{DOMAIN}_{name}", {field: value, "device_id": self.client.device_id}
            )
        elif name == "overheat":
            zones = data.get("thermal_zones")
            if valid_thermal_zones(zones):
                self.hass.bus.async_fire(
                    f"{DOMAIN}_overheat",
                    {"thermal_zones": zones, "device_id": self.client.device_id},
                )
        elif name in _PANEL_EVENTS:
            # Wrong types drop the event, never the link.
            if valid_panel_event(name, data):
                self.hass.bus.async_fire(
                    _PANEL_EVENTS[name], {**data, "device_id": self.client.device_id}
                )
        elif name in _EVENTS:
            self.hass.bus.async_fire(
                _EVENTS[name], {**data, "device_id": self.client.device_id}
            )
            if name == "update_rolled_back":
                if valid_rom_rollback(data):
                    self._rom_rolled_back(data)
                if data.get("reason") != "menu":  # somebody chose that on the panel
                    self._problem("ota_error")
        elif name == "crash_reported" and valid_crash_event(data):
            self._problem(data["kind"], data["crash_id"])

    @callback
    def _problem(self, kind: str, crash_id: str | None = None) -> None:
        # PLAN-048: a fixable repair offers to send a report; nothing is sent yet.
        if analytics := self.hass.data.get(f"{DOMAIN}_analytics"):
            analytics.problem(self.config_entry, self.client.device_id, kind, crash_id)

    def _wifi_accepted(self, number: int) -> None:
        self._wifi_request_id = number
        self.wifi_status = "pending"
        self.async_update_listeners()

    async def async_set_wifi(self, args: dict[str, Any]) -> None:
        # Arm the waiter at the dialog ACK, before the reader handles the next frame.
        if self._wifi_reply is not None:
            raise LinkCommandError("busy")
        self._wifi_request_id = None
        reply = self._wifi_reply = asyncio.get_running_loop().create_future()
        try:
            async with asyncio.timeout(_WIFI_CONFIRM_TIMEOUT):
                await self.client.command(
                    "set_wifi", args, on_accepted=self._wifi_accepted
                )
                status = await asyncio.shield(reply)
        except TimeoutError:
            raise LinkCommandError("wifi_timeout") from None
        finally:
            self._wifi_reply = self._wifi_request_id = None
            if self.wifi_status == "pending":
                self.wifi_status = None
                self.async_update_listeners()
        if status != "confirmed":
            raise LinkCommandError(
                "disconnected" if status == "disconnected" else f"wifi_{status}"
            )

    async def start(self) -> None:
        try:
            await self.client.connect(self.config_entry.data["token"])
            await async_provision(self.hass, self.config_entry, self.client)
        except LinkAuthError, FingerprintMismatch:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN, translation_key="auth_changed"
            ) from None
        except LinkConnectionError as err:
            if str(err) == "wrong_device":
                self._wrong_device()
            raise ConfigEntryNotReady(
                translation_domain=DOMAIN, translation_key="panel_unavailable"
            ) from None

        async def stop(_event: Event) -> None:
            await self.client.close()

        self.config_entry.async_on_unload(
            self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, stop)
        )
