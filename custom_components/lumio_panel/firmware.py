# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Fetch GitHub release assets and publish verified channel snapshots."""

import asyncio
import hashlib
import json
import logging
import math
import os
import re
import shutil
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from http import HTTPStatus
from pathlib import Path
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from aiohttp import ClientError, ClientResponse, ClientSession, ClientTimeout
from awesomeversion import AwesomeVersion, AwesomeVersionException
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import (
    async_dispatcher_connect,
    async_dispatcher_send,
)
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.util import dt as dt_util
from yarl import URL

from . import manifest_store
from .client import LinkCommandError
from .const import (
    CHANNEL_ISSUE,
    CONF_CHANNEL,
    CONF_GITHUB_TOKEN,
    DOMAIN,
    FIRMWARE_CHANNELS,
    FIRMWARE_DIR,
    MIRROR_REPO,
    PRIVATE_REPO,
    ROM_CHANNELS,
    ROM_RELEASE_TAGS,
    ROM_SPACE_ISSUE,
    UPDATE_ACTIVE,
)
from .entries import panel_entries

if TYPE_CHECKING:
    from .coordinator import LumioConfigEntry

_LOGGER = logging.getLogger(__name__)
INTERVAL = timedelta(hours=6)
MAX_ASSET = 200 * 1024 * 1024
# The Core schema accepts recovery ZIP lengths up to Integer.MAX_VALUE.
MAX_ROM_ASSET = 2**31 - 1
MAX_METADATA = 4 * 1024 * 1024
CHUNK = 128 * 1024
FREE_MARGIN = 100 * 1024 * 1024  # left for HA after a download
API = URL("https://api.github.com")
TIMEOUT = ClientTimeout(total=600, sock_connect=15, sock_read=60)
# A ROM is about 700 MB: only silence ends its download, not a slow line.
ASSET_TIMEOUT = ClientTimeout(total=None, sock_connect=15, sock_read=60)
REDIRECTS = {301, 302, 303, 307, 308}
RELEASES_PER_PAGE = 100
CHANNEL_AGAIN = (2, 10, 30)  # seconds after each try the panel did not confirm
CHANNEL_GRACE = 60  # seconds a panel may take to change its channel


class NotPublished(ValueError):
    """GitHub answered: no release has a manifest for this channel."""


class NoSpace(ValueError):
    """The disk of HA lacks this many bytes."""

    def __init__(self, missing: int) -> None:
        super().__init__("no_space")
        self.missing = missing


def store_roots(hass: HomeAssistant, channel: str) -> tuple[Path, ...]:
    """The folder that downloads go to, then others that may hold a release.

    A ROM is 300 MB or more and can be fetched again, so it goes to HA's cache, which
    backups leave out. One copied in by hand for a trial stays in the configuration.
    """
    config = Path(hass.config.path(FIRMWARE_DIR))
    if channel in ROM_CHANNELS:
        return Path(hass.config.cache_path(FIRMWARE_DIR)), config
    return (config,)


def open_store(
    hass: HomeAssistant, entry: LumioConfigEntry, channel: str | None = None
) -> FirmwareStore:
    return FirmwareStore(
        hass,
        channel or entry.options.get(CONF_CHANNEL, "stable"),
        entry.options.get(CONF_GITHUB_TOKEN),
    )


def start(
    hass: HomeAssistant, entry: LumioConfigEntry, channel: str | None = None
) -> FirmwareStore:
    store = open_store(hass, entry, channel)

    @callback
    def scheduled(_now: datetime) -> None:
        entry.async_create_background_task(
            hass, store.refresh(), "Refresh Lumio firmware"
        )

    entry.async_on_unload(async_track_time_interval(hass, scheduled, INTERVAL))
    entry.async_create_task(hass, store.refresh(), "Load Lumio firmware")
    return store


