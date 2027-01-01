# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Ending a call with the voice (C-059).

During a call the assistant of a panel is off. What it records for the call is searched
for its wake word here, and the sentence after that can do one thing: end the call.
"""

import asyncio
import logging
import unicodedata
from importlib import import_module
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, callback

from . import voice

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Callable

    from homeassistant.core import Context

    from .coordinator import LumioConfigEntry

_LOGGER = logging.getLogger(__name__)
COMMAND = 6.0  # s for the sentence after the wake word, then the call goes on
_RETRIES = 5
_AGAIN = 1.0  # s after an engine that is not there
_WAITING = 50  # frames that wait for a slow wake word engine: 2 s
_STOP = {
    "tắt cuộc gọi",
    "kết thúc cuộc gọi",
    "dừng cuộc gọi",
    "ngắt cuộc gọi",
    "cúp máy",
    "ngắt máy",
    "tắt máy",
    "gác máy",
    "hang up",
    "end call",
    "end the call",
    "stop the call",
}
_POLITE = ("nhé", "nha", "đi", "giúp tôi", "giùm tôi", "hộ tôi", "please", "now")


def says_stop(text: str | None) -> bool:
    """Only these words, whatever a recognizer adds of capitals and full stops."""
    plain = "".join(
        c if c.isalnum() or unicodedata.category(c) == "Mn" else " "
        for c in unicodedata.normalize("NFC", text or "").casefold()
    )
    words = " ".join(plain.split())
    for more in _POLITE:
        words = words.removesuffix(f" {more}")
    return words in _STOP


class StopWord:
    """Waits in the sound of one panel for its wake word and "hang up"."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: LumioConfigEntry,
        context: Context,
        *,
        heard: Callable[[bool], None],
        stop: Callable[[], None],
    ) -> None:
        """Set heard(True) at the wake word, heard(False) when the call goes on."""
        self._heard, self._stop = heard, stop
        self._sound: asyncio.Queue[bytes] = asyncio.Queue(_WAITING)
        self._task: asyncio.Task[None] | None = None
        settings = entry.data.get(voice.VOICE, {})
        pipeline = voice._pipeline(hass, settings.get("pipeline_id"))  # noqa: SLF001
        if (
            voice.wake_word_settings(settings)["enabled"]
            and pipeline
            and pipeline.wake_word_entity
        ):
            silence = voice.session_settings(settings)["end_silence_ms"] / 1000
            self._task = entry.async_create_background_task(
                hass,
                self._run(hass, context, pipeline, silence),
                "Lumio call voice",
            )

    @callback
    def feed(self, sound: bytes) -> None:
        """A frame, in which nothing of its own loudspeaker can be."""
        if self._task is None or self._task.done():
            return
        if self._sound.full():
            self._sound.get_nowait()
        self._sound.put_nowait(sound)

    @callback
    def close(self) -> None:
        if self._task:
            self._task.cancel()
            self._task = None

    async def _stream(self) -> AsyncIterator[bytes]:
        while True:
            yield await self._sound.get()

    async def _run(
        self, hass: HomeAssistant, context: Context, pipeline: Any, silence: float
    ) -> None:
        for _ in range(_RETRIES):
            try:
                while True:
                    if says_stop(
                        await self._sentence(hass, context, pipeline, silence)
                    ):
                        self._stop()
                        return
            except Exception as err:  # noqa: BLE001 -- the call goes on without it
                _LOGGER.debug("No voice in this call: %s", type(err).__name__)
                await asyncio.sleep(_AGAIN)

    async def _sentence(
        self, hass: HomeAssistant, context: Context, pipeline: Any, silence: float
    ) -> str | None:
        """What is said after the next wake word; no agent ever gets it."""
        assist = voice._assist()  # noqa: SLF001
        stt = import_module("homeassistant.components.stt")
        text: str | None = None
        broken: str | None = None
        awake = False
        limit = asyncio.timeout(None)

        @callback
        def on_event(event: Any) -> None:
            nonlocal text, broken, awake
            kind, data = str(event.type), event.data or {}
            if kind == "wake_word-end" and data.get("wake_word_output"):
                awake = True
                limit.reschedule(hass.loop.time() + COMMAND)
                self._heard(True)
            elif kind == "stt-end":
                text = (data.get("stt_output") or {}).get("text")
            elif kind == "error" and not awake:
                broken = str(data.get("code"))

        try:
            async with limit:
                await assist.async_pipeline_from_audio_stream(
                    hass,
                    context=context,
                    event_callback=on_event,
                    stt_metadata=stt.SpeechMetadata(
                        language=pipeline.stt_language or pipeline.language,
                        format=stt.AudioFormats.WAV,
                        codec=stt.AudioCodecs.PCM,
                        bit_rate=stt.AudioBitRates.BITRATE_16,
                        sample_rate=stt.AudioSampleRates.SAMPLERATE_16000,
                        channel=stt.AudioChannels.CHANNEL_MONO,
                    ),
                    stt_stream=self._stream(),
                    pipeline_id=pipeline.id,
                    audio_settings=assist.AudioSettings(silence_seconds=silence),
                    start_stage=assist.PipelineStage.WAKE_WORD,
                    end_stage=assist.PipelineStage.STT,
                    wake_word_settings=assist.WakeWordSettings(timeout=None),
                )
        except TimeoutError:
            text = None
        finally:
            if awake:
                self._heard(False)
        if broken:
            raise RuntimeError(broken)
        return text
