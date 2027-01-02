# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""What the owner changed about single cards of a panel (C-073): cap/state `card_look`.

Command `set_card_look` names only what changes. The panel is the source of truth; it
also says what each kind of card can be asked for, so that Home Assistant keeps no list
of its own. `draw_card` has the panel draw one card with a look that is only tried.
"""

import re
from typing import Any

CAP = "card_look"
COMMAND = "set_card_look"
DRAW = "draw_card"
MAX_CARDS = 200
MAX_NAME = 40
MAX_DECIMALS = 3
MAX_JPEG = 280 * 1024  # as base64: what fits one Link frame, see C-063
_MAX_KINDS = 64
_MAX_LIST = 64
_MAX_CELLS = 24
_MAX_PIXELS = 4096
_CODE = re.compile(r"[a-z][a-z0-9_]{0,31}")
_COLOR = re.compile(r"#[0-9A-Fa-f]{6}")
# An entity, or a card of the panel's own such as clock.
_CARD = re.compile(r"(?=.{1,255}\Z)[a-z0-9_]+(?:\.[a-z0-9_]+)?")


def _codes(value: object) -> bool:
    return (
        isinstance(value, list)
        and len(value) <= _MAX_LIST
        and all(isinstance(c, str) and _CODE.fullmatch(c) is not None for c in value)
    )


def _name(value: object) -> bool:
    return isinstance(value, str) and len(value) <= MAX_NAME and value.isprintable()


_FIELDS = {
    "name": _name,
    "color": lambda v: isinstance(v, str) and _COLOR.fullmatch(v) is not None,
    "picture": lambda v: _codes([v]),
    "decimals": lambda v: type(v) is int and 0 <= v <= MAX_DECIMALS,
    "number": lambda v: v in ("room", "set"),
    "rows": _codes,
    "hide": _codes,
}


def _look(value: object, *, clear: bool) -> bool:
    return isinstance(value, dict) and all(
        key in _FIELDS and ((clear and part is None) or _FIELDS[key](part))
        for key, part in value.items()
    )


def _card(value: object) -> bool:
    return isinstance(value, str) and _CARD.fullmatch(value) is not None


def check_args(args: dict[str, Any]) -> bool:
    """{cards: {id: {...} or null}}, no empty one.

    null gives a card, or one thing about it, back to Lumio. Which thing a card can be
    asked for is known to the panel, which refuses the rest and then takes nothing.
    """
    cards = args.get("cards")
    return (
        args.keys() == {"cards"}
        and isinstance(cards, dict)
        and 0 < len(cards) <= MAX_CARDS
        and all(
            _card(card) and (look is None or (bool(look) and _look(look, clear=True)))
            for card, look in cards.items()
        )
    )


def _cells(value: object) -> bool:
    return type(value) is int and 1 <= value <= _MAX_CELLS


def check_draw(args: dict[str, Any]) -> bool:
    """{id, w, h, cols?, rows?, look?}: cols and rows only on a fine grid, together."""
    size = args.keys() - {"id", "look"}
    return (
        size in ({"w", "h"}, {"w", "h", "cols", "rows"})
        and _card(args.get("id"))
        and all(_cells(args[key]) for key in size)
        and _look(args.get("look", {}), clear=False)
    )


def _kind(value: object) -> bool:
    return (
        isinstance(value, dict)
        and ("domains" in value or "widgets" in value)
        and "has" in value
        and all(
            _codes(value.get(key, []))
            for key in ("domains", "widgets", "has", "rows", "hide")
        )
    )


def valid(state: object) -> bool:
    """The panel's state. What only a later app can change is no reason to drop it."""
    return (
        isinstance(state, dict)
        and {"kinds", "pictures", "cards"} <= state.keys()
        and isinstance(state["kinds"], list)
        and 0 < len(state["kinds"]) <= _MAX_KINDS
        and all(_kind(kind) for kind in state["kinds"])
        and _codes(state["pictures"])
        and isinstance(state["cards"], dict)
        and len(state["cards"]) <= MAX_CARDS
        and all(
            _card(card) and isinstance(look, dict)
            for card, look in state["cards"].items()
        )
    )


def read_drawing(answer: Any) -> dict[str, Any] | None:
    """What `draw_card` answered; None when it holds no picture."""
    if not isinstance(answer, dict):
        return None
    jpeg = answer.get("jpeg")
    if (
        not isinstance(jpeg, str)
        or len(jpeg) > MAX_JPEG
        or re.fullmatch(r"/9j/[A-Za-z0-9+/]+={0,2}", jpeg) is None
        or not all(
            type(answer.get(side)) is int and 0 < answer[side] <= _MAX_PIXELS
            for side in ("w", "h")
        )
    ):
        return None
    known = ("jpeg", "w", "h", "name", "rows", "parts", "has", "glows")
    return {key: answer[key] for key in known if key in answer}
