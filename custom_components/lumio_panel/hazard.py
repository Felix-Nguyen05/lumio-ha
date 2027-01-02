# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Smoke, gas, carbon monoxide and water, until somebody says they know (C-061).

Home Assistant keeps the alert: every panel that listens sounds again and again, the
phones of the house are told again and again, and one press anywhere ends it for all of
them. It outlives a restart. The sensor decides when the danger is over, not the press.

Somebody who calls for help at a panel (C-071) is told in the same way. That does not
depend on the switch for the sensors, and the panel hears how many it has gone out to.
"""

from __future__ import annotations

import asyncio
import logging
import re
import secrets
import unicodedata
from contextlib import suppress
from dataclasses import asdict, dataclass, fields
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.components import websocket_api
from homeassistant.components.websocket_api.decorators import (
    async_response,
    require_admin,
    websocket_command,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import (
    ATTR_DEVICE_CLASS,
    ATTR_ENTITY_ID,
    EVENT_HOMEASSISTANT_STARTED,
    EVENT_STATE_CHANGED,
    STATE_OFF,
    STATE_ON,
)
from homeassistant.core import CoreState, HassJob, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify
from homeassistant.util.hass_dict import HassKey

from . import panel_room
from .automation_services import CAP_NOTIFY, async_send_notification
from .const import DOMAIN
from .entries import of_panel, panel_entries
from .house_message import sender
from .protocol import CAP_HAZARD, CAP_HELP
from .services import panel_caps

if TYPE_CHECKING:
    from collections.abc import Iterator

    from homeassistant.auth.models import User
    from homeassistant.components.websocket_api.connection import ActiveConnection
    from homeassistant.core import CALLBACK_TYPE, Event, EventStateChangedData, State

    from .coordinator import LumioConfigEntry

_LOGGER = logging.getLogger(__name__)
_PHONES_LOG = logging.getLogger("homeassistant.components.mobile_app.notify")
_DATA: HassKey[Hazards] = HassKey(f"{DOMAIN}_hazards")
_STORE_KEY = f"{DOMAIN}.hazards"

KINDS = ("smoke", "gas", "carbon_monoxide", "moisture")
TEST = "test"
HELP = "help"  # no sensor: somebody held the button of a panel
# Of the same class, but no leak: wet whenever it rains or somebody waters the plants.
_NO_LEAK = re.compile(r"\b(rain|mua|soil|dat|plants?|cay|garden|vuon)\b")

CALM = 60.0  # s a sensor must be quiet before what it says next is news again
KEPT = 24 * 3600.0  # s: what is over and nobody has seen goes by itself
TESTING = 60.0  # s
# s between two messages to the phones while nobody has answered, then always the last.
TELL_AGAIN = (120.0, 180.0, 300.0, *(600.0,) * 5, 1800.0)
TELL_PAUSE = 60.0  # s: a sensor that comes and goes does not fill a phone
PAST = 10  # alerts that are over, for the page
ANSWER = 8.0  # s the panel that calls for help waits to hear who was told

ACTION = "LUMIO_HAZARD_"  # and the id of the alert: the button on the phone
EVENT_ACTION = "mobile_app_notification_action"

_TITLE = {
    "vi": {
        "smoke": "Có khói",
        "gas": "Rò khí gas",
        "carbon_monoxide": "Có khí CO",
        "moisture": "Rò nước",
        TEST: "Thử báo nguy hiểm",
        HELP: "Có người gọi giúp",
    },
    "en": {
        "smoke": "Smoke",
        "gas": "Gas leak",
        "carbon_monoxide": "Carbon monoxide",
        "moisture": "Water leak",
        TEST: "Hazard alert test",
        HELP: "Somebody calls for help",
    },
}
_ADVICE = {
    "vi": {
        "smoke": "Kiểm tra ngay. Có cháy thì ra ngoài và gọi cứu hỏa{fire}.",
        "gas": "Khóa gas, mở cửa, đừng bật tắt công tắc điện.",
        "carbon_monoxide": "Ra chỗ thoáng ngay, rồi gọi người giúp.",
        "moisture": "Khóa van nước và tìm chỗ rò.",
        TEST: "Đây là lần thử, không có nguy hiểm.",
        HELP: "Tới xem hoặc gọi hỏi thăm ngay. Cấp cứu thì gọi {sos}.",
    },
    "en": {
        "smoke": "Check now. In a fire get out, then call the fire service{fire}.",
        "gas": "Close the gas, open the windows, do not touch any light switch.",
        "carbon_monoxide": "Go into the fresh air now, then call for help.",
        "moisture": "Close the water valve and look for the leak.",
        TEST: "This is a test. There is no danger.",
        HELP: "Go there or call them now. In an emergency call {sos}.",
    },
}
_SAY = {
    "vi": {
        "at": "{name}, lúc {time}. ",
        "again": "Chưa ai bấm Đã biết. ",
        "over": "{name}: đã hết lúc {time}. Chưa ai bấm Đã biết.",
        "know": "Đã biết",
        "off": "{name}: đã hủy lời gọi giúp lúc {time}.",
        "sos": "cấp cứu",
    },
    "en": {
        "at": "{name}, at {time}. ",
        "again": "Nobody has answered yet. ",
        "over": "{name}: over at {time}. Nobody has answered yet.",
        "know": "I know",
        "off": "{name}: the call for help was cancelled at {time}.",
        "sos": "the emergency services",
    },
}
# Since 11/2026 both numbers send an ambulance, and 113 is to take over from 115.
_SOS_VN = {"vi": "113 hoặc 115", "en": "113 or 115"}


@dataclass(eq=False)
class Alert:
    """One sensor, from when it went off until somebody knows and it is quiet."""

    id: str
    entity_id: str | None  # None: a test, or a call for help
    kind: str
    name: str
    area: str | None
    at: float
    cleared: float | None = None  # the sensor is quiet since then
    known_at: float | None = None
    known_by: str | None = None
    told: int = 0  # messages to the phones
    told_at: float = 0.0
    tell_at: float | None = None  # when the next one is due
    caller: str | None = None  # the account that calls for help

    @property
    def loud(self) -> bool:
        return self.cleared is None and self.known_at is None

    @property
    def ends(self) -> float | None:
        """When it goes from the list by itself."""
        if self.kind == TEST:
            return self.at + TESTING
        if self.cleared is None:
            return None
        return self.cleared + (KEPT if self.known_at is None else CALM)


def _plain(text: str) -> str:
    """Lower case without accents: "Mưa sân" -> "mua san"."""
    letters = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
    return "".join(c for c in letters if not unicodedata.combining(c))


def _place(hass: HomeAssistant, entity_id: str) -> str | None:
    entity = er.async_get(hass).async_get(entity_id)
    if entity is None:
        return None
    area_id = entity.area_id
    if area_id is None and entity.device_id:
        device = dr.async_get(hass).async_get(entity.device_id)
        area_id = device.area_id if device else None
    area = ar.async_get(hass).async_get_area(area_id) if area_id else None
    return area.name if area else None


def _phones(hass: HomeAssistant) -> Iterator[tuple[str, str, str]]:
    """Entry id, name and notify action of each phone with Home Assistant's app."""
    for entry in hass.config_entries.async_entries("mobile_app"):
        name = str(entry.data.get("device_name") or entry.title)
        service = f"mobile_app_{slugify(name)}"
        if hass.services.has_service("notify", service):
            yield entry.entry_id, entry.title or name, service


