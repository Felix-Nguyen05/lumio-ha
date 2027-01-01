# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Keep copies of how the panels are set up, and put them back (C-060).

For a panel that broke and for a move to another Home Assistant. The copies are made
while all is well, without anybody thinking of them, and lie in Home Assistant; a file
takes them elsewhere. Restoring finds the devices again (backup_match.py), sends the
look as a copy between panels does (copy_settings.py) and lets the panel fetch the rest
as it fetches its own backup (http.BackupView).
"""

import json
import logging
import time
from collections import Counter
from collections.abc import Mapping
from datetime import datetime, timedelta
from http import HTTPStatus
from pathlib import Path
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from aiohttp import web
from homeassistant.components import persistent_notification, websocket_api
from homeassistant.components.http.const import KEY_HASS_USER
from homeassistant.components.websocket_api.decorators import (
    async_response,
    require_admin,
    websocket_command,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import CALLBACK_TYPE, HassJob, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, Unauthorized
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.http import KEY_HASS, HomeAssistantView
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify
from homeassistant.util.hass_dict import HassKey

from . import (
    backup_match,
    backup_store,
    copy_settings,
    home_rule,
    http,
    panel_room,
    screensaver,
)
from .backup_store import AUTO, BEFORE, EXCHANGE, MANUAL, Copy, FileError, Ref
from .const import (
    DOMAIN,
    RESTORE_FAILED,
    RESTORE_LOST,
    RESTORE_WAITING,
    RESTORED,
    RESTORED_TITLE,
)
from .entries import panel_entries
from .protocol import PACK_DEFAULTS
from .screensaver import ImageError
from .services import entry_for_device, fail, panel_caps, send_control

if TYPE_CHECKING:
    from homeassistant.components.websocket_api.connection import ActiveConnection

    from .coordinator import LumioConfigEntry

_LOGGER = logging.getLogger(__name__)
_BACKUPS: HassKey[Backups] = HassKey(f"{DOMAIN}_backups")
AFTER_CHANGE = 600.0  # s without another change: somebody may be arranging cards
DAY = 86400
RETRY = (20.0, 60.0, 180.0, 600.0, 1800.0)  # s: a new panel may still be set up
# Sent as a look of its own, with a preview; what is in the settings too stays out.
_AS_LOOK = ("layout_config", "saver_config")
# Two panels must not both be "Kitchen", and how one hangs on the wall is its own.
_OWN = ("panel_name", "panel_area", "display_flip_180")
_PACKS = ("theme", "icon_set", "tile_set", "sfx_set", "scene_set")


def _ids(copy: Copy) -> set[str]:
    """The devices somebody chose; not those Home Assistant puts on Home itself."""
    states = {**copy["states"]}
    layout = states.get("layout_config")
    if layout and copy["home_auto"]:
        pages = {k: v for k, v in layout["pages"].items() if k != home_rule.HOME}
        states["layout_config"] = {**layout, "pages": pages}
    prefs = copy["backup"]["prefs"]
    left_out = (*_AS_LOOK, "panel_name")
    return backup_match.entity_ids(
        states, {key: value for key, value in prefs.items() if key not in left_out}
    )


def _about(ref: Ref, copy: Copy) -> dict[str, Any]:
    """A copy as the page lists it."""
    layout = copy["states"].get("layout_config", {})
    return {
        **{key: copy["panel"][key] for key in ("name", "area", "model", "app")},
        "panel": ref.panel,
        "copy_id": ref.copy_id,
        "at": copy["at"],
        "kind": copy["kind"],
        "imported": copy["imported"],
        "cards": sum(len(tiles) for tiles in layout.get("pages", {}).values()),
        "devices": len(_ids(copy)),
    }


def _online(entry: LumioConfigEntry) -> bool:
    return (
        entry.state is ConfigEntryState.LOADED
        and entry.runtime_data.coordinator.available
    )


@callback
def _entries(hass: HomeAssistant) -> dict[str, LumioConfigEntry]:
    """By Link id."""
    return {
        entry.unique_id: entry
        for entry in panel_entries(hass, include_ignore=False)
        if entry.unique_id
    }


@callback
def lost_cards(hass: HomeAssistant, entry: LumioConfigEntry) -> int:
    """Cards of devices that this Home Assistant does not have."""
    if not _online(entry):
        return 0
    layout = entry.runtime_data.coordinator.data.get("layout_config") or {}
    ids = backup_match.entity_ids(layout.get("pages", {}))
    return len(ids - backup_match.describe(hass, ids).keys())


class Backups:
    """All copies of the house."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.root = backup_store.store_root(hass)
        self.exchange = backup_store.Exchange(self._async_taken)
        self.last: dict[str, Ref] = {}  # the newest copy of each panel, by its id
        self.keepers: dict[str, _Keeper] = {}  # by entry id, while it is loaded

    # ---- making copies ----

    async def _async_taken(self, panel_id: str, kind: str, settings: Any) -> None:
        """The panel gave its settings. Raises OSError when they cannot be kept."""
        hass, entry = self.hass, _entries(self.hass).get(panel_id)
        if entry is None or not isinstance(settings, dict):
            return
        runtime = getattr(entry, "runtime_data", None)
        data = runtime.coordinator.data or {} if runtime else {}
        states = {key: data[key] for key in backup_store.STATES if data.get(key)}
        layout = states.get("layout_config")
        hello = runtime.client.hello if runtime else None
        label = panel_room.labels(hass)[entry.entry_id]
        copy = backup_store.parse(
            {
                "at": int(time.time()),
                "kind": kind,
                "panel": {
                    "id": panel_id,
                    "name": label["label"],
                    "area": label["area"],
                    "model": hello and hello.model,
                    "app": hello and hello.sw_version,
                },
                "backup": settings,
                "states": states,
                "home_auto": bool(layout)
                and home_rule.is_automatic(hass, entry, layout or {}),
                "size": copy_settings.frame_bytes(entry) if data else 0,
            },
            imported=False,
        )
        if copy is None:  # settings of an app that writes them in another way
            _LOGGER.debug("No copy of %s: the settings are not known", entry.title)
            return
        prefs = copy["backup"]["prefs"]
        ids = backup_match.entity_ids(copy["states"], prefs)
        rooms = backup_match.area_ids(copy["states"].get("layout_config", {}), prefs)
        copy["entities"] = backup_match.describe(hass, ids)
        names = backup_match.area_names(hass)
        copy["areas"] = {room: names[room] for room in rooms & names.keys()}
        folders = [
            screensaver.panel_dir(library.root(hass), panel_id)
            for library in screensaver.LIBRARIES.values()
        ]

        def save() -> Ref:
            # A device that is gone meanwhile is still known by its old name. One that
            # only the home before had is named by the copy that was restored.
            if ids - copy["entities"].keys() or rooms - copy["areas"].keys():
                old = backup_store.every(self.root)
                for _, one in sorted(old, key=lambda item: item[0].panel != panel_id):
                    for key, wanted in (("entities", ids), ("areas", rooms)):
                        for lost in wanted - copy[key].keys() & one[key].keys():
                            if one[key][lost]:
                                copy[key][lost] = one[key][lost]
            return backup_store.save(self.root, copy, folders)

        self.last[panel_id] = await hass.async_add_executor_job(save)

    async def async_make(self, entry: LumioConfigEntry, kind: str) -> Ref:
        """Ask the panel for its settings and keep them. Raises HomeAssistantError."""
        assert entry.unique_id is not None  # config_flow gives every entry one
        panel_id = entry.unique_id
        self.last.pop(panel_id, None)
        self.exchange.asked[panel_id] = kind
        try:
            await send_control(entry, "backup_now", {})
        finally:
            self.exchange.asked.pop(panel_id, None)
        if (ref := self.last.get(panel_id)) is None:
            raise fail("backup_failed")
        return ref

    async def async_load(self, ref: Ref) -> Copy:
        copy = await self.hass.async_add_executor_job(backup_store.load, self.root, ref)
        if copy is None:
            raise fail("backup_copy_missing")
        return copy

    # ---- putting one back ----

    def _find(self, copy: Copy) -> tuple[dict[str, backup_match.Found], dict[str, Any]]:
        home = backup_match.everything(self.hass)
        wanted = {i: copy["entities"].get(i, {}) for i in _ids(copy)}
        return backup_match.find(wanted, home), home

    def _moved(
        self,
        copy: Copy,
        found: Mapping[str, backup_match.Found],
        choice: Mapping[str, str | None],
    ) -> Copy:
        """The copy as it fits this home: what was found, and over it what was said."""
        entities: dict[str, str | None] = {
            old: about.to for old, about in found.items() if about.to
        }
        entities |= {old: new for old, new in choice.items() if old in found}
        areas = backup_match.area_names(self.hass)
        moves = backup_match.find_areas(copy["areas"], areas)
        return backup_match.remap(copy, entities, moves)

    def _settings(self, copy: Copy, entry: LumioConfigEntry) -> dict[str, Any]:
        """What the panel fetches: all but the look, and nothing that is one panel's."""
        left_out: tuple[str, ...] = _AS_LOOK
        source = copy["panel"]["id"]
        if source != entry.unique_id and source in _entries(self.hass):
            left_out = (*left_out, *_OWN)
        prefs = copy["backup"]["prefs"]
        return {key: value for key, value in prefs.items() if key not in left_out}

    async def async_preview(
        self,
        ref: Ref,
        entry: LumioConfigEntry,
        choice: Mapping[str, str | None],
        *,
        lose: bool,
    ) -> dict[str, Any]:
        """What restoring this copy would do; nothing is changed."""
        copy = await self.async_load(ref)
        if not _online(entry):
            raise fail("panel_offline")
        found, home = self._find(copy)
        moved = self._moved(copy, found, choice)
        look = self._look(moved, back=False)
        async with copy_settings.lock(self.hass):
            steps = await copy_settings.async_apply(
                self.hass, look, entry, lose=lose, dry_run=True
            )
        return {
            "copy": _about(ref, copy),
            "devices": _devices(copy, found, home),
            "packs": _packs(copy, entry),
            "settings": len(self._settings(copy, entry)),
            "parts": await copy_settings.async_answer(self.hass, steps),
        }

    def _look(self, copy: Copy, *, back: bool) -> copy_settings.Look:
        return copy_settings.look_of(
            copy["states"],
            copy["home_auto"],
            backup_store.pictures_dir(self.root),
            copy["size"],
            back=back,
        )

    async def async_restore(
        self,
        ref: Ref,
        entry: LumioConfigEntry,
        choice: Mapping[str, str | None] | None = None,
        *,
        lose: bool = False,
        back: bool = False,
    ) -> dict[str, Any]:
        """Put a copy on a panel, which may be another one than it is from.

        back: the way back of an earlier restore; nothing is looked for again.
        """
        hass, panel_id = self.hass, entry.unique_id
        assert panel_id is not None  # config_flow gives every entry one
        copy = await self.async_load(ref)
        if not _online(entry):
            raise fail("panel_offline")
        found: dict[str, backup_match.Found] = {}
        if not back:
            found, _ = self._find(copy)
            copy = self._moved(copy, found, choice or {})
        async with copy_settings.lock(hass):
            before = await self.async_make(entry, BEFORE)
            body = {**copy["backup"], "prefs": self._settings(copy, entry)}
            self.exchange.served[panel_id] = json.dumps(
                body, ensure_ascii=False, separators=(",", ":")
            ).encode()
            try:
                told = await send_control(entry, "restore_backup", {})
            finally:
                self.exchange.served.pop(panel_id, None)
            look, lose = self._look(copy, back=back), lose or back
            steps = await copy_settings.async_apply(
                hass, look, entry, lose=lose, dry_run=False
            )
        missing = [old for old, about in found.items() if about.to is None]
        return {
            "settings": told.get("restored", 0) if isinstance(told, dict) else 0,
            "parts": await copy_settings.async_answer(hass, steps),
            "found": len(found) - len(missing),
            "missing": len([old for old in missing if old not in (choice or {})]),
            "before": before._asdict(),
        }

    # ---- a panel that was just paired ----

    async def async_candidates(
        self, entry: LumioConfigEntry
    ) -> list[tuple[Ref, dict[str, Any]]]:
        """Copies a new panel may take over, one of each panel that is not here now."""
        here = _entries(self.hass)
        own = lost_cards(self.hass, entry) > 0
        copies = await self.hass.async_add_executor_job(backup_store.every, self.root)
        found: dict[str, tuple[Ref, dict[str, Any]]] = {}
        for ref, copy in copies:
            other = here.get(ref.panel)
            if other is entry:
                if not own or not copy["imported"]:
                    continue
            elif other is not None and _online(other):
                continue
            if ref.panel not in found and copy["kind"] != BEFORE:
                found[ref.panel] = ref, _about(ref, copy)
        return list(found.values())

    @callback
    def async_wait(self, entry: LumioConfigEntry, ref: Ref) -> None:
        """Restore as soon as the panel can take it (see _Keeper)."""
        data = {**entry.data, RESTORE_WAITING: ref._asdict()}
        self.hass.config_entries.async_update_entry(entry, data=data)
        if keeper := self.keepers.get(entry.entry_id):
            keeper.stop()
            keeper.changed()


