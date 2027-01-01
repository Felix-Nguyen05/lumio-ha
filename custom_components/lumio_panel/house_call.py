# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Talking from one panel to another (C-059).

Panels never talk to each other: both are connected here with their own account, and
what one says is passed on to the other. A panel where calls are turned on listens here
(`listen`); nobody else can make it ring, and there is no action for it. Nothing is
passed on before somebody at the other panel has answered from that same connection.
The sound is neither stored nor logged.
"""

import base64
import secrets
from collections import deque
from dataclasses import dataclass, field
from functools import partial
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.websocket_api.decorators import (
    async_response,
    websocket_command,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import CALLBACK_TYPE, Context, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util.hass_dict import HassKey

from . import panel_room
from .call_floor import Floor
from .call_voice import StopWord
from .const import DOMAIN
from .protocol import CAP_CALL, MAX_SENDER
from .services import check_control, panel_caps

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from homeassistant.components.websocket_api.connection import ActiveConnection

    from .coordinator import LumioConfigEntry

RING = 30.0  # s, then nobody is there
LONGEST = 30 * 60.0  # s: a call nobody ended does not stay open all night
ALIVE = 1.0  # s between two signs of life to each panel
LOST = 5.0  # s without a frame: that panel is gone, and not only slow on the Wi-Fi
MOST, WINDOW = 3, 60.0  # a panel makes the others ring so often in so many seconds
PAUSE = 30.0  # s until somebody who declined rings again for the same panel

FRAME_MS = 40
_FRAME = 32 * FRAME_MS  # bytes: 16 kHz, 16 bit, one channel
_HEAD = 5  # flags, level (2), ack (2), then the sound
_ECHO, _PTT = 1, 2
_BURST = 50  # frames that may come at once: 2 s that waited for the Wi-Fi
_BEHIND = 10  # frames a panel has not confirmed: then it gets no more
_ACKS = 1 << 16
_LATE = 5.0  # s in which a panel may still send sound of a call that is over

# What a panel may say of the end of a call; the rest Home Assistant finds out.
ENDS = (
    "hung_up",
    "declined",
    "busy",
    "quiet",
    "off",
    "no_mic",
    "gave_way",
    "lost",
)
# Only these end a call that rings with a reason of their own for the caller.
_RINGING = ("declined", "busy", "quiet", "off")


@dataclass(eq=False)
class _Ear:
    """A panel where calls are on, by its own connection."""

    entry: LumioConfigEntry
    device_id: str
    connection: ActiveConnection
    msg_id: int
    call: _Call | None = None
    placed: deque[float] = field(default_factory=lambda: deque(maxlen=MOST))

    def tell(self, event: dict[str, Any]) -> None:
        self.connection.send_event(self.msg_id, event)


@dataclass(eq=False)
class _Side:
    """What a call knows of one of its two panels."""

    ear: _Ear
    unregister: CALLBACK_TYPE | None = None
    heard_at: float = 0.0
    spare: float = _BURST  # frames it may send now
    sent: int = 0  # frames it got
    ack: int = 0
    asked: bool = False  # its wake word was heard: nobody hears the other one now
    voice: StopWord | None = None

    def behind(self) -> int:
        return (self.sent - self.ack) % _ACKS


@dataclass(eq=False)
class _Call:
    """From the first tap until one of the two is done."""

    hass: HomeAssistant
    sides: tuple[_Side, _Side]  # who called, who was called
    id: str = field(default_factory=lambda: secrets.token_hex(16))
    floor: Floor = field(default_factory=Floor)
    talking: bool = False
    over: bool = False
    until: float = 0.0
    timer: Any = None

    def side(self, ear: _Ear) -> int:
        return 0 if self.sides[0].ear is ear else 1

    @callback
    def begin(self) -> None:
        for side in self.sides:
            side.ear.call = self
        self.until = self.hass.loop.time() + RING
        self._again()

    @callback
    def _again(self) -> None:
        self.timer = self.hass.loop.call_later(ALIVE, self._tick)

    @callback
    def _tick(self) -> None:
        """Once a second: who is gone, and is it late?"""
        now = self.hass.loop.time()
        if now >= self.until:
            self.end("too_long" if self.talking else "no_answer")
            return
        if self.talking:
            if any(now - side.heard_at > LOST for side in self.sides):
                self.end("lost")
                return
            self._say_floor()
        self._again()

    @callback
    def talk(self) -> None:
        """Somebody has answered: both microphones may open."""
        self.talking = True
        self.floor = Floor()  # it measures both rooms from here
        now = self.hass.loop.time()
        self.until = now + LONGEST
        for number, side in enumerate(self.sides):
            side.heard_at = now + LOST  # it has to take the microphone first
            side.voice = StopWord(
                self.hass,
                side.ear.entry,
                Context(user_id=side.ear.connection.user.id),
                heard=partial(self._asked, side),
                stop=partial(self.end, "hung_up"),
            )
            handler, side.unregister = (
                side.ear.connection.async_register_binary_handler(
                    partial(self._hear, number)
                )
            )
            side.ear.tell(
                {
                    "type": "talking",
                    "call": self.id,
                    "handler": handler,
                    "frame_ms": FRAME_MS,
                    "tail_ms": self.floor.tail_ms,
                    "gain": self.floor.gain,
                }
            )

    @callback
    def _asked(self, side: _Side, now: bool) -> None:  # noqa: FBT001 -- a switch
        side.asked = now
        if not self.over:
            self._say_floor()

    @callback
    def _say_floor(self) -> None:
        """Whose turn it is; also the sign that the call is still there."""
        for number, side in enumerate(self.sides):
            holder = self.floor.holder
            side.ear.tell(
                {
                    "type": "floor",
                    "call": self.id,
                    "who": None
                    if holder is None
                    else "you"
                    if holder == number
                    else "them",
                    "gain": self.floor.gain,
                    "ptt": self.floor.ptt_only,
                    "asked": side.asked,
                }
            )

    @callback
    def _hear(
        self, number: int, _hass: HomeAssistant, _from: ActiveConnection, frame: bytes
    ) -> None:
        """What one panel records: for the other when it has the floor, else for nobody.

        A frame without sound is a muted microphone.
        """
        side = self.sides[number]
        size = len(frame) - _HEAD
        if self.over or not 0 <= size <= _FRAME or size % 2:
            return
        now = self.hass.loop.time()
        side.spare = min(
            _BURST, side.spare + max(0, now - side.heard_at) * 1100 / FRAME_MS
        )
        side.heard_at = max(now, side.heard_at)
        ack = int.from_bytes(frame[3:5])
        if (side.sent - ack) % _ACKS <= side.behind():
            side.ack = ack  # never one that was not sent, nor an older one
        if side.spare < 1:
            return
        side.spare -= 1
        floor, pcm = self.floor, frame[_HEAD:]
        echo = bool(frame[0] & _ECHO)
        if size and side.voice:
            # Else the other room could hang up here, or the television there.
            played = echo or floor.hears(number, now)
            side.voice.feed(bytes(size) if played else pcm)
        says = size > 0 and not any(one.asked for one in self.sides)
        before = floor.holder, floor.gain, floor.ptt_only
        sound = floor.frame(
            number,
            now,
            level=int.from_bytes(frame[1:3]) if says else 0,
            echo=echo,
            ptt=bool(frame[0] & _PTT) and says,
            pcm=pcm if says else b"",
        )
        begins = floor.holder != before[0]
        if (floor.holder, floor.gain, floor.ptt_only) != before:
            self._say_floor()
        other = self.sides[1 - number]
        for pcm in sound:
            # Too far behind: it hangs, and what it would play then is long said.
            if other.behind() >= _BEHIND:
                continue
            other.sent = (other.sent + 1) % _ACKS
            event = {"n": other.sent, "pcm": base64.b64encode(pcm).decode()}
            if begins:
                event["first"] = True
                begins = False
            other.ear.tell(event)

    @callback
    def end(self, reason: str, by: _Ear | None = None) -> None:
        """Over for both, once; `by` knows already."""
        if self.over:
            return
        self.over = True
        self.timer.cancel()
        for side in self.sides:
            side.ear.call = None
            if side.ear is not by:
                side.ear.tell({"type": "ended", "call": self.id, "reason": reason})
            if side.voice:
                side.voice.close()
            if side.unregister:  # sound that is on its way is no error
                self.hass.loop.call_later(_LATE, side.unregister)


@dataclass(eq=False)
class _House:
    ears: dict[str, _Ear] = field(default_factory=dict)  # by device id
    # (who called, who declined) -> when
    declined: dict[tuple[str, str], float] = field(default_factory=dict)


_DATA: HassKey[_House] = HassKey(f"{DOMAIN}_calls")


def _panel_of(hass: HomeAssistant, user_id: str) -> tuple[LumioConfigEntry, str] | None:
    """The panel whose account this is, and its device."""
    for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False):
        if entry.data.get("panel_user_id") == user_id:
            device = panel_room.device_of(hass, entry)
            return (entry, device.id) if device else None
    return None


def _ear_of(hass: HomeAssistant, connection: ActiveConnection) -> _Ear | None:
    """The panel that listens on this very connection."""
    return next(
        (e for e in hass.data[_DATA].ears.values() if e.connection is connection), None
    )


def _state(hass: HomeAssistant, entry: LumioConfigEntry, device_id: str) -> str:
    """Whether a panel can be called now, and if not why."""
    if ear := hass.data[_DATA].ears.get(device_id):
        return "busy" if ear.call else "ready"
    if (
        entry.state is not ConfigEntryState.LOADED
        or not entry.runtime_data.coordinator.available
    ):
        return "offline"
    return "off" if CAP_CALL in panel_caps(entry) else "old"


def _names(
    hass: HomeAssistant, entry: LumioConfigEntry, full: dict[str, str]
) -> tuple[str, str | None]:
    """The name of a panel and its room, if it stands in one."""
    label = panel_room.labels(hass)[entry.entry_id]
    if area := label["area"]:
        return str(label["label"])[:MAX_SENDER], area[:MAX_SENDER]
    return full[entry.entry_id][:MAX_SENDER], None


def others(
    hass: HomeAssistant, me: LumioConfigEntry
) -> Iterator[tuple[dict[str, Any], LumioConfigEntry]]:
    """Every panel but this one: how to show it, and whether it can be called."""
    full = panel_room.full_names(hass)
    for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False):
        device = panel_room.device_of(hass, entry)
        if device is None or entry.entry_id == me.entry_id:
            continue
        name, room = _names(hass, entry, full)
        state = _state(hass, entry, device.id)
        yield (
            {"device_id": device.id, "name": name, "room": room, "state": state},
            entry,
        )


def _ear(hass: HomeAssistant, entry: LumioConfigEntry) -> _Ear | None:
    return next((e for e in hass.data[_DATA].ears.values() if e.entry is entry), None)


@callback
def listens(hass: HomeAssistant, entry: LumioConfigEntry) -> bool:
    """Calls are turned on at this panel."""
    return _ear(hass, entry) is not None


@callback
def in_call(hass: HomeAssistant, entry: LumioConfigEntry) -> bool:
    ear = _ear(hass, entry)
    return ear is not None and ear.call is not None


def _error(connection: ActiveConnection, msg: dict[str, Any], code: str) -> None:
    connection.send_error(msg["id"], code, "The call is not possible")


@websocket_command({vol.Required("type"): f"{DOMAIN}/call/listen"})
@callback
def _ws_listen(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Calls are on at this panel. Everything about them comes as events here."""
    me = _panel_of(hass, connection.user.id)
    if me is None:
        _error(connection, msg, "not_a_panel")
        return
    entry, device_id = me
    ears = hass.data[_DATA].ears
    ear = _Ear(entry, device_id, connection, msg["id"])
    if old := ears.get(device_id):  # the panel is back before its old line was missed
        ear.placed = old.placed
        if old.call:
            old.call.end("lost")
    ears[device_id] = ear

    @callback
    def gone() -> None:
        if call := ear.call:
            left = "offline" if call.side(ear) else "hung_up"
            call.end("lost" if call.talking else left, ear)
        if ears.get(device_id) is ear:
            del ears[device_id]

    connection.subscriptions[msg["id"]] = gone
    connection.send_result(msg["id"])


