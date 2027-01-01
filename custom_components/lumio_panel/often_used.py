# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""What the people of the house switch most, for the Home page of the dashboard (C-047).

Home Assistant's own usage prediction counts commands and answers with names only. A
light that a panel leads through its colours sends one every few seconds and would
always come first, so this counts touches: once for a device however many commands
follow each other, and not at all for a button that switches many devices.
"""

from __future__ import annotations

from collections import deque
from datetime import datetime, timedelta
from functools import partial
from typing import TYPE_CHECKING, Any, TypedDict

import voluptuous as vol
from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.components import websocket_api
from homeassistant.components.websocket_api.decorators import websocket_command
from homeassistant.const import ATTR_ENTITY_ID, ATTR_SERVICE_DATA, EVENT_CALL_SERVICE
from homeassistant.core import HassJob, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN

if TYPE_CHECKING:
    from homeassistant.components.websocket_api.connection import ActiveConnection
    from homeassistant.core import Event

_OFTEN: HassKey[OftenUsed] = HassKey(f"{DOMAIN}_often_used")
_STORE_KEY = f"{DOMAIN}.often_used"

# Scenes and scripts have a row of their own on the page.
_DOMAINS = frozenset(
    {
        "alarm_control_panel",
        "climate",
        "cover",
        "fan",
        "humidifier",
        "light",
        "lock",
        "media_player",
        "switch",
        "vacuum",
        "valve",
        "water_heater",
    }
)
_PARTS = (6, 12, 18, 22)  # the hours at which a part of the day begins

SAME_TOUCH = 60.0  # s since the last command: a colour cycle sends every 5 s at most
TOGETHER = 1.0  # s: "all off" on a panel is one command for each device
MANY = 3  # devices at once are a group, not something picked
HALF_LIFE = 14 * 86400.0  # s: habits change
OFTEN = 1.5  # two touches of the last days
FORGOTTEN = 0.05
LEARNING = timedelta(days=7)
MOST = 24  # the page leaves out some and shows eight
SAVE_DELAY = 60.0


class _Use(TypedDict):
    at: float  # when `by` was true; it fades from then on
    by: list[float]  # touches in each part of the day


def _part(now: float) -> int:
    hour = dt_util.as_local(dt_util.utc_from_timestamp(now)).hour
    return sum(hour >= start for start in _PARTS) % len(_PARTS)


def _faded(use: _Use, now: float) -> list[float]:
    factor = 0.5 ** (max(0.0, now - use["at"]) / HALF_LIFE)
    return [count * factor for count in use["by"]]


class OftenUsed:
    """Touches of all people and panels together: who did it is not kept."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, 1, _STORE_KEY)
        self._uses: dict[str, _Use] = {}
        self._since = 0.0
        # A script with a pause goes on while others press something.
        self._contexts: deque[str] = deque(maxlen=64)
        self._last: dict[tuple[str, str], float] = {}  # user, entity -> last command
        self._waiting: dict[str, set[str]] = {}  # user -> touched just now

    async def async_load(self) -> None:
        stored = await self._store.async_load() or {}
        self._uses = stored.get("uses", {})
        self._since = stored.get("since") or dt_util.utcnow().timestamp()
        if not stored:
            self._store.async_delay_save(self._data, SAVE_DELAY)

    @callback
    def _data(self) -> dict[str, Any]:
        now = dt_util.utcnow().timestamp()
        self._uses = {
            entity_id: use
            for entity_id, use in self._uses.items()
            if sum(_faded(use, now)) >= FORGOTTEN
        }
        self._last = {
            key: at for key, at in self._last.items() if now - at < SAME_TOUCH
        }
        return {"since": self._since, "uses": self._uses}

    @callback
    def heard(self, event: Event) -> None:
        """A command. One from an automation carries no user."""
        user, context = event.context.user_id, event.context.id
        if user is None or context in self._contexts:
            return
        # What a scene or a script does in turn comes under the same context.
        self._contexts.append(context)
        ids = event.data[ATTR_SERVICE_DATA].get(ATTR_ENTITY_ID)
        if isinstance(ids, list) and len(ids) == 1:
            ids = ids[0]
        if not isinstance(ids, str) or ids.split(".", 1)[0] not in _DOMAINS:
            return
        now, key = dt_util.utcnow().timestamp(), (user, ids)
        again = now - self._last.get(key, 0.0) < SAME_TOUCH
        self._last[key] = now
        if again:
            return
        if user not in self._waiting:
            self._waiting[user] = set()
            async_call_later(
                self._hass,
                TOGETHER,
                HassJob(partial(self._count, user), cancel_on_shutdown=True),
            )
        self._waiting[user].add(ids)

    @callback
    def _count(self, user: str, when: datetime) -> None:
        touched = self._waiting.pop(user)
        if len(touched) >= MANY:
            return
        now = when.timestamp()
        for entity_id in touched:
            use = self._uses.get(entity_id)
            by = _faded(use, now) if use else [0.0] * len(_PARTS)
            by[_part(now)] += 1
            self._uses[entity_id] = {"at": now, "by": by}
        self._store.async_delay_save(self._data, SAVE_DELAY)

    @callback
    def often(self) -> list[str]:
        """Most used first; the present part of the day counts most."""
        now = dt_util.utcnow().timestamp()
        part, found = _part(now), []
        for entity_id, use in self._uses.items():
            by = _faded(use, now)
            total = sum(by)
            if total >= OFTEN:
                found.append((-(by[part] + (total - by[part]) / 4), entity_id))
        return [entity_id for _, entity_id in sorted(found)]

    @property
    def learning(self) -> bool:
        started = dt_util.utc_from_timestamp(self._since)
        return dt_util.utcnow() - started < LEARNING


@websocket_command({vol.Required("type"): f"{DOMAIN}/often_used"})
@callback
def websocket_often_used(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    often, registry = hass.data[_OFTEN], er.async_get(hass)
    allowed = connection.user.permissions.check_entity

    def shows(entity_id: str) -> bool:
        if not hass.states.get(entity_id) or not allowed(entity_id, POLICY_READ):
            return False
        row = registry.async_get(entity_id)
        return row is None or not (
            row.hidden or row.entity_category or row.platform == DOMAIN
        )

    connection.send_result(
        msg["id"],
        {
            "entities": [found for found in often.often() if shows(found)][:MOST],
            "learning": often.learning,
        },
    )


async def async_setup(hass: HomeAssistant) -> None:
    """Listen from the start, once for the whole house."""
    often = hass.data[_OFTEN] = OftenUsed(hass)
    await often.async_load()
    hass.bus.async_listen(EVENT_CALL_SERVICE, often.heard)
    websocket_api.async_register_command(hass, websocket_often_used)
