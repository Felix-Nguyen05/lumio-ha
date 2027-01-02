# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Issue revocable HA API access for one authenticated panel."""

import asyncio
import hashlib
import logging
import socket
from contextlib import suppress
from datetime import timedelta
from ipaddress import ip_address
from typing import TYPE_CHECKING, Any

from homeassistant.auth.const import GROUP_ID_USER
from homeassistant.auth.models import User
from homeassistant.components import websocket_api
from homeassistant.components.websocket_api.connection import ActiveConnection
from homeassistant.core import Context, HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady, Unauthorized
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import instance_id
from homeassistant.helpers.network import NoURLAvailableError, get_url
from yarl import URL

from .client import LinkCommandError, LumioLinkClient
from .const import DOMAIN
from .entries import panel_entries

if TYPE_CHECKING:
    from .coordinator import LumioConfigEntry

_LOGGER = logging.getLogger(__name__)
_BATCHING = f"{DOMAIN}_batching"
_USER_ID = "panel_user_id"
_DELIVERED = "panel_api_token_id"
_DELIVERED_URL = "panel_api_url"
REVOKED = "panel_revoked"  # set by the revoke button; cleared by a new pairing
# Lumio Panel 1.2.0 keeps the home's id next to the devices its owner picked, so the
# same home paired again from another address keeps that list (C-018).
_HOME_CAP = "ha_home"  # in hello: ha_credentials may carry "home"
_HOME_TOLD = "panel_home_told"  # this panel has the id; cleared by a new pairing
_LIFETIME = timedelta(days=3650)
_CLIENT_NAME = f"{DOMAIN}/"  # + entry id: the refresh token of a panel's account

# Who may use each control entity (translation key), action or device action.
# A name missing here counts as OWN, so another panel's account is refused.
ANY_PANEL = "any_panel"  # harmless from another panel, e.g. in a good-night script
SHARED = "shared"  # belongs to every panel
OWN = "own"  # everyone but another panel's account
ADMIN = "admin"  # cuts the panel off, restarts it or opens its Settings
ACCESS = {
    **dict.fromkeys(
        (
            "accent",
            "accent_shade",
            "accent_tone",
            "backlight",
            "call",  # C-059: it only rings; somebody there has to answer
            "message",  # C-050, says who it is from
            "notify",  # shown on the screen, never read aloud
            "screen_off",
            "screensaver",
            "screensaver_clock",
            "screensaver_delay",
            "screensaver_photo_interval",
            "screensaver_preset",
            "send_notification",
            "set_screensaver_preset",
            "volume",
            "wake",
        ),
        ANY_PANEL,
    ),
    # One list of colour templates for all panels; the app saves to it by itself.
    **dict.fromkeys(("delete_template", "reorder_templates", "save_template"), SHARED),
    **dict.fromkeys(
        (
            "allow_edit",
            "camera",
            "camera_fps",
            "camera_light",
            "camera_light_level",
            "camera_mode",
            "default_page",
            "flip_180",
            "layout",
            "layout_density",
            "layout_style",
            "live",  # C-076, once somebody has agreed to it
            "notify_critical",  # sounds an alarm
            "rail_mic",
            "rail_motion",
            "screensaver_background",
            "screensaver_theme",
            "sfx",
            "share_analytics",
            "share_crash_reports",
            "show_camera",
            "show_page",
            "simple_mode",
            "speak",
            "speaker",  # play_media reads aloud too; its volume counts as "volume"
            "theme",
            "timers",  # C-065: it rings; by voice each panel has its own
            "wallpaper",
            "wallpaper_blur",
            "wallpaper_dim",
        ),
        OWN,
    ),
    **dict.fromkeys(
        (
            "app",
            "core",
            "maintenance",  # locks a panel, or unlocks it without its PIN
            "reboot",
            "restart_app",
            "revoke_access",
            "rom",
            "screenshot",  # what somebody is looking at
            "show_settings",
        ),
        ADMIN,
    ),
}