@websocket_command({vol.Required("type"): f"{DOMAIN}/call/panels"})
@async_response
async def _ws_panels(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Every other panel, its room, and whether it can be called."""
    me = _panel_of(hass, connection.user.id)
    if me is None:
        _error(connection, msg, "not_a_panel")
        return
    context, found = connection.context(msg), []
    for panel, _entry in list(others(hass, me[0])):
        try:
            await check_control(hass, context, panel["device_id"], "call")
        except HomeAssistantError:  # Unauthorized is one, too
            continue
        found.append(panel)
    name = panel_room.full_names(hass)[me[0].entry_id]
    connection.send_result(msg["id"], {"me": name, "panels": found})


@websocket_command(
    {vol.Required("type"): f"{DOMAIN}/call/start", vol.Required("to"): str}
)
@async_response
async def _ws_start(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Make another panel ring. What may not be called is as if it were not there."""
    house, to = hass.data[_DATA], msg["to"]
    try:
        entry = await check_control(hass, connection.context(msg), to, "call")
    except HomeAssistantError:
        _error(connection, msg, "failed")
        return
    # From here nothing waits: nobody comes between the check and the call.
    ear, now = _ear_of(hass, connection), hass.loop.time()
    if ear is None or ear.device_id == to:
        _error(connection, msg, "failed")
        return
    if call := ear.call:
        if call.sides[0].ear.device_id == to and not call.talking:
            # Both called each other at the same moment: that is an answer.
            connection.send_result(msg["id"], {"call": call.id})
            call.talk()
        else:
            _error(connection, msg, "busy")
        return
    if (state := _state(hass, entry, to)) != "ready":
        _error(connection, msg, state)
        return
    said_no = house.declined.get((ear.device_id, to))
    if (len(ear.placed) == MOST and now - ear.placed[0] < WINDOW) or (
        said_no is not None and now - said_no < PAUSE
    ):
        _error(connection, msg, "too_many")
        return
    ear.placed.append(now)
    call = _Call(hass, (_Side(ear), _Side(house.ears[to])))
    call.begin()
    connection.send_result(msg["id"], {"call": call.id})
    name, room = _names(hass, ear.entry, panel_room.full_names(hass))
    ring = {"type": "ring", "call": call.id, "from": name, "from_device": ear.device_id}
    house.ears[to].tell(ring | ({"room": room} if room else {}))


@websocket_command(
    {vol.Required("type"): f"{DOMAIN}/call/answer", vol.Required("call"): str}
)
@callback
def _ws_answer(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Somebody at the panel that rings has answered."""
    ear = _ear_of(hass, connection)
    call = ear.call if ear else None
    if (
        ear is None
        or call is None
        or call.id != msg["call"]
        or call.side(ear) == 0
        or call.talking
    ):
        _error(connection, msg, "hung_up")
        return
    connection.send_result(msg["id"])
    call.talk()


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/call/end",
        vol.Required("call"): str,
        vol.Required("reason"): vol.In(ENDS),
    }
)
@callback
def _ws_end(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Over, whichever of the two says so; one that is over already stays so."""
    ear, reason = _ear_of(hass, connection), msg["reason"]
    if ear and (call := ear.call) and call.id == msg["call"]:
        called = call.side(ear) == 1 and not call.talking
        if called and reason == "declined":
            house = hass.data[_DATA]
            house.declined[call.sides[0].ear.device_id, ear.device_id] = (
                hass.loop.time()
            )
        elif not called and reason in _RINGING:
            reason = "hung_up"
        call.end(reason, ear)
    connection.send_result(msg["id"])


@callback
def async_forget(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """The panel is removed or its integration stops: no call outlives that."""
    for ear in list(hass.data[_DATA].ears.values()):
        if ear.entry.entry_id == entry.entry_id and ear.call:
            ear.call.end("lost")


async def async_setup(hass: HomeAssistant) -> None:
    hass.data[_DATA] = _House()
    commands: tuple[Callable[..., Any], ...] = (
        _ws_listen,
        _ws_panels,
        _ws_start,
        _ws_answer,
        _ws_end,
    )
    for command in commands:
        websocket_api.async_register_command(hass, command)
