# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Restarting a whole panel (C-075): what it may answer instead, in words.

A command is never kept for later: a panel that is away gives an error at once, and
nothing is sent again when it comes back. The panel itself refuses in the first five
minutes after a start, so no automation can keep it restarting.
"""

COMMAND = "reboot"
# The code of the panel (or "unsupported" from here) -> key in "exceptions".
ERRORS = {
    "unsupported": "restart_unsupported",
    "unknown_command": "restart_unsupported",
    "just_started": "restart_just_started",
    "updating": "restart_updating",
    "alarm": "restart_alarm",
}
