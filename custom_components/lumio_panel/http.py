# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Authenticated HTTP access to the published firmware cache."""

import json
import os
import re
import tempfile
from ipaddress import IPv4Address, IPv6Address, ip_address
from pathlib import Path

from aiohttp import web
from homeassistant.components.http.const import KEY_HASS_USER
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.http import KEY_HASS, HomeAssistantView

from . import manifest_store
from .const import CONF_CHANNEL, CONF_GITHUB_TOKEN, DOMAIN, FIRMWARE_DIR
from .firmware import source_name


def _resolve(root: Path, channel: str, name: str, artifact: bool, source: str) -> Path:
    path = manifest_store.file_path(root, channel, name, source)
    if artifact:
        manifest = (
            manifest_store.read_manifest(
                manifest_store.child_path(path.parent, "manifest.json")
            )
            or {}
        )
        if not any(
            isinstance(item, dict) and item.get("file") == name
            for item in manifest.get("artifacts", [])
        ):
            raise ValueError("unknown_artifact")
    if not path.is_file():
        raise FileNotFoundError
    return path


def _address(host: str | None) -> IPv4Address | IPv6Address | None:
    if host is None:
        return None
    try:
        address = ip_address(host)
    except ValueError:
        return None
    if isinstance(address, IPv6Address) and address.ipv4_mapped:
        return address.ipv4_mapped
    return address


def _source(hass: HomeAssistant, channel: str, remote: str | None) -> str:
    # The v1 URL contains only the channel. Use HA's authenticated request
    # address to route a mixed channel to its configured panel's release.
    sources: set[str] = set()
    matches: set[str] = set()
    address = _address(remote)
    entries = hass.config_entries.async_entries(
        DOMAIN, include_ignore=False, include_disabled=False
    )
    for entry in entries:
        if (
            channel not in ("rom", "voice")
            and entry.options.get(CONF_CHANNEL, "stable") != channel
        ):
            continue
        source = source_name(entry.options.get(CONF_GITHUB_TOKEN))
        sources.add(source)
        runtime = getattr(entry, "runtime_data", None)
        peer = runtime.client.peer_host if runtime else None
        if address is not None and address == _address(peer or entry.data.get("host")):
            matches.add(source)
    if len(sources) <= 1:
        return next(iter(sources), "mirror")
    if len(matches) == 1:
        return matches.pop()
    raise web.HTTPConflict(reason="Ambiguous firmware source for this channel")


async def _serve(
    request: web.Request, channel: str, name: str, *, artifact: bool = False
) -> web.FileResponse:
    hass = request.app[KEY_HASS]
    source = _source(hass, channel, request.remote)
    try:
        path = await hass.async_add_executor_job(
            _resolve,
            Path(hass.config.path(FIRMWARE_DIR)),
            channel,
            name,
            artifact,
            source,
        )
    except ValueError, OSError:
        raise web.HTTPNotFound from None
    headers = {"X-Content-Type-Options": "nosniff"}
    if artifact or name.endswith(".sig"):
        headers["Content-Type"] = "application/octet-stream"
        headers["Content-Disposition"] = f'attachment; filename="{name}"'
    return web.FileResponse(path, headers=headers)


class FirmwareManifestView(HomeAssistantView):
    url = "/api/lumio_panel/manifest/{channel}"
    name = "api:lumio_panel:manifest"
    requires_auth = True

    async def get(self, request: web.Request, channel: str) -> web.FileResponse:
        if channel.endswith(".sig"):
            return await _serve(
                request, channel.removesuffix(".sig"), "manifest.json.sig"
            )
        return await _serve(request, channel, "manifest.json")


class FirmwareFileView(HomeAssistantView):
    url = "/api/lumio_panel/files/{channel}/{name}"
    name = "api:lumio_panel:files"
    requires_auth = True

    async def get(
        self, request: web.Request, channel: str, name: str
    ) -> web.FileResponse:
        return await _serve(request, channel, name, artifact=True)


BACKUP_MAX_BYTES = 256 * 1024
_PANEL_ID = re.compile(r"[a-z0-9_-]{1,64}")


def _read_backup(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def _write_backup(path: Path, body: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".backup-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(body)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


class BackupView(HomeAssistantView):
    """One panel's settings backup, keyed by its Link id (entry.data["device_id"])."""

    url = "/api/lumio_panel/backup/{panel_id}"
    name = "api:lumio_panel:backup"
    requires_auth = True

    def _path(self, request: web.Request, panel_id: str) -> tuple[HomeAssistant, Path]:
        hass = request.app[KEY_HASS]
        user = request[KEY_HASS_USER]
        # Only the panel's own system user (credentials.py) may use its slot.
        # Unknown and foreign panels both answer 404 so ids do not leak.
        if not _PANEL_ID.fullmatch(panel_id) or not any(
            entry.data.get("device_id") == panel_id
            and entry.data.get("panel_user_id") == user.id
            for entry in hass.config_entries.async_entries(
                DOMAIN, include_ignore=False, include_disabled=False
            )
        ):
            raise web.HTTPNotFound
        return hass, Path(hass.config.path(DOMAIN, "backups", f"{panel_id}.json"))

    async def get(self, request: web.Request, panel_id: str) -> web.Response:
        hass, path = self._path(request, panel_id)
        body = await hass.async_add_executor_job(_read_backup, path)
        if body is None:
            raise web.HTTPNotFound
        return web.Response(
            body=body,
            content_type="application/json",
            headers={"X-Content-Type-Options": "nosniff"},
        )

    async def put(self, request: web.Request, panel_id: str) -> web.Response:
        hass, path = self._path(request, panel_id)
        if (length := request.content_length or 0) > BACKUP_MAX_BYTES:
            raise web.HTTPRequestEntityTooLarge(
                max_size=BACKUP_MAX_BYTES, actual_size=length
            )
        body = b""
        while chunk := await request.content.read(BACKUP_MAX_BYTES + 1 - len(body)):
            body += chunk
            if len(body) > BACKUP_MAX_BYTES:
                raise web.HTTPRequestEntityTooLarge(
                    max_size=BACKUP_MAX_BYTES, actual_size=len(body)
                )
        try:
            data = json.loads(body)
        except ValueError:
            data = None
        if not isinstance(data, dict):
            raise web.HTTPBadRequest(reason="Backup must be a JSON object")
        await hass.async_add_executor_job(_write_backup, path, body)
        return web.Response(status=204)


@callback
def register(hass: HomeAssistant) -> None:
    hass.http.register_view(FirmwareManifestView)
    hass.http.register_view(FirmwareFileView)
    hass.http.register_view(BackupView)