class _Lost(logging.Handler):
    """Without internet the action for a phone does not fail, it only writes a line.

    found: it has done so for the task that made this.
    """

    def __init__(self) -> None:
        super().__init__(logging.WARNING)
        self._task = asyncio.current_task()
        self.found = False

    def emit(self, _record: logging.LogRecord) -> None:
        with suppress(RuntimeError):  # of another thread
            self.found |= asyncio.current_task() is self._task


def _reached(sent: list[asyncio.Task[bool]]) -> int:
    """How many of them have gone out by now."""
    return sum(
        1
        for one in sent
        if one.done() and not one.cancelled() and not one.exception() and one.result()
    )


class Hazards:
    """The alerts of the house and who is told."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, 1, _STORE_KEY)
        self._alerts: list[Alert] = []
        self._past: list[dict[str, Any]] = []
        self.on = True
        self._sensors: dict[str, bool] = {}  # what the owner chose, by registry id
        self._silent: set[str] = set()  # phones that get nothing, by entry id
        # Who listens, and whether to the sensors, too, or only for a call for help.
        self._ears: dict[tuple[ActiveConnection, int], tuple[User, bool]] = {}
        self._timer: CALLBACK_TYPE | None = None
        # Never run here before: what is on by now, or comes while Home Assistant
        # starts, is no news.
        self._first = False

    async def async_load(self) -> None:
        stored = await self._store.async_load()
        self._first = stored is None
        stored = stored or {}
        self.on = stored.get("on", True)
        self._sensors = stored.get("sensors", {})
        self._silent = set(stored.get("silent", ()))
        self._past = stored.get("past", [])
        names = {field.name for field in fields(Alert)}
        self._alerts = [
            Alert(**{key: value for key, value in alert.items() if key in names})
            for alert in stored.get("alerts", ())
        ]

    @callback
    def _data(self) -> dict[str, Any]:
        return {
            "on": self.on,
            "sensors": self._sensors,
            "silent": sorted(self._silent),
            "past": self._past,
            "alerts": [asdict(a) for a in self._alerts if a.kind != TEST],
        }

    @callback
    def async_start(self) -> None:
        bus = self._hass.bus
        bus.async_listen(EVENT_STATE_CHANGED, self._changed, event_filter=_is_binary)
        bus.async_listen(EVENT_ACTION, self._pressed)
        self.async_look(known=self._first)
        if self._first and self._hass.state is not CoreState.running:
            bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, self._started)
        elif self._first:
            self._started()

    @callback
    def _started(self, _event: Event | None = None) -> None:
        self._first = False
        self._store.async_delay_save(self._data, 1)

    # ---- the sensors ----

    def _key(self, entity_id: str) -> str:
        entity = er.async_get(self._hass).async_get(entity_id)
        return entity.id if entity else entity_id

    def _is_hazard(self, state: State) -> bool:
        if state.attributes.get(ATTR_DEVICE_CLASS) not in KINDS:
            return False
        entity = er.async_get(self._hass).async_get(state.entity_id)
        if entity and of_panel(entity):
            return False
        # A group of them says nothing that they do not say themselves.
        members = state.attributes.get(ATTR_ENTITY_ID)
        return not isinstance(members, (list, tuple)) or not any(
            (member := self._hass.states.get(one))
            and member.attributes.get(ATTR_DEVICE_CLASS) in KINDS
            for one in members
        )

    def watched(self, state: State) -> bool:
        """As the owner chose, else every one but those that only feel the rain."""
        chosen = self._sensors.get(self._key(state.entity_id))
        if chosen is not None:
            return chosen
        if state.attributes[ATTR_DEVICE_CLASS] != "moisture":
            return True
        text = f"{state.name} {state.entity_id.replace('_', ' ').replace('.', ' ')}"
        return not _NO_LEAK.search(_plain(text))

    @callback
    def _changed(self, event: Event[EventStateChangedData]) -> None:
        state = event.data["new_state"]
        if state is None:
            self._quiet(event.data["entity_id"])
        elif state.state == STATE_OFF:
            self._quiet(state.entity_id)
        elif state.state == STATE_ON and self._is_hazard(state):
            self._on(state, known=self._first)

    @callback
    def async_look(self, *, known: bool) -> None:
        """Compare with the sensors as they are. known: what is on by now is no news."""
        for state in self._hass.states.async_all("binary_sensor"):
            if state.state == STATE_ON and self._is_hazard(state):
                self._on(state, known=known)
            elif state.state == STATE_OFF:
                self._quiet(state.entity_id)
        self._arm()

    def _of(self, entity_id: str) -> Alert | None:
        return next((a for a in self._alerts if a.entity_id == entity_id), None)

    @callback
    def _on(self, state: State, *, known: bool) -> None:
        if not self.on or not self.watched(state):
            return
        now = dt_util.utcnow().timestamp()
        if alert := self._of(state.entity_id):
            if alert.cleared is None:
                return
            if alert.ends is not None and now < alert.ends:
                if now - alert.cleared > CALM:
                    alert.at = now  # nobody knew of the last time; now it is this one
                alert.cleared = None  # else the same one: it only paused
                if alert.loud:
                    alert.tell_at = max(now, alert.told_at + TELL_PAUSE)
                self._news()
                return
            self._drop(alert)
        alert = Alert(
            id=secrets.token_hex(8),
            entity_id=state.entity_id,
            kind=state.attributes[ATTR_DEVICE_CLASS],
            name=state.name,
            area=_place(self._hass, state.entity_id),
            at=now,
            known_at=now if known else None,
        )
        self._raise(alert)

    @callback
    def _raise(self, alert: Alert) -> None:
        self._alerts.append(alert)
        if alert.loud:
            alert.tell_at = alert.at
            self._tell_old_panels(alert)
        self._news()

    @callback
    def _quiet(self, entity_id: str) -> None:
        alert = self._of(entity_id)
        if alert is None or alert.cleared is not None:
            return
        loud, alert.cleared = alert.loud, dt_util.utcnow().timestamp()
        alert.tell_at = (
            max(alert.cleared, alert.told_at + TELL_PAUSE)
            if loud and alert.told
            else None
        )
        self._news()

    # ---- somebody knows ----

    @callback
    def acknowledge(self, ids: list[str], by: str) -> None:
        now, done = dt_util.utcnow().timestamp(), False
        for alert in list(self._alerts):
            if alert.id not in ids or alert.known_at is not None:
                continue
            done, alert.known_at, alert.known_by = True, now, by
            alert.tell_at = None
            if alert.kind == HELP:
                alert.cleared = now  # no sensor says so: who called sees who knows
            if alert.told:
                self._tell(alert, {"message": "clear_notification"})
            if alert.kind == TEST:
                self._alerts.remove(alert)
        if done:
            self._news()

    async def _pressed(self, event: Event) -> None:
        action = event.data.get("action")
        if not isinstance(action, str) or not action.startswith(ACTION):
            return
        user_id = event.context.user_id
        user = await self._hass.auth.async_get_user(user_id) if user_id else None
        by = sender(self._hass, user)[0] if user else "Home Assistant"
        self.acknowledge([action.removeprefix(ACTION)], by)

    @callback
    def _drop(self, alert: Alert) -> None:
        self._alerts.remove(alert)
        if alert.kind == TEST:
            if alert.told:
                self._tell(alert, {"message": "clear_notification"})
            return
        row = asdict(alert)
        for key in ("id", "entity_id", "told", "told_at", "tell_at", "caller"):
            del row[key]
        self._past = [row, *self._past][:PAST]

    # ---- somebody calls for help ----

    def _others(self, user: User) -> list[LumioConfigEntry]:
        return [e for e in self._entries() if e.data.get("panel_user_id") != user.id]

    def _hears_help(self, entry: LumioConfigEntry) -> bool:
        """An app that only knows the sensors drops it without a word."""
        users = {user.id for user, _sensors in self._ears.values()}
        return entry.data.get("panel_user_id") in users and CAP_HELP in panel_caps(
            entry
        )

    def _takes_notice(self, entry: LumioConfigEntry) -> bool:
        return (
            entry.state is ConfigEntryState.LOADED
            and entry.runtime_data.coordinator.available
            and CAP_NOTIFY in panel_caps(entry)
        )

    def reach(self, user: User) -> dict[str, int]:
        """Who would be told now."""
        return {
            "panels": sum(
                self._hears_help(entry) or self._takes_notice(entry)
                for entry in self._others(user)
            ),
            "phones": sum(
                entry_id not in self._silent
                for entry_id, _name, _service in _phones(self._hass)
            ),
        }

    def _call_of(self, user: User) -> Alert | None:
        calls = (a for a in self._alerts if a.caller == user.id)
        return next((a for a in calls if a.known_at is None), None)

    async def call_help(self, user: User) -> dict[str, Any]:
        """Tell the others (again), and say how many it has gone out to."""
        now = dt_util.utcnow().timestamp()
        alert = self._call_of(user)
        if alert is None:
            name, area = sender(self._hass, user)[0], None
            for entry in self._entries():
                if entry.data.get("panel_user_id") == user.id:
                    found = panel_room.labels(self._hass)[entry.entry_id]
                    name, area = found["label"] or name, found["area"]
            alert = Alert(
                secrets.token_hex(8), None, HELP, name, area, now, caller=user.id
            )
            self._alerts.append(alert)
        others = self._others(user)
        hear = [entry for entry in others if self._hears_help(entry)]
        panels = self._tell_by_notice(
            alert, [e for e in others if e not in hear and self._takes_notice(e)]
        )
        phones = self._tell_phones(alert, now)
        self._news()
        if sent := [*panels, *phones]:
            await asyncio.wait(sent, timeout=ANSWER)
        return {
            "id": alert.id,
            "panels": len(hear) + _reached(panels),
            "phones": _reached(phones),
        }

    @callback
    def cancel_help(self, user: User) -> None:
        """Whoever called is fine. Who has read of it reads that, too."""
        while alert := self._call_of(user):
            now = dt_util.utcnow().timestamp()
            alert.known_at = alert.cleared = now
            alert.known_by = alert.name
            text = self._text(alert, now, "off")
            self._tell(
                alert,
                {"title": self._title(alert), "message": text},
                {"url": "/lumio-home", "clickAction": "/lumio-home"},
            )
            others = [e for e in self._others(user) if not self._hears_help(e)]
            self._tell_by_notice(
                alert, [e for e in others if self._takes_notice(e)], text
            )
            self._drop(alert)
            self._news()

    # ---- time ----

    @callback
    def _news(self) -> None:
        """Something has changed: everybody who listens hears of it."""
        self._store.async_delay_save(self._data, 1)
        self._send()
        self._arm()

    @callback
    def _arm(self) -> None:
        if self._timer:
            self._timer()
            self._timer = None
        times = [t for a in self._alerts for t in (a.tell_at, a.ends) if t is not None]
        if times:
            wait = max(0.0, min(times) - dt_util.utcnow().timestamp())
            job = HassJob(self._due, cancel_on_shutdown=True)
            self._timer = async_call_later(self._hass, wait, job)

    @callback
    def _due(self, _now: Any) -> None:
        self._timer = None
        now, gone = dt_util.utcnow().timestamp(), False
        for alert in list(self._alerts):
            if alert.ends is not None and now >= alert.ends:
                self._drop(alert)
                gone = True
            elif alert.tell_at is not None and now >= alert.tell_at:
                self._tell_phones(alert, now)
        if gone:
            self._news()
        else:
            self._store.async_delay_save(self._data, 1)
            self._arm()

    # ---- the phones ----

    @property
    def _language(self) -> str:
        return "vi" if self._hass.config.language.startswith("vi") else "en"

    def _title(self, alert: Alert) -> str:
        title = _TITLE[self._language][alert.kind]
        place = alert.area or alert.name
        return title if alert.kind == TEST else f"{title}: {place}"

    def _advice(self, alert: Alert) -> str:
        language, home = self._language, self._hass.config.country == "VN"
        return _ADVICE[language][alert.kind].format(
            fire=" 114" if home else "",
            sos=_SOS_VN[language] if home else _SAY[language]["sos"],
        )

    def _text(self, alert: Alert, at: float, key: str) -> str:
        time = dt_util.as_local(dt_util.utc_from_timestamp(at))
        return _SAY[self._language][key].format(name=alert.name, time=f"{time:%H:%M}")

    @callback
    def _tell_phones(self, alert: Alert, now: float) -> list[asyncio.Task[bool]]:
        over = alert.cleared is not None
        if over:
            text = self._text(alert, alert.cleared or now, "over")
            alert.tell_at = None
        else:
            text = "" if alert.kind == TEST else self._text(alert, alert.at, "at")
            if alert.told:
                text += _SAY[self._language]["again"]
            text += self._advice(alert)
            wait = TELL_AGAIN[min(alert.told, len(TELL_AGAIN) - 1)]
            alert.tell_at = None if alert.kind == TEST else now + wait
        alert.told, alert.told_at = alert.told + 1, now
        know = {"action": ACTION + alert.id, "title": _SAY[self._language]["know"]}
        data: dict[str, Any] = {"actions": [know], "url": "/lumio-home"}
        data["clickAction"] = data["url"]
        if not over:
            # Heard also on a silent phone: iOS asks its owner once, Android rings
            # like an alarm clock.
            data |= {"ttl": 0, "priority": "high", "channel": "alarm_stream"}
            sound = {"name": "default", "critical": 1, "volume": 1.0}
            data["push"] = {"sound": sound, "interruption-level": "critical"}
        return self._tell(alert, {"title": self._title(alert), "message": text}, data)

    @callback
    def _tell(
        self, alert: Alert, message: dict[str, str], data: dict[str, Any] | None = None
    ) -> list[asyncio.Task[bool]]:
        data = {"tag": f"lumio_hazard_{alert.id}"} | (data or {})
        return [
            self._hass.async_create_task(
                self._notify(service, {**message, "data": data}), eager_start=True
            )
            for entry_id, _name, service in _phones(self._hass)
            if entry_id not in self._silent
        ]

    async def _notify(self, service: str, data: dict[str, Any]) -> bool:
        """True: it has gone out. Whether the phone has it nobody says."""
        lost = _Lost()
        _PHONES_LOG.addHandler(lost)
        try:
            await self._hass.services.async_call("notify", service, data, blocking=True)
        except (HomeAssistantError, vol.Invalid) as err:
            _LOGGER.warning("Could not tell %s about a hazard: %s", service, err)
            return False
        finally:
            _PHONES_LOG.removeHandler(lost)
        return not lost.found

    # ---- the panels ----

    def _entries(self) -> Iterator[LumioConfigEntry]:
        yield from panel_entries(self._hass, include_ignore=False)

    def _panel(self, entry: LumioConfigEntry) -> str:
        """ready: it sounds; off: turned off there; old: it gets one notice."""
        users = {user.id for user, sensors in self._ears.values() if sensors}
        if entry.data.get("panel_user_id") in users:
            return "ready"
        if (
            entry.state is not ConfigEntryState.LOADED
            or not entry.runtime_data.coordinator.available
        ):
            return "offline"
        return "off" if CAP_HAZARD in panel_caps(entry) else "old"

    @callback
    def _tell_old_panels(self, alert: Alert) -> None:
        """An older app has no button for it: its red notice comes once, and sounds."""
        old = [entry for entry in self._entries() if self._panel(entry) == "old"]
        self._tell_by_notice(alert, [e for e in old if CAP_NOTIFY in panel_caps(e)])

    @callback
    def _tell_by_notice(
        self, alert: Alert, entries: list[LumioConfigEntry], over: str | None = None
    ) -> list[asyncio.Task[bool]]:
        """over: what takes the place of the red notice, without a sound of alarm."""
        args = {
            "title": self._title(alert)[:80],
            "message": over or self._advice(alert),
            "priority": "normal" if over else "critical",
            "tag": "lumio_help" if alert.kind == HELP else "lumio_hazard",
        }
        return [
            self._hass.async_create_task(
                self._notify_panel(entry, args), eager_start=True
            )
            for entry in entries
        ]

    async def _notify_panel(
        self, entry: LumioConfigEntry, args: dict[str, Any]
    ) -> bool:
        try:
            await async_send_notification(entry, args)
        except HomeAssistantError as err:
            _LOGGER.warning("Could not tell %s about a hazard: %s", entry.title, err)
            return False
        return True

    # ---- who listens ----

    def _seen_by(self, user: User, sensors: bool) -> dict[str, Any]:
        """mine: this account calls for help, so it is not told of it but by whom."""
        may = user.permissions.check_entity
        return {
            "alerts": [
                {
                    key: getattr(alert, key)
                    for key in (
                        "id",
                        "entity_id",
                        "kind",
                        "name",
                        "area",
                        "at",
                        "cleared",
                        "known_at",
                        "known_by",
                    )
                }
                | ({"mine": True} if alert.caller == user.id else {})
                for alert in self._alerts
                if (sensors or alert.kind == HELP)
                and (alert.entity_id is None or may(alert.entity_id, POLICY_READ))
            ]
        }

    @callback
    def _send(self) -> None:
        for (connection, msg_id), ear in list(self._ears.items()):
            connection.send_event(msg_id, self._seen_by(*ear))

    @callback
    def listen(self, connection: ActiveConnection, msg_id: int, sensors: bool) -> None:
        self._ears[connection, msg_id] = ear = (connection.user, sensors)

        @callback
        def gone() -> None:
            self._ears.pop((connection, msg_id), None)

        connection.subscriptions[msg_id] = gone
        connection.send_result(msg_id)
        connection.send_event(msg_id, self._seen_by(*ear))

    # ---- what the owner chooses ----

    def config(self) -> dict[str, Any]:
        names = panel_room.full_names(self._hass)
        sensors = [
            {
                "entity_id": state.entity_id,
                "name": state.name,
                "area": _place(self._hass, state.entity_id),
                "kind": state.attributes[ATTR_DEVICE_CLASS],
                "on": self.watched(state),
            }
            for state in self._hass.states.async_all("binary_sensor")
            if self._is_hazard(state)
        ]
        sensors.sort(key=lambda s: (KINDS.index(s["kind"]), str(s["name"]).casefold()))
        return {
            "on": self.on,
            "sensors": sensors,
            "phones": [
                {"id": entry_id, "name": name, "on": entry_id not in self._silent}
                for entry_id, name, _service in _phones(self._hass)
            ],
            "panels": [
                {"name": names[entry.entry_id], "state": self._panel(entry)}
                for entry in self._entries()
            ],
            "past": self._past,
        }

    @callback
    def configure(self, change: dict[str, Any]) -> None:
        """What is on already when it is chosen is no news."""
        self.on = change.get("on", self.on)
        for entity_id, chosen in change.get("sensors", {}).items():
            self._sensors[self._key(entity_id)] = chosen
        for entry_id, chosen in change.get("phones", {}).items():
            (self._silent.discard if chosen else self._silent.add)(entry_id)
        for alert in list(self._alerts):
            if alert.kind == HELP:
                continue
            state = self._hass.states.get(alert.entity_id) if alert.entity_id else None
            if not self.on or (state and not self.watched(state)):
                if alert.told and alert.known_at is None:
                    self._tell(alert, {"message": "clear_notification"})
                self._alerts.remove(alert)
        self.async_look(known=True)
        self._news()

    @callback
    def test(self) -> bool:
        """Sound everywhere for a minute, or until somebody answers."""
        if not self.on or any(alert.kind == TEST for alert in self._alerts):
            return False
        now = dt_util.utcnow().timestamp()
        title = _TITLE[self._language][TEST]
        self._raise(Alert(secrets.token_hex(8), None, TEST, title, None, now))
        return True


@callback
def _is_binary(data: EventStateChangedData) -> bool:
    return data["entity_id"].startswith("binary_sensor.")


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/hazard/subscribe",
        vol.Optional("sensors", default=True): bool,
    }
)
@callback
def _ws_subscribe(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """All alerts now and after every change; sensors false: only calls for help."""
    hass.data[_DATA].listen(connection, msg["id"], msg["sensors"])


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/hazard/ack",
        vol.Required("ids"): vol.All([str], vol.Length(min=1, max=64)),
    }
)
@callback
def _ws_ack(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Somebody knows. Whoever stands there may say so, also a guest."""
    hass.data[_DATA].acknowledge(msg["ids"], sender(hass, connection.user)[0])
    connection.send_result(msg["id"])


