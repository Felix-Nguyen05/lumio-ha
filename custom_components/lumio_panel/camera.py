# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""The panel's own camera, pulled as on-demand JPEG snapshots over Lumio Link.

The panel keeps one VGA-or-smaller frame only in camera_mode "stream"; HA's MJPEG
proxy polls this entity at camera_fps, so nothing is encoded while nobody watches.
"""

import base64
import binascii
from typing import Any

from homeassistant.components.camera import Camera
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import slugify

from .client import LinkCommandError
from .coordinator import LumioConfigEntry, LumioCoordinator
from .entity import LumioEntity
from .protocol import CAMERA_FPS

_CAP = "camera_snapshot"


def _supports_camera(coordinator: LumioCoordinator) -> bool:
    return _CAP in coordinator.hello.caps


def _extract_jpeg_b64(result: Any) -> str | None:
    if isinstance(result, str):
        return result
    if isinstance(result, dict):
        for key in ("jpeg", "image", "data", "snapshot"):
            value = result.get(key)
            if isinstance(value, str):
                return value
    return None


PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LumioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Discover the panel camera when the panel advertises camera_snapshot."""
    coordinator = entry.runtime_data.coordinator
    added = False

    @callback
    def discover() -> None:
        nonlocal added
        if not added and _supports_camera(coordinator):
            async_add_entities([LumioPanelCamera(coordinator)])
            added = True

    discover()
    if not added:
        entry.async_on_unload(coordinator.async_add_listener(discover))


class LumioPanelCamera(LumioEntity, Camera):
    """The panel's main camera entity: camera.<panel name>."""

    def __init__(self, coordinator: LumioCoordinator) -> None:
        LumioEntity.__init__(self, coordinator, "camera")
        Camera.__init__(self)
        self._attr_translation_key = "picture"
        # The device page needs a name for its line; the id stays the documented one.
        self.entity_id = f"camera.{slugify(coordinator.hello.name)}"

    @property
    def available(self) -> bool:
        return super().available and _supports_camera(self.coordinator)

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.get("camera_mode") == "stream"

    @property
    def frame_interval(self) -> float:
        fps = self.coordinator.data.get("camera_fps")
        if type(fps) is not int or not CAMERA_FPS[0] <= fps <= CAMERA_FPS[1]:
            return super().frame_interval
        return 1 / fps

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        """Fetch the latest JPEG snapshot from the panel."""
        if not self.available or not self.is_on:
            return None
        try:
            result = await self.coordinator.client.command(_CAP, {})
        except LinkCommandError:
            return None
        encoded = _extract_jpeg_b64(result)
        if not encoded:
            return None
        try:
            raw = base64.b64decode(encoded, validate=True)
        except binascii.Error, ValueError:
            return None
        return raw or None
