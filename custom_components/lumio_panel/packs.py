# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Theme and icon packs (C-036): the signed catalog, its files, the store page.

Home Assistant only carries bytes and commands. The panel checks the same catalog and
files again by itself, and decides what it uses.
"""

import asyncio
import base64
import hashlib
import json
import logging
import os
import re
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from math import isfinite
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple
from unicodedata import category

import voluptuous as vol
from aiohttp import ClientError
from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
from cryptography.hazmat.primitives.asymmetric.ec import (
    ECDSA,
    SECP256R1,
    EllipticCurvePublicKey,
)
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.serialization import load_der_public_key
from homeassistant.components import websocket_api
from homeassistant.components.websocket_api.connection import ActiveConnection
from homeassistant.components.websocket_api.decorators import (
    async_response,
    require_admin,
    websocket_command,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import (
    async_dispatcher_connect,
    async_dispatcher_send,
)
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util
from homeassistant.util.file import write_utf8_file_atomic
from yarl import URL

from .client import LinkCommandError
from .const import DOMAIN, PACKS_DIR, THEMES_REPO
from .firmware import API, INTERVAL, _chunks, _metadata, _response
from .protocol import CAP_PACKS, PACK_COMMANDS, PACK_DEFAULTS

if TYPE_CHECKING:
    from .coordinator import LumioConfigEntry

_LOGGER = logging.getLogger(__name__)
DATA_KEY = f"{DOMAIN}_packs"
SIGNAL = f"{DOMAIN}_packs_panel"
CATALOG, SIGNATURE = "manifest-packs.json", "manifest-packs.json.sig"
KEYS = Path(__file__).with_name("pack_keys.json")
MIN_REFRESH = timedelta(seconds=60)
FRESH = INTERVAL - timedelta(minutes=5)  # the timer may fire a little early
CATALOG_TIMEOUT, FILE_TIMEOUT = 30, 120
# A release lists every file it carries: a hundred releases pass the size limit.
RELEASES_PER_PAGE = 5
_TAG = re.compile(r"packs-\d{8}")
_SHA = re.compile(r"[0-9a-f]{64}")
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
_PREFIX = "lumio-pack-"
_ID = re.compile(r"(theme|icons|sfx|tiles|scene|intro|set)-[a-z0-9-]{1,40}")
# A theme of format 2 has a half for the day and one for the night.
# A set only names packs of the other types; an intro comes along with its theme.
_FORMATS = {
    "theme": (1, 2),
    **dict.fromkeys(("icons", "sfx", "tiles", "scene", "intro", "set"), (1,)),
}
_PLAIN = re.compile(r"-?[0-9]+\.[0-9]+")
_ISO = re.compile(
    r"\d{4}-\d\d-\d\d([T ]([01]\d|2[0-3]):\d\d(:\d\d(\.\d+)?)?(Z|[+-]\d\d:?\d\d)?)?",
    re.ASCII,
)
KB = 1024
MAX_CATALOG, MAX_SIGNATURE = 256 * KB, 256
MAX_FILE, MAX_THUMB, MAX_IMAGE = 3 * KB * KB, 25 * KB, 100 * KB
MAX_OPEN, MAX_KEYS = 4 * KB * KB, 16 * KB
MAX_STORE = 100 * KB * KB
MAX_DEPTH, MAX_INT, MAX_PANEL = 8, 2**31 - 1, 99_999_999
MAX_NAME, MAX_DESC = 40, 160


class Asset(NamedTuple):
    kind: str  # "file" or "image", the two routes that serve them
    name: str
    size: int


@dataclass(frozen=True, slots=True)
class Catalog:
    body: bytes
    signature: bytes
    tag: str
    seq: int
    packs: list[dict[str, Any]]  # the rows this version of Lumio knows
    revoked: list[dict[str, Any]]
    expires_at: datetime
    files: dict[str, Asset]  # by SHA-256; nothing else is ever served


def _need(ok: bool) -> None:
    if not ok:
        raise ValueError("invalid_catalog")


def _whole(value: Any, low: int, high: int = MAX_INT) -> int:
    if type(value) is int and low <= value <= high:
        return value
    raise ValueError("invalid_catalog")


def _strict_json(raw: bytes, limit: int) -> dict[str, Any]:
    """One object as every reader of C-036 takes it: look_pack.py, PackJson.java."""
    _need(len(raw) <= limit)
    text, depth = raw.decode(), 0
    for char in re.sub(r'"(?:[^"\\]|\\.)*"', "", text):
        depth += (char in "[{") - (char in "]}")
        if depth > MAX_DEPTH:
            raise ValueError("invalid_catalog")

    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        found = dict(pairs)
        _need(len(found) == len(pairs))
        return found

    def plain(value: str) -> float:  # no exponent, NaN or Infinity
        _need(_PLAIN.fullmatch(value) is not None)
        _need(isfinite(float(value)))
        return float(value)

    def whole(value: str) -> int:  # the panel reads a long one as a double
        _need(isfinite(float(value)))
        return int(value)

    data = json.loads(
        text,
        object_pairs_hook=unique,
        parse_float=plain,
        parse_int=whole,
        parse_constant=plain,
    )
    if not isinstance(data, dict):
        raise ValueError("invalid_catalog")
    return data


def load_keys(path: Path = KEYS) -> tuple[list[EllipticCurvePublicKey], int]:
    """Public pack keys and the lowest packs_seq; anything wrong: no key, no pack."""
    try:
        data = _strict_json(path.read_bytes(), MAX_KEYS)
        _whole(data.get("schema"), 1, 1)
        floor = _whole(data.get("min_packs_seq"), 0)
        loaded = [
            load_der_public_key(base64.b64decode(row["x509_b64"], validate=True))
            for row in data["keys"]
        ]
        keys = [
            key
            for key in loaded
            if isinstance(key, EllipticCurvePublicKey)
            and isinstance(key.curve, SECP256R1)
        ]
        _need(len(keys) == len(loaded))
    except OSError, ValueError, KeyError, TypeError, UnsupportedAlgorithm:
        return [], 0
    return keys, floor


def _verify(body: bytes, signature: bytes, keys: list[EllipticCurvePublicKey]) -> None:
    for key in keys:
        try:
            key.verify(signature, body, ECDSA(SHA256()))
        except InvalidSignature:
            continue
        return
    raise ValueError("bad_signature")


def _asset(kind: str, item: Any, limit: int) -> dict[str, Asset]:
    """The file that this part of a row speaks of, by hash; empty: none to serve."""
    if (
        isinstance(item, dict)
        and isinstance(name := item.get("file"), str)
        and _NAME.fullmatch(name)
        and isinstance(sha256 := item.get("sha256"), str)
        and _SHA.fullmatch(sha256)
        and type(size := item.get("size")) is int
        and 0 < size <= limit
    ):
        return {sha256: Asset(kind, name, size)}
    return {}


def _assets(row: dict[str, Any]) -> list[dict[str, Asset]]:
    """ZIP, thumb and images of one row, also of one that only a newer panel reads."""
    images = row.get("images")
    return [
        _asset("file", row, MAX_FILE),
        _asset("image", row.get("thumb"), MAX_THUMB),
        *(
            _asset("image", item, MAX_IMAGE)
            for item in (images if isinstance(images, list) else [])
        ),
    ]


def _check_words(value: Any, limit: int) -> None:
    """{vi, en}, each printable. A character newer than this Python is no fault."""
    _need(isinstance(value, dict) and value.keys() == {"vi", "en"})
    for text in value.values():
        _need(
            isinstance(text, str)
            and 0 < len(text) <= limit
            and text == text.strip()
            and all(
                char == " "
                or category(char) not in {"Cc", "Cf", "Cs", "Co", "Zl", "Zp", "Zs"}
                for char in text
            )
        )


def _check_row(row: dict[str, Any]) -> None:
    """A pack this version reads. One bad row refuses the catalog, as on the panel."""
    pack = row["package"].removeprefix(_PREFIX)
    match = _ID.fullmatch(pack)
    _need(match is not None and match[1] == row["type"] and pack not in PACK_DEFAULTS)
    _whole(row.get("versionCode"), 1)
    _whole(row.get("min_panel"), 0, MAX_PANEL)
    _whole(row.get("decoded_bytes"), 1, MAX_OPEN)
    if row.get("icon_count") is not None:
        _whole(row["icon_count"], 0)
    _need(isinstance(row.get("license"), str))
    _need(isinstance(row.get("min_panel_name"), str | None))
    _check_words(row.get("name"), MAX_NAME)
    _check_words(row.get("desc"), MAX_DESC)
    _need(bool(row.get("images")) and isinstance(row["images"], list))
    _need(all(_assets(row)))


def _rows(value: Any) -> list[dict[str, Any]]:
    _need(isinstance(value, list) and all(isinstance(row, dict) for row in value))
    rows: list[dict[str, Any]] = value
    return rows


def _moment(value: Any) -> datetime:
    _need(isinstance(value, str) and _ISO.fullmatch(value) is not None)
    moment = datetime.fromisoformat(value)
    moment = moment if moment.tzinfo else moment.replace(tzinfo=UTC)
    _need(moment.timestamp() > 0)
    return moment


def parse(
    body: bytes,
    signature: bytes,
    tag: str,
    keys: list[EllipticCurvePublicKey],
    floor: int,
) -> Catalog:
    """Check the signature on the bytes first, then read them. ValueError: refused.

    Says yes and no as PackCatalog.java does: a list that the panels refuse must not
    replace one that they can use.
    """
    _verify(body, signature, keys)
    data = _strict_json(body, MAX_CATALOG)
    _whole(data.get("schema"), 1, 1)
    _need(data.get("channel") == "packs")
    seq = _whole(data.get("packs_seq"), max(1, floor))
    revoked: dict[str, int] = {}
    for row in _rows(data.get("revoked")):
        pack = row.get("id")
        if not isinstance(pack, str) or pack in revoked:
            raise ValueError("invalid_catalog")
        revoked[pack] = _whole(row.get("max_version"), 1)
    rows = _rows(data.get("artifacts"))
    known: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in rows:
        if (
            row.get("kind") != "pack"
            or row.get("price") is not None
            or row.get("type") not in _FORMATS
        ):
            continue
        package = row.get("package")
        _need(isinstance(package, str) and package.startswith(_PREFIX))
        _need(package not in seen)
        seen.add(package)
        if type(row.get("format")) is int and row["format"] in _FORMATS[row["type"]]:
            _check_row(row)
            known.append(row)
    return Catalog(
        body,
        signature,
        tag,
        seq,
        known,
        [{"id": pack, "max_version": upto} for pack, upto in revoked.items()],
        _moment(data.get("expires_at")),
        {
            sha: asset
            for row in rows
            for found in _assets(row)
            for sha, asset in found.items()
        },
    )


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(f".{path.name}.part")
    partial.write_bytes(data)
    os.replace(partial, path)


class PackStore:
    """One for the whole home: every panel and the store page read the same catalog."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.root = Path(hass.config.path(PACKS_DIR))
        self.catalog: Catalog | None = None
        self.fetched_at: str | None = None
        self.status = "offline"
        self._tried: float | None = None
        self._keys: list[EllipticCurvePublicKey] = []
        self._floor = 0
        self._lock = asyncio.Lock()
        self._files: dict[str, asyncio.Lock] = {}

    def _load(self) -> None:
        """The catalog of the last run. A half-written pair fails its signature."""
        self._keys, self._floor = load_keys()
        try:
            meta = json.loads((self.root / "meta.json").read_bytes())
            self.catalog = parse(
                (self.root / CATALOG).read_bytes(),
                (self.root / SIGNATURE).read_bytes(),
                str(meta["tag"]),
                self._keys,
                self._floor,
            )
            self.fetched_at = str(meta["fetched_at"])
        except OSError, ValueError, KeyError, TypeError, RecursionError:
            self.catalog = None

    def _save(self, catalog: Catalog, fetched_at: str) -> None:
        _write(self.root / CATALOG, catalog.body)
        _write(self.root / SIGNATURE, catalog.signature)
        write_utf8_file_atomic(
            str(self.root / "meta.json"),
            json.dumps({"tag": catalog.tag, "fetched_at": fetched_at}),
        )
        for path in self._stored():
            if path.name not in catalog.files:
                path.unlink(missing_ok=True)

    def _stored(self) -> list[Path]:
        return [path for path in self.root.glob("*") if _SHA.fullmatch(path.name)]

    async def refresh(self, max_age: timedelta = FRESH) -> None:
        """Ask GitHub, unless the last try is younger than max_age."""
        async with self._lock:
            now = time.monotonic()
            if self._tried is None:
                await self.hass.async_add_executor_job(self._load)
            elif now - self._tried < max_age.total_seconds():
                return
            self._tried = now
            before, self.status = self.status, await self._fetch()
            if self.status == "bad_signature" != before:
                _LOGGER.warning("The list of Lumio packs is not signed by Lumio")

    async def _fetch(self) -> str:
        """Always the public repository, also in a home with a GitHub token."""
        old, body, signature = self.catalog, b"", b""
        try:
            async with asyncio.timeout(CATALOG_TIMEOUT):
                tag = await self._newest_tag()
                if tag is None:
                    return "not_published"
                if old is None or old.tag != tag:
                    body = await self._download(tag, CATALOG, MAX_CATALOG)
                    signature = await self._download(tag, SIGNATURE, MAX_SIGNATURE)
        except (
            ClientError,
            OSError,
            TimeoutError,
            ValueError,
            KeyError,
            TypeError,
        ) as err:
            # The message of a remote error may carry a signed URL.
            _LOGGER.debug("Could not fetch the Lumio packs: %s", type(err).__name__)
            return "offline"
        job = self.hass.async_add_executor_job
        try:
            new = old if not body else None
            if new is None:
                floor = max(self._floor, old.seq if old else 0)
                new = await job(parse, body, signature, tag, self._keys, floor)
        except ValueError:
            return "bad_signature"  # also an older list, signed or not
        self.catalog, self.fetched_at = new, dt_util.utcnow().isoformat()
        try:
            await job(self._save, new, self.fetched_at)
        except OSError as err:
            _LOGGER.warning("Could not store the list of Lumio packs: %s", err)
        return "ok"

    async def _newest_tag(self) -> str | None:
        page = 1
        while True:
            releases = await _metadata(
                async_get_clientsession(self.hass),
                (API / "repos" / THEMES_REPO / "releases").with_query(
                    per_page=RELEASES_PER_PAGE, page=page
                ),
                None,
            )
            tags = [
                release["tag_name"]
                for release in releases
                if not release["draft"]
                and not release["prerelease"]
                and _TAG.fullmatch(release["tag_name"])
            ]
            if tags or len(releases) < RELEASES_PER_PAGE:
                return max(tags, default=None)
            page += 1

    async def _download(self, tag: str, name: str, limit: int) -> bytes:
        url = URL(f"https://github.com/{THEMES_REPO}/releases/download/{tag}/{name}")
        session = async_get_clientsession(self.hass)
        async with _response(session, url, None, asset=True) as response:
            return b"".join([part async for part in _chunks(response, limit)])

    async def file(self, kind: str, sha256: str) -> Path | None:
        """A file of the catalog, fetched at the first request. None: no such file.

        ValueError, ClientError, OSError and TimeoutError: it cannot be had now.
        """
        catalog = self.catalog
        asset = catalog.files.get(sha256) if catalog else None
        if catalog is None or asset is None or asset.kind != kind:
            return None
        path, job = self.root / sha256, self.hass.async_add_executor_job
        async with self._files.setdefault(sha256, asyncio.Lock()):
            if not await job(path.is_file):
                async with asyncio.timeout(FILE_TIMEOUT):
                    body = await self._download(catalog.tag, asset.name, asset.size)
                await job(self._keep, path, body, asset.size)
        return path

    def _keep(self, path: Path, body: bytes, size: int) -> None:
        if len(body) != size or hashlib.sha256(body).hexdigest() != path.name:
            raise ValueError("invalid_asset_contents")
        stored = sorted(self._stored(), key=lambda old: old.stat().st_mtime)
        room = MAX_STORE - size - sum(old.stat().st_size for old in stored)
        for old in stored:
            if room >= 0:
                break
            room += old.stat().st_size
            old.unlink(missing_ok=True)
        _write(path, body)

    async def listing(self) -> dict[str, Any]:
        """The answer of lumio_panel/packs/list."""
        catalog = self.catalog
        cached = {
            path.name for path in await self.hass.async_add_executor_job(self._stored)
        }
        return {
            "packs": [
                {**row, "cached": row["sha256"] in cached}
                for row in (catalog.packs if catalog else [])
            ],
            "revoked": catalog.revoked if catalog else [],
            "fetched_at": self.fetched_at if catalog else None,
            "stale": catalog is not None and catalog.expires_at < dt_util.utcnow(),
            "status": self.status,
        }


