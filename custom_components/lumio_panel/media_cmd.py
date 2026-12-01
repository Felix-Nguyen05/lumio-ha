# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Build pure media command payloads."""

_MAX_URL_LENGTH = 2048


def valid_url(url: object) -> bool:
    """Allow HTTP(S) URLs and paths rooted at Home Assistant."""
    return (
        isinstance(url, str)
        and len(url) <= _MAX_URL_LENGTH
        and url.startswith(("http://", "https://", "/"))
        and not url.startswith("//")
    )


def play(url: str, announce: bool) -> dict[str, str | bool]:
    """Prepare a playback payload."""
    if not valid_url(url):
        raise ValueError("invalid_args")
    return {"lumio": "play", "url": url, "announce": announce}


def stop() -> dict[str, str]:
    """Prepare a stop payload."""
    return {"lumio": "stop"}


def volume(level: float) -> dict[str, str | int]:
    """Convert a Home Assistant volume level to a rounded percentage."""
    return {"lumio": "volume", "pct": round(min(1, max(0, level)) * 100)}