@callback
def async_keep_lists_apart(hass: HomeAssistant) -> None:
    """Compatibility for Lumio Panel before 0.5.7, which drops any frame over 1 MiB.

    HA joins the registry lists a panel asks for at connect into one frame once the
    panel sends `supported_features`; in a large home that frame passes the limit and
    the panel reconnects forever. Everyone else gets HA's own handler, unchanged.
    Panel 0.5.7 never asks for joined messages, so this does nothing for it.
    """
    if _BATCHING in hass.data:
        return  # an entry reload or a second panel: wrap once, warn once
    try:
        original, schema = hass.data[websocket_api.DOMAIN]["supported_features"]
    except KeyError, TypeError, ValueError:
        original = schema = None
    if not callable(original):
        # hass.data is not a public API: a changed HA must not stop the integration.
        _LOGGER.warning(
            "This Home Assistant version joins messages in a way Lumio does not know; "
            "update panels older than Lumio Panel 0.5.7"
        )
        hass.data[_BATCHING] = None
        return

    @callback
    def supported_features(
        hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
    ) -> None:
        if any(
            entry.data.get(_USER_ID) == connection.user.id
            for entry in panel_entries(hass)
        ):
            features = dict(msg["features"])
            features.pop("coalesce_messages", None)
            msg = {**msg, "features": features}
        original(hass, connection, msg)

    websocket_api.async_register_command(
        hass, "supported_features", supported_features, schema
    )
    hass.data[_BATCHING] = (supported_features, original, schema)


@callback
def async_restore_batching(hass: HomeAssistant) -> None:
    """Give HA its own handler back with the last panel."""
    if (kept := hass.data.pop(_BATCHING, None)) is None:
        return
    ours, original, schema = kept
    if hass.data[websocket_api.DOMAIN]["supported_features"][0] is ours:
        websocket_api.async_register_command(
            hass, "supported_features", original, schema
        )


async def _async_listening(host: str, port: int | None) -> bool | None:
    """False only when the port refuses; None when nothing can be said."""
    try:
        async with asyncio.timeout(3):
            _, writer = await asyncio.open_connection(host, port)
    except ConnectionRefusedError:
        return False
    except OSError:  # includes a timeout
        return None
    writer.close()
    return True


async def _async_panel_url(hass: HomeAssistant, delivered: str | None = None) -> str:
    """HA's address as a panel can reach it.

    Android 6 cannot resolve `.local`, and `internal_url` may still carry the port HA
    used before. A port that answers is kept: it may be a proxy or a Docker mapping.
    While a name does not resolve, as right after a restart, `delivered` stays in use.
    """
    configured = get_url(hass, prefer_external=False)
    url, api = URL(configured), hass.config.api
    if url.scheme != "http" or api is None or api.use_ssl or not url.host:
        return configured
    if url.host.lower().endswith(".local"):
        try:
            async with asyncio.timeout(5):
                found = await hass.loop.getaddrinfo(
                    url.host, None, family=socket.AF_INET, type=socket.SOCK_STREAM
                )
        except OSError:  # includes a timeout
            return delivered or configured
        # The host also announces its container bridges, which no panel can reach.
        hosts = [info[4][0] for info in found if not ip_address(info[4][0]).is_loopback]
        if hosts:
            url = url.with_host(api.local_ip if api.local_ip in hosts else hosts[0])
    if (
        url.host == api.local_ip
        and url.port != api.port
        and await _async_listening(url.host, url.port) is False
        and await _async_listening(url.host, api.port)
    ):
        url = url.with_port(api.port)
    return configured if url == URL(configured) else str(url).rstrip("/")


