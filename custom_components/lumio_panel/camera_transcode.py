# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""One ffmpeg per camera, shared by every panel that watches it (C-029).

No Home Assistant import: the view and the policy live in camera_stream.py.
A command line and an ffmpeg message can hold the camera's password, so neither is
ever logged or put in an exception.
"""

from __future__ import annotations

import asyncio
import logging
import os
import re
import shutil
from collections.abc import Callable, Coroutine, Mapping
from contextlib import suppress
from typing import Any

_LOGGER = logging.getLogger(__name__)
DEFAULT_LIMIT = 2
MAX_LIMIT = 8
MAX_LOAD = 0.8  # 1-minute load average per core above which no new ffmpeg starts
FRAME_TIMEOUT = 10  # seconds without a frame: ffmpeg or the camera hangs
LINGER = 3  # seconds an unwatched ffmpeg waits for a panel that comes back
MAX_FRAME = 512 * 1024  # what the panel accepts
MIN_GAP = 0.15  # seconds between two frames to a panel; at 5 fps they come every 0.2
_NICE = shutil.which("nice")
_TRANSPORTS = ("tcp", "udp", "udp_multicast", "http")
# Only the network: a source must never make ffmpeg read files of this computer.
_SOURCE = re.compile(r"(rtsps?|rtmps?|https?|srt|udp|rtp)://", re.IGNORECASE)
# The same for whatever the source points to (playlists), plus what those open inside.
_PROTOCOLS = (
    "rtsp,rtsps,rtmp,rtmps,http,https,httpproxy,srt,udp,rtp,srtp,tcp,tls,crypto"
)
_FILTER = (
    "fps=5,scale=w='min(960,iw)':h='min(540,ih)'"
    ":force_original_aspect_ratio=decrease:force_divisible_by=2"
)


class Busy(Exception):
    """No room for one more ffmpeg."""


class UnsupportedSource(Exception):
    """Not an address on the network; the address itself is never in the text."""


def load_per_core() -> float | None:
    """The host's 1-minute load average per core; None where it cannot be read."""
    try:
        load = os.getloadavg()[0]
    except AttributeError, OSError:
        return None
    cores = os.cpu_count()
    return load / cores if cores else None


def command(binary: str, source: str, options: Mapping[str, Any]) -> list[str]:
    """Ffmpeg arguments: any stream in, 960x540 MJPEG at 5 fps out."""
    if not _SOURCE.match(source):
        raise UnsupportedSource
    transport: list[str] = []
    if source.lower().startswith(("rtsp://", "rtsps://")):
        wanted = options.get("rtsp_transport")
        transport = ["-rtsp_transport", wanted if wanted in _TRANSPORTS else "tcp"]
        # The time in the stream jumps when go2rtc or Frigate reconnects to a camera,
        # and the fps filter then repeats one picture at full speed to fill the gap.
        transport += ["-use_wallclock_as_timestamps", "1"]
    return [
        *([_NICE, "-n", "19"] if _NICE else []),
        *(binary, "-nostdin", "-loglevel", "quiet", "-threads", "2"),
        # No "-fflags nobuffer": it drops what ffmpeg reads to recognise the stream, so
        # the first picture has to wait for the next key frame, or never comes.
        *("-protocol_whitelist", _PROTOCOLS),
        *(*transport, "-i", source, "-map", "0:v:0", "-vf", _FILTER),
        *("-c:v", "mjpeg", "-pix_fmt", "yuvj420p", "-q:v", "6", "-threads", "2"),
        # Without a flush the end of each picture waits for the next one.
        *("-flush_packets", "1", "-f", "mpjpeg", "-"),
    ]


async def read_frame(stream: asyncio.StreamReader) -> bytes:
    """Next JPEG of an ffmpeg `mpjpeg` output."""
    size = 0
    while line := await stream.readline():
        name, _, value = line.partition(b":")
        if name.lower() == b"content-length":
            size = int(value)
            if not 0 < size <= MAX_FRAME:
                raise ValueError("frame size")
        elif size and not line.strip():
            return await stream.readexactly(size)
    raise EOFError


class Transcode:
    """One running ffmpeg and its newest frame."""

    def __init__(self) -> None:
        self.viewers: set[Viewer] = set()
        self.frame = b""
        self.count = 0
        self.ended = False
        self.changed = asyncio.Event()
        self.task: asyncio.Task[None] | None = None
        self.linger: asyncio.TimerHandle | None = None

    def wake(self) -> None:
        self.changed.set()
        self.changed = asyncio.Event()