def watch_rom(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """Look only for the ROM of the board this panel reports."""
    runtime = entry.runtime_data
    seen: tuple[FirmwareStore, str | None] | None = None

    @callback
    def refresh(now: datetime | None = None) -> None:
        nonlocal seen
        state = runtime.coordinator.data
        store = runtime.rom_firmware.get(f"rom-{state.get('board')}")
        if store is None:
            return
        # A panel flashed back to an older ROM may need a file that was left out.
        current = (store, state.get("rom_version"))
        if now is None and current == seen:
            return
        seen = current
        entry.async_create_background_task(hass, store.refresh(), "Refresh Lumio ROM")

    entry.async_on_unload(runtime.coordinator.async_add_listener(refresh))
    entry.async_on_unload(async_track_time_interval(hass, refresh, INTERVAL))
    refresh()


def watch_channel(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """C-022a: the entry decides the app channel; saving it starts a new connection."""
    coordinator, client = entry.runtime_data.coordinator, entry.runtime_data.client
    channel = entry.options.get(CONF_CHANNEL, "stable")
    issue_id = CHANNEL_ISSUE.format(entry.entry_id)
    online = False
    waiting: CALLBACK_TYPE | None = None

    async def push() -> None:
        hello = client.hello
        for wait in (*CHANNEL_AGAIN, None):
            try:
                await client.command("set_channel", {"channel": channel})
                return
            except LinkCommandError as err:
                _LOGGER.debug("Panel did not take the update channel: %s", err.code)
            if wait is not None:
                await asyncio.sleep(wait)
            if not coordinator.available or client.hello is not hello:
                return  # the next connection sends it

    @callback
    def settle(clear: bool = True) -> None:
        nonlocal waiting
        if waiting is not None:
            waiting()
            waiting = None
        if clear:
            ir.async_delete_issue(hass, DOMAIN, issue_id)

    @callback
    def mismatch(_now: datetime) -> None:
        nonlocal waiting
        waiting = None
        ir.async_create_issue(
            hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="update_channel_mismatch",
            translation_placeholders={
                "name": entry.title,
                "panel": coordinator.data["update_channel"],
                "channel": channel,
            },
        )

    @callback
    def changed() -> None:
        nonlocal online, waiting
        came = coordinator.available and not online
        online = coordinator.available
        if not online:
            settle(clear=False)
            return
        if "set_channel" not in coordinator.hello.caps:
            settle()
            return
        if came:  # also when it matches: the panel then locks its own choice
            entry.async_create_background_task(hass, push(), "Lumio update channel")
        reported = coordinator.data.get("update_channel")
        if reported == channel:
            settle()
        elif reported is None or coordinator.data.get("update_state") in UPDATE_ACTIVE:
            settle(clear=False)
        elif waiting is None:
            waiting = async_call_later(hass, CHANNEL_GRACE, mismatch)

    entry.async_on_unload(settle)
    entry.async_on_unload(coordinator.async_add_listener(changed))
    changed()


def watch_voice_packs(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """PLAN-044: tell the panel's Core to pull voice packs when HA has new ones."""
    store = entry.runtime_data.voice_firmware
    assert store is not None  # async_setup_entry starts it before this runs
    coordinator = entry.runtime_data.coordinator
    online = False

    async def offer() -> None:
        runtime = entry.runtime_data
        client = runtime.client
        if (
            runtime.coordinator.available
            and client.hello is not None
            and "update_check" in client.hello.caps
            and manifest_store.voice_packs(store.latest_manifest())
        ):
            try:
                await client.command("update_check", {"kind": "voice"})
            except LinkCommandError as err:
                _LOGGER.debug("Panel did not take the voice pack check: %s", err.code)

    @callback
    def changed() -> None:
        entry.async_create_background_task(hass, offer(), "Offer Lumio voice packs")

    @callback
    def connected() -> None:
        """A panel paired later, or off when HA got the packs, hears it now."""
        nonlocal online
        if coordinator.available and not online:
            changed()
        online = coordinator.available

    entry.async_on_unload(async_dispatcher_connect(hass, store.signal, changed))
    entry.async_on_unload(coordinator.async_add_listener(connected))
    connected()


def source_name(github_token: str | None) -> str:
    return "private" if github_token else "mirror"


def headers(token: str | None, binary: bool = False) -> dict[str, str]:
    result = {
        "Accept": "application/octet-stream"
        if binary
        else "application/vnd.github+json"
    }
    if token:
        result["Authorization"] = f"Bearer {token}"
    return result


async def valid_token(hass: HomeAssistant, token: str) -> bool:
    if not token.isascii() or not token.isprintable() or " " in token:
        return False
    async with async_get_clientsession(hass).get(
        API / "repos" / PRIVATE_REPO,
        headers=headers(token),
        allow_redirects=False,
        timeout=ClientTimeout(total=15),
    ) as response:
        return response.status == HTTPStatus.OK


def _redirect(url: URL, location: str) -> URL:
    target = url.join(URL(location))
    host = target.host or ""
    if (
        target.scheme != "https"
        or target.port != API.port
        or target.user is not None
        or not (
            host in ("api.github.com", "github.com")
            or host.endswith(".githubusercontent.com")
        )
    ):
        raise ValueError("invalid_asset_redirect")
    return target


@asynccontextmanager
async def _response(
    session: ClientSession,
    url: URL,
    token: str | None,
    *,
    asset: bool = False,
    offset: int = 0,
) -> AsyncIterator[ClientResponse]:
    resume = {"Range": f"bytes={offset}-"} if offset else {}
    for _ in range(6):
        async with session.get(
            url,
            headers=headers(token, asset) | resume,
            timeout=ASSET_TIMEOUT if asset else TIMEOUT,
            allow_redirects=False,
        ) as response:
            if response.status == HTTPStatus.OK or (
                offset and response.status == HTTPStatus.PARTIAL_CONTENT
            ):
                yield response
                return
            if response.status == HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE:
                raise ValueError("invalid_asset_contents")
            # 401 only: GitHub answers 403 for rate limits even with a valid token.
            if token and response.status == HTTPStatus.UNAUTHORIZED:
                raise ValueError("token_rejected")
            if not asset or response.status not in REDIRECTS:
                raise ValueError("release_unavailable")
            url = _redirect(url, response.headers["Location"])
            token = None
    raise ValueError("too_many_redirects")


async def _chunks(response: ClientResponse, limit: int) -> AsyncIterator[bytes]:
    if int(response.headers.get("Content-Length", 0)) > limit:
        raise ValueError("asset_too_large")
    size = 0
    async for chunk in response.content.iter_chunked(CHUNK):
        size += len(chunk)
        if size > limit:
            raise ValueError("asset_too_large")
        yield chunk


async def _metadata(session: ClientSession, url: URL, token: str | None) -> Any:
    async with _response(session, url, token) as response:
        return json.loads(
            b"".join([part async for part in _chunks(response, MAX_METADATA)])
        )


def _artifacts(stage: Path, manifest: Any, channel: str) -> list[dict[str, Any]]:
    if (
        not isinstance(manifest, dict)
        or type(manifest.get("schema")) is not int
        or manifest["schema"] != 1
        or manifest.get("channel") != channel
        or not isinstance(manifest.get("artifacts"), list)
        or not manifest["artifacts"]
    ):
        raise ValueError("invalid_manifest")
    names = {"manifest.json", "manifest.json.sig"}
    rom = manifest_store.rom_artifact(manifest) if channel in ROM_CHANNELS else None
    if channel in ROM_CHANNELS and rom is None:
        raise ValueError("invalid_rom_manifest")
    if channel == "voice" and not all(
        manifest_store.voice_pack(item) for item in manifest["artifacts"]
    ):
        raise ValueError("invalid_voice_manifest")
    packages: set[str] = set()
    for item in manifest["artifacts"]:
        path = manifest_store.child_path(stage, item["file"])
        size = item["size"]
        if (
            path.name.startswith(".")
            or path.name.casefold() in names
            or item["package"] in packages
            or not isinstance(item["versionName"], str)
            or not item["versionName"]
            or not isinstance(item.get("notes", ""), str)
            or not re.fullmatch("[0-9a-f]{64}", item["sha256"])
            or type(size) is not int
            or not 0 < size <= (MAX_ROM_ASSET if item is rom else MAX_ASSET)
            or not manifest_store.valid_boards(item)
        ):
            raise ValueError("invalid_artifact")
        names.add(path.name.casefold())
        packages.add(item["package"])
    artifacts: list[dict[str, Any]] = manifest["artifacts"]
    return artifacts


def _stage(root: Path, channel: str, source: str) -> Path:
    directory = manifest_store.child_path(
        manifest_store.channel_path(root, channel), source
    )
    directory.mkdir(parents=True, exist_ok=True)
    stage = directory / ("release-" + uuid4().hex)
    stage.mkdir()
    return stage


def _publish(stage: Path, previous: Path) -> None:
    # Files within a generation never change. One rename commits the signed set.
    pointer = stage / ".pointer"
    pointer.write_text(stage.name, encoding="ascii")
    # Retain the active set and the last published set for in-flight responses.
    for path in stage.parent.glob("release-*"):
        if (
            path not in (stage, previous)
            and re.fullmatch("release-[0-9a-f]{32}", path.name)
            and path.is_dir()
            and not path.is_symlink()
        ):
            shutil.rmtree(path, ignore_errors=True)
    os.replace(pointer, stage.parent / ".current")


def _generation(directory: Path) -> str | None:
    """The release in use; None also for a pointer that a power cut left damaged."""
    try:
        name = (directory / ".current").read_text(encoding="ascii")
    except FileNotFoundError, UnicodeDecodeError:
        return None
    if (
        re.fullmatch("release-[0-9a-f]{32}", name)
        and (directory / name / "manifest.json").is_file()
    ):
        return name
    return None


def _prune_releases(directory: Path, *, keep_current: bool) -> None:
    """Remove what was downloaded here, never what was copied in by hand."""
    current = _generation(directory) if keep_current else None
    if current is None:
        (directory / ".current").unlink(missing_ok=True)
    for path in directory.glob("release-*"):
        if (
            path.name != current
            and re.fullmatch("release-[0-9a-f]{32}", path.name)
            and path.is_dir()
            and not path.is_symlink()
        ):
            shutil.rmtree(path, ignore_errors=True)
    if not keep_current:
        for path in directory.glob(".partial-*"):
            path.unlink(missing_ok=True)


def _append(path: Path, chunk: bytes) -> None:
    with path.open("ab") as stream:
        stream.write(chunk)


def _partial(stage: Path, item: dict[str, Any]) -> Path:
    """Named by its hash and outside the stage, so it outlives a failed refresh."""
    return stage.parent / f".partial-{item['sha256']}"


def _prune_partials(stage: Path, items: list[dict[str, Any]]) -> None:
    wanted = {_partial(stage, item) for item in items}
    for path in stage.parent.glob(".partial-*"):
        if path not in wanted:
            path.unlink(missing_ok=True)


def _size(path: Path) -> int:
    return path.stat().st_size if path.exists() else 0


def _missing(partial: Path, size: int) -> int:
    """Bytes the disk lacks for the rest of a download; it fits if this is <= 0."""
    free = shutil.disk_usage(partial.parent).free
    return size - _size(partial) + FREE_MARGIN - free


def _resume_at(partial: Path, size: int) -> int:
    """Bytes already here; checks that the rest fits on the disk."""
    if (missing := _missing(partial, size)) > 0:
        raise NoSpace(missing)
    return _size(partial)


def _make_room(stage: Path, items: list[dict[str, Any]]) -> bool:
    """Give up the ROM in use if the next one fits only without it.

    Else a small disk would stay on the old one for good. Core asks GitHub until the
    next one is here; a panel that is downloading keeps its open file.
    """
    directory = stage.parent
    current = _generation(directory)
    missing = max((_missing(_partial(stage, i), i["size"]) for i in items), default=0)
    if current is None or missing <= 0:
        return False
    if sum(_size(path) for path in (directory / current).iterdir()) < missing:
        return False
    (directory / ".current").unlink()
    shutil.rmtree(directory / current, ignore_errors=True)
    return True


def _is_item(path: Path, item: dict[str, Any]) -> bool:
    if not path.is_file() or path.stat().st_size != item["size"]:
        return False
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256")
    return bool(digest.hexdigest() == item["sha256"])


def _finish(partial: Path, item: dict[str, Any], output: Path) -> None:
    """Hash the whole file, resumed parts included, before it gets its name."""
    if not _is_item(partial, item):
        raise ValueError("invalid_asset_contents")
    os.replace(partial, output)


def _older(version: str, than: str) -> bool:
    try:
        return bool(AwesomeVersion(version) < AwesomeVersion(than))
    except AwesomeVersionException:
        return False  # Core compares neither: ROM_VERSION_UNKNOWN


def _published(stage: Path, previous: Path, items: list[dict[str, Any]]) -> bool:
    """The same signed set is already here, as after a restart of HA."""
    return all(
        (previous / name).is_file()
        and (previous / name).read_bytes() == (stage / name).read_bytes()
        for name in ("manifest.json", "manifest.json.sig")
    ) and all(_is_item(previous / item["file"], item) for item in items)


@dataclass
class _Channel:
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    manifest: dict[str, Any] | None = None
    revision: int = 0
    identity: tuple[tuple[Any, ...], ...] | None = None
    last_refresh: datetime | None = None
    last_error: str | None = None


class FirmwareStore:
    """Share downloads only among entries using the same channel and repository."""

    def __init__(
        self, hass: HomeAssistant, channel: str, github_token: str | None
    ) -> None:
        if channel not in FIRMWARE_CHANNELS:
            raise ValueError("invalid_channel")
        self.hass = hass
        self.channel = channel
        self._token = github_token
        self.source = source_name(github_token)
        self.signal = f"{DOMAIN}_firmware_{channel}_{self.source}"
        self.repo = PRIVATE_REPO if self.source == "private" else MIRROR_REPO
        self.base = API / "repos" / self.repo / "releases"
        self.roots = store_roots(hass, channel)
        self.root = self.roots[0]  # where downloads go
        # HassDict stubs only type str/HassKey keys; this tuple key predates them.
        channels: dict[tuple[str, str], _Channel] = hass.data.setdefault(
            (DOMAIN, "firmware"),  # type: ignore[call-overload]
            {},
        )
        self.shared = channels.setdefault((channel, self.source), _Channel())

    def latest_manifest(self) -> dict[str, Any] | None:
        return self.shared.manifest

    @property
    def nothing_published(self) -> bool:
        """GitHub was asked and has no release: what runs is the latest there is."""
        shared = self.shared
        return (
            shared.manifest is None
            and shared.last_error is None
            and shared.last_refresh is not None
        )

    def _load(self) -> dict[str, Any] | None:
        root = manifest_store.release_root(self.roots, self.channel, self.source)
        return manifest_store.latest(root, self.channel, self.source)

    def _tidy(self, keep_current: bool = True) -> None:
        """Old ROMs go before the next one comes, else a full disk stays full.

        Up to 0.5.16 they were downloaded into the configuration, so into every backup.
        """
        for root in self.roots:
            channel = manifest_store.channel_path(root, self.channel)
            _prune_releases(
                manifest_store.child_path(channel, self.source),
                keep_current=keep_current and root == self.root,
            )

    def _installed(self) -> tuple[tuple[str, str], ...]:
        """The ROM and the Core of every panel with this channel's board."""
        states = [
            runtime.coordinator.data
            for entry in panel_entries(self.hass)
            if (runtime := getattr(entry, "runtime_data", None)) is not None
        ]
        return tuple(
            sorted(
                (state.get("rom_version") or "", state.get("core_version") or "")
                for state in states
                if f"rom-{state.get('board')}" == self.channel
            )
        )

    async def _release(self, session: ClientSession) -> dict[str, Any]:
        manifest_name = f"manifest-{self.channel}.json"

        def has_manifest(release: dict[str, Any]) -> bool:
            return any(a["name"] == manifest_name for a in release.get("assets", []))

        if self.channel == "stable":
            release: dict[str, Any] = await _metadata(
                session, self.base / "latest", self._token
            )
            if release["draft"] or release["prerelease"]:
                raise ValueError("invalid_stable_release")
            if has_manifest(release):
                return release
        rule = ROM_RELEASE_TAGS.get(self.channel)
        best: tuple[tuple[int, ...], dict[str, Any]] | None = None
        page = 1
        while True:
            url = self.base.with_query(per_page=RELEASES_PER_PAGE, page=page)
            releases: list[dict[str, Any]] = await _metadata(session, url, self._token)
            for release in releases:
                if release["draft"] or not has_manifest(release):
                    continue
                tag = release.get("tag_name")
                tag = tag if isinstance(tag, str) else ""
                if rule is not None:
                    if match := re.fullmatch(rule, tag):
                        version = tuple(int(n) for n in match[1].split("."))
                        if best is None or version > best[0]:
                            best = (version, release)
                elif release["prerelease"] == (self.channel == "beta") and not (
                    self.channel in ROM_CHANNELS
                    and ("-p1" in tag or tag.startswith("beta-"))
                ):
                    return release
            if len(releases) < RELEASES_PER_PAGE:
                if best is not None:
                    return best[1]
                raise NotPublished("release_unavailable")
            page += 1

    def _asset_url(self, asset: dict[str, Any]) -> URL:
        asset_id = asset["id"]
        if type(asset_id) is not int or asset_id <= 0:
            raise ValueError("invalid_asset_id")
        return self.base / "assets" / str(asset_id)

    async def _download(
        self, session: ClientSession, asset: dict[str, Any], output: Path
    ) -> None:
        url = self._asset_url(asset)
        async with _response(session, url, self._token, asset=True) as response:
            data = b"".join([part async for part in _chunks(response, MAX_METADATA)])
        if not data:
            raise ValueError("invalid_asset_contents")
        await self.hass.async_add_executor_job(output.write_bytes, data)

    async def _receive(
        self,
        session: ClientSession,
        asset: dict[str, Any],
        partial: Path,
        size: int,
        offset: int,
    ) -> None:
        job = self.hass.async_add_executor_job
        async with _response(
            session, self._asset_url(asset), self._token, asset=True, offset=offset
        ) as response:
            if offset and response.status != HTTPStatus.PARTIAL_CONTENT:
                offset = 0  # no Range support: start over
                await job(partial.unlink)
            async for chunk in _chunks(response, size - offset):
                await job(_append, partial, chunk)

    async def _download_item(
        self,
        session: ClientSession,
        asset: dict[str, Any],
        stage: Path,
        item: dict[str, Any],
    ) -> None:
        """Continue where an interrupted download stopped, also in a later refresh."""
        job = self.hass.async_add_executor_job
        partial, size = _partial(stage, item), item["size"]
        try:
            while (offset := await job(_resume_at, partial, size)) < size:
                try:
                    await self._receive(session, asset, partial, size, offset)
                    break
                except ClientError, TimeoutError:
                    # Try again at once only while the file still grows.
                    if await job(_size, partial) <= offset:
                        raise
            await job(_finish, partial, item, stage / item["file"])
        except ValueError as err:
            if err.args[0] in ("invalid_asset_contents", "asset_too_large"):
                await job(partial.unlink, True)
            raise

    async def _withdraw(self) -> None:
        """GitHub has no ROM for this board, or no longer: a faulty one goes there."""
        await self.hass.async_add_executor_job(self._tidy, False)
        self.shared.identity = None
        self._show(await self.hass.async_add_executor_job(self._load))

    @callback
    def _show(self, manifest: dict[str, Any] | None) -> None:
        if manifest != self.shared.manifest:
            self.shared.manifest = manifest
            async_dispatcher_send(self.hass, self.signal)

    async def _fetch(
        self,
        session: ClientSession,
        assets: dict[str, dict[str, Any]],
        installed: tuple[tuple[str, str], ...] = (),
    ) -> dict[str, Any]:
        job = self.hass.async_add_executor_job
        stage = await job(_stage, self.root, self.channel, self.source)
        try:
            name = f"manifest-{self.channel}.json"
            manifest_path = stage / "manifest.json"
            await self._download(session, assets[name], manifest_path)
            manifest: dict[str, Any] = json.loads(await job(manifest_path.read_bytes))
            items = await job(_artifacts, stage, manifest, self.channel)
            # A file that no panel can install, or none needs, stays on GitHub.
            items = [
                item
                for item in items
                if not manifest_store.held_back(item)
                and (
                    not installed
                    or any(
                        _older(rom, item["versionName"])
                        and not manifest_store.needs_newer_core(item, core)
                        for rom, core in installed
                    )
                )
            ]
            await self._download(
                session, assets[name + ".sig"], stage / "manifest.json.sig"
            )
            previous = await job(
                manifest_store.file_path,
                self.root,
                self.channel,
                "manifest.json",
                self.source,
            )
            if await job(_published, stage, previous.parent, items):
                await job(_discard_unpublished, stage)
                return manifest
            await job(_prune_partials, stage, items)
            if self.channel in ROM_CHANNELS and await job(_make_room, stage, items):
                self._show(await job(self._load))
            for item in items:
                await self._download_item(session, assets[item["file"]], stage, item)
            # Once the commit starts, finish it under the channel lock even on unload.
            commit = job(_publish, stage, previous.parent)
            try:
                await asyncio.shield(commit)
            except asyncio.CancelledError:
                await commit
                self.shared.manifest = manifest
                self.shared.identity = None
                async_dispatcher_send(self.hass, self.signal)
                raise
        except BaseException:
            await job(_discard_unpublished, stage)
            raise
        return manifest

    async def refresh(self, _now: datetime | None = None) -> None:
        shared = self.shared
        revision = shared.revision
        rom = self.channel in ROM_CHANNELS
        async with shared.lock:
            # Panels of one board may run different ROMs: each has a say.
            if revision != shared.revision and not rom:
                return
            nothing = self.nothing_published
            try:
                if rom:
                    await self.hass.async_add_executor_job(self._tidy)
                if shared.manifest is None:
                    self._show(await self.hass.async_add_executor_job(self._load))
                session = async_get_clientsession(self.hass)
                try:
                    release = await self._release(session)
                except NotPublished:
                    if not rom:
                        raise
                    _LOGGER.debug("No %s release published", self.channel)
                    await self._withdraw()
                else:
                    assets = {asset["name"]: asset for asset in release["assets"]}
                    installed = self._installed() if rom else ()
                    identity = (
                        *(
                            (a["name"], a["id"], a.get("updated_at"))
                            for a in assets.values()
                        ),
                        installed,
                    )
                    if shared.identity != identity:
                        shared.manifest = await self._fetch(session, assets, installed)
                        shared.identity = identity
                        shared.revision += 1
                        async_dispatcher_send(self.hass, self.signal)
            except (
                ClientError,
                OSError,
                TimeoutError,
                ValueError,
                KeyError,
                TypeError,
                RecursionError,
            ) as err:
                # HTTP errors may contain credentials or signed URLs. Only publish
                # known local codes, never an exception message from the remote.
                known = (
                    "release_unavailable",
                    "invalid_asset_contents",
                    "asset_too_large",
                    "no_space",
                    "token_rejected",
                    "invalid_artifact",
                )
                code: str | None = next(
                    (c for c in known if err.args == (c,)), "refresh_failed"
                )
                if isinstance(err, NoSpace):
                    self._report_space(err.missing)
                # Log a new failure once, not every 6 h. No published manifest for
                # the channel yet is normal (the public mirror may have none): INFO.
                if code != shared.last_error:
                    _LOGGER.log(
                        logging.INFO
                        if code == "release_unavailable"
                        else logging.WARNING,
                        "Could not refresh the %s firmware channel (%s)",
                        self.channel,
                        code,
                    )
                shared.last_error = code
            else:
                shared.last_error = None
                self._report_space(0)
            shared.last_refresh = dt_util.utcnow()
            if self.nothing_published != nothing:
                async_dispatcher_send(self.hass, self.signal)
            self._report_token(shared.last_error == "token_rejected")

    def _report_space(self, missing: int) -> None:
        """One issue for each board: the ROM is the only download that is this big."""
        if self.channel not in ROM_CHANNELS:
            return
        issue_id = ROM_SPACE_ISSUE.format(self.channel)
        if missing <= 0:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="rom_no_space",
            translation_placeholders={"missing": str(math.ceil(missing / 10**6))},
        )

    def _report_token(self, rejected: bool) -> None:
        """One shared issue: every private channel uses the same token."""
        # shortcut: removing the token entirely leaves the issue until HA restarts;
        # track private stores per entry if that case shows up in practice.
        if self.source != "private":
            return
        if rejected:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                "github_token_rejected",
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="github_token_rejected",
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, "github_token_rejected")


def _discard_unpublished(stage: Path) -> None:
    pointer = stage.parent / ".current"
    if not pointer.exists() or pointer.read_text(encoding="ascii") != stage.name:
        shutil.rmtree(stage, ignore_errors=True)
