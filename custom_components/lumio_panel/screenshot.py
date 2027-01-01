# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""One picture of what a panel shows (C-063), kept in memory until the next one."""

import base64
import binascii
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.util import dt as dt_util

COMMAND = "screenshot"
MAX_BYTES = 200 * 1024
_JPEG = b"\xff\xd8\xff"


@dataclass(frozen=True, slots=True)
class Screenshot:
    """masked: a PIN or a password was on the screen and is hidden in the picture."""

    jpeg: bytes
    masked: bool
    taken: datetime


def read(answer: Any) -> Screenshot | None:
    """What the panel answered; None when it holds no picture."""
    if not isinstance(answer, dict) or not isinstance(answer.get("jpeg"), str):
        return None
    try:
        jpeg = base64.b64decode(answer["jpeg"], validate=True)
    except binascii.Error, ValueError:
        return None
    if not jpeg.startswith(_JPEG) or len(jpeg) > MAX_BYTES:
        return None
    return Screenshot(jpeg, answer.get("masked") is True, dt_util.utcnow())