async def async_check_caller(
    hass: HomeAssistant,
    context: Context | None,
    entry: LumioConfigEntry | None,
    control: str,
) -> None:
    """Refuse a user who may not use this control; automations carry no user.

    Scripts, scenes and voice started on a panel run as that panel's account.
    `entry` is the target panel, None for what all panels share.
    """
    if context is None or context.user_id is None:
        return
    user = await hass.auth.async_get_user(context.user_id)
    if user is not None and user.is_admin:
        return
    access = ACCESS.get(control, OWN)
    if user is None or access == ADMIN:
        key = "admin_only"
    else:
        panels = {e.data.get(_USER_ID) for e in panel_entries(hass)}
        own = entry is not None and entry.data.get(_USER_ID) == user.id
        # The account of a panel that is no longer paired may do nothing.
        orphan = is_panel_account(user)
        if user.id in panels:
            if own or access != OWN:
                return
        elif not orphan:
            return
        key = "other_panel"
    err = Unauthorized(context=context)
    # Unauthorized takes no translation; HA sends these on to whoever called.
    err.translation_domain, err.translation_key = DOMAIN, key
    err.generate_message = True
    raise err


def is_panel_account(user: User) -> bool:
    """An account made for a panel, also when that panel is no longer paired."""
    return user.system_generated and any(
        (token.client_name or "").startswith(_CLIENT_NAME)
        for token in user.refresh_tokens.values()
    )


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


async def _async_panel_user(hass: HomeAssistant, entry: LumioConfigEntry) -> User:
    """The panel's own account, made on first use and never an administrator."""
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
    return user


async def async_provision(
    hass: HomeAssistant, entry: LumioConfigEntry, client: LumioLinkClient
) -> None:
    """Run after Link authentication and only for an advertised capability."""
    if client.hello is None or "ha_credentials" not in client.hello.caps:
        return
    try:
        url = await _async_panel_url(hass, entry.data.get(_DELIVERED_URL))
    except NoURLAvailableError:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN, translation_key="ha_url_unavailable"
        ) from None

    user = await _async_panel_user(hass, entry)

    # HA requires system-type refresh tokens for system users. Only the signed,
    # long-lived access token leaves HA. Record its ID after the panel's ACK.
    name = f"{_CLIENT_NAME}{entry.entry_id}"
    refresh = next(
        (t for t in user.refresh_tokens.values() if t.client_name == name), None
    )
    tells_home = _HOME_CAP in client.hello.caps
    only_home = False
    if refresh is None:
        refresh = await hass.auth.async_create_refresh_token(
            user, client_name=name, access_token_expiration=_LIFETIME
        )
    elif (
        entry.data.get(_DELIVERED) == refresh.id
        and entry.data.get(_DELIVERED_URL) == url
    ):
        # Resend only when HA's own URL moved (for example a new HTTP port), and
        # once to a panel that took its token before it could keep the home's id.
        if not tells_home or entry.data.get(_HOME_TOLD):
            return
        only_home = True
    try:
        args = {"url": url, "token": hass.auth.async_create_access_token(refresh)}
        if tells_home:
            args["home"] = await _async_home_id(hass)
        await client.command("ha_credentials", args)
    except BaseException as err:
        if entry.data.get(_DELIVERED) != refresh.id:  # else the panel still uses it
            hass.auth.async_remove_refresh_token(refresh)
        if isinstance(err, LinkCommandError):
            if only_home:
                return  # its token is good as it is; the id waits for the next start
            raise ConfigEntryNotReady(
                translation_domain=DOMAIN, translation_key="credentials_rejected"
            ) from None
        raise
    data = {**entry.data, _DELIVERED: refresh.id, _DELIVERED_URL: url}
    if tells_home:
        data[_HOME_TOLD] = True
    hass.config_entries.async_update_entry(entry, data=data)


async def _async_home_id(hass: HomeAssistant) -> str:
    """Name this Home Assistant to its panels without handing out its own id."""
    own = await instance_id.async_get(hass)
    return hashlib.sha256(f"{DOMAIN}:{own}".encode()).hexdigest()[:32]
