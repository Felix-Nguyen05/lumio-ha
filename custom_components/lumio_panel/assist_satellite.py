# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""What the assistant of a panel is doing, as Home Assistant shows it (C-066).

Waiting, listening, thinking or answering: enough to turn the TV down while somebody
talks to the panel. It only follows the turns that voice.py runs, and never starts one.

It supports no feature, on purpose. For a device with a satellite that "announces" the
frontend offers "Set up voice assistant", by itself right after pairing, and that
installs the first update it finds on the device without asking: here the app or a ROM.
What an announcement is for, house_broadcast.py does.
"""

from typing import TYPE_CHECKING, Any

from homeassistant.components.assist_satellite import (
    AssistSatelliteConfiguration,
    AssistSatelliteEntity,
    AssistSatelliteEntityFeature,
)
from homeassistant.components.assist_satellite.entity import AssistSatelliteState
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later

from . import voice
from .const import DOMAIN
from .entity import LumioEntity

if TYPE_CHECKING:
    from datetime import datetime

    from homeassistant.components.assist_pipeline import PipelineEvent
    from homeassistant.core import CALLBACK_TYPE, HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from .coordinator import LumioConfigEntry, LumioCoordinator

PARALLEL_UPDATES = 0
KEY = "assistant"
# The panel does not say when it has finished reading an answer, so that is estimated
# from its length. A panel that waits for its wake word starts to again right after it,
# and that ends it exactly.
_LETTERS = 14  # a second; read by Piper and Gemini in Vietnamese
_START, _SHORTEST, _LONGEST = 1.0, 2.0, 60.0  # s


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LumioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Loaded only for a panel whose assistant is set up, see `_platforms`."""
    async_add_entities([LumioAssistant(entry.runtime_data.coordinator)])


class LumioAssistant(LumioEntity, AssistSatelliteEntity):
    _attr_supported_features = AssistSatelliteEntityFeature(0)

    def __init__(self, coordinator: LumioCoordinator) -> None:
        super().__init__(coordinator, KEY)
        self._letters = 0
        self._spoken: CALLBACK_TYPE | None = None

    @property
    def timer_list_entity_id(self) -> str | None:
        """Where the timers set by voice on this panel are (C-065)."""
        return er.async_get(self.hass).async_get_entity_id(
            "timer_list", DOMAIN, f"{self.coordinator.hello.id}_timers"
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        followers = self.hass.data.setdefault(voice.SATELLITES, {})
        entry_id = self.coordinator.config_entry.entry_id
        followers[entry_id] = self

        @callback
        def leave() -> None:
            self._clear()
            if followers.get(entry_id) is self:
                del followers[entry_id]

        self.async_on_remove(leave)

    @callback
    def async_follow(self, event: PipelineEvent | None) -> None:
        """An event of a turn; None: it is over, however it ended."""
        if event is None:
            # A turn that was cut off has no `run-end`, and its answer is not read.
            if self.state != AssistSatelliteState.RESPONDING or not self._spoken:
                self._rest()
            return
        kind, data = str(event.type), event.data or {}
        if kind == "run-start":
            self._rest()  # it listens again, so it has finished reading
            self._letters = 0
            self._run_has_tts = False  # as the entity does where it runs the pipeline
        elif kind == "intent-end":
            said = data.get("intent_output", {}).get("response", {}).get("speech", {})
            self._letters = len(said.get("plain", {}).get("speech") or "")
        self._internal_on_pipeline_event(event)
        if kind == "tts-end":
            self._clear()
            seconds = max(_SHORTEST, self._letters / _LETTERS)
            self._spoken = async_call_later(
                self.hass, _START + min(seconds, _LONGEST), self._rest
            )

    @callback
    def async_show(self, state: str) -> None:
        """What it does in a conversation with Gemini Live (C-076)."""
        self._clear()
        self._set_state(AssistSatelliteState(state))

    @callback
    def _rest(self, _now: datetime | None = None) -> None:
        self._clear()
        if self.state != AssistSatelliteState.IDLE:
            self.tts_response_finished()

    @callback
    def _clear(self) -> None:
        if self._spoken:
            self._spoken()
            self._spoken = None

    @callback
    def _handle_coordinator_update(self) -> None:
        if not self.coordinator.available:
            self._rest()
        super()._handle_coordinator_update()

    def on_pipeline_event(self, event: PipelineEvent) -> None:
        """Nothing more: voice.py sends the events to the panel."""

    @callback
    def async_get_configuration(self) -> AssistSatelliteConfiguration:
        """Wake words are chosen in Lumio's own settings, here and on the panel."""
        return AssistSatelliteConfiguration(
            available_wake_words=[], active_wake_words=[], max_active_wake_words=0
        )

    async def async_set_configuration(self, config: Any) -> None:
        raise HomeAssistantError(
            translation_domain=DOMAIN, translation_key="unsupported"
        )
