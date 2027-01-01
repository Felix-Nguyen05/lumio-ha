# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""The solar inverters a panel reads by itself over the home network (C-068).

State `inverter`: a list, None when the panel reads none. It names them by the words of
the owner only: no serial number and no address. Names and links of a later app pass as
they are and are ignored.
"""

import math
import re
from typing import Any

from .const import DOMAIN

STATE = "inverter"
GOOD = "good"
STATUSES = ("standby", "on_grid", "off_grid", "updating", "fault")
# What the codes of `brand` are called; another one is shown as it is.
BRANDS = {"luxpower": "Luxpower"}
_MAX_UNITS = 32
_MAX_NAME = 64
_MAX_NUMBERS = 128
_MAX_NUMBER = 1e10
_WORD = re.compile(r"[a-z][a-z0-9_]{0,31}")
_ID = re.compile(r"[a-z0-9]{1,32}")


def _word(value: object) -> bool:
    return isinstance(value, str) and _WORD.fullmatch(value) is not None


def _number(value: object) -> bool:
    return (
        type(value) in (int, float)
        and math.isfinite(value)  # type: ignore[arg-type]
        and abs(value) <= _MAX_NUMBER  # type: ignore[arg-type]
    )


def _unit(value: Any) -> bool:
    """{id, name, brand, link, status?, data?: {name: number}}."""
    if not isinstance(value, dict):
        return False
    data = value.get("data", {})
    return (
        isinstance(value.get("id"), str)
        and _ID.fullmatch(value["id"]) is not None
        and isinstance(value.get("name"), str)
        and len(value["name"]) <= _MAX_NAME
        and _word(value.get("brand"))
        and _word(value.get("link"))
        and ("status" not in value or _word(value["status"]))
        and isinstance(data, dict)
        and len(data) <= _MAX_NUMBERS
        and all(_word(name) and _number(number) for name, number in data.items())
    )


def valid(value: Any) -> bool:
    """One entry for each inverter, or None."""
    return value is None or (
        isinstance(value, list)
        and len(value) <= _MAX_UNITS
        and all(map(_unit, value))
        and len({unit["id"] for unit in value}) == len(value)
    )


def units(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """The inverters in the state of a panel, by id."""
    return {unit["id"]: unit for unit in data.get(STATE) or ()}


def device_identifier(panel: str, unit: str) -> tuple[str, str]:
    """Not under the domain of the integration.

    Whoever looks for panels, here or in an automation of the owner, finds them by it.
    """
    return (f"{DOMAIN}_inverter", f"{panel}_{unit}")
