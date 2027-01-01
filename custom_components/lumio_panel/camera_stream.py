# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Video of any Home Assistant camera for the paired panels (C-029).

Panel -> GET /api/lumio_panel/camera_stream/{entity_id} with its own token. A camera
that already sends MJPEG, or has no stream, is left to Home Assistant's own address.
"""

from __future__ import annotations

import asyncio
import logging
import re
import socket
from contextlib import suppress
from functools import partial
from typing import TYPE_CHECKING

from aiohttp import web
from homeassistant.auth import EVENT_USER_REMOVED
from homeassistant.auth.models import User
from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.components.camera import (
    Camera,
    CameraEntityFeature,
    StreamType,
    get_camera_from_entity_id,
)
from homeassistant.components.http.const import KEY_HASS_REFRESH_TOKEN_ID, KEY_HASS_USER
from homeassistant.components.mjpeg import MjpegCamera
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import EVENT_HOMEASSISTANT_STOP, STATE_UNAVAILABLE
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import (
    async_dispatcher_connect,
    async_dispatcher_send,
)
from homeassistant.helpers.http import KEY_HASS, HomeAssistantView
from homeassistant.helpers.storage import Store
from homeassistant.setup import async_setup_component
from homeassistant.util.hass_dict import HassKey

from .camera_transcode import (
    DEFAULT_LIMIT,
    Busy,
    Pool,
    UnsupportedSource,
    Viewer,
    command,
)
from .client import LinkCommandError
from .const import DOMAIN
from .entries import of_panel, panel_entries

if TYPE_CHECKING:
    from .coordinator import LumioConfigEntry

_LOGGER = logging.getLogger(__name__)
CAP_CAMERA_STREAM = "camera_stream"
CONF_LIMIT = "limit"
VERSION = 1
OPEN_TIMEOUT = 11  # the panel gives up after 12 s
WRITE_TIMEOUT = 10  # a panel that reads nothing any more
SILENCE = 10  # a panel that lost its power or network: nothing it was sent arrives
MAX_WATCH = 600  # after the last touch; the panel may hang and never leave
ANNOUNCE_AGAIN = (2, 10, 30)  # seconds after each try the panel did not confirm
_POOL: HassKey[Pool] = HassKey(f"{DOMAIN}_camera_stream")
_STORE_KEY = f"{DOMAIN}.camera_stream"
_SIGNAL = f"{DOMAIN}_camera_stream"  # video for the whole house was turned on or off
_BOUNDARY = "lumio"
_STATUS = {
    "denied": 403,
    "not_found": 404,
    "native": 409,  # use Home Assistant's own camera address
    "webrtc_only": 409,
    "off": 409,
    "idle": 409,  # nobody has touched the panel for MAX_WATCH
    "unavailable": 409,
    "no_video": 502,
    "busy": 503,
    "starting": 503,  # the panel is paired, its entry is loading: ask again
}
# Words that only name the size of a picture, from the lightest up.
_QUALITY = {
    **dict.fromkeys(("sub", "substream", "low", "sd", "fluent"), 0),
    **dict.fromkeys(("medium", "balanced"), 1),
    **dict.fromkeys(("main", "mainstream", "high", "hd", "clear"), 2),
}


class CameraStreamError(Exception):
    """No Lumio video; `code` tells the panel what to do instead."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _store(hass: HomeAssistant) -> Store[dict[str, int]]:
    return Store(hass, 1, _STORE_KEY)


async def async_setup(hass: HomeAssistant) -> None:
    """One pool for the whole house, whatever the number of panels."""
    stored = await _store(hass).async_load() or {}
    pool = hass.data[_POOL] = Pool(
        lambda run: hass.async_create_background_task(run, "Lumio camera video"),
        stored.get(CONF_LIMIT, DEFAULT_LIMIT),
    )

    async def stop(_event: Event) -> None:
        await pool.shutdown()

    @callback
    def removed(event: Event) -> None:
        pool.drop(event.data["user_id"])

    # Older versions of Home Assistant remove a user without revoking the tokens.
    hass.bus.async_listen(EVENT_USER_REMOVED, removed)
    hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, stop)
    hass.http.register_view(CameraStreamView)


@callback
def limit(hass: HomeAssistant) -> int:
    """How many cameras may be converted at once, all panels together."""
    return hass.data[_POOL].limit


async def async_set_limit(hass: HomeAssistant, value: int) -> None:
    """Applies at once, also to running videos; 0 leaves only pictures."""
    pool = hass.data[_POOL]
    before = pool.limit
    pool.set_limit(value)
    if bool(before) is not bool(value):
        async_dispatcher_send(hass, _SIGNAL)
    await _store(hass).async_save({CONF_LIMIT: value})


