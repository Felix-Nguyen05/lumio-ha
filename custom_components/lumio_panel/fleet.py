# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""C-026: carries Lumio Core's signed Fleet requests when the panel has no internet.

Core signs and checks everything end to end (fleet/CONTRACT.md); Home Assistant only
passes bytes to one fixed address. It keeps nothing and logs nothing.
"""

import re
from http import HTTPStatus

import aiohttp
from aiohttp import web
from homeassistant.components.http.const import KEY_HASS_USER
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.http import KEY_HASS, HomeAssistantView

from .const import DOMAIN

FLEET_URL = "https://lumio.felixnguyen.tech"
MAX_BYTES = 64 * 1024
_TIMEOUT = 25
_ROUTES = re.compile(
    r"POST (?:devices|heartbeats|claim-codes|logs/[0-9a-f-]{36})|DELETE devices/me",
    re.ASCII,
)
# Signed inside the box, so that nobody on the way learns which panel it is.
_BOXED = ("POST box-keys", "POST sealed")
_HEADERS = {
    "X-Lumio-Device": re.compile(r"[0-9a-f]{32}", re.ASCII),
    "X-Lumio-Seq": re.compile(r"[0-9]{1,16}", re.ASCII),
    "X-Lumio-Epoch": re.compile(r"[0-9]{1,16}", re.ASCII),
    "X-Lumio-Signature": re.compile(r"[A-Za-z0-9+/=]{1,128}", re.ASCII),
}


async def _read(stream: aiohttp.StreamReader) -> bytes | None:
    """The whole stream, or None when it is over the limit."""
    body = b""
    while chunk := await stream.read(MAX_BYTES + 1 - len(body)):
        body += chunk
        if len(body) > MAX_BYTES:
            return None
    return body


class FleetRelayView(HomeAssistantView):
    """An answer without a Fleet error code means "relay failed", not "refused"."""

    url = "/api/lumio_panel/fleet/v1/{path:.+}"
    name = "api:lumio_panel:fleet"
    requires_auth = True

    async def post(self, request: web.Request, path: str) -> web.Response:
        return await self._relay(request, path)

    async def delete(self, request: web.Request, path: str) -> web.Response:
        return await self._relay(request, path)

    async def _relay(self, request: web.Request, path: str) -> web.Response:
        hass = request.app[KEY_HASS]
        user = request[KEY_HASS_USER]
        route = f"{request.method} {path}"
        boxed = route in _BOXED
        # Panels only: other accounts have no business sending through this house.
        if not (boxed or _ROUTES.fullmatch(route)) or not any(
            entry.data.get("panel_user_id") == user.id
            for entry in hass.config_entries.async_entries(
                DOMAIN, include_ignore=False, include_disabled=False
            )
        ):
            raise web.HTTPNotFound
        headers = (
            {} if boxed else {name: request.headers.get(name, "") for name in _HEADERS}
        )
        if not all(_HEADERS[name].fullmatch(value) for name, value in headers.items()):
            raise web.HTTPBadRequest
        if (body := await _read(request.content)) is None:
            raise web.HTTPRequestEntityTooLarge(
                max_size=MAX_BYTES, actual_size=MAX_BYTES + 1
            )
        try:
            async with async_get_clientsession(hass).request(
                request.method,
                f"{FLEET_URL}/v1/{path}",
                data=body,
                headers={
                    **headers,
                    "Content-Type": "application/json",
                    "X-Lumio-Relay": "1",
                },
                allow_redirects=False,
                timeout=aiohttp.ClientTimeout(total=_TIMEOUT),
            ) as response:
                answer = await _read(response.content)
                status = response.status
                retry = response.headers.get("Retry-After", "")
        except aiohttp.ClientError, TimeoutError, OSError:
            return web.Response(status=502)
        if answer is None or (
            HTTPStatus.MULTIPLE_CHOICES <= status < HTTPStatus.BAD_REQUEST
        ):
            return web.Response(status=502)
        return web.Response(
            status=status,
            body=answer,
            content_type="application/json",
            headers={
                "X-Content-Type-Options": "nosniff",
                **({"Retry-After": retry} if retry.isdecimal() else {}),
            },
        )