@websocket_command({vol.Required("type"): f"{DOMAIN}/hazard/config"})
@require_admin
@callback
def _ws_config(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    connection.send_result(msg["id"], hass.data[_DATA].config())


_CHOICE = vol.Schema({str: bool})


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/hazard/configure",
        vol.Optional("on"): bool,
        vol.Optional("sensors"): _CHOICE,
        vol.Optional("phones"): _CHOICE,
    }
)
@require_admin
@callback
def _ws_configure(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    hazards = hass.data[_DATA]
    hazards.configure(msg)
    connection.send_result(msg["id"], hazards.config())


@websocket_command({vol.Required("type"): f"{DOMAIN}/hazard/test"})
@require_admin
@callback
def _ws_test(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    connection.send_result(msg["id"], {"started": hass.data[_DATA].test()})


@websocket_command({vol.Required("type"): f"{DOMAIN}/help/reach"})
@callback
def _ws_reach(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    connection.send_result(msg["id"], hass.data[_DATA].reach(connection.user))


@websocket_command({vol.Required("type"): f"{DOMAIN}/help/call"})
@async_response
async def _ws_call_help(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Every account may: whoever stands at the panel needs somebody."""
    told = await hass.data[_DATA].call_help(connection.user)
    connection.send_result(msg["id"], told)


@websocket_command({vol.Required("type"): f"{DOMAIN}/help/cancel"})
@callback
def _ws_cancel_help(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    hass.data[_DATA].cancel_help(connection.user)
    connection.send_result(msg["id"])


async def async_setup(hass: HomeAssistant) -> None:
    """Listen from the start, once for the whole house."""
    hazards = hass.data[_DATA] = Hazards(hass)
    await hazards.async_load()
    hazards.async_start()
    for command in (
        _ws_subscribe,
        _ws_ack,
        _ws_config,
        _ws_configure,
        _ws_test,
        _ws_reach,
        _ws_call_help,
        _ws_cancel_help,
    ):
        websocket_api.async_register_command(hass, command)
