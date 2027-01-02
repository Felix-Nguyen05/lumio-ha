# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Play Home Assistant media on a Lumio Link panel."""

from collections.abc import Callable
from typing import Any

from homeassistant.components import media_source
from homeassistant.components.media_player import (
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
)
from homeassistant.components.media_player.browse_media import (
    async_process_play_media_url,
)
from homeassistant.components.media_player.const import (
    ATTR_MEDIA_ANNOUNCE,
    MediaPlayerEntityFeature,
    MediaPlayerState,
)
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_call_later

from . import media_cmd
from .const import DOMAIN, EVENT_MEDIA_ENDED
from .coordinator import LumioConfigEntry, LumioCoordinator
from .entity import LumioEntity

_PLAYBACK_TIMEOUT = 120
_MEDIA_COMMANDS = {"media_play", "media_stop", "config"}


def _supports_media(coordinator: LumioCoordinator) -> bool:
    return coordinator.hello.caps.issuperset(_MEDIA_COMMANDS)


PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LumioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Discover the speaker when the panel advertises media commands."""
    coordinator = entry.runtime_data.coordinator
    added = False

    @callback
    def discover() -> None:
        nonlocal added
        if not added and _supports_media(coordinator):
            async_add_entities([LumioSpeaker(coordinator)])
            added = True

    discover()
    if not added:
        entry.async_on_unload(coordinator.async_add_listener(discover))


class LumioSpeaker(LumioEntity, MediaPlayerEntity):
    """A speaker with optimistic playback state and Link feedback."""

    _attr_device_class = MediaPlayerDeviceClass.SPEAKER
    _attr_state = MediaPlayerState.IDLE
    _attr_supported_features = (
        MediaPlayerEntityFeature.PLAY_MEDIA
        | MediaPlayerEntityFeature.STOP
        | MediaPlayerEntityFeature.VOLUME_SET
        | MediaPlayerEntityFeature.MEDIA_ANNOUNCE
    )

    def __init__(self, coordinator: LumioCoordinator) -> None:
        super().__init__(coordinator, "speaker")
        self._active = False
        self._panel_state: str | None = None
        self._cancel_timeout: Callable[[], None] | None = None

    @property
    def available(self) -> bool:
        return super().available and _supports_media(self.coordinator)

    @property
    def volume_level(self) -> float | None:
        volume = self.coordinator.data.get("volume")
        return None if volume is None else volume / 100

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self._active = True
        self.async_on_remove(
            self.hass.bus.async_listen(EVENT_MEDIA_ENDED, self._media_ended)
        )
        self._handle_coordinator_update()

    async def async_will_remove_from_hass(self) -> None:
        self._active = False
        self._clear_timeout()
        await super().async_will_remove_from_hass()

    async def async_play_media(
        self, media_type: str, media_id: str, **kwargs: Any
    ) -> None:
        caller = self._caller
        if media_source.is_media_source_id(media_id):
            item = await media_source.async_resolve_media(
                self.hass, media_id, self.entity_id
            )
            media_id = item.url
            self._caller = caller  # another call may have come in meanwhile

        try:
            args = media_cmd.play(media_id, bool(kwargs.get(ATTR_MEDIA_ANNOUNCE)))
            args["url"] = async_process_play_media_url(
                self.hass, media_id, allow_relative_url=True
            )
        except ValueError:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="invalid_args"
            ) from None
        del args["lumio"]
        # Arm at the ACK so an immediate media_ended frame cannot race the service.
        await self.async_command("media_play", args, on_accepted=self._started)

    async def async_media_stop(self) -> None:
        await self.async_command("media_stop", {}, on_accepted=self._stopped)

    async def async_set_volume_level(self, volume: float) -> None:
        await self.async_command(
            "config", {"volume": media_cmd.volume(volume)["pct"]}, control="volume"
        )

    @callback
    def _handle_coordinator_update(self) -> None:
        panel_state = self.coordinator.data.get("media_state")
        if panel_state != self._panel_state:
            self._panel_state = panel_state
            if panel_state == "playing" and self._attr_state is MediaPlayerState.IDLE:
                self._started()
                return
            if panel_state == "idle" and self._attr_state is MediaPlayerState.PLAYING:
                self._stopped()
                return
        super()._handle_coordinator_update()

    @callback
    def _media_ended(self, event: Event) -> None:
        if event.data.get("device_id") == self.coordinator.client.device_id:
            self._stopped()

    @callback
    def _started(self, _command_id: int | None = None) -> None:
        if self._active:
            self._clear_timeout()
            self._cancel_timeout = async_call_later(
                self.hass, _PLAYBACK_TIMEOUT, self._timed_out
            )
            self._attr_state = MediaPlayerState.PLAYING
            self.async_write_ha_state()

    @callback
    def _timed_out(self, _now: Any) -> None:
        """End a playback nobody ended, unless the panel says it still plays."""
        self._clear_timeout()
        if self.coordinator.data.get("media_state") != "playing":
            self._stopped()

    @callback
    def _stopped(self, _event_data: Any = None) -> None:
        if self._active:
            self._clear_timeout()
            self._attr_state = MediaPlayerState.IDLE
            self.async_write_ha_state()

    def _clear_timeout(self) -> None:
        if self._cancel_timeout is not None:
            self._cancel_timeout()
            self._cancel_timeout = None
