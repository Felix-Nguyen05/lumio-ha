# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""What a panel found out about itself when somebody last tested it (C-062).

The test runs on the panel only, with a person in front of it. State `self_test`: None
before the first one. New parts and reasons of a later app pass as they are: a mark says
enough without them.
"""

import re
from typing import Any

STATE = "self_test"
MARKS = ("pass", "check", "fail", "skip")
NEVER = "never"  # the sensor before the first test
_MAX_PARTS = 32
_MAX_SECONDS = 3600
_WORD = re.compile(r"[a-z][a-z0-9_]{0,31}")


def _word(value: object) -> bool:
    return isinstance(value, str) and _WORD.fullmatch(value) is not None


def _part(value: object) -> bool:
    return (
        isinstance(value, dict)
        and value.keys() == {"mark", "why", "value"}
        and value["mark"] in MARKS
        and _word(value["why"])
        and type(value["value"]) is int
    )


def valid(value: Any) -> bool:
    """{result, at, took, parts: {name: {mark, why, value}}}, or None."""
    return value is None or (
        isinstance(value, dict)
        and value.keys() == {"result", "at", "took", "parts"}
        and value["result"] in MARKS
        and type(value["at"]) is int
        and value["at"] >= 0
        and type(value["took"]) is int
        and 0 <= value["took"] <= _MAX_SECONDS
        and isinstance(value["parts"], dict)
        and 0 < len(value["parts"]) <= _MAX_PARTS
        and all(_word(name) and _part(part) for name, part in value["parts"].items())
    )
