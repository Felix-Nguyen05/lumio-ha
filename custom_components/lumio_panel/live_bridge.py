# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Whose turn it is in a conversation with Gemini Live (C-076).

Three sides with three clocks. Google sends an answer faster than it can be played and
only guesses when it has been heard. The panel knows what its speaker does and says so
in every frame it sends. This class decides which speech reaches Google and which call
of a tool is carried out. Speech that reaches Google before a call is answered cancels
that call, while the door is already closing: so no microphone is open to Google from
the first sign of an answer until the panel has played it and every tool is done.

Nothing of Home Assistant, of the network or of a clock is in here. `live.py` says what
happened and when, and does what comes out of it, in the same order. That way the tests
play thousands of conversations through this very class.
"""

import json
from collections import deque
from dataclasses import dataclass, field
from enum import StrEnum
from typing import TYPE_CHECKING, Any, Protocol

from .live_google import RATE_OUT

if TYPE_CHECKING:
    from .live_google import News, ToolCall

FRAME_MS = 40
_SOUND = 2 * RATE_OUT * FRAME_MS // 1000  # bytes of one frame for the panel
_HEAD = 7  # flags, done (2), ack (2), level (2), then the sound
_LONGEST_FRAME = 3200  # bytes: 100 ms
_ECHO, _CUT, _GO = 1, 2, 4
_COUNTS = 1 << 16
_SECOND = 32_000  # bytes of what the microphone hears

OPEN = 2.5  # s for Google to be ready; the panel gives up after 3
_GO_LIMIT = 2.0  # s until the panel has answered `ready`
_LOST = 5.0  # s without a frame: the panel is gone
_REPLY = 10.0  # s Google may be silent when it is its turn
_DROP = 15.0  # s in which Google has to finish an answer nobody listens to
_STUCK = 75.0  # s: longer than any answer plays, so the panel has lost count
_ALIVE = 60.0  # s after which Google hears a moment of silence; it hangs up after 120
_ANSWER_FRAMES = 60_000 // FRAME_MS  # one answer, then it is cut off
_EARLY = 5 * _SECOND  # bytes kept until Google is ready
_BURST = 7 * _SECOND  # bytes that may come at once; then only as fast as one can speak
_PATIENCE = 10.0  # s a noise alone can put off the end
_LAST_WORD = 15.0  # s for who is speaking when the time is up
_AGAIN = 10.0  # s in which a call is known again
_ROUNDS = 10  # times Google may ask for tools before the user has the word again
_CALLS = 30  # and tools in all of them
_OVERTIME = 90.0  # s an answer may go on when the time is up: its sound, its tools
# What is speech and not the room, as in call_floor.py; here it only ever buys time.
_MIN_LEVEL, _OVER_ROOM, _ROOM_RISES = 120, 3.0, 1.01

CANCELLED = {"error": "cancelled", "error_text": "The user spoke, so it was not done."}
STOPPED = {"error": "stopped", "error_text": "The user stopped it. It was not done."}
RUNNING = {"error": "running", "error_text": "It is still at work. Not begun again."}


class State(StrEnum):
    OPENING = "opening"  # Google is not ready
    WAIT_GO = "wait_go"  # it is, and the panel may still go the old way
    LISTEN = "listen"
    ANSWER = "answer"
    CLOSED = "closed"


class Hands(Protocol):
    """What `live.py` does for the bridge. Nothing here waits or answers."""

    def tell(self, event: dict[str, Any]) -> None:
        """To the panel."""

    def hear(self, pcm: bytes) -> None:
        """To Google: what the microphone heard."""

    def pause(self) -> None:
        """To Google: the microphone is closed."""

    def answer(self, answers: list[tuple[ToolCall, dict[str, Any]]]) -> None:
        """To Google: what the tools said, all of them in one message."""

    def work(self) -> None:
        """Wait a moment, then carry out `next_call` until there is none."""

    def tell_tool(
        self, turn: int, call: ToolCall, state: str, text: str | None
    ) -> None:
        """To the panel: how far this tool is."""

    def ended(self, why: str, *, fallback: bool, show: bool) -> None:
        """Over. `show`: somebody was speaking and has to be told."""


@dataclass(frozen=True, slots=True)
class Limits:
    window: int = 50  # frames on their way to the speaker
    first_s: float = 8.0  # nobody says anything
    follow_up_s: float = 8.0  # nobody goes on
    session_s: float = 300.0
    last: str = "limit"  # why it ends when `session_s` is over


@dataclass(slots=True)
class _Batch:
    """The calls Google is waiting for. One after the other, one answer for all."""

    calls: list[ToolCall]
    at: int = 0
    halted: int = 0  # of these first ones, what has not begun stays undone
    results: dict[str, dict[str, Any]] = field(default_factory=dict)

    def halt(self) -> None:
        self.halted = len(self.calls)


def _same(call: ToolCall) -> str:
    return f"{call.name} {json.dumps(call.args, sort_keys=True, default=str)}"


class Bridge:
    def __init__(self, hands: Hands, now: float, limits: Limits | None = None) -> None:
        self._hands, self._limits = hands, limits or Limits()
        self.state = State.OPENING
        self.turn = 0  # answers so far
        self.answered = False  # Google has said or done something
        self.begun: float | None = None  # from here Google listens, and is paid
        self._since = self._seen = now  # of this state; the last frame
        self._early: deque[bytes] = deque()
        self._early_size = 0
        self._spare, self._spare_at = float(_BURST), now
        self._room = float("inf")
        self._loud_at = float("-inf")
        self._until = 0.0
        self._owed = False  # Google heard a question
        self._end_at = float("inf")
        self._closing: str | None = None
        # The answer
        self._cycle = False  # Google is not done with it
        self._dropping = False  # and nobody wants the rest
        self._dropped_at = now
        self._news_at = self._fed_at = now
        self._queue: deque[tuple[int, bytes | None]] = deque()  # None: that was all
        self._rest = b""
        self._frames = 0
        self._sent = self._ack = 0
        # The tools
        self._batch: _Batch | None = None
        self._cut_wait = False  # the panel is done, the tools are not
        self._known: set[str] = set()
        self._cancelled: set[str] = set()
        self._ran: dict[str, tuple[str, float, dict[str, Any]]] = {}
        self._void: dict[str, tuple[float, dict[str, Any]]] = {}
        self._phone: dict[str, Any] | None = None
        self._by_user = False
        self._rounds = self._asked = 0  # of tools, since the user had the word
        self._slow: set[str] = set()  # told "too long" to Google, still at work
        self._gone: str | None = None  # Google is; the panel still plays

    # ---------- From the panel

    def frame(self, now: float, data: bytes) -> None:
        """What the panel heard, and what its speaker does: every 40 to 100 ms."""
        size = len(data) - _HEAD
        if self.state is State.CLOSED or not 0 <= size <= _LONGEST_FRAME or size % 2:
            return
        flags, done = data[0], int.from_bytes(data[1:3])
        ack, level = int.from_bytes(data[3:5]), int.from_bytes(data[5:7])
        pcm = b"" if flags & _ECHO else data[_HEAD:]
        self._seen = now
        if (self._sent - ack) % _COUNTS <= self._behind():
            self._ack = ack  # never one that was not sent, nor an older one
        if pcm:
            self._listen(now, level)
        if self.state is State.WAIT_GO and flags & _GO:
            self.begun, self._end_at = now, now + self._limits.session_s
            self._to_listen(now, self._limits.first_s)
            if self._loud_at > float("-inf"):
                self._loud_at = now  # said while Google was not ready yet
            for early in self._early:
                self._forward(now, early)
            self._early.clear()
        elif self.state in (State.OPENING, State.WAIT_GO):
            self._keep(pcm)
            return
        if self.state is State.ANSWER and done >= self.turn and not self._cut_wait:
            if flags & _CUT:
                self._forget_answer()
                if self._cycle and not self._dropping:
                    self._drop(now)
                if self._batch:
                    self._batch.halt()
            self._leave_answer(now, cut=bool(flags & _CUT))
        if self.state is State.LISTEN and pcm:
            self._forward(now, pcm)
        self._pace()

    def _listen(self, now: float, level: int) -> None:
        self._room = min(self._room * _ROOM_RISES, max(1, level))
        if level >= max(_MIN_LEVEL, _OVER_ROOM * self._room):
            self._loud_at = now

    def _keep(self, pcm: bytes) -> None:
        if pcm:
            self._early.append(pcm)
            self._early_size += len(pcm)
        while self._early_size > _EARLY:
            self._early_size -= len(self._early.popleft())

    def _forward(self, now: float, pcm: bytes) -> None:
        """Google is paid by the second: nobody speaks faster than time goes by."""
        self._spare += (now - self._spare_at) * _SECOND * 1.1
        self._spare, self._spare_at = min(self._spare, _BURST), now
        if self._spare >= len(pcm):
            self._spare -= len(pcm)
            self._fed_at = now
            self._hands.hear(pcm)

    @property
    def speaks(self) -> bool:
        """There is an answer to hear, and not only a tool at work."""
        return self._frames > 0

    def _behind(self) -> int:
        return (self._sent - self._ack) % _COUNTS

    # ---------- From Google

    def ready(self, now: float) -> bool:
        """Google is there. False: too late."""
        if self.state is not State.OPENING:
            return False
        self.state, self._since = State.WAIT_GO, now
        return True

    def news(self, now: float, news: News) -> None:
        """One message of Google."""
        if self.state not in (State.LISTEN, State.ANSWER) or self._gone:
            return
        self._news_at = now
        self._cancel(news.cancelled)
        if news.interrupted:
            self._interrupted(now)
        if news.heard:
            self._hands.tell(
                {"live": "heard", "t": self._next_answer(), "text": news.heard}
            )
            if self.state is State.LISTEN:
                self._owed = self._owed or self._loud_at >= self._since
                self._until = max(self._until, now + _REPLY)
        if news.sound and not news.interrupted and not self._dropping:
            self._answers(now)
            self._speak(now, news.sound)
        if news.says and not self._dropping:
            self._hands.tell(
                {"live": "text", "t": self._next_answer(), "text": news.says}
            )
        if news.calls:
            self._called(now, news.calls)
        if (news.generated or news.done) and self._batch is None:
            # With a tool at work the answer goes on, whatever Google calls it.
            self._complete()
        if news.leaving and self._closing is None:
            self._closing, self._end_at = "google", min(self._end_at, now)
        self._pace()

    def _next_answer(self) -> int:
        """The answer that words belong to: they may come before its first sound."""
        return self.turn + (self.state is State.LISTEN)

    def _answers(self, now: float) -> None:
        """The first sign of an answer: the microphone is closed for Google."""
        if self._cycle:
            return
        if self.state is State.LISTEN:
            self._hands.pause()
        self.answered = True
        self._cycle, self._owed, self._cut_wait = True, False, False
        self.turn += 1
        self._frames, self._rest = 0, b""
        self.state, self._since = State.ANSWER, now
        self._hands.tell({"live": "turn", "t": self.turn})

    def _speak(self, now: float, sound: bytes) -> None:
        sound = self._rest + sound
        whole = len(sound) - len(sound) % _SOUND
        self._rest = sound[whole:]
        for start in range(0, whole, _SOUND):
            if self._frames >= _ANSWER_FRAMES:
                self._rest = b""
                self._complete(still=True)
                self._drop(now)
                return
            self._frames += 1
            self._queue.append((self.turn, sound[start : start + _SOUND]))

    def _complete(self, *, still: bool = False) -> None:
        """All of the answer is here. `still`: Google does not think so."""
        if self._cycle and not self._dropping:
            if self._rest:
                self._queue.append((self.turn, self._rest.ljust(_SOUND, b"\0")))
                self._rest = b""
            self._queue.append((self.turn, None))
        if not still:
            self._cycle = self._dropping = False

    def _drop(self, now: float) -> None:
        self._dropping, self._dropped_at = True, now

    def _forget_answer(self) -> None:
        self._queue.clear()
        self._rest = b""

    def _interrupted(self, now: float) -> None:
        """Google heard somebody speak and threw the rest of its answer away."""
        if self.state is State.ANSWER and not self._cut_wait:
            self._forget_answer()
            self._hands.tell({"live": "stop", "t": self.turn})
        self._cycle = self._dropping = False
        if self._batch:
            self._batch.halt()
        if self.state is State.ANSWER:
            self._leave_answer(now, cut=True)

    def _pace(self) -> None:
        """The panel gets no more than it can keep. It says what it has played."""
        while self._queue and self.state is not State.CLOSED:
            turn, pcm = self._queue[0]
            if pcm is None:
                self._hands.tell({"live": "said", "t": turn})
            elif self._behind() < self._limits.window:
                # Counted when it is sent: what is thrown away here has no number.
                self._sent = (self._sent + 1) % _COUNTS
                self._hands.tell(
                    {"live": "sound", "t": turn, "n": self._sent, "pcm": pcm}
                )
            else:
                return
            self._queue.popleft()

    # ---------- The tools

    def _cancel(self, ids: list[str]) -> None:
        for one in ids:
            self._cancelled.add(one)
            if one in self._ran:
                key, at, result = self._ran[one]
                self._void[key] = at, result

    def _called(self, now: float, calls: list[ToolCall]) -> None:
        fresh = [call for call in calls if call.id not in self._known]
        self._known.update(call.id for call in fresh)
        if not fresh:
            return
        if self._dropping:
            self._fed_at = now
            self._hands.answer([(call, STOPPED) for call in fresh])
            return
        self._rounds += self._batch is None
        self._asked += len(fresh)
        if self._rounds > _ROUNDS or self._asked > _CALLS:
            # It asks and asks and never comes to an end: nothing more is done for it.
            self._enough("google")
            return
        self._answers(now)
        if self._batch:
            self._batch.calls += fresh
            return
        self._batch = _Batch(fresh)
        self._hands.work()

    def next_call(self, now: float) -> ToolCall | None:
        """What to carry out now; also when Google or the panel has gone since: the
        user has said it. None: that was all, and Google has its answer."""
        batch = self._batch
        if batch is None:
            return None
        while batch.at < len(batch.calls):
            call = batch.calls[batch.at]
            if batch.at < batch.halted or call.id in self._cancelled:
                result = CANCELLED
            elif self._by_user:
                result = STOPPED
            elif _same(call) in self._slow:
                result = RUNNING
            elif (old := self._void.pop(_same(call), None)) and now - old[0] < _AGAIN:
                result = old[1]  # Google thinks it was not done. It was.
            else:
                self._tool(call, "run")
                return call
            batch.results[call.id] = result
            batch.at += 1
        self._batch = None
        self._finish(now, batch)
        return None

    def ran(  # noqa: PLR0913 -- all there is to say of one call
        self,
        now: float,
        call: ToolCall,
        result: dict[str, Any],
        state: str,
        *,
        text: str | None = None,
        phone: dict[str, Any] | None = None,
    ) -> None:
        """A tool is done, or takes so long that Google gets an error for now."""
        self._ran[call.id] = key, *_ = _same(call), now, result
        if state == "late":
            self._slow.add(key)
        if call.id in self._cancelled:
            self._void[key] = now, result
        self._phone = self._phone or phone
        if self._batch:
            self._batch.results[call.id] = result
            self._batch.at += 1
        self._tool(call, state, text)

    def ran_late(self, call: ToolCall) -> None:
        """What took too long for Google is done now, or has failed."""
        self._slow.discard(_same(call))

    def _tool(self, call: ToolCall, state: str, text: str | None = None) -> None:
        if self.state is not State.CLOSED:
            self._hands.tell_tool(self.turn, call, state, text)

    def _finish(self, now: float, batch: _Batch) -> None:
        if self.state is State.CLOSED:
            return
        if self._phone:
            self._hands.tell({"live": "call", "call": self._phone})
            self.end("call")
            return
        if self._gone:
            self.end(self._gone, show=True)
            return
        answers = [
            (call, batch.results[call.id])
            for call in batch.calls
            if call.id not in self._cancelled
        ]
        self._news_at = self._dropped_at = now  # Google's clock starts here
        if answers:
            self._fed_at = now
            self._hands.answer(answers)
        if self._cut_wait:
            self._to_listen(now, self._patient())

    # ---------- Back to the microphone, and the end

    def _patient(self) -> float:
        """Who cuts an answer off wants to say something."""
        return max(self._limits.first_s, self._limits.follow_up_s)

    def _leave_answer(self, now: float, *, cut: bool) -> None:
        if self._batch is not None:
            self._cut_wait = True
        elif self._gone:
            self.end(self._gone)
        else:
            self._to_listen(now, self._patient() if cut else self._limits.follow_up_s)

    def _to_listen(self, now: float, wait: float) -> None:
        self.state, self._since = State.LISTEN, now
        self._cut_wait = self._owed = False
        self._rounds = self._asked = 0
        self._until = now + wait
        if self._closing:
            self.end(self._closing)

    def _speaking(self, now: float) -> bool:
        return self._owed or now - self._loud_at < 1

    def gone(self, now: float, why: str) -> None:
        """Google has hung up. What it said before is still played."""
        if self.state is State.CLOSED or self._gone:
            return
        if self.state is State.ANSWER and (
            self._batch is not None or self._dropping or not self._cycle
        ):
            self._gone = why
            if self._cycle:
                self._complete()
            self._pace()
        else:
            show = self.state is State.ANSWER or self._speaking(now)
            self.end(why, show=show)

    def leave(self, *, by_user: bool) -> None:
        """The panel has gone. What a user stopped is not begun any more."""
        if self.state is not State.CLOSED:
            self._by_user = by_user
            self.end("off" if by_user else "lost")

    def _enough(self, why: str) -> None:
        """Over in the middle of an answer. What has not begun stays undone."""
        self._by_user = True
        self.end(why, show=True)

    def end(self, why: str, *, show: bool = False) -> None:
        """Over, once."""
        if self.state is State.CLOSED:
            return
        fallback = self.state in (State.OPENING, State.WAIT_GO)
        self.state = State.CLOSED
        self._forget_answer()
        self._early.clear()
        self._hands.ended(why, fallback=fallback, show=show)

    def tick(self, now: float) -> None:
        """A few times a second: who is late?"""
        if self.state is State.OPENING:
            if now - self._since >= OPEN:
                self.end("google")
        elif self.state is State.WAIT_GO:
            if now - self._since >= _GO_LIMIT:
                self.end("lost")
        elif self.state is State.CLOSED:
            return
        elif now - self._seen >= _LOST:
            self.end("lost")
        else:
            if now >= self._end_at and not self._closing:
                self._closing = self._limits.last
            if self._closing and now >= self._end_at + _OVERTIME:
                # An answer, or its tools, without end: the time is up all the same.
                self._enough(self._closing)
                return
            if self.state is State.LISTEN:
                self._wait_listening(now)
            else:
                self._wait_answer(now)

    def _wait_listening(self, now: float) -> None:
        if self._closing:
            if not (speaks := self._speaking(now)) or now >= self._end_at + _LAST_WORD:
                self.end(self._closing, show=speaks)
        elif self._dropping and now - self._dropped_at >= _DROP:
            self.gone(now, "google")
        elif now >= self._until:
            if self._owed:
                self.end("google", show=True)
            elif not self._speaking(now) or now >= self._until + _PATIENCE:
                self.end("idle")

    def _wait_answer(self, now: float) -> None:
        if now - self._fed_at >= _ALIVE and not self._gone:
            self._fed_at = now
            self._hands.hear(bytes(_SECOND * FRAME_MS // 1000))
        if self._batch is not None:
            return  # each tool has its own limit
        if self._dropping:
            if now - self._dropped_at >= _DROP:
                self.gone(now, "google")
        elif self._cycle:
            # Without a `generationComplete` it is silent until it thinks all is played.
            if now - self._news_at >= _REPLY + self._frames * FRAME_MS / 1000:
                self.gone(now, "google")
        elif now - self._news_at >= _STUCK:
            self.end("lost")
