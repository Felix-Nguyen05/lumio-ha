# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Authenticated HTTP access to the published firmware cache."""

import contextlib
import hashlib
import json
import logging
import os
import re
import tempfile
import threading
import time
from ipaddress import IPv4Address, IPv6Address, ip_address
from pathlib import Path
from typing import Any

from aiohttp import BodyPartReader, ClientError, web
from aiohttp.http_exceptions import HttpProcessingError
from homeassistant.components.http.const import KEY_HASS_USER
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import Unauthorized
from homeassistant.helpers.http import KEY_HASS, HomeAssistantView

from . import backup_store, manifest_store, packs, screensaver, wallpaper
from .const import CONF_CHANNEL, CONF_GITHUB_TOKEN, DOMAIN, ROM_CHANNELS
from .firmware import source_name, store_roots
from .fleet import FleetRelayView

_LOGGER = logging.getLogger(__name__)


def _resolve(
    roots: tuple[Path, ...], channel: str, name: str, artifact: bool, source: str
) -> Path:
    root = manifest_store.release_root(roots, channel, source)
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
            channel not in ("voice", *ROM_CHANNELS)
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
            store_roots(hass, channel),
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
_HA_IMAGE = re.compile(rb"h-[0-9a-f]{16}\.jpg")
# A save, a swap and a move each look at both copies before they write.
_BACKUP_LOCK = threading.Lock()


def backup_path(hass: HomeAssistant, panel_id: str) -> Path:
    return Path(hass.config.path(DOMAIN, "backups", f"{panel_id}.json"))


def _previous(path: Path) -> Path:
    """The backup before the last one; no panel id has a dot, so no name clash."""
    return path.with_suffix(".previous.json")


def _times_path(path: Path) -> Path:
    return path.with_suffix(".times.json")


