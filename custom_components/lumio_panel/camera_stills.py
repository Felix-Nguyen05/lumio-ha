# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Cameras whose tiles on the panel only load a picture when tapped (C-028).

Every picture wakes a battery camera. A camera that shares its device with a
battery sensor is picked by itself; the options keep only what the owner changed
from that, so a battery camera added later is still picked.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Collection, Mapping
from typing import TYPE_CHECKING, Any

from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.debounce import Debouncer

from .camera_stream import ANNOUNCE_AGAIN
from .client import LinkCommandError
from .const import DOMAIN
from .protocol import MAX_CAMERAS

if TYPE_CHECKING:
    from .coordinator import LumioConfigEntry

_LOGGER = logging.getLogger(__name__)
CAP_CAMERA_STILLS = "camera_stills"
CONF_CAMERA_STILLS = "camera_stills"  # options: {entity_id: "tap" | "normal"}
CONF_CAMERAS = "cameras"
TAP, NORMAL = "tap", "normal"
REGISTRY_COOLDOWN = 10
_SENSORS = ("sensor", "binary_sensor")


def _guess(hass: HomeAssistant) -> dict[str, str]:
    """Every camera that shares its device with a sensor, by battery sensor or not.

    A panel's own camera sits next to the panel's battery sensor but runs on mains.
    """
    entries = er.async_get(hass).entities.values()
    battery: dict[str, bool] = {}
    for entry in entries:
        if entry.device_id and entry.domain in _SENSORS:
            is_battery = (
                entry.device_class or entry.original_device_class
            ) == "battery"
            battery[entry.device_id] = battery.get(entry.device_id, False) or is_battery
    return {
        entry.entity_id: TAP
        if battery[entry.device_id] and entry.platform != DOMAIN
        else NORMAL
        for entry in entries
        if entry.domain == "camera" and entry.device_id in battery
    }


def battery_cameras(hass: HomeAssistant) -> set[str]:
    """Cameras on the same device as a battery sensor."""
    return {camera for camera, mode in _guess(hass).items() if mode == TAP}


def picked(battery: Collection[str], options: Mapping[str, Any]) -> set[str]:
    """Cameras that only load when tapped: the battery ones with the owner's changes."""
    changes = options.get(CONF_CAMERA_STILLS) or {}
    return {camera for camera in battery if changes.get(camera) != NORMAL} | {
        camera for camera, mode in changes.items() if mode == TAP
    }


def changed(
    hass: HomeAssistant,
    battery: Collection[str],
    options: Mapping[str, Any],
    cameras: Collection[str],
) -> dict[str, str]:
    """What the owner's pick changes from `battery`, the cameras the form offered.

    A camera Home Assistant does not have right now is not on the form, so an
    earlier removal of it stays.
    """
    registry = er.async_get(hass)
    changes = {
        camera: NORMAL
        for camera, mode in (options.get(CONF_CAMERA_STILLS) or {}).items()
        if mode == NORMAL
        and registry.async_get(camera) is None
        and hass.states.get(camera) is None
    }
    changes |= {camera: NORMAL for camera in battery if camera not in cameras}
    return changes | {camera: TAP for camera in cameras if camera not in battery}


def modes(hass: HomeAssistant, options: Mapping[str, Any]) -> dict[str, str]:
    """C-028 `cameras`: the guess with the owner's changes.

    The panel cannot always read the sensors of a camera, so mains cameras next to
    a sensor are named too. It guesses by itself for every camera not in here.
    """
    return {**_guess(hass), **(options.get(CONF_CAMERA_STILLS) or {})}


def _fit(cameras: dict[str, str], options: Mapping[str, Any]) -> dict[str, str]:
    """One command holds MAX_CAMERAS: the owner's changes, then battery cameras."""
    if len(cameras) <= MAX_CAMERAS:
        return cameras
    changes = options.get(CONF_CAMERA_STILLS) or {}
    order = sorted(cameras, key=lambda c: (c not in changes, cameras[c] != TAP, c))
    _LOGGER.warning(
        "%s of %s cameras do not fit in the message to the panel; the panel decides "
        "by itself whether their tiles load pictures only when tapped",
        len(order) - MAX_CAMERAS,
        len(order),
    )
    return {camera: cameras[camera] for camera in order[:MAX_CAMERAS]}


def _supported(entry: LumioConfigEntry) -> bool:
    hello = entry.runtime_data.client.hello
    return hello is not None and CAP_CAMERA_STILLS in hello.caps


async def async_push(
    hass: HomeAssistant, entry: LumioConfigEntry, cameras: dict[str, str]
) -> bool:
    """Send the modes if the panel supports it; True when sent."""
    if not _supported(entry):
        return False
    try:
        await entry.runtime_data.client.command(
            CAP_CAMERA_STILLS, {CONF_CAMERAS: _fit(cameras, entry.options)}
        )
    except LinkCommandError as err:
        _LOGGER.debug("Camera choice not delivered: %s", err)
        return False
    return True


@callback
def attach(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """Push on every connection and when a sensor or camera changes the result.

    Changed options reload the entry.
    """
    coordinator = entry.runtime_data.coordinator
    online = False
    sent: dict[str, str] | None = None

    async def push() -> None:
        nonlocal sent
        for wait in (*ANNOUNCE_AGAIN, None):
            cameras = modes(hass, entry.options)  # as they are at this try
            if cameras == sent:
                return
            if await async_push(hass, entry, cameras):
                sent = cameras
                return
            if wait is None or not _supported(entry):
                return
            await asyncio.sleep(wait)
            if not coordinator.available:
                return  # the next connection sends it

    @callback
    def start() -> None:
        entry.async_create_background_task(hass, push(), "Lumio camera choice")

    @callback
    def update() -> None:
        nonlocal online, sent
        if coordinator.available and not online:
            sent = None  # the panel may have been reset
            start()
        online = coordinator.available

    @callback
    def relevant(data: er.EventEntityRegistryUpdatedData) -> bool:
        domain = data["entity_id"].partition(".")[0]
        return domain in (*_SENSORS, "camera") and _supported(entry)

    # A new camera registers its entities one by one; wait until they are all there.
    debouncer = Debouncer(
        hass,
        _LOGGER,
        cooldown=REGISTRY_COOLDOWN,
        immediate=False,
        function=start,
    )

    @callback
    def registry_changed(_event: Event[er.EventEntityRegistryUpdatedData]) -> None:
        debouncer.async_schedule_call()

    update()
    entry.async_on_unload(debouncer.async_shutdown)
    entry.async_on_unload(
        hass.bus.async_listen(
            er.EVENT_ENTITY_REGISTRY_UPDATED, registry_changed, event_filter=relevant
        )
    )
    entry.async_on_unload(coordinator.async_add_listener(update))
