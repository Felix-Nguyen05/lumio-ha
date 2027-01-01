# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Whose turn it is to speak in a call between two panels.

A panel has its speaker and its microphone in one small case, and nothing on it is
known to cancel echo. So only one side is heard at a time: the panels tag every frame
and this class decides which frames reach the other side. It does no audio processing,
knows nothing of Home Assistant, and neither stores nor logs what is said: at most
KEEP_FRAMES frames of a side wait here, and only until that side speaks or is heard.

Every number is a first guess until it is measured on a real panel.
"""

from collections import deque
from dataclasses import dataclass, field

SIDES = (0, 1)  # the caller, the callee

TAIL_MS = 300  # how long a panel calls its frames echo after its speaker went quiet
GAIN = 4.0  # what a panel multiplies its microphone by
MIN_LEVEL = 120  # raw RMS below which nothing is speech
NOISE_FACTOR = 3.0  # speech is this much louder than the room
NOISE_WINDOW = 10.0  # s, the room is the quietest frame in it; longer than RUN_MAX,
# or a howl of one level would pass for the room before it is caught
WARM_UP = 0.5  # s of a side's first frames that only measure the room
TAKE_FRAMES = 2  # frames of speech in a row that take the turn
KEEP_FRAMES = 3  # frames before them that go along, so the first word is whole
HOLD = 0.4  # s without speech after which the turn is free again
TOGETHER = 0.1  # s, both began to speak within it
GAP = 0.2  # s, a pause that ordinary speech has and a loop does not
RUN_MAX = 8.0  # s of speech with no such pause: two panels hear each other
HELD_MAX = 60.0  # s with the turn never free: the same, with pauses in the loop
STEP = 0.5  # the gain is halved (6 dB) ...
STEPS = 2  # ... this often, and then only the button opens a microphone


@dataclass
class _Side:
    levels: deque[tuple[float, int]] = field(default_factory=deque)  # rising levels
    kept: deque[bytes] = field(default_factory=lambda: deque(maxlen=KEEP_FRAMES))
    first: float | None = None  # its first frame with sound
    run: int = 0  # frames of speech in a row while it has no turn
    spoke: float = float("-inf")
    seen: float = float("-inf")
    heard: float = float("-inf")  # the last frame that went to it
    ptt: bool = False

    def room(self, now: float, level: int) -> int:
        """The quietest frame of the window, this one included."""
        while self.levels and self.levels[-1][1] >= level:
            self.levels.pop()
        self.levels.append((now, level))
        while self.levels[0][0] <= now - NOISE_WINDOW:
            self.levels.popleft()
        return self.levels[0][1]


class Floor:
    """The turn of one call. Compare holder, gain and ptt_only around frame()."""

    def __init__(
        self, *, tail_ms: int = TAIL_MS, gain: float = GAIN, ptt_only: bool = False
    ) -> None:
        self.holder: int | None = None
        self.gain = gain
        self.ptt_only = ptt_only
        self.tail_ms = tail_ms
        self._sides = (_Side(), _Side())
        self._last: int | None = None  # who had the turn before
        self._since = 0.0  # when the holder took it
        self._run = 0.0  # when its speech without a pause began
        self._steps = 0

    def frame(  # noqa: PLR0913 -- one frame as the panel sent it
        self,
        side: int,
        now: float,
        *,
        level: int,
        echo: bool,
        ptt: bool,
        pcm: bytes,
    ) -> list[bytes]:
        """The frames to pass to the other side, oldest first."""
        if side not in SIDES:
            raise ValueError(side)
        me, other = self._sides[side], self._sides[1 - side]
        said = self._speech(me, now, level, echo, pcm)
        paused = now - me.spoke
        if said:
            me.spoke = now
        me.ptt, me.seen = ptt, now
        self._release(now)
        if self.holder == side:
            out = self._held(me, now, said and paused >= GAP, pcm)
        elif self._takes(side, now, said):
            out = self._take(side, now, pcm)
        else:
            self._keep(me, echo, pcm)
            out = []
        if out:
            other.heard = now
        return out

    def hears(self, side: int, now: float) -> bool:
        """Its speaker plays the other side, or did a moment ago."""
        return now - self._sides[side].heard < self.tail_ms / 1000

    def _speech(
        self, me: _Side, now: float, level: int, echo: bool, pcm: bytes
    ) -> bool:
        if not pcm or level <= 0:  # muted
            return False
        if me.first is None:
            me.first = now
        room = me.room(now, level)
        if echo or now - me.first < WARM_UP:
            return False
        return level >= max(NOISE_FACTOR * room, MIN_LEVEL)

    def _pressed(self, side: int, now: float) -> bool:
        """The button is down, by a frame that is not old."""
        one = self._sides[side]
        return one.ptt and now - one.seen < HOLD

    def _release(self, now: float) -> None:
        if self.holder is None or self._pressed(self.holder, now):
            return
        if self.ptt_only or now - self._sides[self.holder].spoke >= HOLD:
            self._drop()

    def _drop(self) -> None:
        self._last, self.holder = self.holder, None

    def _held(self, me: _Side, now: float, again: bool, pcm: bytes) -> list[bytes]:
        """A frame of the side that has the turn."""
        if me.ptt:  # somebody holds the button: not a loop
            self._since = self._run = now
        elif again:  # speech after a pause
            self._run = now
        elif now - self._run >= RUN_MAX or now - self._since >= HELD_MAX:
            self._quieter(now)
        return [pcm] if pcm and self.holder is not None else []

    def _quieter(self, now: float) -> None:
        """The sound goes round: turn it down, and in the end take the turns away."""
        self._since = self._run = now
        if self._steps < STEPS:
            self._steps += 1
            self.gain *= STEP
            return
        self.ptt_only = True
        self._drop()
        for one in self._sides:
            one.kept.clear()
            one.run = 0

    def _takes(self, side: int, now: float, said: bool) -> bool:
        me, other = self._sides[side], self._sides[1 - side]
        if me.ptt:  # the button wins, but not over the other button
            me.run = 0
            return self.holder is None or not self._pressed(1 - side, now)
        me.run = me.run + 1 if said else 0
        if self.ptt_only or self.holder is not None or me.run < TAKE_FRAMES:
            return False
        # Both began together: who spoke last lets the other one go first.
        waits = other.run > 0 and now - other.seen < TOGETHER
        return not (side == self._last and waits)

    def _take(self, side: int, now: float, pcm: bytes) -> list[bytes]:
        me = self._sides[side]
        if self.holder is not None:
            self._last = self.holder
        self.holder = side
        self._since = self._run = now
        # A held button sends what is said while it is held, and nothing from before.
        out = [] if me.ptt else list(me.kept)
        me.kept.clear()
        me.run = 0
        if pcm:
            out.append(pcm)
        return out

    @staticmethod
    def _keep(me: _Side, echo: bool, pcm: bytes) -> None:
        """What may go along when this side takes the turn: never echo."""
        if echo or not pcm:
            me.kept.clear()
        else:
            me.kept.append(pcm)
