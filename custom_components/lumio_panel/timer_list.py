# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Timers by voice, one list for each panel, which sounds by itself (C-065).

Home Assistant keeps the list, also on disk: saving the assistant's settings reloads the
entry, and an update restarts everything, while the eggs are boiling. The panel gets the
whole list after every change and every time it comes back, and counts by itself.

Loaded only where Home Assistant has timer lists (2026.12).
"""

from __future__ import annotations

import math
from collections.abc import Coroutine
from datetime import datetime, timedelta
from functools import partial
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.timer_list import DOMAIN as TIMER_LIST
from homeassistant.components.timer_list import (
    TimerItem,
    TimerListEntity,
    TimerListEntityFeature,
    TimerListEventType,
    TimerStatus,
)
from homeassistant.components.websocket_api.decorators import (
    async_response,
    websocket_command,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import (
    async_dispatcher_connect,
    async_dispatcher_send,
)
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util import ulid as ulid_util
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN
from .entity import LumioEntity
from .entries import panel_entries
from .protocol import CAP_TIMERS

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from homeassistant.components.websocket_api.connection import ActiveConnection
    from homeassistant.core import CALLBACK_TYPE
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from .coordinator import LumioConfigEntry, LumioCoordinator

PARALLEL_UPDATES = 0
KEY = "timers"
MAX_RUNNING = 20  # more is refused
MAX_ENDED = 10
SHORTEST, LONGEST = timedelta(seconds=1), timedelta(hours=100)
# What ended longer ago is no news for a panel that was away.
NEWS = timedelta(minutes=30)
MAX_NAME = 40  # on the panel
SAVE_DELAY = 1

_LISTS: HassKey[dict[str, LumioTimerList]] = HassKey(f"{DOMAIN}_timer_lists")
_SIGNAL = f"{DOMAIN}_timers_{{}}"
_RUNNING = (TimerStatus.ACTIVE, TimerStatus.PAUSED)
_ENDS = {
    TimerStatus.FINISHED: TimerListEventType.FINISHED,
    TimerStatus.CANCELLED: TimerListEventType.CANCELLED,
}


def _store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    return Store(hass, 1, f"{DOMAIN}.timers.{entry_id}")


async def async_forget(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """The panel is no longer one of this home."""
    await _store(hass, entry.entry_id).async_remove()


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LumioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """A list only for an app that can sound.

    With one for an older app the assistant would say "it is set", and nothing would
    ever be heard. An app that went back to an older version loses it again.
    """
    coordinator = entry.runtime_data.coordinator
    registry = er.async_get(hass)
    known: bool | None = None

    @callback
    def look() -> None:
        nonlocal known
        able = CAP_TIMERS in coordinator.hello.caps
        if able is known:
            return
        known = able
        if able:
            async_add_entities([LumioTimerList(coordinator)])
        elif entity_id := registry.async_get_entity_id(
            TIMER_LIST, DOMAIN, f"{coordinator.hello.id}_{KEY}"
        ):
            registry.async_remove(entity_id)

    look()
    entry.async_on_unload(coordinator.async_add_listener(look))


class LumioTimerList(LumioEntity, TimerListEntity):
    """What was set on one panel; its room is the room of these timers."""

    _attr_supported_features = (
        TimerListEntityFeature.CREATE_TIMER
        | TimerListEntityFeature.PAUSE_TIMER
        | TimerListEntityFeature.CANCEL_TIMER
        | TimerListEntityFeature.FINISH_TIMER
        | TimerListEntityFeature.ADD_TIME
        | TimerListEntityFeature.REMOVE_TIMER
    )

    def __init__(self, coordinator: LumioCoordinator) -> None:
        LumioEntity.__init__(self, coordinator, KEY)
        TimerListEntity.__init__(self)
        self._entry_id = coordinator.config_entry.entry_id
        self._items: dict[str, TimerItem] = {}
        self._due: dict[str, CALLBACK_TYPE] = {}
        self._unsaved = False

    @property
    def available(self) -> bool:
        """Also while the panel is away: both go on counting."""
        return True

    @property
    def timers(self) -> list[TimerItem]:
        return list(self._items.values())

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self._disk = _store(self.hass, self._entry_id)
        self._restore(await self._disk.async_load() or {})
        self.hass.data.setdefault(_LISTS, {})[self._entry_id] = self
        self._tell()

    async def async_will_remove_from_hass(self) -> None:
        for cancel in self._due.values():
            cancel()
        self._due.clear()
        self.hass.data[_LISTS].pop(self._entry_id, None)
        if self._unsaved:  # the next one reads it in a moment
            await self._disk.async_save(self._saved())
        await super().async_will_remove_from_hass()

    # ------------------------------------------------------------- what can be done

    async def async_request_call[T](self, coro: Coroutine[Any, Any, T]) -> T:
        """One action. The assistant and the panel itself call the methods below
        directly; they must not be taken for whoever used an action before them."""
        try:
            return await super().async_request_call(coro)
        finally:
            self._caller = None

    async def async_create_timer(self, *, name: str | None, duration: timedelta) -> str:
        await self.async_check_caller()
        if not SHORTEST <= duration <= LONGEST:
            raise _wrong_length()
        if sum(t.status in _RUNNING for t in self._items.values()) >= MAX_RUNNING:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="too_many_timers",
                translation_placeholders={"most": str(MAX_RUNNING)},
            )
        now = dt_util.utcnow()
        item = TimerItem(
            timer_id=ulid_util.ulid_now(),
            name=name,
            status=TimerStatus.ACTIVE,
            created_duration=duration,
            created_at=now,
        )
        self._items[item.timer_id] = item
        self._run(item, now + duration)
        self._changed(TimerListEventType.CREATED, item)
        return item.timer_id

    async def async_pause_timer(self, timer_id: str) -> None:
        await self.async_check_caller()
        item = self._get(timer_id)
        if item.status != TimerStatus.ACTIVE:
            return
        item.paused_remaining = item.remaining_at(dt_util.utcnow())
        item.finishes_at = None
        item.status = TimerStatus.PAUSED
        self._stop(timer_id)
        self._changed(TimerListEventType.PAUSED, item)

    async def async_unpause_timer(self, timer_id: str) -> None:
        await self.async_check_caller()
        item = self._get(timer_id)
        if item.status != TimerStatus.PAUSED or item.paused_remaining is None:
            return
        self._run(item, dt_util.utcnow() + item.paused_remaining)
        item.paused_remaining = None
        item.status = TimerStatus.ACTIVE
        self._changed(TimerListEventType.UNPAUSED, item)

    async def async_cancel_timer(self, timer_id: str) -> None:
        await self.async_check_caller()
        item = self._get(timer_id)
        if item.status in _RUNNING:
            self._end(item, TimerStatus.CANCELLED)

    async def async_finish_timer(self, timer_id: str) -> None:
        await self.async_check_caller()
        item = self._get(timer_id)
        if item.status in _RUNNING:
            self._end(item, TimerStatus.FINISHED)

    async def async_add_time(self, timer_id: str, duration: timedelta) -> None:
        await self.async_check_caller()
        item = self._get(timer_id)
        if item.status not in _RUNNING or not duration:
            return
        now = dt_util.utcnow()
        left = item.remaining_at(now) + duration
        if left <= timedelta(0):
            self._end(item, TimerStatus.FINISHED)
            return
        if left > LONGEST:
            raise _wrong_length()
        if item.status == TimerStatus.PAUSED:
            item.paused_remaining = left
        else:
            self._run(item, now + left)
        whole = timedelta(seconds=math.ceil(left.total_seconds()))
        item.total_duration = max(item.total_duration, whole)
        self._changed(TimerListEventType.TIME_CHANGED, item, duration)

    async def async_remove_timer(self, timer_id: str) -> None:
        await self.async_check_caller()
        item = self._get(timer_id)
        self._stop(timer_id)
        del self._items[timer_id]
        self._changed(TimerListEventType.REMOVED, item)

    # ------------------------------------------------------------- how it is kept

    def has(self, timer_id: str) -> bool:
        return timer_id in self._items

    def _get(self, timer_id: str) -> TimerItem:
        if (item := self._items.get(timer_id)) is None:
            raise ServiceValidationError(
                translation_domain=TIMER_LIST,
                translation_key="timer_not_found",
                translation_placeholders={"timer_id": timer_id},
            )
        return item

    @callback
    def _run(self, item: TimerItem, until: datetime) -> None:
        self._stop(item.timer_id)
        item.finishes_at = until
        self._due[item.timer_id] = async_track_point_in_utc_time(
            self.hass, partial(self._over, item.timer_id), until
        )

    @callback
    def _stop(self, timer_id: str) -> None:
        if cancel := self._due.pop(timer_id, None):
            cancel()

    @callback
    def _over(self, timer_id: str, _now: datetime) -> None:
        del self._due[timer_id]
        self._end(self._items[timer_id], TimerStatus.FINISHED)

    @callback
    def _end(self, item: TimerItem, how: TimerStatus) -> None:
        self._stop(item.timer_id)
        item.status = how
        item.finishes_at = item.paused_remaining = None
        item.ended_at = dt_util.utcnow()
        self._changed(_ENDS[how], item)
        for old in self._ended()[MAX_ENDED:]:
            del self._items[old.timer_id]
            self._changed(TimerListEventType.REMOVED, old)

    def _ended(self) -> list[TimerItem]:
        """The latest first."""
        ended = [(t.ended_at, t.timer_id) for t in self._items.values() if t.ended_at]
        return [self._items[timer_id] for _, timer_id in sorted(ended, reverse=True)]

    @callback
    def _changed(
        self,
        event: TimerListEventType,
        item: TimerItem,
        delta: timedelta | None = None,
    ) -> None:
        self._unsaved = True
        self._disk.async_delay_save(self._saved, SAVE_DELAY)
        self._tell()
        self._notify(event, item, delta)

    # ------------------------------------------------------------- on disk

    @callback
    def _saved(self) -> dict[str, Any]:
        self._unsaved = False
        now = dt_util.utcnow()
        return {KEY: [item.as_dict(now) for item in self._items.values()]}

    @callback
    def _restore(self, saved: dict[str, Any]) -> None:
        """What was due while nobody counted here is over since then."""
        now = dt_util.utcnow()
        for row in saved.get(KEY, ()):
            left = row["paused_remaining"]
            item = TimerItem(
                timer_id=row["timer_id"],
                name=row["name"],
                status=TimerStatus(row["status"]),
                created_duration=timedelta(seconds=row["created_duration"]),
                created_at=datetime.fromisoformat(row["created_at"]),
                total_duration=timedelta(seconds=row["total_duration"]),
                finishes_at=_moment(row["finishes_at"]),
                paused_remaining=None if left is None else timedelta(seconds=left),
                ended_at=_moment(row["ended_at"]),
            )
            self._items[item.timer_id] = item
            if (until := item.finishes_at) is None:
                continue
            if until > now:
                self._run(item, until)
            else:
                item.status, item.finishes_at = TimerStatus.FINISHED, None
                item.ended_at = until
        for old in self._ended()[MAX_ENDED:]:
            del self._items[old.timer_id]

    # ------------------------------------------------------------- on the panel

    @callback
    def _tell(self) -> None:
        async_dispatcher_send(self.hass, _SIGNAL.format(self._entry_id))

    @callback
    def as_told(self) -> dict[str, Any]:
        """All a panel has to know. Spans, no moments: its clock may be wrong."""
        now = dt_util.utcnow()
        return {
            "timers": [
                {
                    "id": item.timer_id,
                    "name": _line(item.name),
                    "status": item.status.value,
                    "left": round(item.remaining_at(now).total_seconds(), 3),
                    "total": math.ceil(item.total_duration.total_seconds()),
                }
                for item in self._items.values()
                if item.status in _RUNNING
            ],
            "ended": [
                {
                    "id": item.timer_id,
                    "name": _line(item.name),
                    "how": item.status.value,
                    "ago": round(max(0, (now - ended).total_seconds()), 3),
                    "total": math.ceil(item.total_duration.total_seconds()),
                }
                for item in self._ended()
                if (ended := item.ended_at) and now - ended <= NEWS
            ],
        }


def _wrong_length() -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN, translation_key="timer_length"
    )


def _moment(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def _line(name: str | None) -> str:
    return " ".join((name or "").split())[:MAX_NAME]


# ----------------------------------------------------------------- the panel's side


def _own(hass: HomeAssistant, connection: ActiveConnection) -> str | None:
    """The entry of the panel that asks: a panel has its own list and no other."""
    for entry in panel_entries(hass, include_ignore=False):
        if entry.data.get("panel_user_id") == connection.user.id:
            return entry.entry_id
    return None


@websocket_command({vol.Required("type"): f"{DOMAIN}/timers/subscribe"})
@callback
def _ws_subscribe(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """The whole list now and after every change; none yet while it is loaded."""
    if (entry_id := _own(hass, connection)) is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "No panel")
        return

    @callback
    def tell() -> None:
        if timers := hass.data.get(_LISTS, {}).get(entry_id):
            connection.send_event(msg["id"], timers.as_told())

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(
        hass, _SIGNAL.format(entry_id), tell
    )
    connection.send_result(msg["id"])
    tell()


async def _with_own(
    hass: HomeAssistant,
    connection: ActiveConnection,
    msg: dict[str, Any],
    run: Callable[[LumioTimerList], Awaitable[Any]],
) -> None:
    entry_id = _own(hass, connection)
    timers = hass.data.get(_LISTS, {}).get(entry_id) if entry_id else None
    if timers is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "No list")
    elif "timer" in msg and not timers.has(msg["timer"]):
        connection.send_result(msg["id"])  # pressed while it ended: no error
    else:
        connection.send_result(msg["id"], await run(timers))


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/timers/add",
        vol.Required("seconds"): vol.All(int, vol.Range(1, 360_000)),
        vol.Optional("name"): vol.All(str, vol.Length(max=MAX_NAME)),
    }
)
@async_response
async def _ws_add(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    async def add(timers: LumioTimerList) -> dict[str, str]:
        name, span = msg.get("name") or None, timedelta(seconds=msg["seconds"])
        return {"timer": await timers.async_create_timer(name=name, duration=span)}

    await _with_own(hass, connection, msg, add)


@websocket_command(
    {vol.Required("type"): f"{DOMAIN}/timers/cancel", vol.Required("timer"): str}
)
@async_response
async def _ws_cancel(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    await _with_own(
        hass, connection, msg, lambda timers: timers.async_cancel_timer(msg["timer"])
    )


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/timers/pause",
        vol.Required("timer"): str,
        vol.Required("on"): bool,
    }
)
@async_response
async def _ws_pause(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    async def pause(timers: LumioTimerList) -> None:
        if msg["on"]:
            await timers.async_pause_timer(msg["timer"])
        else:
            await timers.async_unpause_timer(msg["timer"])

    await _with_own(hass, connection, msg, pause)


@callback
def async_setup(hass: HomeAssistant) -> None:
    for command in (_ws_subscribe, _ws_add, _ws_cancel, _ws_pause):
        websocket_api.async_register_command(hass, command)
