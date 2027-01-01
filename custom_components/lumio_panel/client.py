# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Async Lumio Link v1 client. Each socket has its own challenge and counters."""

import asyncio
import base64
import hmac
import json
import logging
import random
import re
import secrets
import time
from collections.abc import Callable
from contextlib import suppress
from http import HTTPStatus
from typing import Any, cast

import aiohttp
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from yarl import URL

from . import protocol
from .const import BACKOFF, COMMAND_TIMEOUT, PING_INTERVAL, PONG_TIMEOUT

FRAME_LIMIT = 64 * 1024  # a panel closes the Link at a longer one
_MAX_INCOMING_FRAME = 512 * 1024
_WS_CLOCK_SKEW = 30
_KEY_BYTES = 32
_PAIR_ERRORS = ("invalid_code", "too_many_attempts", "pairing_closed")
_LOGGER = logging.getLogger(__name__)


class LinkConnectionError(Exception):
    """A socket, identity or protocol error."""


class FingerprintMismatch(LinkConnectionError):
    """The peer did not present the pinned certificate."""


class LinkAuthError(Exception):
    """The peer failed authentication."""


class LinkPairError(Exception):
    """A pairing attempt needs user intervention."""


class LinkCommandError(Exception):
    """A panel command failed."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _decode(value: object) -> bytes:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise ValueError("invalid_encoding")
    raw = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    if _encode(raw) != value:
        raise ValueError("invalid_encoding")
    return raw


def _key(token: object) -> bytes:
    try:
        raw = _decode(token)
    except ValueError:
        raise LinkAuthError("invalid_auth") from None
    if len(raw) != _KEY_BYTES:
        raise LinkAuthError("invalid_auth")
    return raw


class _SignedFrames:
    """HS256 framing used by the pre-provisioned LAN transport."""

    header = _encode(b'{"alg":"HS256"}')

    def __init__(self, token: str | None) -> None:
        self.key = _key(token)
        self.client_nonce = secrets.token_urlsafe(16)
        self.nonce: str | None = None
        self.sent = self.received = 0

    def _signature(self, payload: str) -> str:
        return _encode(
            hmac.digest(self.key, f"{self.header}.{payload}".encode("ascii"), "sha256")
        )

    def wrap(self, msg: dict[str, Any]) -> dict[str, str]:
        cmd = msg.get("cmd", "")
        field = {
            "set_pin": "pin",
            "set_wifi": "password",
            "ha_credentials": "token",
        }.get(cmd)
        if field and field in msg["args"]:
            salt = _decode(self.client_nonce) + _decode(self.nonce)
            key = HKDF(hashes.SHA256(), 32, salt, b"Lumio Link v1 control").derive(
                self.key
            )
            nonce = (self.sent + 1).to_bytes(12, "big")
            encrypted = AESGCM(key).encrypt(
                nonce, msg["args"][field].encode(), f"{cmd}.{field}".encode("ascii")
            )
            args = {
                **msg["args"],
                field: {"nonce": _encode(nonce), "ciphertext": _encode(encrypted)},
            }
            msg = {**msg, "args": args}
        claims = {
            "from": "client",
            "client_nonce": self.client_nonce,
            "nonce": self.nonce,
            "seq": self.sent + 1,
            "iat": int(time.time()),
            "message": msg,
        }
        payload = _encode(json.dumps(claims, separators=(",", ":")).encode())
        return {
            "protected": self.header,
            "payload": payload,
            "signature": self._signature(payload),
        }

    def unwrap(self, frame: dict[str, Any]) -> dict[str, Any]:
        if (
            set(frame) != {"protected", "payload", "signature"}
            or frame["protected"] != self.header
        ):
            raise LinkAuthError("invalid_auth")
        payload, sig = frame["payload"], frame["signature"]
        raw = _decode(payload)
        if not (
            isinstance(sig, str)
            and sig.isascii()
            and hmac.compare_digest(self._signature(payload), sig)
        ):
            raise LinkAuthError("invalid_auth")
        claims = json.loads(raw.decode("utf-8"))
        if not isinstance(claims, dict):
            raise LinkAuthError("invalid_auth")
        msg = claims.get("message")
        nonce = claims.get("nonce")
        if not (
            claims.get("from") == "panel"
            and claims.get("client_nonce") == self.client_nonce
            and isinstance(msg, dict)
            and nonce is not None
            and nonce == (msg.get("nonce") if self.nonce is None else self.nonce)
            and type(claims.get("seq")) is int
            and claims["seq"] == self.received + 1
            and type(claims.get("iat")) is int
            and abs(int(time.time()) - claims["iat"]) <= _WS_CLOCK_SKEW
        ):
            raise LinkAuthError("invalid_auth")
        self.received += 1
        self.nonce = nonce
        return msg


class _Socket:
    def __init__(
        self, ws: aiohttp.ClientWebSocketResponse, signed: _SignedFrames | None
    ) -> None:
        self.ws = ws
        self.signed = signed

    async def receive(self) -> dict[str, Any]:
        frame = await self.ws.receive()
        if frame.type != aiohttp.WSMsgType.TEXT:
            raise LinkConnectionError("cannot_connect")
        try:
            msg = json.loads(frame.data)
            if not isinstance(msg, dict):
                raise ValueError("invalid_frame")
            return self.signed.unwrap(msg) if self.signed else msg
        except ValueError, RecursionError, LinkAuthError:
            if self.signed:
                await self.ws.close(code=aiohttp.WSCloseCode.POLICY_VIOLATION)
                raise LinkAuthError("invalid_auth") from None
            raise LinkConnectionError("cannot_connect") from None

    def frame(self, msg: dict[str, Any]) -> str:
        envelope = self.signed.wrap(msg) if self.signed else msg
        return json.dumps(envelope, separators=(",", ":"))  # emits ASCII

    async def send(self, msg: dict[str, Any]) -> None:
        frame = self.frame(msg)
        if len(frame) > FRAME_LIMIT:
            raise LinkCommandError("frame_too_large")
        if self.signed:
            self.signed.sent += 1
        await self.ws.send_str(frame)


_IO_ERRORS = (aiohttp.ClientError, OSError, TimeoutError, ValueError, RecursionError)


def _handshake_error(
    status: int, *, signed: bool
) -> LinkAuthError | LinkConnectionError:
    """A panel with a revoked WS key refuses the upgrade before sending hello."""
    if signed and status == HTTPStatus.FORBIDDEN:
        return LinkAuthError("invalid_auth")
    return LinkConnectionError("cannot_connect")


class LumioLinkClient:
    """One authenticated panel with a single reader for commands and push data."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        port: int,
        fingerprint: str | None,
        *,
        tls: bool = True,
    ) -> None:
        if not tls and fingerprint is not None:
            raise FingerprintMismatch("cannot_connect")
        self.session = session
        self.url = URL.build(
            scheme="wss" if tls else "ws", host=host, port=port, path="/link"
        )
        self.tls = tls
        self.fingerprint = fingerprint
        self.device_id: str | None = None
        self.client_name = "Home Assistant"
        self.hello: protocol.Hello | None = None
        self.on_state: Callable[[dict[str, Any]], None] | None = None
        self.on_event: Callable[[str, dict[str, Any]], None] | None = None
        self.on_connection: Callable[[bool], None] | None = None
        self.on_auth_error: Callable[[], None] | None = None
        self.on_wrong_device: Callable[[], None] | None = None
        self._socket: _Socket | None = None
        self._task: asyncio.Task[None] | None = None
        self._state: dict[str, Any] = {}
        self.update_state_revision = 0
        self._pending: dict[
            int, tuple[asyncio.Future[Any], Callable[[int], None] | None]
        ] = {}
        self._sequence = 0

    @property
    def peer_host(self) -> str | None:
        """Current authenticated Link peer, including entries configured by DNS."""
        if self._socket is None:
            return None
        peer = self._socket.ws.get_extra_info("peername")
        return peer[0] if peer else None

    async def _open(self, token: str | None = None) -> _Socket:
        signed = None if self.tls else _SignedFrames(token)
        headers = {"X-Lumio-Nonce": signed.client_nonce} if signed else {}
        ws: aiohttp.ClientWebSocketResponse | None = None
        try:
            async with asyncio.timeout(COMMAND_TIMEOUT):
                ws = await self.session.ws_connect(
                    self.url,
                    ssl=False,
                    headers=headers,
                    max_msg_size=_MAX_INCOMING_FRAME,
                    timeout=aiohttp.ClientWSTimeout(ws_close=2),
                )
                # Read the certificate from the very socket carrying the proof/token.
                # A redirect to plain WS cannot supply a peer certificate.
                fp = None
                if self.tls:
                    peer = ws.get_extra_info("ssl_object")
                    if peer is None:
                        raise FingerprintMismatch("cannot_connect")
                    fp = protocol.fingerprint(peer.getpeercert(binary_form=True))
                socket = _Socket(ws, signed)
                # The hello comes first and proves nothing, so another id only means
                # that the address belongs to another panel now: nothing was sent to
                # it, and the right one may come back. The same id with another
                # certificate needs a new pairing.
                hello = protocol.parse_hello(await socket.receive())
                if self.device_id is not None and hello.id != self.device_id:
                    raise LinkConnectionError("wrong_device")
                if self.fingerprint is not None and self.fingerprint != fp:
                    raise FingerprintMismatch("cannot_connect")
                self.hello = hello
                self.device_id = hello.id
                self.fingerprint = fp
                ws = None  # Ownership transferred to the caller.
                return socket
        except protocol.ProtocolError as err:
            raise LinkConnectionError(str(err)) from None
        except aiohttp.WSServerHandshakeError as err:
            raise _handshake_error(err.status, signed=signed is not None) from None
        except _IO_ERRORS:
            raise LinkConnectionError("cannot_connect") from None
        finally:
            if ws is not None:
                await ws.close()

    async def probe(self) -> tuple[protocol.Hello, str | None]:
        """Learn the identity and pin from the opening WSS handshake."""
        socket = await self._open()
        await socket.ws.close()
        assert self.hello is not None  # _open() sets it on success.
        return self.hello, self.fingerprint

    async def pair(self, code: str, *, secret_kind: str = "code") -> str:
        """Exchange a WSS proof bound to this connection's nonce and certificate."""
        if not self.tls:
            raise LinkPairError("pairing_closed")
        socket = await self._open()
        assert self.hello is not None  # _open() sets it on success.
        try:
            proof = protocol.pair_proof(
                code, self.hello.nonce, self.fingerprint, secret_kind=secret_kind
            )
            async with asyncio.timeout(COMMAND_TIMEOUT):
                await socket.send(
                    {
                        "type": "pair",
                        "proof": proof,
                        "client": self.client_name,
                        "secret_kind": secret_kind,
                    }
                )
                reply = await socket.receive()
            if reply.get("type") == "error" and reply.get("code") in _PAIR_ERRORS:
                raise LinkPairError(reply["code"])
            if reply.get("type") != "paired":
                raise LinkConnectionError("cannot_connect")
            token = reply.get("token")
            _key(token)  # Validates that the token is a 32-byte base64url str.
            return cast(str, token)
        except protocol.ProtocolError as err:
            raise LinkPairError(str(err)) from None
        except _IO_ERRORS:
            raise LinkConnectionError("cannot_connect") from None
        finally:
            await socket.ws.close()

    async def _login(self, token: str) -> None:
        if self.tls and self.fingerprint is None:
            raise FingerprintMismatch("cannot_connect")
        socket = await self._open(token)
        try:
            async with asyncio.timeout(COMMAND_TIMEOUT):
                auth = {"type": "auth"}
                if self.tls:
                    auth["token"] = token
                await socket.send(auth)
                reply = await socket.receive()
                if reply.get("type") == "auth_invalid":
                    raise LinkAuthError("invalid_auth")
                if reply.get("type") != "auth_ok":
                    raise LinkConnectionError("cannot_connect")
                frame = await socket.receive()
                if frame.get("full") is not True:
                    raise LinkConnectionError("cannot_connect")
                try:
                    self._state = protocol.merge_state({}, frame)
                except protocol.ProtocolError:
                    # A newer or older panel must not lock HA out with one bad key.
                    if not isinstance(frame.get("data"), dict):
                        raise
                    data = protocol.valid_state_data(frame["data"])
                    _LOGGER.warning(
                        "Ignoring invalid panel state keys: %s",
                        sorted(frame["data"].keys() - data.keys()),
                    )
                    frame = {**frame, "data": data}
                    self._state = protocol.merge_state({}, frame)
            self._socket = socket
            if self.on_connection:
                self.on_connection(True)
            self._publish_state(frame)
        finally:
            if self._socket is not socket:
                await socket.ws.close()

    async def connect(self, token: str) -> None:
        """Wait for authenticated full state before starting the push loop."""
        await self.close()
        try:
            await self._login(token)
        except _IO_ERRORS:
            raise LinkConnectionError("cannot_connect") from None
        self._task = asyncio.create_task(self._run(token), name="Lumio Link")

    def _publish_state(self, frame: dict[str, Any]) -> None:
        # Count explicit OTA reports, including a repeated error on a retry.
        if "update_state" in frame["data"]:
            self.update_state_revision += 1
        if self.on_state:
            self.on_state(self._state)

    def _dispatch(self, msg: dict[str, Any]) -> None:
        kind = msg.get("type")
        if kind == "state":
            try:
                self._state = protocol.merge_state(self._state, msg)
            except protocol.ProtocolError:
                # Deltas stay atomic: drop the frame, keep the link.
                _LOGGER.warning("Ignoring invalid panel state update")
                return
            self._publish_state(msg)
        elif kind == "event" and self.on_event and isinstance(msg.get("data"), dict):
            if isinstance(msg.get("event"), str):
                self.on_event(msg["event"], msg["data"])
        elif kind == "result" and type(msg.get("id")) is int:
            pending = self._pending.get(msg["id"])
            if pending is None:
                return
            future, on_accepted = pending
            if not future.done():
                if msg.get("ok") is True:
                    if on_accepted is not None:
                        on_accepted(msg["id"])
                    payload = msg.get("data")
                    if payload is None:
                        extra = {
                            k: v
                            for k, v in msg.items()
                            if k not in ("type", "id", "ok", "error")
                        }
                        payload = extra or None
                    future.set_result(payload)
                else:
                    error = msg.get("error")
                    future.set_exception(
                        LinkCommandError(
                            error
                            if isinstance(error, str)
                            and re.fullmatch("[a-zA-Z0-9_]{1,40}", error)
                            else "command_failed"
                        )
                    )

    async def _listen(self) -> None:
        socket = self._socket
        assert socket is not None  # Only called after a successful _login().
        loop = asyncio.get_running_loop()
        deadline, awaiting_pong = loop.time() + PING_INTERVAL, False
        while True:
            if loop.time() >= deadline:
                if awaiting_pong:
                    raise LinkConnectionError("cannot_connect")
                async with asyncio.timeout(PONG_TIMEOUT):
                    await socket.send({"type": "ping"})
                deadline, awaiting_pong = loop.time() + PONG_TIMEOUT, True
            try:
                async with asyncio.timeout_at(deadline):
                    msg = await socket.receive()
            except TimeoutError:
                continue
            if msg.get("type") == "ping":
                async with asyncio.timeout(PONG_TIMEOUT):
                    await socket.send({"type": "pong"})
            elif msg.get("type") == "pong" and awaiting_pong:
                deadline, awaiting_pong = loop.time() + PING_INTERVAL, False
            else:
                self._dispatch(msg)

    async def _disconnect(self) -> None:
        socket, self._socket = self._socket, None
        if socket is not None:
            for future, _ in self._pending.values():
                if not future.done():
                    future.set_exception(LinkCommandError("disconnected"))
            if self.on_connection:
                self.on_connection(False)
            await socket.ws.close()

    async def _run(self, token: str) -> None:
        attempt = 0
        while True:
            try:
                if self._socket is None:
                    # Jitter: many panels must not reconnect in lockstep.
                    delay = BACKOFF[min(attempt, len(BACKOFF) - 1)]
                    await asyncio.sleep(delay * random.uniform(0.8, 1.2))
                    attempt += 1
                    await self._login(token)
                    attempt = 0
                await self._listen()
            except FingerprintMismatch, LinkAuthError:
                if self.on_auth_error:
                    self.on_auth_error()
                return
            except LinkConnectionError as err:
                if str(err) == "wrong_device" and self.on_wrong_device:
                    self.on_wrong_device()
            except _IO_ERRORS:
                pass
            except Exception:
                # A failing listener must not leave the link dead until reload.
                _LOGGER.exception("Unexpected Lumio Link error, reconnecting")
            finally:
                await self._disconnect()

    def frame_size(self, cmd: str, args: dict[str, Any]) -> int:
        """Bytes this command takes on the present connection, 0 without one."""
        msg = {"type": "command", "id": self._sequence + 1, "cmd": cmd, "args": args}
        return len(self._socket.frame(msg)) if self._socket else 0

    async def command(
        self,
        cmd: str,
        args: dict[str, Any],
        *,
        on_accepted: Callable[[int], None] | None = None,
    ) -> Any:
        socket = self._socket
        if socket is None:
            raise LinkCommandError("disconnected")
        self._sequence += 1
        number = self._sequence
        try:
            assert self.hello is not None  # Set before any socket exists.
            if cmd in protocol.CONTROL_COMMANDS and cmd not in self.hello.caps:
                raise LinkCommandError("unsupported")
            if cmd in protocol.PACK_COMMANDS and (
                protocol.CAP_PACKS not in self.hello.caps
            ):
                raise LinkCommandError("unsupported")
            msg = protocol.command(number, cmd, args, state=self._state)
        except protocol.ProtocolError as err:
            raise LinkCommandError(str(err)) from None
        future: asyncio.Future[Any] = asyncio.get_running_loop().create_future()
        self._pending[number] = (future, on_accepted)
        try:
            async with asyncio.timeout(COMMAND_TIMEOUT):
                await socket.send(msg)
                return await future
        except TimeoutError:
            raise LinkCommandError("timeout") from None
        except aiohttp.ClientError, OSError:
            raise LinkCommandError("disconnected") from None
        except TypeError, ValueError, RecursionError:
            raise LinkCommandError("invalid_args") from None
        finally:
            self._pending.pop(number)
            if not future.done():
                future.cancel()
            elif not future.cancelled():
                future.exception()

    async def close(self) -> None:
        if self._task is not None:
            self._task.cancel()
            with suppress(asyncio.CancelledError):
                await self._task
            self._task = None
        await self._disconnect()