def _devices(
    copy: Copy, found: Mapping[str, backup_match.Found], home: Mapping[str, Any]
) -> dict[str, Any]:
    """How many are sure, and one line for each that is not."""
    lines = []
    for old, about in sorted(found.items()):
        if about.how == backup_match.SAME:
            continue
        known = copy["entities"].get(old, {})
        line: dict[str, Any] = {
            "entity_id": old,
            "name": known.get("name"),
            "area": known.get("area"),
            "how": about.how,
            "to": about.to,
            "near": list(about.near),
        }
        if about.to:
            line |= {
                "to_name": home[about.to].get("name"),
                "to_area": home[about.to].get("area"),
            }
        lines.append(line)
    return {
        "total": len(found),
        "same": Counter(about.how for about in found.values())[backup_match.SAME],
        "lines": lines,
    }


def _packs(copy: Copy, entry: LumioConfigEntry) -> list[str]:
    """Themes and sounds in the copy that this panel does not have."""
    installed = entry.runtime_data.coordinator.data.get("packs") or {"installed": ()}
    have = {pack["id"] for pack in installed["installed"]} | {*PACK_DEFAULTS}
    used = (copy["backup"]["prefs"].get(key) for key in _PACKS)
    return sorted({i for i in used if isinstance(i, str) and i not in have})