def _digest(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def _read_times(path: Path) -> dict[str, int]:
    """When each copy was saved, by its hash, so a swap has nothing to change here.

    A backup saved before this file existed has no time.
    """
    try:
        times = json.loads(_times_path(path).read_bytes())
    except OSError, ValueError, RecursionError:
        return {}
    if not isinstance(times, dict):
        return {}
    return {k: t for k, t in times.items() if type(t) is int and 0 < t < 2**32}


def _times_file(path: Path, times: dict[str, int]) -> tuple[Path, bytes]:
    return _times_path(path), json.dumps(times).encode()


def backup_time(hass: HomeAssistant, panel_id: str) -> int | None:
    """When the last backup was saved; None if that is not known."""
    path = backup_path(hass, panel_id)
    with _BACKUP_LOCK:
        body = _read_backup(path)
        return None if body is None else _read_times(path).get(_digest(body))


def move_backup(hass: HomeAssistant, old_id: str, new_id: str) -> None:
    """A replaced panel (new Link id) keeps its settings backups.

    What the new id saved last stays first and the old panel's last comes next.
    Never raises for a disk error: the panel is paired already.
    """
    if not _PANEL_ID.fullmatch(old_id) or not _PANEL_ID.fullmatch(new_id):
        return
    old, new = backup_path(hass, old_id), backup_path(hass, new_id)
    try:
        with _BACKUP_LOCK:
            kept = [path for path in (old, _previous(old)) if path.is_file()]
            free = [path for path in (new, _previous(new)) if not path.exists()]
            for source, target in zip(kept, free or [_previous(new)], strict=False):
                os.replace(source, target)
            if times := _read_times(old):
                with contextlib.suppress(OSError):  # then only the times are lost
                    _write_files(_times_file(new, times | _read_times(new)))
                    _times_path(old).unlink()
    except OSError as err:
        _LOGGER.warning("The replaced panel's settings backup did not move: %s", err)


def _read_backup(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def backup_images(hass: HomeAssistant, panel_id: str) -> set[str]:
    """Pictures sent from HA that one of the two settings backups names."""
    path = backup_path(hass, panel_id)
    with _BACKUP_LOCK:  # else a swap could hide one of them
        bodies = (_read_backup(path), _read_backup(_previous(path)))
    return {name.decode() for body in bodies for name in _HA_IMAGE.findall(body or b"")}


def _write_files(*files: tuple[Path, bytes]) -> None:
    """Replace no file before everything is written: the disk may be full."""
    written: list[tuple[str, Path]] = []
    try:
        for path, body in files:
            path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(
                dir=path.parent, prefix=".backup-", suffix=".tmp"
            )
            written.append((tmp, path))
            with os.fdopen(fd, "wb") as out:
                out.write(body)
        for tmp, path in written:
            os.replace(tmp, path)
    except BaseException:
        for tmp, _ in written:
            Path(tmp).unlink(missing_ok=True)
        raise


def _write_backup(path: Path, body: bytes) -> None:
    """Keep the backup before this one; the same content again is only a newer time."""
    with _BACKUP_LOCK:
        files = [(path, body)]
        before = _read_backup(path)
        if before == body:
            files, before = [], _read_backup(_previous(path))
        elif before is not None:
            files.insert(0, (_previous(path), before))
        times = _read_times(path)
        kept = () if before is None else (_digest(before),)
        times = {digest: times[digest] for digest in kept if digest in times}
        times[_digest(body)] = int(time.time())
        # With no new copy to write, a full disk loses only the newer time.
        with contextlib.nullcontext() if files else contextlib.suppress(OSError):
            _write_files(*files, _times_file(path, times))


def _from_copy(hass: HomeAssistant, panel_id: str) -> bytes | None:
    """The settings in the newest copy of this panel, with their pictures at hand."""
    root = backup_store.store_root(hass)
    found = backup_store.newest(root, panel_id, settled=True)
    if found is None:
        return None
    for kind, library in screensaver.LIBRARIES.items():
        if state := found[1]["states"].get(kind):
            names = [name for name in library.ids(state) if name.startswith("h-")]
            shelf = backup_store.pictures_dir(root)
            screensaver.adopt(library.root(hass), panel_id, shelf, names)
    return json.dumps(found[1]["backup"], ensure_ascii=False).encode()


def has_backup(hass: HomeAssistant, panel_id: str) -> bool:
    """Is there anything to restore, saved by somebody or a copy?"""
    root = backup_store.store_root(hass)
    return backup_path(hass, panel_id).is_file() or bool(
        backup_store.refs(root, panel_id)
    )


def swap_backup(hass: HomeAssistant, panel_id: str) -> bool:
    """Trade the last backup with the one before it; False if there is none."""
    path = backup_path(hass, panel_id)
    with _BACKUP_LOCK:
        current, previous = _read_backup(path), _read_backup(_previous(path))
        if current is None or previous is None:
            return False
        _write_files((path, previous), (_previous(path), current))
    return True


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
        return hass, backup_path(hass, panel_id)

    async def get(self, request: web.Request, panel_id: str) -> web.Response:
        hass, path = self._path(request, panel_id)
        exchange = hass.data.get(backup_store.EXCHANGE)
        body = exchange.served.get(panel_id) if exchange else None
        if body is None:
            body = await hass.async_add_executor_job(_read_backup, path)
        if body is None:  # nobody ever saved one, but copies are made all the same
            body = await hass.async_add_executor_job(_from_copy, hass, panel_id)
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
        exchange = hass.data.get(backup_store.EXCHANGE)
        kind = exchange.asked.get(panel_id) if exchange else None
        if kind is None or kind == backup_store.MANUAL:
            # What "Restore" on the panel brings back: only what somebody saved.
            await hass.async_add_executor_job(_write_backup, path, body)
        if exchange:
            try:
                await exchange.taken(panel_id, kind or backup_store.MANUAL, data)
            except OSError as err:
                _LOGGER.warning("Could not keep a copy of a panel: %s", err)
                if kind:  # Home Assistant wanted nothing but this copy
                    raise web.HTTPInsufficientStorage from None
        return web.Response(status=204)


_STATUS = {
    "not_found": 404,
    "too_large": 413,
    "unsupported_type": 400,
    "library_full": 409,
}


def _error(code: str) -> web.Response:
    """C-019 §4: every HTTP error has the shape {"error": {"code": ...}}."""
    return web.json_response({"error": {"code": code}}, status=_STATUS[code])


def _screensaver_entry(hass: HomeAssistant, panel_id: str) -> Any:
    if not screensaver.PANEL_ID.fullmatch(panel_id):
        return None
    return next(
        (
            entry
            for entry in hass.config_entries.async_entries(
                DOMAIN, include_ignore=False, include_disabled=False
            )
            if entry.unique_id == panel_id
        ),
        None,
    )


async def read_upload(
    request: web.Request, limit: int = screensaver.MAX_UPLOAD
) -> bytes:
    """Exactly one multipart file, at most `limit` bytes."""
    if (request.content_length or 0) > limit + 64 * 1024:
        raise screensaver.ImageError("too_large")
    data: bytes | None = None
    # A bad Content-Type, boundary or part header must be 400, never 500.
    try:
        reader = await request.multipart()
        while (part := await reader.next()) is not None:
            if (
                not isinstance(part, BodyPartReader)
                or part.filename is None
                or data is not None
            ):
                raise screensaver.ImageError("unsupported_type")
            body = bytearray()
            while chunk := await part.read_chunk(256 * 1024):
                body += chunk
                if len(body) > limit:
                    raise screensaver.ImageError("too_large")
            data = bytes(body)
    # HttpProcessingError: InvalidHeader, LineTooLong in a part (BUG-1202-45).
    except AssertionError, ValueError, KeyError, HttpProcessingError:
        raise screensaver.ImageError("unsupported_type") from None
    if not data:
        raise screensaver.ImageError("unsupported_type")
    return data


class ScreensaverUploadView(HomeAssistantView):
    """Admin upload into one panel's HA-side library (C-019 §4)."""

    url = "/api/lumio_panel/screensaver/{panel_id}"
    name = "api:lumio_panel:screensaver"
    requires_auth = True
    kind = "saver_config"

    async def post(self, request: web.Request, panel_id: str) -> web.Response:
        hass = request.app[KEY_HASS]
        if not request[KEY_HASS_USER].is_admin:
            raise Unauthorized
        if (entry := _screensaver_entry(hass, panel_id)) is None:
            return _error("not_found")
        try:
            data = await read_upload(request)
            image = await hass.async_add_executor_job(
                screensaver.add, hass, entry, self.kind, data
            )
        except screensaver.ImageError as err:
            return _error(err.code)
        return web.json_response({"id": image})


class ScreensaverImageView(HomeAssistantView):
    """GET by the panel's own user or an admin; DELETE by an admin."""

    url = "/api/lumio_panel/screensaver/{panel_id}/{image_id}"
    name = "api:lumio_panel:screensaver:image"
    requires_auth = True
    root = staticmethod(screensaver.store_root)

    async def get(
        self, request: web.Request, panel_id: str, image_id: str
    ) -> web.Response:
        hass = request.app[KEY_HASS]
        user = request[KEY_HASS_USER]
        entry = _screensaver_entry(hass, panel_id)
        # Wrong user, unknown panel and missing file all look the same.
        if entry is None or not (
            user.is_admin or entry.data.get("panel_user_id") == user.id
        ):
            return _error("not_found")
        try:
            body = await hass.async_add_executor_job(
                screensaver.read, self.root(hass), panel_id, image_id
            )
        except screensaver.ImageError as err:
            return _error(err.code)
        return web.Response(
            body=body,
            content_type="image/jpeg",
            headers={
                "Cache-Control": "private, max-age=31536000, immutable",
                "X-Content-Type-Options": "nosniff",
            },
        )

    async def delete(
        self, request: web.Request, panel_id: str, image_id: str
    ) -> web.Response:
        hass = request.app[KEY_HASS]
        if not request[KEY_HASS_USER].is_admin:
            raise Unauthorized
        if _screensaver_entry(hass, panel_id) is None:
            return _error("not_found")
        try:
            await hass.async_add_executor_job(
                screensaver.delete, self.root(hass), panel_id, image_id
            )
        except screensaver.ImageError as err:
            return _error(err.code)
        return web.Response(status=204)


class WallpaperUploadView(ScreensaverUploadView):
    """LM-2612-0304: same rules, the panel's wallpaper library."""

    url = "/api/lumio_panel/wallpaper/{panel_id}"
    name = "api:lumio_panel:wallpaper"
    kind = "wallpaper"


class WallpaperImageView(ScreensaverImageView):
    """LM-2612-0304: the panel downloads its wallpaper photos here."""

    url = "/api/lumio_panel/wallpaper/{panel_id}/{image_id}"
    name = "api:lumio_panel:wallpaper:image"
    root = staticmethod(wallpaper.store_root)


def _pack_store(request: web.Request) -> packs.PackStore:
    """C-036: administrators and the panels' own users only.

    403 for the others: HA counts a 401 as a failed login and may ban the address.
    """
    hass = request.app[KEY_HASS]
    user = request[KEY_HASS_USER]
    if not user.is_admin and not any(
        entry.data.get("panel_user_id") == user.id
        for entry in hass.config_entries.async_entries(
            DOMAIN, include_ignore=False, include_disabled=False
        )
    ):
        raise web.HTTPForbidden
    store: packs.PackStore = hass.data[packs.DATA_KEY]
    return store


class PackCatalogView(HomeAssistantView):
    """The signed bytes as they were published; the panel checks them itself."""

    url = "/api/lumio_panel/packs/catalog"
    extra_urls = ["/api/lumio_panel/packs/catalog.sig"]
    name = "api:lumio_panel:packs:catalog"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        store = _pack_store(request)
        await store.refresh()
        if (catalog := store.catalog) is None:
            raise web.HTTPNotFound
        return web.Response(
            body=catalog.signature if request.path.endswith(".sig") else catalog.body,
            content_type="application/octet-stream",
            headers={"X-Content-Type-Options": "nosniff"},
        )


class PackFileView(HomeAssistantView):
    """A picture or a pack, by its hash in the catalog."""

    url = "/api/lumio_panel/packs/{kind}/{sha256}"
    name = "api:lumio_panel:packs:file"
    requires_auth = True

    async def get(
        self, request: web.Request, kind: str, sha256: str
    ) -> web.FileResponse:
        try:
            path = await _pack_store(request).file(kind, sha256)
        except (ClientError, OSError, TimeoutError, ValueError) as err:
            _LOGGER.debug("Could not fetch a Lumio pack: %s", type(err).__name__)
            raise web.HTTPBadGateway from None
        if path is None:
            raise web.HTTPNotFound
        return web.FileResponse(
            path,
            headers={
                "Content-Type": "image/jpeg"
                if kind == "image"
                else "application/octet-stream",
                "Cache-Control": "private, max-age=31536000, immutable",
                "X-Content-Type-Options": "nosniff",
            },
        )


@callback
def register(hass: HomeAssistant) -> None:
    hass.http.register_view(FirmwareManifestView)
    hass.http.register_view(FirmwareFileView)
    hass.http.register_view(BackupView)
    hass.http.register_view(ScreensaverUploadView)
    hass.http.register_view(ScreensaverImageView)
    hass.http.register_view(WallpaperUploadView)
    hass.http.register_view(WallpaperImageView)
    hass.http.register_view(PackCatalogView)
    hass.http.register_view(PackFileView)
    hass.http.register_view(FleetRelayView)