@callback
def attach(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """Tell a panel that can use it, on every connection; stop its video on unload."""
    coordinator = entry.runtime_data.coordinator
    client = entry.runtime_data.client
    online = False

    async def push() -> None:
        for wait in (*ANNOUNCE_AGAIN, None):
            args: dict[str, int | bool] = {"version": VERSION}
            if not limit(hass):  # as it is now, not as it was at the first try
                args["video"] = False  # not even the video a camera sends by itself
            try:
                await client.command(CAP_CAMERA_STREAM, args)
                return
            except LinkCommandError as err:
                _LOGGER.debug("Camera video not announced: %s", err)
            if wait is not None:
                await asyncio.sleep(wait)
            if not coordinator.available:
                return  # the next connection announces it

    @callback
    def announce() -> None:
        hello = client.hello
        if (
            coordinator.available
            and hello is not None
            and CAP_CAMERA_STREAM in hello.caps
        ):
            entry.async_create_background_task(hass, push(), "Lumio camera video")

    @callback
    def update() -> None:
        nonlocal online
        if not online:
            announce()
        if online and not coordinator.available:
            drop()
        online = coordinator.available

    @callback
    def drop() -> None:
        if user_id := entry.data.get("panel_user_id"):
            hass.data[_POOL].drop(user_id)

    update()
    entry.async_on_unload(coordinator.async_add_listener(update))
    entry.async_on_unload(async_dispatcher_connect(hass, _SIGNAL, announce))
    entry.async_on_unload(drop)


def _allow(hass: HomeAssistant, user: User, entity_id: str) -> None:
    """Only a paired panel's own account, and never another panel's camera (C-018)."""
    panel = next(
        (
            entry
            for entry in panel_entries(hass)
            if entry.data.get("panel_user_id") == user.id
        ),
        None,
    )
    if panel is None or not user.permissions.check_entity(entity_id, POLICY_READ):
        raise CameraStreamError("denied")
    camera = er.async_get(hass).async_get(entity_id)
    if (
        camera is not None
        and of_panel(camera)
        and camera.config_entry_id != panel.entry_id
    ):
        raise CameraStreamError("denied")
    if panel.state is not ConfigEntryState.LOADED:
        # Unloading it later ends its video, so none may start before it is loaded.
        raise CameraStreamError("denied" if panel.disabled_by else "starting")


def _quality(name: str | None) -> tuple[int, tuple[str, ...]] | None:
    """Picture size named in `name` and the other words; None without exactly one."""
    words = re.findall(r"[^\W_]+", (name or "").lower())
    sizes = [_QUALITY[word] for word in words if word in _QUALITY]
    if len(sizes) != 1:
        return None
    return sizes[0], tuple(word for word in words if word not in _QUALITY)


def lighter(hass: HomeAssistant, entity_id: str) -> str:
    """The smallest stream of the same picture that Home Assistant offers.

    Many integrations add one camera entity per stream to a device, named alike but
    for the size ("Clear" and "Fluent", "main" and "sub"). Two lenses are never mixed
    up: any other difference, or two streams of one size, keeps the camera asked for.
    """
    registry = er.async_get(hass)
    asked = registry.async_get(entity_id)
    if asked is None or asked.device_id is None:
        return entity_id
    streams = [
        entry
        for entry in er.async_entries_for_device(registry, asked.device_id)
        if entry.domain == "camera"
        and entry.platform == asked.platform
        and entry.config_entry_id == asked.config_entry_id
    ]
    for field in ("unique_id", "original_name"):
        named = {e.entity_id: _quality(getattr(e, field)) for e in streams}
        if (own := named[entity_id]) is None:
            continue
        same = {c: q[0] for c, q in named.items() if q is not None and q[1] == own[1]}
        if len(set(same.values())) != len(same):
            continue
        for camera in sorted(same, key=same.__getitem__):
            state = hass.states.get(camera)
            if camera == entity_id or (
                state is not None
                and state.state != STATE_UNAVAILABLE
                and state.attributes.get("supported_features", 0)
                & CameraEntityFeature.STREAM
            ):
                return camera
    return entity_id


def _camera(hass: HomeAssistant, entity_id: str) -> Camera:
    state = hass.states.get(entity_id)
    if state is None or state.domain != "camera":
        raise CameraStreamError("not_found")
    if state.state == STATE_UNAVAILABLE:
        raise CameraStreamError("unavailable")
    try:
        return get_camera_from_entity_id(hass, entity_id)
    except HomeAssistantError:  # it has a state, so it is switched off
        raise CameraStreamError("off") from None


def _watchable(hass: HomeAssistant, entity_id: str) -> bool:
    """False once the camera is switched off, unavailable or removed."""
    try:
        _camera(hass, entity_id)
    except CameraStreamError:
        return False
    return True


async def _source(camera: Camera) -> str | None:
    try:
        return await camera.stream_source()
    except Exception as err:  # noqa: BLE001  any integration; its text may hold a password
        _LOGGER.debug("No stream from %s: %s", camera.entity_id, type(err).__name__)
        return None


async def _ffmpeg(hass: HomeAssistant) -> str:
    if not await async_setup_component(hass, "ffmpeg", {}):
        raise CameraStreamError("no_video")
    # Its requirement is installed by the setup above; Lumio must load without it.
    from homeassistant.components.ffmpeg import get_ffmpeg_manager  # noqa: PLC0415

    return get_ffmpeg_manager(hass).binary


async def _open(hass: HomeAssistant, user: User, entity_id: str) -> Viewer:
    pool = hass.data[_POOL]
    turn = pool.enter(user.id)
    camera = _camera(hass, entity_id)
    if isinstance(camera, MjpegCamera) or (
        CameraEntityFeature.STREAM not in camera.supported_features
    ):
        raise CameraStreamError("native")
    source = None
    for name in dict.fromkeys((lighter(hass, entity_id), entity_id)):
        try:
            camera = _camera(hass, name)
        except CameraStreamError:
            if name == entity_id:
                raise
            continue  # the smaller stream alone is switched off
        if source := await _source(camera):
            break
    if not source:
        types = camera.camera_capabilities.frontend_stream_types
        only_webrtc = types == {StreamType.WEB_RTC}
        raise CameraStreamError("webrtc_only" if only_webrtc else "no_video")
    binary = await _ffmpeg(hass)
    if not pool.latest(user.id, turn):
        raise CameraStreamError("starting")  # another camera, or the panel went away
    try:
        cmd = command(binary, source, camera.stream_options)
        return pool.open(camera.entity_id, user.id, cmd)
    except UnsupportedSource:
        raise CameraStreamError("no_video") from None
    except Busy:
        raise CameraStreamError("busy") from None


async def _first(request: web.Request, entity_id: str) -> tuple[Viewer, bytes]:
    viewer = None
    code = "no_video"
    try:
        async with asyncio.timeout(OPEN_TIMEOUT):
            viewer = await _open(
                request.app[KEY_HASS], request[KEY_HASS_USER], entity_id
            )
            if frame := await viewer.next():
                return viewer, frame
            if viewer.closed:  # by the pool, not by the camera
                code = "starting"
    except TimeoutError:
        pass
    except BaseException:
        if viewer:
            viewer.close()
        raise
    if viewer:
        viewer.close()
    raise CameraStreamError(code)


def _idle(request: web.Request) -> int:
    """Seconds since somebody touched the panel, as it says itself."""
    value = request.query.get("idle", "")
    return int(value) if re.fullmatch("[0-9]{1,9}", value) else 0


def _notice_silence(request: web.Request) -> None:
    """Close the connection once the panel has confirmed nothing for SILENCE seconds.

    Without it the frames for a panel without power pile up in the system for minutes.
    """
    option = getattr(socket, "TCP_USER_TIMEOUT", None)  # Linux
    sock = request.transport and request.transport.get_extra_info("socket")
    if option is not None and sock:
        with suppress(OSError):  # not TCP
            sock.setsockopt(socket.IPPROTO_TCP, option, SILENCE * 1000)


class CameraStreamView(HomeAssistantView):
    """MJPEG at 5 fps, at most 960x540, or {"error": {"code": ...}}."""

    url = "/api/lumio_panel/camera_stream/{entity_id}"
    name = "api:lumio_panel:camera_stream"
    requires_auth = True

    async def get(self, request: web.Request, entity_id: str) -> web.StreamResponse:
        hass = request.app[KEY_HASS]
        user = request[KEY_HASS_USER]
        end = hass.loop.time() + MAX_WATCH - _idle(request)
        try:
            _allow(hass, user, entity_id)
            if end <= hass.loop.time():
                raise CameraStreamError("idle")
            # Home Assistant checks the token once, but the video goes on for minutes.
            forget = hass.auth.async_register_revoke_token_callback(
                request[KEY_HASS_REFRESH_TOKEN_ID],
                partial(hass.data[_POOL].drop, user.id),
            )
            try:
                return await self._watch(request, entity_id, end)
            finally:
                forget()
        except CameraStreamError as err:
            return web.json_response(
                {"error": {"code": err.code}}, status=_STATUS[err.code]
            )

    async def _watch(
        self, request: web.Request, entity_id: str, end: float
    ) -> web.StreamResponse:
        viewer, frame = await _first(request, entity_id)
        response = web.StreamResponse(
            headers={
                "Content-Type": f"multipart/x-mixed-replace; boundary={_BOUNDARY}",
                "Cache-Control": "no-store",
                "X-Accel-Buffering": "no",  # nginx would hold frames back
                "X-Content-Type-Options": "nosniff",
            }
        )
        latest: bytes | None = frame
        try:
            _notice_silence(request)
            await response.prepare(request)
            while (
                latest
                and asyncio.get_running_loop().time() < end
                and _watchable(request.app[KEY_HASS], entity_id)
            ):
                head = (
                    f"--{_BOUNDARY}\r\nContent-Type: image/jpeg\r\n"
                    f"Content-Length: {len(latest)}\r\n\r\n"
                )
                async with asyncio.timeout(WRITE_TIMEOUT):
                    await response.write(head.encode() + latest + b"\r\n")
                latest = await viewer.next()
        except ConnectionResetError:
            pass  # the panel left the camera
        except TimeoutError:
            if request.transport:
                request.transport.abort()  # type: ignore[attr-defined]
        finally:
            viewer.close()
        return response
