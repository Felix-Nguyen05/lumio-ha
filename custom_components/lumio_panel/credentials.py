# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Issue revocable HA API access for one authenticated panel."""

from contextlib import suppress
from datetime import timedelta
from typing import TYPE_CHECKING

from homeassistant.auth.const import GROUP_ID_USER
from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.network import NoURLAvailableError, get_url

from .client import LinkCommandError, LumioLinkClient
from .const import DOMAIN

if TYPE_CHECKING:
    from .coordinator import LumioConfigEntry

_USER_ID = "panel_user_id"
_DELIVERED = "panel_api_token_id"
_DELIVERED_URL = "panel_api_url"
REVOKED = "panel_revoked"  # set by the revoke button; cleared by a new pairing
_LIFETIME = timedelta(days=3650)


async def _entry_user(hass: HomeAssistant, entry: LumioConfigEntry) -> User | None:
    if user_id := entry.data.get(_USER_ID):
        user = await hass.auth.async_get_user(user_id)
        if user is not None and user.system_generated:
            return user
    return None


def _user_name(hass: HomeAssistant, entry: LumioConfigEntry) -> str:
    """One HA user per panel, named with its room so Settings › People shows it."""
    name = f"Lumio Panel {entry.title}"
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, entry.unique_id), entry.entry_id
    )
    area = (
        device and device.area_id and ar.async_get(hass).async_get_area(device.area_id)
    )
    return f"{name} · {area.name}" if area else name


async def async_revoke_panel(
    hass: HomeAssistant, entry: LumioConfigEntry, client: LumioLinkClient
) -> None:
    """B23: cut the panel off now; it must be paired again to come back."""
    await async_revoke(hass, entry)
    # Online, the panel forgets HA and shows its pairing screen. Offline, its HA
    # token is already dead and the entry stays revoked.
    with suppress(LinkCommandError):
        await client.command("unpair", {})
    data = {
        k: v for k, v in entry.data.items() if k not in (_DELIVERED, _DELIVERED_URL)
    }
    hass.config_entries.async_update_entry(entry, data={**data, REVOKED: True})
    hass.config_entries.async_schedule_reload(entry.entry_id)


async def async_revoke(
    hass: HomeAssistant, entry: LumioConfigEntry, *, remove_user: bool = False
) -> None:
    """Invalidate issued JWTs and notify any live HA WebSocket sessions."""
    if user := await _entry_user(hass, entry):
        for refresh in list(user.refresh_tokens.values()):
            hass.auth.async_remove_refresh_token(refresh)
        if remove_user:
            await hass.auth.async_remove_user(user)


async def async_provision(
    hass: HomeAssistant, entry: LumioConfigEntry, client: LumioLinkClient
) -> None:
    """Run after Link authentication and only for an advertised capability."""
    if client.hello is None or "ha_credentials" not in client.hello.caps:
        return
    try:
        url = get_url(hass, prefer_external=False)
    except NoURLAvailableError:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN, translation_key="ha_url_unavailable"
        ) from None

    user = await _entry_user(hass, entry)
    name = _user_name(hass, entry)
    if user is None:
        # A system user can never become the owner during first-time HA setup.
        user = await hass.auth.async_create_system_user(name, group_ids=[GROUP_ID_USER])
        hass.config_entries.async_update_entry(
            entry, data={**entry.data, _USER_ID: user.id}
        )
    elif user.name != name:
        # B23 migration: existing panels keep their user and token, gain the room.
        await hass.auth.async_update_user(user, name=name)
    if user.is_admin or not user.is_active:
        await async_revoke(hass, entry)
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN, translation_key="panel_user_invalid"
        )

    # HA requires system-type refresh tokens for system users. Only the signed,
    # long-lived access token leaves HA. Record its ID after the panel's ACK.
    name = f"lumio_panel/{entry.entry_id}"
    refresh = next(
        (t for t in user.refresh_tokens.values() if t.client_name == name), None
    )
    if refresh is None:
        refresh = await hass.auth.async_create_refresh_token(
            user, client_name=name, access_token_expiration=_LIFETIME
        )
    elif (
        entry.data.get(_DELIVERED) == refresh.id
        and entry.data.get(_DELIVERED_URL) == url
    ):
        # Resend only when HA's own URL moved (for example a new HTTP port).
        return
    try:
        await client.command(
            "ha_credentials",
            {"url": url, "token": hass.auth.async_create_access_token(refresh)},
        )
    except BaseException as err:
        hass.auth.async_remove_refresh_token(refresh)
        if isinstance(err, LinkCommandError):
            raise ConfigEntryNotReady(
                translation_domain=DOMAIN, translation_key="credentials_rejected"
            ) from None
        raise
    hass.config_entries.async_update_entry(
        entry, data={**entry.data, _DELIVERED: refresh.id, _DELIVERED_URL: url}
    )