class Viewer:
    """One panel watching; it gets the newest frame and skips what it was slow for."""

    def __init__(self, pool: Pool, transcode: Transcode, user: str) -> None:
        self._pool = pool
        self._transcode = transcode
        self._seen = 0
        self._due = 0.0
        self.user = user
        self.closed = False

    async def next(self) -> bytes | None:
        """The next frame; None once the video ended or this viewer was closed."""
        transcode = self._transcode
        loop = asyncio.get_running_loop()
        while not (self.closed or transcode.ended):
            if transcode.count != self._seen:
                if (early := self._due - loop.time()) > 0:
                    await asyncio.sleep(early)  # a rush: only its newest frame goes out
                    continue
                self._seen = transcode.count
                self._due = loop.time() + MIN_GAP
                return transcode.frame
            await transcode.changed.wait()
        return None

    def close(self) -> None:
        if not self.closed:
            self.closed = True
            self._pool.leave(self, self._transcode)


class Pool:
    """Every ffmpeg of this Home Assistant. Event loop only."""

    def __init__(
        self,
        spawn: Callable[[Coroutine[Any, Any, None]], asyncio.Task[None]],
        limit: int = DEFAULT_LIMIT,
    ) -> None:
        self.limit = limit
        self._spawn = spawn
        self._running: dict[str, Transcode] = {}
        self._viewers: dict[str, Viewer] = {}
        self._turns: dict[str, int] = {}

    def set_limit(self, limit: int) -> None:
        """Holds at once: ends what is too much, unwatched first, then the newest."""
        self.limit = limit
        newest = list(reversed(self._running.items()))
        newest.sort(key=lambda video: bool(video[1].viewers))
        for key, transcode in newest[: max(0, len(newest) - limit)]:
            for viewer in list(transcode.viewers):
                viewer.close()  # the panel is told to ask again, not that it is broken
            self._stop(key, transcode)

    def enter(self, user: str) -> int:
        """A request of this user begins; the number tells it from a later one."""
        turn = self._turns[user] = self._turns.get(user, 0) + 1
        return turn

    def latest(self, user: str, turn: int) -> bool:
        """False once the user has asked for another camera meanwhile."""
        return self._turns.get(user) == turn

    def open(self, key: str, user: str, cmd: list[str]) -> Viewer:
        """Join the video of `key` or start it; a user's earlier video is closed."""
        if earlier := self._viewers.get(user):
            earlier.close()
        transcode = self._running.get(key)
        if transcode is None:
            self._make_room()
            transcode = self._running[key] = Transcode()
            transcode.task = self._spawn(self._run(key, transcode, cmd))
        if transcode.linger:
            transcode.linger.cancel()
            transcode.linger = None
        viewer = self._viewers[user] = Viewer(self, transcode, user)
        transcode.viewers.add(viewer)
        return viewer

    def _make_room(self) -> None:
        for key, transcode in list(self._running.items()):
            if len(self._running) < self.limit:
                break
            if not transcode.viewers:
                self._stop(key, transcode)
        if len(self._running) >= self.limit:
            raise Busy
        # Only a new ffmpeg is refused; a busy moment never cuts a running one.
        load = load_per_core()
        if load is not None and load > MAX_LOAD:
            raise Busy

    def leave(self, viewer: Viewer, transcode: Transcode) -> None:
        """Called by Viewer.close."""
        if self._viewers.get(viewer.user) is viewer:
            del self._viewers[viewer.user]
        transcode.viewers.discard(viewer)
        transcode.wake()
        if transcode.viewers or transcode.ended:
            return
        for key, running in self._running.items():
            if running is transcode:
                transcode.linger = asyncio.get_running_loop().call_later(
                    LINGER, self._stop, key, transcode
                )

    def _stop(self, key: str, transcode: Transcode) -> None:
        if self._running.get(key) is transcode:
            del self._running[key]
        if transcode.linger:
            transcode.linger.cancel()
            transcode.linger = None
        if transcode.task:
            transcode.task.cancel()

    def drop(self, user: str) -> None:
        """This panel is gone: end its video now, without waiting for its return."""
        self.enter(user)  # a request still waiting for the camera must not start one
        if viewer := self._viewers.get(user):
            viewer.close()
        for key, transcode in list(self._running.items()):
            if not transcode.viewers:
                self._stop(key, transcode)

    async def shutdown(self) -> None:
        """End every ffmpeg and wait until the processes are gone."""
        running = dict(self._running)
        for key, transcode in running.items():
            self._stop(key, transcode)
        await asyncio.gather(
            *(t.task for t in running.values() if t.task), return_exceptions=True
        )

    async def _run(self, key: str, transcode: Transcode, cmd: list[str]) -> None:
        process = None
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
            )
            assert process.stdout is not None
            while True:
                async with asyncio.timeout(FRAME_TIMEOUT):
                    transcode.frame = await read_frame(process.stdout)
                transcode.count += 1
                transcode.wake()
        except (OSError, EOFError, ValueError, TimeoutError) as err:
            _LOGGER.debug("Camera video ended: %s", type(err).__name__)
        finally:
            transcode.ended = True
            if self._running.get(key) is transcode:
                del self._running[key]
            transcode.wake()
            if process:
                with suppress(ProcessLookupError):
                    process.kill()
                await process.wait()