# --- panels -----------------------------------------------------------------


def _device_id(hass: HomeAssistant, entry: ConfigEntry[Any]) -> str | None:
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, entry.data.get("device_id", "")), entry.entry_id
    )
    return device.id if device else None


def _entries(hass: HomeAssistant) -> list[ConfigEntry[Any]]:
    return hass.config_entries.async_entries(
        DOMAIN, include_ignore=False, include_disabled=False
    )


def panel_row(hass: HomeAssistant, entry: ConfigEntry[Any]) -> dict[str, Any] | None:
    """One panel as the store page sees it; None before it has a device."""
    if (device_id := _device_id(hass, entry)) is None:
        return None
    runtime = getattr(entry, "runtime_data", None)
    hello = runtime.client.hello if runtime else None
    state = (runtime.coordinator.data if runtime else None) or {}
    return {
        "device_id": device_id,
        "available": bool(runtime and runtime.coordinator.available),
        # Null: not connected since Home Assistant started, so nobody knows.
        "supported": None if hello is None else CAP_PACKS in hello.caps,
        "sw_version": hello.sw_version if hello else None,
        # A panel that leaves out one of the `…_set` keys has only what is in its app
        # and takes no pack of that type. `look_set`: the set it wears as a whole.
        **{
            key: state.get(key)
            for key in (
                "packs",
                "pack_job",
                "theme",
                "icon_set",
                "sfx_set",
                "tile_set",
                "scene_set",
                "look_set",
            )
        },
    }


