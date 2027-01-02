# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Export a local snapshot of one panel without its identity or credentials."""

from collections.abc import Collection, Mapping
from typing import Any

from homeassistant.components.diagnostics import REDACTED, async_redact_data
from homeassistant.core import HomeAssistant

from . import inverter, panel_battery, self_test
from .analytics import DATA_KEY as ANALYTICS
from .const import (
    APP_ID,
    AUTHOR,
    AUTHOR_URL,
    CONF_CHANNEL,
    CONF_FINGERPRINT,
    CONF_GITHUB_TOKEN,
    CONF_TOKEN,
    COPYRIGHT,
    CORE_ID,
    LICENSE,
)
from .coordinator import LumioConfigEntry
from .entries import is_tuya
from .manifest_store import package
from .saver_config import clock_style
from .voice import async_turns

_MAX_PORT = 65535
_PRIVATE = {
    CONF_FINGERPRINT,
    CONF_GITHUB_TOKEN,
    CONF_TOKEN,
    "code",
    "host",
    "device_id",
    "id",
    "ip",
    "name",
    "nonce",
}
# Omit these fields entirely, even if an older entry contains them.
_OMIT = {
    "lumio_secret",
    "panel_api_token_id",
    "panel_user_id",
    "password",
    "pin",
    "qr_secret",
    "security",
}
_STATE_FIELDS = {
    "screen",
    "brightness",
    "motion",
    "charging",
    "wifi_rssi",
    "ip",
    "boot_time",
    "app_version",
    "core_version",
    "rom_version",
    "update_state",
    "update_progress",
    "update_channel",
    "update_checked_at",
}


def _scalar_fields(data: Mapping[str, Any], keys: Collection[str]) -> dict[str, Any]:
    """These fields have scalar schemas. Drop unexpected nested data wholesale."""
    return {
        key: value
        for key, value in data.items()
        if key in keys and (value is None or isinstance(value, (str, int, bool)))
    }


def _entry_settings(entry: LumioConfigEntry) -> dict[str, dict[str, Any]]:
    """Expose only valid public settings, including when setup failed."""
    data = _scalar_fields(entry.data, _PRIVATE)
    options = _scalar_fields(entry.options, _PRIVATE)
    port = entry.data.get("port")
    if type(port) is int and 0 < port <= _MAX_PORT:
        data["port"] = port
    if isinstance(tls := entry.data.get("tls"), bool):
        data["tls"] = tls
    if (channel := entry.options.get(CONF_CHANNEL)) in ("stable", "beta"):
        options[CONF_CHANNEL] = channel
    return {"data": data, "options": options}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: LumioConfigEntry
) -> dict[str, Any]:
    """Only export fields defined by this integration, including for older entries."""
    if is_tuya(entry):
        house: dict[str, Any] = entry.runtime_data.diagnostics()
        return house
    private_values = {
        value
        for settings in (entry.data, entry.options)
        for key in _PRIVATE | _OMIT
        if isinstance(value := settings.get(key), str) and value
    }
    # A legacy entry may store a PIN as an integer. Panel text can echo that value.
    private_values.update(
        str(pin)
        for settings in (entry.data, entry.options)
        if type(pin := settings.get("pin")) is int
    )

    def public_value(value: object) -> object:
        """Public panel or release text can repeat private entry data."""
        if isinstance(value, str) and any(item in value for item in private_values):
            return REDACTED
        return value

    result: dict[str, Any] = {
        "about": {
            "author": AUTHOR,
            "homepage": AUTHOR_URL,
            "copyright": COPYRIGHT,
            "license": LICENSE,
        },
        "entry": _entry_settings(entry),
        "available": False,
        "hello": None,
        "state": None,
        "firmware": None,
    }
    if (runtime := getattr(entry, "runtime_data", None)) is not None:
        result["available"] = runtime.coordinator.available
        if hello := runtime.client.hello:
            result["hello"] = {
                "id": hello.id,
                "name": hello.name,
                "nonce": hello.nonce,
                "api": hello.api,
                "model": public_value(hello.model),
                "sw_version": public_value(hello.sw_version),
                "paired": hello.paired,
            }
        if runtime.coordinator.available:
            data = runtime.coordinator.data
            state = _scalar_fields(data, _STATE_FIELDS)
            if state.get("update_state", "").startswith("error:"):
                # Panel error details are free text on the wire.
                state["update_state"] = "error"
            result["state"] = {key: public_value(value) for key, value in state.items()}
            if tested := data.get(self_test.STATE):  # C-062: marks and measurements
                result["state"][self_test.STATE] = tested
            if battery := data.get(panel_battery.STATE):  # C-074: a word and a number
                result["state"][panel_battery.STATE] = {
                    "state": panel_battery.charge(data),
                    "percent": battery.get("percent"),
                }
            if solar := data.get(inverter.STATE):
                # C-068: how each runs and which numbers it gives, not how much.
                result["state"][inverter.STATE] = [
                    {
                        **{key: unit.get(key) for key in ("brand", "link", "status")},
                        **{
                            key: unit.get("data", {}).get(key)
                            for key in ("fault", "warning")
                        },
                        "numbers": sorted(unit.get("data", {})),
                    }
                    for unit in solar
                ]
            if saver := data.get("saver_config"):
                # C-019 §7: counts and kinds only, never image ids or sensors.
                result["screensaver"] = {
                    "preset": saver["preset"],
                    "background": saver["background"]["type"],
                    "images": len(saver["background"]["images"]),
                    "clock": clock_style(saver),
                }
        store = runtime.firmware
        manifest = store.latest_manifest() or {}
        versions: dict[str, object] = {}
        for kind, identifier in (("app", APP_ID), ("core", CORE_ID)):
            version = (package(manifest, identifier) or {}).get("versionName")
            versions[kind] = public_value(version) if isinstance(version, str) else None
        stamp = store.shared.last_refresh
        result["firmware"] = {
            "channel": store.channel,
            "source": store.source,
            "versions": versions,
            "last_refresh": stamp.isoformat(timespec="seconds") if stamp else None,
            "last_error": store.shared.last_error,
        }
    result["analytics"] = _analytics(hass, entry)
    result["voice_turns"] = list(async_turns(hass, entry.entry_id))
    return async_redact_data(result, _PRIVATE)


def _analytics(hass: HomeAssistant, entry: LumioConfigEntry) -> dict[str, Any] | None:
    """Consent and counts only: no records, install id, secret or key."""
    analytics = hass.data.get(ANALYTICS)
    if analytics is None:
        return None
    device_id = entry.unique_id
    consent = analytics.consent(device_id)
    return {
        "consent": consent.get("consent"),
        "policy": consent.get("policy"),
        "days_stored": len(analytics.data["days"].get(device_id, {})),
        "crashes_stored": len(analytics.data["crashes"].get(device_id, [])),
        "last_upload": analytics.data.get("last_upload"),
        "last_error": analytics.data.get("last_error"),
    }
