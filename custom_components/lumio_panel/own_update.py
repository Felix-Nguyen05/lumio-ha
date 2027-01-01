# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""C-055: this integration's version, update and restart, for the panels.

A panel has an account without administrator rights, and the Marketplace only installs
for somebody who accepted its warning. So the panel asks here, and this does the two
things it may: put in the newest Lumio Panel, and restart Home Assistant.
"""

import asyncio
import json
import logging
import re
from http import HTTPStatus
from pathlib import Path
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from aiohttp import ClientError, ClientTimeout
from awesomeversion import AwesomeVersion
from homeassistant.components import websocket_api
from homeassistant.components.homeassistant import SERVICE_HOMEASSISTANT_RESTART
from homeassistant.components.update import (
    ATTR_IN_PROGRESS,
    ATTR_LATEST_VERSION,
    ATTR_RELEASE_URL,
    ATTR_UPDATE_PERCENTAGE,
    ATTR_VERSION,
    SERVICE_INSTALL,
)
from homeassistant.components.update import DOMAIN as UPDATE_DOMAIN
from homeassistant.components.websocket_api.decorators import (
    async_response,
    websocket_command,
)
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE
from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import DOMAIN as HA_DOMAIN
from homeassistant.core import CoreState, HomeAssistant, State, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.loader import async_get_integration
from homeassistant.util.hass_dict import HassKey

from . import panel_room
from .const import DOMAIN
from .entries import panel_entries
from .firmware import API, headers

if TYPE_CHECKING:
    from homeassistant.auth.models import User
    from homeassistant.components.websocket_api.connection import ActiveConnection

_LOGGER = logging.getLogger(__name__)
_OWN: HassKey[OwnUpdate] = HassKey(f"{DOMAIN}_own_update")
_STORES = ("marketplace", "hacs")
# GitHub's number of lumio-ha: the unique id of its update entity in either store.
_REPO_ID = "1465328126"
_REPO_URL = re.compile(r"/lumio-ha(/|$)")
_LATEST = API / "repos" / "Felix-Nguyen05" / "lumio-ha" / "releases" / "latest"
_TAG = re.compile(r"v?([0-9]+\.[0-9]+\.[0-9]+(?:b[0-9]+)?)")
_MANIFEST = Path(__file__).with_name("manifest.json")
ASK_AGAIN = 60.0  # s between two questions to GitHub that it answered


class Refused(Exception):
    """Its text is the error code of the answer."""


def _version(tag: object) -> AwesomeVersion | None:
    match = _TAG.fullmatch(tag) if isinstance(tag, str) else None
    return AwesomeVersion(match[1]) if match else None


def _on_disk() -> str | None:
    """What the next start runs. None while an install replaces the files."""
    try:
        version = json.loads(_MANIFEST.read_text("utf-8"))["version"]
    except OSError, ValueError, KeyError, TypeError:
        return None
    return version if isinstance(version, str) else None


class OwnUpdate:
    """Once for the whole house, however many panels ask."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._lock = asyncio.Lock()
        self._tag: str | None = None  # the newest release, as GitHub said
        self._asked: float | None = None
        self._job: asyncio.Task[None] | None = None
        self._failed = False
        self._restarting = False

    async def async_look(self) -> None:
        """Ask GitHub: the Marketplace may see a release up to two days later."""
        now = self._hass.loop.time
        async with self._lock:
            if self._asked is not None and now() - self._asked < ASK_AGAIN:
                return
            try:
                async with async_get_clientsession(self._hass).get(
                    _LATEST, headers=headers(None), timeout=ClientTimeout(total=15)
                ) as response:
                    if response.status != HTTPStatus.OK:
                        raise ValueError(response.status)
                    self._tag = (await response.json())["tag_name"]
            except (ClientError, TimeoutError, ValueError, KeyError, TypeError) as err:
                _LOGGER.debug("No answer about the newest Lumio Panel: %r", err)
                return
            self._asked = now()

    @callback
    def _entity(self) -> State | None:
        """The update entity of this integration. None: it was installed by hand."""
        for row in er.async_get(self._hass).entities.values():
            if row.domain != UPDATE_DOMAIN or row.platform not in _STORES:
                continue
            state = self._hass.states.get(row.entity_id)
            if state and (
                row.unique_id == _REPO_ID
                or _REPO_URL.search(state.attributes.get(ATTR_RELEASE_URL) or "")
            ):
                return state
        return None

    def _newest(self, entity: State | None) -> str | None:
        """The tag to install: GitHub's, or a beta that the store was told to offer."""
        offered = entity.attributes.get(ATTR_LATEST_VERSION) if entity else None
        tags = [tag for tag in (self._tag, offered) if _version(tag)]
        return max(tags, key=_version) if tags else None

    def _installing(self, entity: State | None) -> bool:
        return (self._job is not None and not self._job.done()) or bool(
            entity and entity.attributes.get(ATTR_IN_PROGRESS)
        )

    async def async_status(self) -> dict[str, Any]:
        running = str((await async_get_integration(self._hass, DOMAIN)).version)
        installed = await self._hass.async_add_executor_job(_on_disk) or running
        entity = self._entity()
        tag, have = self._newest(entity), _version(installed)
        newest = _version(tag)
        if self._restarting:
            state = "restarting"
        elif self._installing(entity):
            state = "installing"
        elif newest and have and newest > have:
            state = "available"
        elif installed != running:
            state = "restart"
        else:
            state = "current" if newest else "unknown"
        percent = entity.attributes.get(ATTR_UPDATE_PERCENTAGE) if entity else None
        return {
            "state": state,
            "version": running,
            "installed": installed,
            "latest": str(newest) if newest else None,
            "can_install": bool(entity and entity.state != STATE_UNAVAILABLE),
            "progress": round(percent)
            if state == "installing" and isinstance(percent, int | float)
            else None,
            "problem": "install_failed"
            if self._failed and state == "available"
            else None,
            "ha_version": HA_VERSION,
        }

    async def async_install(self, name: str) -> None:
        """Start it; how it goes is in the status."""
        status = await self.async_status()
        entity = self._entity()
        if status["state"] in ("installing", "restarting"):
            raise Refused("busy")
        if status["state"] != "available":
            raise Refused("nothing_new")
        if entity is None or not status["can_install"]:
            raise Refused("not_managed")
        tag = self._newest(entity)
        _LOGGER.info("Lumio Panel %s asked for on %s", tag, name)
        self._job = self._hass.async_create_background_task(
            self._install(entity.entity_id, tag), "Update Lumio Panel"
        )

    async def _install(self, entity_id: str, tag: str | None) -> None:
        self._failed = True  # until the new files are there, whatever goes wrong
        try:
            # Without a user: a panel never saw the warning its owner accepted.
            # With the version: the store may not have heard of it yet.
            await self._hass.services.async_call(
                UPDATE_DOMAIN,
                SERVICE_INSTALL,
                {ATTR_ENTITY_ID: entity_id, ATTR_VERSION: tag},
                blocking=True,
            )
        except HomeAssistantError as err:
            _LOGGER.warning("Lumio Panel %s was not installed: %s", tag, err)
            return
        installed = await self._hass.async_add_executor_job(_on_disk)
        self._failed = _version(installed) != _version(tag)

    async def async_restart(self, name: str) -> None:
        """Home Assistant checks its configuration first, and stays if it is broken."""
        if (
            self._restarting
            or self._hass.state is not CoreState.running
            or self._installing(self._entity())
        ):
            raise Refused("busy")
        self._restarting = True
        # A warning, so that the log says why the house was without it for a while.
        _LOGGER.warning("Home Assistant restarts, as asked for on %s", name)
        try:
            await self._hass.services.async_call(
                HA_DOMAIN, SERVICE_HOMEASSISTANT_RESTART, blocking=True
            )
        except Exception as err:  # the Supervisor has errors of its own
            self._restarting = False
            _LOGGER.warning("Home Assistant did not restart: %s", err)
            raise Refused("refused") from err