class _Keeper:
    """Copies one panel by itself, and restores what waits for it."""

    def __init__(
        self, hass: HomeAssistant, entry: LumioConfigEntry, backups: Backups
    ) -> None:
        self._hass, self._entry, self._backups = hass, entry, backups
        self._coordinator = entry.runtime_data.coordinator
        self._seen: list[Any] | None = None  # the look at the last change
        self._timer: CALLBACK_TYPE | None = None
        self._tries = 0

    @callback
    def _later(self, seconds: float) -> None:
        self.stop()
        job = HassJob(self._async_run, cancel_on_shutdown=True)
        self._timer = async_call_later(self._hass, seconds, job)

    @callback
    def stop(self) -> None:
        if self._timer:
            self._timer()
            self._timer = None

    @callback
    def changed(self) -> None:
        if not self._coordinator.available:
            self.stop()
            return
        if RESTORE_WAITING in self._entry.data:
            if self._timer is None:
                self._later(RETRY[min(self._tries, len(RETRY) - 1)])
            return
        data = self._coordinator.data
        look = [data.get(key) for key in backup_store.STATES]
        if self._seen is not None and look != self._seen:
            self._later(AFTER_CHANGE)
        self._seen = look

    async def async_daily(self, _now: datetime | None = None) -> None:
        """The other settings tell nobody that they changed."""
        if self._timer or not self._coordinator.available:
            return
        assert self._entry.unique_id is not None  # config_flow gives every entry one
        last = await self._hass.async_add_executor_job(
            backup_store.newest, self._backups.root, self._entry.unique_id
        )
        if last is None or time.time() - last[1]["at"] >= DAY:
            self._later(0)

    async def _async_run(self, _now: datetime) -> None:
        self._timer = None
        entry = self._entry
        if not _online(entry):
            return
        if RESTORE_WAITING in entry.data:
            await self._async_restore(Ref(**entry.data[RESTORE_WAITING]))
            return
        if "backup_now" not in panel_caps(entry):
            return
        try:
            async with copy_settings.lock(self._hass):
                await self._backups.async_make(entry, AUTO)
        except HomeAssistantError as err:
            _LOGGER.debug("No copy of %s this time: %s", entry.title, err)

    async def _async_restore(self, ref: Ref) -> None:
        entry, tries = self._entry, self._tries + 1
        try:
            done = await self._backups.async_restore(ref, entry, lose=True)
        except HomeAssistantError as err:
            _LOGGER.debug("%s did not take its copy: %s", entry.title, err)
            if err.translation_key != "backup_copy_missing" and tries < len(RETRY):
                self._tries = tries
                self.changed()
                return
            self._tell(RESTORE_FAILED, 0)
        else:
            self._tell(RESTORE_LOST if done["missing"] else RESTORED, done["missing"])
        self._tries = 0
        data = {k: v for k, v in entry.data.items() if k != RESTORE_WAITING}
        self._hass.config_entries.async_update_entry(entry, data=data)

    @callback
    def _tell(self, texts: Mapping[str, str], count: int) -> None:
        lang = "vi" if (self._hass.config.language or "").startswith("vi") else "en"
        persistent_notification.async_create(
            self._hass,
            texts[lang].format(name=self._entry.title, count=count),
            RESTORED_TITLE[lang],
            f"lumio_restored_{self._entry.entry_id}",
        )