@callback
def attach(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """Tell open store pages about this panel, and keep the catalog current for it."""
    runtime, store = entry.runtime_data, hass.data[DATA_KEY]

    @callback
    def changed() -> None:
        async_dispatcher_send(hass, SIGNAL, entry)

    @callback
    def refresh(_now: datetime | None = None) -> None:
        # A home without a panel that takes packs never asks GitHub for them.
        if CAP_PACKS in runtime.coordinator.hello.caps:
            entry.async_create_background_task(
                hass, store.refresh(), "Refresh Lumio packs"
            )

    entry.async_on_unload(runtime.coordinator.async_add_listener(changed))
    entry.async_on_unload(async_track_time_interval(hass, refresh, INTERVAL))
    changed()
    refresh()


@callback
def async_setup(hass: HomeAssistant) -> None:
    hass.data[DATA_KEY] = PackStore(hass)
    for command in (websocket_list, websocket_subscribe, websocket_pack_command):
        websocket_api.async_register_command(hass, command)


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/packs/list",
        vol.Optional("refresh", default=False): bool,
    }
)
@require_admin
@async_response
async def websocket_list(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    store: PackStore = hass.data[DATA_KEY]
    await store.refresh(MIN_REFRESH if msg["refresh"] else FRESH)
    connection.send_result(msg["id"], await store.listing())


@websocket_command({vol.Required("type"): f"{DOMAIN}/packs/subscribe"})
@require_admin
@callback
def websocket_subscribe(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    sent: dict[str, dict[str, Any]] = {}

    @callback
    def push(entry: ConfigEntry[Any]) -> None:
        row = panel_row(hass, entry)
        # The coordinator also speaks for motion, brightness and everything else.
        if row is not None and sent.get(row["device_id"]) != row:
            sent[row["device_id"]] = row
            connection.send_event(msg["id"], row)

    # Every panel before the result: a page that has the result knows the whole home.
    for entry in _entries(hass):
        push(entry)
    connection.subscriptions[msg["id"]] = async_dispatcher_connect(hass, SIGNAL, push)
    connection.send_result(msg["id"])


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/packs/command",
        vol.Required("device_id"): str,
        vol.Required("cmd"): vol.In(sorted(PACK_COMMANDS)),
        vol.Required("args"): dict,
    }
)
@require_admin
@async_response
async def websocket_pack_command(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Send one pack command; the errors are the codes of C-036."""
    entry = next(
        (e for e in _entries(hass) if _device_id(hass, e) == msg["device_id"]), None
    )
    if entry is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "No such panel")
        return
    runtime = getattr(entry, "runtime_data", None)
    try:
        if runtime is None:
            raise LinkCommandError("disconnected")
        result = await runtime.client.command(msg["cmd"], msg["args"])
    except LinkCommandError as err:
        connection.send_error(msg["id"], err.code, err.code)
    else:
        connection.send_result(msg["id"], result or {})
