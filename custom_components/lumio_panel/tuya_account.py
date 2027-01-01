# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Read the devices of a Tuya account once, with Tuya's own library (C-067).

Local keys are only in the account. The customer scans a code with the Smart Life or
Tuya Smart app; Lumio reads the devices, signs out again and keeps no token. Library and
client id are those of Home Assistant's own Tuya integration, which need not be set up.
"""

import hashlib
import logging
from importlib import import_module
from types import ModuleType
from typing import Any, NamedTuple

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.loader import IntegrationNotFound
from homeassistant.requirements import (
    RequirementsNotFound,
    async_get_integration_with_requirements,
)

from .tuya_model import Record, from_account

_LOGGER = logging.getLogger(__name__)
_TUYA = "tuya"


class NoLibrary(HomeAssistantError):
    """Tuya's library is not here and could not be fetched."""


class Refused(HomeAssistantError):
    """Tuya does not know this user code, or cannot be reached."""


class Sdk(NamedTuple):
    sharing: ModuleType
    const: ModuleType


async def _sdk(hass: HomeAssistant) -> Sdk:
    """Fetched on first use: most homes never add a Tuya account."""
    try:
        await async_get_integration_with_requirements(hass, _TUYA)
        const = await hass.async_add_import_executor_job(
            import_module, f"homeassistant.components.{_TUYA}.const"
        )
        sharing = await hass.async_add_import_executor_job(
            import_module, "tuya_sharing"
        )
    except (ImportError, IntegrationNotFound, RequirementsNotFound) as err:
        _LOGGER.warning("No Tuya library: %s", err)
        raise NoLibrary from err
    return Sdk(sharing, const)


async def async_code(hass: HomeAssistant, user_code: str) -> str:
    """What the customer's app has to scan."""
    sdk = await _sdk(hass)

    def ask() -> dict[str, Any]:
        found: dict[str, Any] = sdk.sharing.LoginControl().qr_code(
            sdk.const.TUYA_CLIENT_ID, sdk.const.TUYA_SCHEMA, user_code
        )
        return found

    try:
        answer = await hass.async_add_executor_job(ask)
        return str(answer["result"]["qrcode"])
    except Exception as err:  # the library passes on whatever its HTTP client raises
        _LOGGER.debug("No Tuya code: %s", type(err).__name__)
        raise Refused from err


async def async_scanned(
    hass: HomeAssistant, user_code: str, code: str
) -> dict[str, Any] | None:
    """The short session Tuya opens once the app confirmed, None until then."""
    sdk = await _sdk(hass)

    def ask() -> tuple[bool, dict[str, Any]]:
        found: tuple[bool, dict[str, Any]] = sdk.sharing.LoginControl().login_result(
            code, sdk.const.TUYA_CLIENT_ID, user_code
        )
        return found

    try:
        done, session = await hass.async_add_executor_job(ask)
    except Exception as err:
        _LOGGER.debug("No Tuya session: %s", type(err).__name__)
        raise Refused from err
    return session if done else None


def account_id(session: dict[str, Any]) -> str:
    """Tells two accounts apart without keeping whose they are."""
    return f"{_TUYA}_{hashlib.sha256(str(session['uid']).encode()).hexdigest()[:16]}"


async def async_devices(
    hass: HomeAssistant, user_code: str, session: dict[str, Any]
) -> list[Record]:
    """All devices of the account, then the session is given back."""
    sdk = await _sdk(hass)

    def read() -> list[Record]:
        manager = sdk.sharing.Manager(
            sdk.const.TUYA_CLIENT_ID,
            user_code,
            session["terminal_id"],
            session["endpoint"],
            {
                key: session[key]
                for key in ("t", "uid", "expire_time", "access_token", "refresh_token")
            },
            None,
        )
        try:
            manager.update_device_cache()
            devices, answers = [*manager.device_map.values()], {}
            for device in devices:
                path = f"/v1.0/m/life/devices/{device.id}/status"
                try:
                    answer = manager.customer_api.get(path) or {}
                except Exception as err:  # noqa: BLE001 -- the others still count
                    _LOGGER.debug("A Tuya device stays unread: %s", type(err).__name__)
                    continue
                answers[device.id] = answer.get("result") or {}
            return from_account(devices, answers)
        finally:
            try:
                manager.unload()
            except Exception as err:  # noqa: BLE001 -- the devices are read either way
                _LOGGER.debug("Tuya session stays open: %s", type(err).__name__)

    try:
        return await hass.async_add_executor_job(read)
    except Exception as err:
        _LOGGER.debug("No Tuya devices: %s", type(err).__name__)
        raise Refused from err