@callback
def attach(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    store = hass.data[_BACKUPS]
    keeper = store.keepers[entry.entry_id] = _Keeper(hass, entry, store)

    @callback
    def detach() -> None:
        keeper.stop()
        store.keepers.pop(entry.entry_id, None)

    for unsubscribe in (
        entry.runtime_data.coordinator.async_add_listener(keeper.changed),
        async_track_time_interval(
            hass, keeper.async_daily, timedelta(hours=1), cancel_on_shutdown=True
        ),
        # By then Home Assistant knows its devices, and a new panel is set up.
        async_call_later(
            hass, AFTER_CHANGE, HassJob(keeper.async_daily, cancel_on_shutdown=True)
        ),
        detach,
    ):
        entry.async_on_unload(unsubscribe)
    keeper.changed()


@callback
def backups(hass: HomeAssistant) -> Backups:
    return hass.data[_BACKUPS]


# ---- the page ----


@websocket_command({vol.Required("type"): f"{DOMAIN}/backup/list"})
@require_admin
@async_response
async def _ws_list(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Every panel here with its copies, then the copies of panels that are not."""
    store = hass.data[_BACKUPS]
    copies: dict[str, list[dict[str, Any]]] = {}
    for ref, copy in await hass.async_add_executor_job(backup_store.every, store.root):
        copies.setdefault(ref.panel, []).append(_about(ref, copy))
    labels, panels = panel_room.labels(hass), []
    for panel_id, entry in _entries(hass).items():
        if device := panel_room.device_of(hass, entry):
            online = _online(entry)
            panels.append(
                {
                    "device_id": device.id,
                    **labels[entry.entry_id],
                    "online": online,
                    "supported": online
                    and {"backup_now", "restore_backup"} <= panel_caps(entry),
                    "waiting": RESTORE_WAITING in entry.data,
                    "lost": lost_cards(hass, entry),
                    "copies": copies.pop(panel_id, []),
                }
            )
    connection.send_result(msg["id"], {"panels": panels, "others": [*copies.values()]})


_COPY: dict[str | vol.Marker, Any] = {
    vol.Required("panel"): str,
    vol.Required("copy_id"): str,
}
_CHOICE: dict[str | vol.Marker, Any] = {
    vol.Required("device_id"): str,
    **_COPY,
    vol.Optional("choice", default=dict): {
        vol.Match(r"^[a-z_]+\.[a-z0-9_]+$"): vol.Any(
            None, vol.Match(r"^[a-z_]+\.[a-z0-9_]+$")
        )
    },
    vol.Optional("allow_device_image_loss", default=False): bool,
}


@websocket_command(
    {vol.Required("type"): f"{DOMAIN}/backup/now", vol.Required("device_id"): str}
)
@require_admin
@async_response
async def _ws_now(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    store, entry = hass.data[_BACKUPS], entry_for_device(hass, msg["device_id"])
    async with copy_settings.lock(hass):
        ref = await store.async_make(entry, MANUAL)
    connection.send_result(msg["id"], ref._asdict())


@websocket_command({vol.Required("type"): f"{DOMAIN}/backup/preview", **_CHOICE})
@require_admin
@async_response
async def _ws_preview(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    answer = await hass.data[_BACKUPS].async_preview(
        Ref(msg["panel"], msg["copy_id"]),
        entry_for_device(hass, msg["device_id"]),
        msg["choice"],
        lose=msg["allow_device_image_loss"],
    )
    connection.send_result(msg["id"], answer)


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/backup/restore",
        **_CHOICE,
        vol.Optional("back", default=False): bool,
    }
)
@require_admin
@async_response
async def _ws_restore(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    answer = await hass.data[_BACKUPS].async_restore(
        Ref(msg["panel"], msg["copy_id"]),
        entry_for_device(hass, msg["device_id"]),
        msg["choice"],
        lose=msg["allow_device_image_loss"],
        back=msg["back"],
    )
    connection.send_result(msg["id"], answer)


@websocket_command({vol.Required("type"): f"{DOMAIN}/backup/delete", **_COPY})
@require_admin
@async_response
async def _ws_delete(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    store, ref = hass.data[_BACKUPS], Ref(msg["panel"], msg["copy_id"])
    if not await hass.async_add_executor_job(backup_store.delete, store.root, ref):
        raise fail("backup_copy_missing")
    await hass.async_add_executor_job(backup_store.sweep, store.root)
    connection.send_result(msg["id"])


_STATUS = {
    "not_found": HTTPStatus.NOT_FOUND,
    "too_large": HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
}


def _error(code: str) -> web.Response:
    return web.json_response(
        {"error": {"code": code}}, status=_STATUS.get(code, HTTPStatus.BAD_REQUEST)
    )


class BackupFilesView(HomeAssistantView):
    """GET: the newest copy of every panel as one file. POST: bring one in."""

    url = "/api/lumio_panel/backup_file"
    name = "api:lumio_panel:backup_file"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        return await _file(request, None)

    async def post(self, request: web.Request) -> web.Response:
        hass = request.app[KEY_HASS]
        if not request[KEY_HASS_USER].is_admin:
            raise Unauthorized
        store = hass.data[_BACKUPS]
        try:
            data = await http.read_upload(request, backup_store.MAX_FILE)
            refs = await hass.async_add_executor_job(
                backup_store.unpack, store.root, data
            )
        except ImageError as err:  # http.read_upload speaks of pictures
            code = err.code if err.code == "too_large" else "not_a_backup"
            return _error(code)
        except FileError as err:
            return _error(err.code)
        except OSError as err:
            _LOGGER.warning("The uploaded copies could not be kept: %s", err)
            return _error("disk_error")
        return web.json_response({"copies": [ref._asdict() for ref in refs]})


class BackupFileView(HomeAssistantView):
    """One copy as a file."""

    url = "/api/lumio_panel/backup_file/{panel_id}/{copy_id}"
    name = "api:lumio_panel:backup_file:one"
    requires_auth = True

    async def get(
        self, request: web.Request, panel_id: str, copy_id: str
    ) -> web.Response:
        return await _file(request, Ref(panel_id, copy_id))


async def _file(request: web.Request, ref: Ref | None) -> web.Response:
    hass = request.app[KEY_HASS]
    if not request[KEY_HASS_USER].is_admin:
        raise Unauthorized
    root = hass.data[_BACKUPS].root

    def pack() -> tuple[bytes, str]:
        if ref:
            copy = backup_store.load(root, ref)
            names = slugify((copy and copy["panel"]["name"]) or "")
            return backup_store.pack(root, [ref]), f"-{names}" if names else ""
        return backup_store.pack(root, _latest(root)), ""

    try:
        body, name = await hass.async_add_executor_job(pack)
    except FileError as err:
        return _error(err.code)
    except OSError:
        return _error("disk_error")
    name += f"-{dt_util.now():%Y-%m-%d}"
    return web.Response(
        body=body,
        content_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="lumio-backup{name}.zip"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


def _latest(root: Path) -> list[Ref]:
    """The newest copy of each panel, not one made in between two restores."""
    return [
        found[0]
        for panel_id in {ref.panel for ref, _ in backup_store.every(root)}
        if (found := backup_store.newest(root, panel_id, settled=True))
    ][: backup_store.MAX_COPIES]


async def async_setup(hass: HomeAssistant) -> None:
    store = hass.data[_BACKUPS] = Backups(hass)
    hass.data[EXCHANGE] = store.exchange
    for command in (_ws_list, _ws_now, _ws_preview, _ws_restore, _ws_delete):
        websocket_api.async_register_command(hass, command)
    hass.http.register_view(BackupFilesView)
    hass.http.register_view(BackupFileView)
    labels = panel_room.labels(hass)
    about = {
        panel_id: {
            "name": labels[entry.entry_id]["label"],
            "area": labels[entry.entry_id]["area"],
        }
        for panel_id, entry in _entries(hass).items()
    }

    def tidy(_now: datetime | None = None) -> None:
        try:
            backup_store.sweep(store.root)
        except OSError as err:
            _LOGGER.warning("Could not tidy the copies: %s", err)

    def begin() -> None:
        backup_store.adopt_old(
            store.root,
            http.backup_path(hass, "_").parent,
            about,
            lambda panel_id: http.backup_time(hass, panel_id),
        )
        tidy()

    await hass.async_add_executor_job(begin)
    async_track_time_interval(hass, tidy, timedelta(days=1), cancel_on_shutdown=True)
