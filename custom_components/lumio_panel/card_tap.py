# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Whether a tap on a card opens its page full screen (C-053): cap/state `card_tap`.

Command `set_card_tap` names only what changes. The panel is the source of truth; it
also says which kinds of card it knows and what belongs to them, so that Home Assistant
keeps no list of its own.
"""

import re
from typing import Any

CAP = "card_tap"
COMMAND = "set_card_tap"
MAX_CARDS = 200
_MAX_GROUPS = 32
_MAX_MEMBERS = 64
_GROUP = re.compile(r"[a-z][a-z0-9_]{0,31}")
# An entity, or a card of the panel's own such as lumio_house or energy_flow.
_CARD = re.compile(r"(?=.{1,255}\Z)[a-z0-9_]+(?:\.[a-z0-9_]+)?(?:@[a-z0-9_.-]+)?")


def _cards(value: object, *, clear: bool) -> bool:
    return (
        isinstance(value, dict)
        and len(value) <= MAX_CARDS
        and all(
            isinstance(card, str)
            and _CARD.fullmatch(card) is not None
            and (type(opens) is bool or (clear and opens is None))
            for card, opens in value.items()
        )
    )


def check_args(args: dict[str, Any]) -> bool:
    """{groups?: {kind: bool}, cards?: {id: bool or null}}, at least one; no empty one.

    null gives a card back to its kind. The panel refuses kinds and cards it has not.
    """
    groups = args.get("groups", {})
    return (
        bool(args)
        and args.keys() <= {"groups", "cards"}
        and all(args.values())
        and isinstance(groups, dict)
        and len(groups) <= _MAX_GROUPS
        and all(
            isinstance(group, str)
            and _GROUP.fullmatch(group) is not None
            and type(opens) is bool
            for group, opens in groups.items()
        )
        and _cards(args.get("cards", {}), clear=True)
    )


def _names(value: object) -> bool:
    return (
        isinstance(value, list)
        and len(value) <= _MAX_MEMBERS
        and all(isinstance(n, str) and _GROUP.fullmatch(n) is not None for n in value)
    )


def _valid_group(group: object) -> bool:
    return (
        isinstance(group, dict)
        and {"id", "open", "domains"} <= group.keys()
        and _names([group["id"]])
        and type(group["open"]) is bool
        and _names(group["domains"])
        and _names(group.get("widgets", []))
    )


def valid(state: object) -> bool:
    """The panel's state: its kinds of card, and cards with a choice of their own."""
    return (
        isinstance(state, dict)
        and {"groups", "cards"} <= state.keys()
        and isinstance(state["groups"], list)
        and 0 < len(state["groups"]) <= _MAX_GROUPS
        and all(_valid_group(group) for group in state["groups"])
        and _cards(state["cards"], clear=False)
    )
