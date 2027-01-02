# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""The battery of a panel that still has one (C-074).

Every panel counts as running on direct power (C-013). Whoever kept the battery can have
the panel show it: somebody reads the fire warning there and enters the PIN. Until then
the state `panel_battery` is None and Home Assistant has no battery entities; nothing in
Home Assistant switches it on.
"""

from typing import Any

STATE = "panel_battery"
LEVEL = "battery_level"
CHARGE = "battery_state"
CHARGING = "battery_charging"
# The panel sends one more, "unknown": no level, and nothing that says why.
STATES = ("charging", "full", "not_charging", "discharging", "missing")
_UNKNOWN = "unknown"
_FULL = 100


def valid(value: Any) -> bool:
    """{state, percent}, or None. Fields of a later app pass."""
    if value is None:
        return True
    if not isinstance(value, dict) or value.get("state") not in (*STATES, _UNKNOWN):
        return False
    percent = value.get("percent")
    return percent is None or (type(percent) is int and 0 <= percent <= _FULL)


def level(data: dict[str, Any]) -> int | None:
    percent: int | None = (data.get(STATE) or {}).get("percent")
    return percent


def charge(data: dict[str, Any]) -> str | None:
    """One of STATES."""
    state = (data.get(STATE) or {}).get("state")
    return state if state in STATES else None


def charging(data: dict[str, Any]) -> bool | None:
    state = charge(data)
    return None if state in (None, "missing") else state == "charging"
