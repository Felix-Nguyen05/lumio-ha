# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Talk to one Tuya device over the home network: protocols 3.3, 3.4 and 3.5 (C-067).

Nothing here knows Home Assistant or the Tuya cloud. A device needs its address, its id
and its 16 character local key. One link is one TCP connection, kept open; a hub carries
all its sub-devices on that one connection, told apart by `cid`.
"""

import asyncio
import binascii
import contextlib
import hashlib
import hmac
import json
import logging
import os
import struct
import time
from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_LOGGER = logging.getLogger(__name__)

PORT = 6668
VERSIONS = ("3.3", "3.4", "3.5")
NEG_START, NEG_RESP, NEG_FINISH = 3, 4, 5
CONTROL, STATUS, HEART_BEAT, DP_QUERY = 7, 8, 9, 10
CONTROL_NEW, DP_QUERY_NEW, EXTRA = 13, 16, 0x40
# These go out without the "3.x" header in front of the JSON.
_BARE = {NEG_START, NEG_RESP, NEG_FINISH, HEART_BEAT, DP_QUERY, DP_QUERY_NEW, EXTRA}
_OLD, _OLD_END = b"\x00\x00\x55\xaa", b"\x00\x00\xaa\x55"
_NEW, _NEW_END = b"\x00\x00\x66\x99", b"\x00\x00\x99\x66"
_MAX_FRAME = 64 * 1024
_BLOCK = 16
_RETCODE = 4
_HEADER = 15  # "3.x" and twelve zeros

TIMEOUT = 5.0
BEAT = 10.0  # devices hang up after about half a minute of silence
GAP = 0.15  # between two commands; some devices restart when flooded
PROOF = 15.0  # a device that says nothing we can read by then has another key
BACKOFF = (1, 2, 5, 10, 30, 60)
SILENT = 5  # connections in a row without a word before the owner is told


class TuyaError(Exception):
    """The device could not be reached, or said no."""


class WrongKey(TuyaError):
    """The device answered, but not to this key: it was paired again."""


@dataclass(frozen=True, slots=True)
class Frame:
    cmd: int
    seq: int
    body: bytes  # clear text, without return code


def _ecb(key: bytes, data: bytes, *, encrypt: bool, pad: bool = True) -> bytes:
    cipher = Cipher(algorithms.AES(key), modes.ECB())  # noqa: S305 -- the device's format
    if encrypt:
        if pad:
            fill = _BLOCK - len(data) % _BLOCK
            data += bytes([fill]) * fill
        sealer = cipher.encryptor()
        return sealer.update(data) + sealer.finalize()
    if len(data) % _BLOCK:
        raise WrongKey("the answer is not whole blocks")
    opener = cipher.decryptor()
    clear = opener.update(data) + opener.finalize()
    if not pad or not clear:
        return clear
    fill = clear[-1]
    if not 1 <= fill <= _BLOCK or clear[-fill:] != bytes([fill]) * fill:
        raise WrongKey("the answer does not open with this key")
    return clear[:-fill]


class Codec:
    """Frames of one connection. `key` becomes the session key after the handshake."""

    def __init__(self, version: str, key: bytes) -> None:
        if version not in VERSIONS:
            raise TuyaError(f"protocol {version} is not supported")
        if len(key) != _BLOCK:
            raise WrongKey("a local key has 16 characters")
        self.version = version
        self.key = key
        self._head = version.encode() + bytes(12)
        self._buffer = bytearray()

    def encode(self, cmd: int, body: bytes, seq: int) -> bytes:
        headed = cmd not in _BARE
        if self.version == "3.5":
            clear = self._head + body if headed else body
            head = struct.pack(">HIII", 0, seq, cmd, len(clear) + 28)
            iv = os.urandom(12)
            sealed = AESGCM(self.key).encrypt(iv, clear, head)
            return _NEW + head + iv + sealed + _NEW_END
        if self.version == "3.4":
            clear = self._head + body if headed else body
            sealed = _ecb(self.key, clear, encrypt=True)
            data = struct.pack(">4sIII", _OLD, seq, cmd, len(sealed) + 36) + sealed
            return data + hmac.digest(self.key, data, "sha256") + _OLD_END
        sealed = _ecb(self.key, body, encrypt=True)
        if headed:
            sealed = self._head + sealed
        data = struct.pack(">4sIII", _OLD, seq, cmd, len(sealed) + 8) + sealed
        return data + struct.pack(">I", binascii.crc32(data)) + _OLD_END

    def feed(self, data: bytes) -> list[Frame]:
        """Every whole frame so far; the rest waits for the next piece."""
        self._buffer += data
        frames = []
        while (found := self._cut()) is not None:
            frames.append(found)
        return frames

    def _cut(self) -> Frame | None:
        buffer = self._buffer
        new = self.version == "3.5"
        start, size = (_NEW, 18) if new else (_OLD, 16)
        at = buffer.find(start)
        if at < 0:
            del buffer[:-3]  # the first bytes of a prefix may have arrived
            return None
        del buffer[:at]
        if len(buffer) < size:
            return None
        seq, cmd, length = struct.unpack_from(">III", buffer, 6 if new else 4)
        if length > _MAX_FRAME:
            raise TuyaError("the device sent a frame that makes no sense")
        whole = size + length + (4 if new else 0)
        if len(buffer) < whole:
            return None
        raw = bytes(buffer[:whole])
        del buffer[:whole]
        return Frame(cmd, seq, self._open_new(raw) if new else self._open_old(raw))

    def _open_new(self, raw: bytes) -> bytes:
        try:
            clear = AESGCM(self.key).decrypt(raw[18:30], raw[30:-4], raw[4:18])
        except (InvalidTag, ValueError) as err:
            raise WrongKey("the answer does not open with this key") from err
        # A return code stands in front of some answers.
        if len(clear) >= _RETCODE and clear[:3] == bytes(3):
            clear = clear[_RETCODE:]
        return self._bare(clear)

    def _open_old(self, raw: bytes) -> bytes:
        tail = 36 if self.version == "3.4" else 8
        body = raw[16:-tail]
        if self.version == "3.4":
            signed = hmac.digest(self.key, raw[:-tail], "sha256")
            if not hmac.compare_digest(signed, raw[-tail:-4]):
                raise WrongKey("the answer is not signed with this key")
        elif binascii.crc32(raw[:-tail]) != int.from_bytes(raw[-tail:-4]):
            raise TuyaError("the answer is damaged")
        # Sealed text is whole blocks, and the 3.3 header is 15 bytes, so the
        # length alone tells whether a 4 byte return code stands in front.
        if len(body) % _BLOCK in (3, _RETCODE) and body[:3] == bytes(3):
            body = body[_RETCODE:]
        if self.version == "3.3" and body.startswith(b"3.3"):
            body = body[_HEADER:]
        if not body:
            return b""
        if len(body) % _BLOCK:
            return body  # a plain complaint such as "json obj data unvalid"
        return self._bare(_ecb(self.key, body, encrypt=False))

    def _bare(self, clear: bytes) -> bytes:
        return clear[_HEADER:] if clear.startswith(self.version.encode()) else clear


def _spawn(job: Coroutine[Any, Any, None], name: str) -> asyncio.Task[None]:
    return asyncio.create_task(job, name=name)


class Link:
    """One device kept connected. All calls belong to the event loop."""

    def __init__(  # noqa: PLR0913 -- an address, an identity and three listeners
        self,
        host: str,
        device_id: str,
        key: str,
        version: str,
        *,
        on_values: Callable[[str | None, dict[str, Any]], None],
        on_online: Callable[[bool], None],
        on_silent: Callable[[], None] = lambda: None,
        cids: tuple[str, ...] = (),
        hub: bool = False,
        beat: float = BEAT,
        spawn: Callable[[Coroutine[Any, Any, None], str], asyncio.Task[None]] = _spawn,
    ) -> None:
        self.host, self.version, self.device_id = host, version, device_id
        self.cids, self.hub = cids, hub
        self._key = key.encode("latin-1", "replace")
        self._on_values, self._on_online = on_values, on_online
        self._on_silent = on_silent
        self._beat, self._spawn = beat, spawn
        self._codec: Codec | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._seq = 0
        self._opened = self._heard = 0.0
        self._lock = asyncio.Lock()
        self._task: asyncio.Task[None] | None = None
        self._wake = asyncio.Event()
        self._reached = True
        self._silent = 0
        self._query_by_control = False  # "device22": ids of 22 characters, mostly
        self._children: asyncio.Future[list[str]] | None = None
        self.online = False

    def start(self) -> None:
        if self._task is None:
            self._task = self._spawn(self._run(), f"Lumio Tuya {self.device_id}")

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
            self._task = None

    def seen(self, host: str, version: str) -> None:
        """The device called on the network, maybe from a new address (DHCP).

        Anyone at home can send such a call, so one that answers is left where it is.
        """
        if self.online:
            return
        moved = (host, version) != (self.host, self.version)
        self.host, self.version = host, version
        if moved and self._writer:
            self._writer.close()
        if moved or not self._reached:
            self._wake.set()

    async def set(self, values: dict[str, Any], cid: str | None = None) -> None:
        """Write data points, all in one message."""
        if not self.online:
            raise TuyaError("the device is not connected")
        now = int(time.time())
        if self.version == "3.3":
            body: dict[str, Any] = {"devId": cid or self.device_id, "dps": values}
            body |= {"uid": self.device_id, "t": str(now)}
            if cid:
                body |= {"cid": cid, "t": now}
            await self._send(CONTROL, body)
            return
        data: dict[str, Any] = {"dps": values}
        if cid:
            data |= {"cid": cid, "ctype": 0}
        await self._send(CONTROL_NEW, {"protocol": 5, "t": now, "data": data})

    async def query(self) -> None:
        for cid in self.cids or (None,):
            if self.version != "3.3":
                await self._send(DP_QUERY_NEW, {"cid": cid} if cid else {})
                continue
            body: dict[str, Any] = {"devId": cid or self.device_id}
            body |= {"uid": self.device_id, "t": str(int(time.time()))}
            if cid:
                body["cid"] = cid
            if self._query_by_control:
                await self._send(CONTROL_NEW, body | {"dps": {"1": None}})
            else:
                await self._send(DP_QUERY, body | {"gwId": self.device_id})

    async def children(self) -> list[str]:
        """Ask a hub which sub-devices it carries; Tuya's account does not say."""
        self._children = asyncio.get_running_loop().create_future()
        ask = {"reqType": "subdev_online_stat_query", "data": {"cids": []}}
        try:
            await self._send(EXTRA, ask)
            return await asyncio.wait_for(self._children, TIMEOUT)
        except TimeoutError as err:
            raise TuyaError("the hub does not name its devices") from err
        finally:
            self._children = None

    async def _send(self, cmd: int, body: dict[str, Any] | bytes) -> None:
        if isinstance(body, dict):
            body = json.dumps(body, separators=(",", ":")).encode()
        async with self._lock:
            if not (self._writer and self._codec):
                raise TuyaError("the device is not connected")
            self._seq += 1
            try:
                self._writer.write(self._codec.encode(cmd, body, self._seq))
                await asyncio.wait_for(self._writer.drain(), TIMEOUT)
            except OSError as err:  # includes a timeout
                raise TuyaError("the device stopped listening") from err
            if cmd in (CONTROL, CONTROL_NEW):
                await asyncio.sleep(GAP)

    async def _run(self) -> None:
        tries = 0
        while True:
            self._wake.clear()
            self._reached = worked = False
            try:
                reader = await self._connect()
                await self._listen(reader)
            except (TuyaError, OSError) as err:
                _LOGGER.debug("Tuya %s: %s", self.device_id, err or type(err).__name__)
            finally:
                worked = self.online
                self._hang_up()
            if worked:
                tries = self._silent = 0
            elif self._reached:
                self._silent += 1
                if self._silent == SILENT:
                    self._on_silent()
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(
                    self._wake.wait(), BACKOFF[min(tries, len(BACKOFF) - 1)]
                )
            tries += 1

    async def _connect(self) -> asyncio.StreamReader:
        codec = Codec(self.version, self._key)
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(self.host, PORT), TIMEOUT
        )
        self._reached = True
        self._codec, self._writer, self._seq = codec, writer, 0
        if self.version != "3.3":
            await self._shake_hands(reader, codec)
        self._opened = self._heard = time.monotonic()
        await self.query()
        return reader

    async def _shake_hands(self, reader: asyncio.StreamReader, codec: Codec) -> None:
        for _ in range(4):
            mine = os.urandom(16)
            await self._send(NEG_START, mine)
            frame = await asyncio.wait_for(self._one(reader, codec, NEG_RESP), TIMEOUT)
            theirs, proof = frame.body[:16], frame.body[16:48]
            wanted = hmac.digest(self._key, mine, "sha256")
            if len(theirs) < _BLOCK or not hmac.compare_digest(wanted, proof):
                raise WrongKey("the device does not know this key")
            mixed = bytes(a ^ b for a, b in zip(mine, theirs, strict=True))
            if self.version == "3.4":
                session = _ecb(self._key, mixed, encrypt=True, pad=False)
            else:
                session = AESGCM(self._key).encrypt(mine[:12], mixed, None)[:16]
            # A session key that starts with 0 is taken for an empty one.
            if session[0]:
                await self._send(NEG_FINISH, hmac.digest(self._key, theirs, "sha256"))
                codec.key = session
                return
        raise TuyaError("no session key after four tries")

    @staticmethod
    async def _one(reader: asyncio.StreamReader, codec: Codec, cmd: int) -> Frame:
        while data := await reader.read(4096):
            for frame in codec.feed(data):
                if frame.cmd == cmd:
                    return frame
        # A wrong key makes most devices close without a word.
        raise WrongKey("the device hung up during the handshake")

    async def _listen(self, reader: asyncio.StreamReader) -> None:
        assert self._codec
        while True:
            now = time.monotonic()
            if not self.online and now - self._opened > PROOF:
                raise WrongKey("the device says nothing this key can read")
            if now - self._heard > self._beat * 2.5:
                raise TuyaError("the device went quiet")
            try:
                data = await asyncio.wait_for(reader.read(4096), self._beat)
            except TimeoutError:
                beat = {"gwId": self.device_id, "devId": self.device_id}
                await self._send(HEART_BEAT, beat if self.version == "3.3" else {})
                continue
            if not data:
                raise TuyaError("the device closed the connection")
            self._heard = time.monotonic()
            for frame in self._codec.feed(data):
                await self._take(frame)

    async def _take(self, frame: Frame) -> None:
        if b"data unvalid" in frame.body and not self._query_by_control:
            self._query_by_control = True
            await self.query()
            return
        said: dict[str, Any] = {}
        if frame.body:
            with contextlib.suppress(ValueError):
                found = json.loads(frame.body)
                said = found if isinstance(found, dict) else {}
        data = said.get("data")
        inner: dict[str, Any] = data if isinstance(data, dict) else {}
        if frame.cmd == EXTRA and self._children and not self._children.done():
            named = [inner.get(which) for which in ("online", "offline")]
            cids = [str(c) for some in named if isinstance(some, list) for c in some]
            self._children.set_result(cids)
        # After a handshake the key is known to be right. 3.3 has none: there only an
        # answer that opens proves it, and a hub may have nothing of its own to say.
        if not self.online and (self.version != "3.3" or self.hub or said):
            self.online = True
            self._on_online(True)
        values = said.get("dps") or inner.get("dps")
        if frame.cmd in (STATUS, DP_QUERY, DP_QUERY_NEW, CONTROL_NEW) and isinstance(
            values, dict
        ):
            self._on_values(said.get("cid") or inner.get("cid"), values)

    def _hang_up(self) -> None:
        writer, self._writer, self._codec = self._writer, None, None
        if writer:
            writer.close()
        if self.online:
            self.online = False
            self._on_online(False)


UDP_KEY = hashlib.md5(b"yGAdlopoPVldABfn").digest()  # noqa: S324 -- published by Tuya
UDP_PORTS = (6666, 6667, 7000)


def read_broadcast(packet: bytes) -> dict[str, Any] | None:
    """What a device shouts on the network: ip, gwId, productKey, version."""
    if packet[:4] == _NEW:
        codec = Codec("3.5", UDP_KEY)
    elif packet[:4] == _OLD:
        codec = Codec("3.3", UDP_KEY)
    else:
        return None
    try:
        frames = codec.feed(packet)
        said = json.loads(frames[0].body.rstrip(b"\0")) if frames else None
    except TuyaError, ValueError:
        return None
    return said if isinstance(said, dict) and "gwId" in said else None


def ask_packet(my_ip: str) -> bytes:
    """Sent to port 7000: newer devices only speak up when asked."""
    body = json.dumps({"from": "app", "ip": my_ip}).encode()
    head = struct.pack(">HIII", 0, 0, 0x25, len(body) + 28)
    iv = os.urandom(12)
    return _NEW + head + iv + AESGCM(UDP_KEY).encrypt(iv, body, head) + _NEW_END