@callback
def _caller(hass: HomeAssistant, user: User) -> str | None:
    """Who asks: a panel, or an administrator. None: nobody who may."""
    for entry in panel_entries(hass, include_ignore=False):
        if entry.data.get("panel_user_id") == user.id:
            return panel_room.full_names(hass)[entry.entry_id]
    return (user.name or "Home Assistant") if user.is_admin else None


async def _answer(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any], do: str
) -> None:
    if (name := _caller(hass, connection.user)) is None:
        connection.send_error(msg["id"], "unauthorized", "Not a Lumio panel")
        return
    own = hass.data[_OWN]
    try:
        if do == "install":
            await own.async_install(name)
        elif do == "restart":
            await own.async_restart(name)
        elif msg["look"]:
            await own.async_look()
    except Refused as err:
        connection.send_error(msg["id"], str(err), "Not now")
        return
    connection.send_result(msg["id"], await own.async_status())


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/integration/status",
        vol.Optional("look", default=False): bool,
    }
)
@async_response
async def _ws_status(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    await _answer(hass, connection, msg, "status")


@websocket_command({vol.Required("type"): f"{DOMAIN}/integration/install"})
@async_response
async def _ws_install(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    await _answer(hass, connection, msg, "install")


@websocket_command({vol.Required("type"): f"{DOMAIN}/integration/restart"})
@async_response
async def _ws_restart(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    await _answer(hass, connection, msg, "restart")


@callback
def async_setup(hass: HomeAssistant) -> None:
    hass.data[_OWN] = OwnUpdate(hass)
    for command in (_ws_status, _ws_install, _ws_restart):
        websocket_api.async_register_command(hass, command)
