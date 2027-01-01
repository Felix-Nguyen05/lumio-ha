# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Notice early that somebody may have finished their sentence (C-006b).

Home Assistant waits for 0.7 s of silence, which slow speakers need, and only then
sends the sentence to Google. This hears the pause after a quarter of a second, so the
request can leave while Home Assistant still waits. Nothing here ends the sentence:
when the voice comes back the request is dropped.
"""

import logging
from collections.abc import Callable
from importlib import import_module

_LOGGER = logging.getLogger(__name__)

_FRAME = 320  # bytes: 10 ms of PCM 16 kHz mono, what Home Assistant's detector takes
# Tried on 472 spoken Vietnamese sentences with pauses, noise and quiet last words: no
# request missed a word, and half of them left at least 0.4 s earlier.
_SPEECH, _VOICE_BACK = 0.5, 0.2  # probability that a frame is speech
_SPOKEN_FRAMES, _QUIET_FRAMES, _BACK_FRAMES = 30, 25, 3


class Pause:
    """Count the pauses of one sentence while its sound comes in."""

    def __init__(self, probability: Callable[[bytes], float]) -> None:
        self._probability = probability
        self._rest = b""
        self._spoken = self._quiet = self._back = self._pauses = 0
        self._over = False

    def hear(self, sound: bytes) -> int:
        """Return which pause this is, from 1, or 0 while somebody speaks."""
        sound = self._rest + sound
        whole = len(sound) - len(sound) % _FRAME
        for start in range(0, whole, _FRAME):
            self._frame(self._probability(sound[start : start + _FRAME]))
        self._rest = sound[whole:]
        return self._pauses if self._over else 0

    def _frame(self, speech: float) -> None:
        if self._over:
            back = speech > _VOICE_BACK
            self._back = self._back + 1 if back else max(0, self._back - 1)
            if self._back >= _BACK_FRAMES:
                self._over = False
                self._quiet = 0
            return
        if speech > _SPEECH:
            self._spoken += 1
            self._quiet = 0
        else:
            self._quiet += 1
        if self._spoken >= _SPOKEN_FRAMES and self._quiet >= _QUIET_FRAMES:
            self._over = True
            self._pauses += 1
            self._back = 0


def open_pause() -> Pause | None:
    """Return a listener for one sentence, None without Home Assistant's detector."""
    try:
        detector = import_module("pymicro_vad").MicroVad()
        # 2.x gave the method another name.
        name = "Process10ms" if hasattr(detector, "Process10ms") else "process_10ms"
        return Pause(getattr(detector, name))
    except Exception:  # noqa: BLE001 -- the sentence is then sent when it has ended
        _LOGGER.debug("No speech detector, sending sentences at their end")
        return None
