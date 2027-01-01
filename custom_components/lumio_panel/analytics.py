# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""PLAN-048, C-064: consented usage counts and user feedback, sent to the Lumio server.

Nothing leaves HA unless a panel consented (analytics) or a user pressed Send
(feedback). The integration holds no write secret: each install signs with its
own Ed25519 key and the server keeps the key of the private repository.
"""

import base64
import contextlib
import gzip
import hashlib
import hmac
import json
import logging
import random
import secrets
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

import aiohttp
import voluptuous as vol
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
    PublicFormat,
)
from homeassistant.components import persistent_notification, websocket_api
from homeassistant.components.websocket_api.connection import ActiveConnection
from homeassistant.components.websocket_api.decorators import (
    async_response,
    require_admin,
    websocket_command,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.loader import async_get_integration
from homeassistant.util import dt as dt_util

from . import protocol
from .client import LinkCommandError
from .const import (
    CAP_ANALYTICS,
    DOMAIN,
    FEEDBACK_DIR,
    FEEDBACK_PROMPTS,
    POLICY_VERSION,
    RELAY_URL,
)

if TYPE_CHECKING:
    from .coordinator import LumioConfigEntry

_LOGGER = logging.getLogger(__name__)
DATA_KEY = f"{DOMAIN}_analytics"
# PLAN-050 B02 consent boxes (`set_analytics` `kind`).
USAGE = "usage"
CRASH = "crash"
_STORE_KEY = f"{DOMAIN}.analytics"
_RETENTION_DAYS = 30
_MAX_BYTES = 5 * 1024 * 1024
_MAX_UPLOAD = 256 * 1024
_MAX_TEXT = 2000
_MAX_CRASHES = 5
_MAX_PAGES = 20
_MAX_HA_LOG_LINES = 100
_OFFLINE_PROBLEM = 30 * 60
_PROBLEM_EVERY = 24 * 3600
_PROMPT_AFTER = 3 * 24 * 3600
_BACKOFF = (3600, 4 * 3600, 12 * 3600, 24 * 3600)
_HTTP_TIMEOUT = 20
_MAX_PANELS = 16  # of one report; the server refuses more
# The server will never take this one: it is not away, the report is not good.
_REFUSED = frozenset({"http_400", "http_413", "http_422"})
FEEDBACK_KINDS = ("bug", "idea", "rating")
# Only these state readings go with feedback, to say which build had the problem.
_VERSION_KEYS = ("app_version", "core_version", "rom_version")


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def _now() -> float:
    return time.time()


def _new_identity() -> dict[str, str]:
    key = Ed25519PrivateKey.generate().private_bytes(
        Encoding.Raw, PrivateFormat.Raw, NoEncryption()
    )
    return {
        "install_id": str(uuid.uuid4()),
        "install_secret": secrets.token_hex(32),
        "private_key": _b64(key),
    }


def _merge(old: dict[str, Any], new: dict[str, Any]) -> dict[str, Any]:
    """Sum counters per day; versions, enums, choices and peaks keep latest/max."""
    out = dict(old)
    for key, value in new.items():
        if key == "choices":
            out[key] = value
        elif isinstance(value, dict):
            counts = dict(out.get(key) or {})
            for name, count in value.items():
                counts[name] = counts.get(name, 0) + count
            out[key] = counts
        elif key == "thermal_max_c" and key in out:
            out[key] = max(out[key], value)
        elif type(value) is int and key not in ("ram_free_mb_p50",):
            out[key] = out.get(key, 0) + value
        else:
            out[key] = value
    return out


def sign_request(
    private_key: bytes, install_id: str, method: str, path: str, body: bytes
) -> dict[str, str]:
    """Headers the server verifies; the first report registers the public key."""
    key = Ed25519PrivateKey.from_private_bytes(private_key)
    stamp = str(int(_now()))
    digest = hashlib.sha256(body).hexdigest()
    message = f"lumio-v1\n{install_id}\n{stamp}\n{method}\n{path}\n{digest}"
    public = key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return {
        "X-Lumio-Install": install_id,
        "X-Lumio-Timestamp": stamp,
        "X-Lumio-Key": _b64(public),
        "X-Lumio-Signature": _b64(key.sign(message.encode("utf-8"))),
    }


class Analytics:
    """One per HA install: identity, consent mirror, merged days, outbox."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, 1, _STORE_KEY)
        self.data: dict[str, Any] = {}
        self.outbox = Path(hass.config.path(FEEDBACK_DIR, "outbox"))
        self._pulling: set[str] = set()

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        if not isinstance(data.get("identity"), dict):
            data["identity"] = _new_identity()
        for key in ("panels", "days", "crashes", "seq", "problems"):
            data.setdefault(key, {})
        data.setdefault("pending_deletes", [])
        data.setdefault("prompted", [])
        if data.get("policy") != POLICY_VERSION:
            # Collected under other words than those of today: it goes nowhere.
            data.update(policy=POLICY_VERSION, days={}, crashes={})
            await self.hass.async_add_executor_job(self._remove_outbox, "analytics")
        self.data = data
        self._save()

    @callback
    def _save(self) -> None:
        self._store.async_delay_save(lambda: self.data, 5)

    # --- identity and consent -------------------------------------------------
    @property
    def install_id(self) -> str:
        return cast(str, self.data["identity"]["install_id"])

    def panel_id(self, device_id: str) -> str:
        secret = bytes.fromhex(self.data["identity"]["install_secret"])
        return hmac.new(secret, device_id.encode(), "sha256").hexdigest()[:16]

    def consent(self, device_id: str) -> dict[str, Any]:
        return cast(dict[str, Any], self.data["panels"].get(device_id, {}))

    def allowed(self, device_id: str, kind: str = USAGE) -> bool:
        """Automatic sharing only for a box the panel agreed to under this policy.

        PLAN-050 B02: `usage` (periodic stats) and `crash` (each crash report) are
        separate boxes; `crash` mirrors `state.analytics.crash`. A panel that never
        sent `crash` (older app) still files crashes under usage, as before.
        """
        panel = self.consent(device_id)
        box = "crash" if kind == CRASH and "crash_rev" in panel else "consent"
        on = panel.get(box)
        return on is True and panel.get("policy") == POLICY_VERSION

    def any_allowed(self, device_id: str) -> bool:
        return self.allowed(device_id) or self.allowed(device_id, CRASH)

    def can_enable(self, device_id: str, kind: str = USAGE) -> bool:
        """HA may turn sharing back on only for a policy the panel once accepted."""
        key = "accepted_policy" if kind == USAGE else "accepted_crash_policy"
        return self.consent(device_id).get(key) == POLICY_VERSION

    @callback
    def sync_state(self, device_id: str, state: dict[str, Any]) -> None:
        """Mirror the panel's choices; a newer rev wins, a revoke wipes HA data."""
        panel = self.data["panels"].setdefault(device_id, {"rev": -1})
        was = {kind: self.allowed(device_id, kind) for kind in (USAGE, CRASH)}
        if state["rev"] >= panel["rev"]:
            panel.update(
                consent=state["consent"], rev=state["rev"], policy=state["policy"]
            )
            if state["consent"] is True:
                panel["accepted_policy"] = state["policy"]
        if "crash" in state and state["crash_rev"] >= panel.get("crash_rev", -1):
            panel.update(crash=state["crash"], crash_rev=state["crash_rev"])
            panel.setdefault("policy", state["policy"])
            if state["crash"] is True:
                panel["accepted_crash_policy"] = state["policy"]
        if was[USAGE] and not self.allowed(device_id):
            self.wipe_local(device_id, USAGE)
        if was[CRASH] and not self.allowed(device_id, CRASH):
            self.wipe_local(device_id, CRASH)
        self._save()

    @callback
    def wipe_local(self, device_id: str, kind: str | None = None) -> None:
        """Drop HA copies for one box (`None` = both, e.g. delete all data)."""
        keys = {USAGE: ("days", "seq"), CRASH: ("crashes",)}.get(
            kind or "", ("days", "crashes", "seq")
        )
        for key in keys:
            self.data[key].pop(device_id, None)
        # shortcut: bundles mix panels, so a revoke drops every queued analytics
        # bundle; split the outbox per panel if that ever loses too much.
        self.hass.async_add_executor_job(self._remove_outbox, "analytics")
        self._save()

    # --- panel records --------------------------------------------------------
    @callback
    def add_records(self, device_id: str, records: list[dict[str, Any]]) -> None:
        days = self.data["days"].setdefault(device_id, {})
        crashes = self.data["crashes"].setdefault(device_id, [])
        for record in records:
            if record["type"] == "crash":
                crashes.append({"day": record["day"], **record["data"]})
                del crashes[:-_MAX_CRASHES]
            elif record["type"] == "ota":
                day = days.setdefault(record["day"], {})
                day.setdefault("ota", []).append(record["data"])
            else:
                day = days.setdefault(record["day"], {})
                day[record["type"]] = _merge(
                    day.get(record["type"], {}), record["data"]
                )
        self._save()

    async def async_pull(self, entry: LumioConfigEntry) -> None:
        """Page through the panel buffer, then acknowledge what HA stored."""
        client = entry.runtime_data.client
        # A set-up entry's client knows its device id and, once online, its hello.
        device_id = cast(str, client.device_id)
        if (
            device_id in self._pulling
            or not self.any_allowed(device_id)
            or not entry.runtime_data.coordinator.available
            or CAP_ANALYTICS not in cast(protocol.Hello, client.hello).caps
        ):
            return
        self._pulling.add(device_id)
        try:
            for _ in range(_MAX_PAGES):
                after = self.data["seq"].get(device_id, 0)
                result = await client.command(
                    "analytics_pull", {"after_seq": after, "logs": False}
                )
                records, next_seq, more, _logs = protocol.parse_analytics_pull(result)
                if not self.any_allowed(device_id):
                    return  # Revoked while the page was in flight.
                # The panel filters per box too; keep only boxes still allowed here.
                crash_ok = self.allowed(device_id, CRASH)
                usage_ok = self.allowed(device_id)
                self.add_records(
                    device_id,
                    [
                        r
                        for r in records
                        if (crash_ok if r["type"] == "crash" else usage_ok)
                    ],
                )
                if next_seq > after:
                    await client.command("analytics_ack", {"upto_seq": next_seq})
                    self.data["seq"][device_id] = next_seq
                    self._save()
                if not more or next_seq <= after:
                    return
        except (LinkCommandError, protocol.ProtocolError) as err:
            _LOGGER.debug("Analytics pull from %s stopped: %s", device_id, err)
        finally:
            self._pulling.discard(device_id)

    # --- upload ---------------------------------------------------------------
    def _base(self, kind: str, version: str) -> dict[str, Any]:
        return {
            "v": 1,
            "type": kind,
            "install_id": self.install_id,
            "sent_at": dt_util.utcnow().isoformat(timespec="seconds"),
            "versions": {"ha_version": HA_VERSION, "integration_version": version},
        }

    async def _version(self) -> str:
        version = (await async_get_integration(self.hass, DOMAIN)).version
        return "0" if version is None else str(version)

    def _bundle_devices(self) -> list[str]:
        """Panels with data in a box they still allow, each once."""
        return [
            device_id
            for device_id in dict.fromkeys(
                list(self.data["days"]) + list(self.data["crashes"])
            )
            if (self.allowed(device_id) and self.data["days"].get(device_id))
            or (self.allowed(device_id, CRASH) and self.data["crashes"].get(device_id))
        ]

    def analytics_bundles(self, version: str) -> list[dict[str, Any]]:
        """One report for every sixteen panels that have something to tell."""
        panels: list[dict[str, Any]] = []
        for device_id in self._bundle_devices():
            days = (
                self.data["days"].get(device_id, {}) if self.allowed(device_id) else {}
            )
            crashes = (
                self.data["crashes"].get(device_id, [])
                if self.allowed(device_id, CRASH)
                else []
            )
            if days or crashes:
                panels.append(
                    {
                        "panel_id": self.panel_id(device_id),
                        "policy": POLICY_VERSION,
                        "days": days,
                        "crashes": crashes,
                    }
                )
        return [
            {
                **self._base("analytics", version),
                "panels": panels[first : first + _MAX_PANELS],
            }
            for first in range(0, len(panels), _MAX_PANELS)
        ]

    async def _post(
        self, method: str, path: str, body: bytes, key: dict[str, Any] | None
    ) -> bool:
        identity = key or self.data["identity"]
        headers = {
            # Not Content-Encoding: a proxy could unpack it, and the signature
            # is of the packed body.
            "Content-Type": "application/gzip",
            **sign_request(
                base64.b64decode(identity["private_key"]),
                identity["install_id"],
                method,
                path,
                body,
            ),
        }
        try:
            async with async_get_clientsession(self.hass).request(
                method,
                RELAY_URL + path,
                data=body,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=_HTTP_TIMEOUT),
            ) as response:
                ok = response.ok
                self.data["last_error"] = None if ok else f"http_{response.status}"
        except (aiohttp.ClientError, TimeoutError, OSError) as err:
            self.data["last_error"] = type(err).__name__
            ok = False
        if ok:
            self.data["last_upload"] = dt_util.utcnow().isoformat(timespec="seconds")
        self._save()
        return ok

    async def async_send(self, payload: dict[str, Any]) -> bool:
        """Send now; on failure the gzip body waits in the outbox (channel C)."""
        body = gzip.compress(json.dumps(payload, ensure_ascii=False).encode("utf-8"))
        if len(body) > _MAX_UPLOAD:
            raise ValueError("payload_too_large")
        if await self._post("POST", "/v1/report", body, None):
            return True
        await self.hass.async_add_executor_job(
            self._write_outbox, payload["type"], body
        )
        return False

    def _write_outbox(self, kind: str, body: bytes) -> None:
        self.outbox.mkdir(parents=True, exist_ok=True)
        name = f"{int(_now() * 1000)}-{kind}-{secrets.token_hex(3)}.json.gz"
        (self.outbox / name).write_bytes(body)

    def _outbox_files(self) -> list[Path]:
        return sorted(self.outbox.glob("*.json.gz")) if self.outbox.is_dir() else []

    def _remove_outbox(self, kind: str | None) -> None:
        for path in self._outbox_files():
            if kind is None or f"-{kind}-" in path.name:
                path.unlink(missing_ok=True)

    def export_outbox(self) -> list[dict[str, Any]]:
        """Channel C: the queued reports for the user to send by hand."""
        return [
            {
                "name": path.name,
                "payload": json.loads(gzip.decompress(path.read_bytes())),
            }
            for path in self._outbox_files()
        ]

    async def _retry_outbox(self) -> None:
        files = await self.hass.async_add_executor_job(self._outbox_files)
        for path in files:
            body = await self.hass.async_add_executor_job(path.read_bytes)
            if not await self._post("POST", "/v1/report", body, None):
                if self.data["last_error"] not in _REFUSED:
                    return
                if "-analytics-" not in path.name:
                    continue  # the words of a person: there to be sent by hand
            await self.hass.async_add_executor_job(path.unlink)
        for pending in list(self.data["pending_deletes"]):
            url = f"/v1/install/{pending['install_id']}"
            if not await self._post("DELETE", url, b"", pending):
                return
            self.data["pending_deletes"].remove(pending)
            self._save()

    # --- feedback, delete, daily ----------------------------------------------
    def _ha_logs(self) -> list[str]:
        try:
            records = self.hass.data["system_log"].records.to_list()
        except KeyError, AttributeError, TypeError:
            return []
        lines = [
            protocol.redact(f"{record['level']} {message}")[:500]
            for record in records
            if str(record.get("name", "")).startswith(f"custom_components.{DOMAIN}")
            for message in record.get("message", [])
        ]
        return lines[-_MAX_HA_LOG_LINES:]

    async def async_feedback(  # noqa: PLR0913 -- one keyword per form field
        self,
        entry: LumioConfigEntry | None,
        *,
        text: str,
        kind: str,
        include_logs: bool = False,
        rating: int | None = None,
        crash_id: str | None = None,
        problem: str | None = None,
    ) -> bool:
        """User pressed Send: their words, versions and, if ticked, filtered logs."""
        feedback: dict[str, Any] = {
            "kind": kind,
            "text": protocol.redact(text[:_MAX_TEXT]),
        }
        if rating is not None:
            feedback["rating"] = rating
        if problem is not None:
            feedback["problem"] = problem
        panel_logs: list[str] = []
        crash: dict[str, Any] | None = None
        if entry is not None:
            device_id = cast(str, entry.runtime_data.client.device_id)
            data = entry.runtime_data.coordinator.data or {}
            feedback["panel_id"] = self.panel_id(device_id)
            feedback["panel"] = {
                key: data[key]
                for key in _VERSION_KEYS
                if isinstance(data.get(key), str)
                and protocol._VERSION.fullmatch(data[key])
            }
            if crash_id:
                feedback["crash_id"] = crash_id
            if include_logs or crash_id:
                panel_logs, crash = await self._feedback_pull(
                    entry, include_logs, crash_id
                )
        if crash:
            feedback["crash"] = crash
        if include_logs:
            feedback["logs"] = {"panel": panel_logs, "ha": self._ha_logs()}
        payload = {
            **self._base("feedback", await self._version()),
            "feedback": feedback,
        }
        return await self.async_send(payload)

    async def _feedback_pull(
        self, entry: LumioConfigEntry, logs: bool, crash_id: str | None
    ) -> tuple[list[str], dict[str, Any] | None]:
        """One read for this Send only; nothing is acknowledged or stored."""
        client = entry.runtime_data.client
        if CAP_ANALYTICS not in cast(protocol.Hello, client.hello).caps:
            return [], None
        args: dict[str, Any] = {"after_seq": 0, "logs": logs}
        if crash_id:
            args["crash_id"] = crash_id
        try:
            result = await client.command("analytics_pull", args)
            records, _, _, lines = protocol.parse_analytics_pull(result)
        except LinkCommandError, protocol.ProtocolError:
            return [], None
        crash = next(
            (
                {"day": r["day"], **r["data"]}
                for r in records
                if r["type"] == "crash" and r["data"].get("crash_id") == crash_id
            ),
            None,
        )
        return (lines if logs else []), crash

    async def async_delete(
        self, entries: list[LumioConfigEntry], everything: bool
    ) -> None:
        """Wipe panels' data here and on the panel; `everything` also asks the
        server to delete this install and starts a new identity."""
        for entry in entries:
            # unique_id is the Link device id; callers pass only entries with one.
            self.wipe_local(cast(str, entry.unique_id))
            runtime = getattr(entry, "runtime_data", None)
            client = runtime.client if runtime else None
            if client and client.hello and CAP_ANALYTICS in client.hello.caps:
                with contextlib.suppress(LinkCommandError):
                    await client.command("analytics_wipe", {})
        if not everything:
            return
        old = self.data["identity"]
        self.data["pending_deletes"].append(
            {"install_id": old["install_id"], "private_key": old["private_key"]}
        )
        self.data["identity"] = _new_identity()
        for key in ("days", "crashes", "seq"):
            self.data[key] = {}
        await self.hass.async_add_executor_job(self._remove_outbox, None)
        self._save()
        await self._retry_outbox()

    async def async_tick(self) -> None:
        """Hourly: daily upload at a random hour, outbox retry, retention, prompt."""
        now = _now()
        if now >= self.data.get("retry_at", 0):
            await self._retry_outbox()
            failed = bool(await self.hass.async_add_executor_job(self._outbox_files))
            step = min(self.data.get("backoff", 0), len(_BACKOFF) - 1) if failed else 0
            self.data["backoff"] = min(step + 1, len(_BACKOFF)) if failed else 0
            self.data["retry_at"] = now + _BACKOFF[step] if failed else 0
        if now >= self.data.get("next_daily", 0):
            self.data["next_daily"] = now + random.uniform(20, 28) * 3600
            bundles = self.analytics_bundles(await self._version())
            # Handed over once: what cannot be sent now waits in the outbox, and the
            # server adds up what it gets. Before the first await, so that a record
            # that comes in meanwhile is not lost.
            for device_id in self._bundle_devices():
                if self.allowed(device_id):
                    self.data["days"].pop(device_id, None)
                if self.allowed(device_id, CRASH):
                    self.data["crashes"].pop(device_id, None)
            for bundle in bundles:
                with contextlib.suppress(ValueError):  # a month of a hundred panels
                    await self.async_send(bundle)
            await self.async_prune()
            await self._prompt(await self._version())
        self._save()

    async def async_prune(self) -> None:
        """Keep at most 30 days and 5 MB, dropping the oldest first."""
        cutoff = (dt_util.utcnow() - timedelta(days=_RETENTION_DAYS)).date().isoformat()
        for days in self.data["days"].values():
            for day in [d for d in days if d < cutoff]:
                del days[day]
        for device_id, crashes in self.data["crashes"].items():
            self.data["crashes"][device_id] = [c for c in crashes if c["day"] >= cutoff]
        files = await self.hass.async_add_executor_job(
            self._prune_files, self._data_size()
        )
        while files + self._data_size() > _MAX_BYTES and any(
            self.data["days"].values()
        ):
            day, device_id = min(
                (day, device_id)
                for device_id, days in self.data["days"].items()
                for day in days
            )
            del self.data["days"][device_id][day]
        self._save()

    def _data_size(self) -> int:
        return len(json.dumps(self.data))

    def _prune_files(self, data_size: int) -> int:
        """Drop outbox files past retention, then the oldest while over the cap."""
        files = []
        for path in self._outbox_files():
            if path.stat().st_mtime < _now() - _RETENTION_DAYS * 86400:
                path.unlink(missing_ok=True)
            else:
                files.append(path)
        total = sum(path.stat().st_size for path in files)
        while files and total + data_size > _MAX_BYTES:
            path = files.pop(0)
            total -= path.stat().st_size
            path.unlink(missing_ok=True)
        return total

    async def _prompt(self, version: str) -> None:
        """Ask for feedback once per integration version, three days after it lands."""
        seen = self.data.setdefault("seen_version", {})
        if seen.get("version") != version:
            self.data["seen_version"] = {"version": version, "since": _now()}
            return
        if version in self.data["prompted"] or _now() - seen["since"] < _PROMPT_AFTER:
            return
        lang = "vi" if (self.hass.config.language or "").startswith("vi") else "en"
        title, message = FEEDBACK_PROMPTS[lang]
        persistent_notification.async_create(
            self.hass,
            message.format(version=version),
            title.format(version=version),
            f"lumio_feedback_{version}",
        )
        self.data["prompted"] = [*self.data["prompted"], version][-10:]

    # --- per-entry wiring -------------------------------------------------------
    @callback
    def problem(
        self, entry: ConfigEntry, device_id: str, kind: str, crash_id: str | None = None
    ) -> None:
        """A fixable repair inviting the user to send a report, ≤1 per panel/day."""
        if _now() - self.data["problems"].get(device_id, 0) < _PROBLEM_EVERY:
            return
        self.data["problems"][device_id] = _now()
        self._save()
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            f"panel_problem_{entry.entry_id}",
            is_fixable=True,
            is_persistent=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="panel_problem_feedback",
            translation_placeholders={"name": entry.title, "problem": kind},
            data={"entry_id": entry.entry_id, "kind": kind, "crash_id": crash_id},
        )

    @callback
    def attach(self, entry: LumioConfigEntry) -> None:
        """Mirror consent from state, pull when allowed, watch long outages."""
        hass = self.hass
        coordinator = entry.runtime_data.coordinator
        device_id = cast(str, entry.runtime_data.client.device_id)
        offline: dict[str, Any] = {"cancel": None, "online": False}

        def pull() -> None:
            entry.async_create_background_task(
                hass, self.async_pull(entry), f"Lumio analytics {device_id}"
            )

        @callback
        def changed() -> None:
            # Shape checked by valid_analytics_state before use.
            state = cast(dict[str, Any], (coordinator.data or {}).get("analytics"))
            online = coordinator.available
            if online and protocol.valid_analytics_state(state):
                self.sync_state(device_id, state)
                if self.any_allowed(device_id) and (
                    state.get("pending", 0) > 0 or not offline["online"]
                ):
                    pull()
            if online:
                clear_offline()
            if online and offline["cancel"]:
                offline["cancel"]()
                offline["cancel"] = None
            elif not online and offline["online"] and not offline["cancel"]:
                offline["cancel"] = async_call_later(hass, _OFFLINE_PROBLEM, gone)
            offline["online"] = online

        @callback
        def clear_offline() -> None:
            # Back online (also after a reload, e.g. a ROM flash): drop the old hint.
            issue_id = f"panel_problem_{entry.entry_id}"
            issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id)
            if issue is not None and (issue.data or {}).get("kind") == "offline":
                ir.async_delete_issue(hass, DOMAIN, issue_id)

        @callback
        def gone(_now: datetime) -> None:
            offline["cancel"] = None
            self.problem(entry, device_id, "offline")

        async def tick(_now: datetime) -> None:
            await self.async_pull(entry)
            await self.async_tick()

        def stop() -> None:
            if offline["cancel"]:
                offline["cancel"]()

        changed()
        entry.async_on_unload(coordinator.async_add_listener(changed))
        entry.async_on_unload(async_track_time_interval(hass, tick, timedelta(hours=1)))
        entry.async_on_unload(stop)


async def async_setup(hass: HomeAssistant) -> Analytics:
    analytics = Analytics(hass)
    await analytics.async_load()
    hass.data[DATA_KEY] = analytics
    websocket_api.async_register_command(hass, websocket_export)
    return analytics


@websocket_command({vol.Required("type"): f"{DOMAIN}/feedback_export"})
@require_admin
@async_response
async def websocket_export(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Channel C: hand the outbox to the browser to save and send by hand."""
    analytics: Analytics = hass.data[DATA_KEY]

    files = await hass.async_add_executor_job(analytics.export_outbox)
    connection.send_result(msg["id"], {"files": files})
