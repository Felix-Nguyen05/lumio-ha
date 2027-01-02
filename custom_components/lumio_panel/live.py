# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Talking with Gemini Live at a panel (C-076).

The panel only records and plays. Home Assistant holds the line to Google, as the key
and the devices are here; `live_google.py` is that line and `live_bridge.py` says whose
turn it is. This file connects the three, carries out what Google asks for and watches
the cost. Off until somebody turns it on for a panel. Without it, and whenever it cannot
start, the panel uses `voice_run` as before.

What is said goes to Google. It is neither stored nor logged here.
"""

import asyncio
import base64
import logging
from dataclasses import dataclass, field, replace
from functools import partial
from typing import TYPE_CHECKING, Any, NamedTuple

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.websocket_api.decorators import websocket_command
from homeassistant.core import Context, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, TemplateError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers import llm
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.template import Template
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from . import live_google, live_words, voice, voice_guard, voice_readers
from .const import DOMAIN
from .live_bridge import FRAME_MS, OPEN, Bridge, Limits, State

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from homeassistant.components.websocket_api.connection import ActiveConnection

    from .coordinator import LumioConfigEntry
    from .live_google import ToolCall

_LOGGER = logging.getLogger(__name__)
# All of these are first guesses until they are measured on a real panel.
WINDOW = 50  # frames on their way to the speaker: 2 s
TAIL_MS = 300  # how long a panel calls its frames echo after its speaker went quiet
OPEN_MS = 3000  # then the panel goes the old way
_TICK = 0.25  # s
_GRACE = 0.1  # s in which Google can still take a call back
_TOOL_LIMIT = 10.0  # s, then Google gets an error and the tool goes on
_LATE = 5.0  # s in which a panel may still send frames of what is over

SESSION = 300.0  # s, the longest conversation
DAY = 30 * 60.0  # s a day for all panels together
MOST = 2  # conversations at once
_SHORTEST = 20.0  # s: with less than that left of the day none is begun
_FAILURES, _REST = 2, 300.0  # so many in a row, then no more for so many seconds
_QUOTA_REST = 3600.0
_QUOTA_ISSUE = "live_quota"

_RULES = (
    "You are talking with somebody at a wall panel, by voice. Say one or two short "
    "sentences, no lists, no symbols, no markup. If the speech begins with a wake "
    'phrase such as "Okay Nabu", ignore that phrase. Say that something was done only '
    'after the tool has answered. If a tool answers with "say", say exactly that and '
    "do not try again. Speech that is clearly not meant for you, such as a television, "
    "gets no answer."
)
_TOO_LONG = {
    "error": "timeout",
    "error_text": "It takes long and is still running. Do not start it again.",
}
_TEXTS = {
    "google": (
        "Mất kết nối với Gemini. Bạn nói lại giúp nhé.",
        "The connection to Gemini was lost. Please say it again.",
    ),
    "limit": (
        "Cuộc trò chuyện này đã đủ dài. Muốn hỏi tiếp, bạn gọi lại nhé.",
        "This conversation has reached its limit. To go on, start a new one.",
    ),
    "quota": (
        "Khóa Gemini đã hết lượt trò chuyện trực tiếp. Bạn nói lại để hỏi trợ lý "
        "thường.",
        "The Gemini key has no live conversations left. Ask again for the normal "
        "assistant.",
    ),
    "day": (
        "Đã dùng hết thời gian trò chuyện trực tiếp của hôm nay.",
        "Today's time for live conversations is used up.",
    ),
}
_SHOWN = ("limit", "day")  # also when nobody was speaking


@dataclass(eq=False)
class _House:
    """What all panels share."""

    store: Store[dict[str, Any]]
    talks: dict[str, _Talk] = field(default_factory=dict)  # by entry id
    day: str = ""
    used: float = 0.0  # s of that day
    failures: int = 0
    rest_until: float = 0.0
    rest_why: str = ""
    model: int = 0  # of live_google.MODELS: the one that worked last

    def today(self) -> float:
        """Seconds used today."""
        if self.day != (day := dt_util.now().date().isoformat()):
            self.day, self.used, self.model = day, 0.0, 0
        return self.used

    def spend(self, seconds: float) -> None:
        self.used = self.today() + seconds
        self.store.async_delay_save(
            lambda: {"day": self.day, "seconds": round(self.used)}, 10
        )

    def resting(self, now: float) -> int:
        """Seconds until the next try; 0: now."""
        return max(0, round(self.rest_until - now))


_DATA: HassKey[_House] = HassKey(f"{DOMAIN}_live")


class _Done(NamedTuple):
    """What came of one tool."""

    result: dict[str, Any]
    state: str
    text: str | None = None
    phone: dict[str, Any] | None = None


def _plain(result: Any) -> dict[str, Any]:
    """A tool's answer as Google takes it: an object."""
    data = getattr(result, "data", result)  # llm.ToolResult since 2026.12
    return data if isinstance(data, dict) else {"output": data}


class _Talk:
    """One conversation, from `open` until `ended`. The hands of its bridge."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: LumioConfigEntry,
        connection: ActiveConnection,
        msg_id: int,
    ) -> None:
        self.hass, self.entry, self._house = hass, entry, hass.data[_DATA]
        self._connection, self._msg_id = connection, msg_id
        self._config: dict[str, Any] = entry.data.get(voice.VOICE, {})
        self._language: str = self._config.get("language") or "vi"
        session = voice.session_settings(self._config)
        left = DAY - self._house.today()
        self._silence_ms: int = session["end_silence_ms"]
        # Who wants one question at a time has the other assistant.
        self.limits = Limits(
            window=WINDOW,
            follow_up_s=session["follow_up_window_s"],
            session_s=min(SESSION, left),
            last="limit" if left > SESSION else "day",
        )
        self.begun = self.now()
        self.bridge = Bridge(self, self.begun, self.limits)
        self._line = live_google.Line(
            async_get_clientsession(hass),
            voice.assistant_key(hass, self._config) or "",
            live_google.HOST,
        )
        self.handler, self._unregister = connection.async_register_binary_handler(
            self._frame
        )
        connection.subscriptions[msg_id] = self._left
        self._outbox: asyncio.Queue[Callable[[], Awaitable[None]]] = asyncio.Queue()
        self._api: llm.APIInstance | None = None
        self._shown = "idle"
        self._task: asyncio.Task[None] | None = None
        self._timer: asyncio.TimerHandle | None = None

    def now(self) -> float:
        return self.hass.loop.time()

    # ---------- The hands of the bridge

    def tell(self, event: dict[str, Any]) -> None:
        if pcm := event.get("pcm"):
            event = {**event, "pcm": base64.b64encode(pcm).decode()}
        self._connection.send_event(self._msg_id, event)

    def hear(self, pcm: bytes) -> None:
        self._outbox.put_nowait(partial(self._line.speech, pcm))

    def pause(self) -> None:
        self._outbox.put_nowait(self._line.pause)

    def answer(self, answers: list[tuple[ToolCall, dict[str, Any]]]) -> None:
        self._outbox.put_nowait(partial(self._line.answer, answers))

    def work(self) -> None:
        # Not a task of the entry or of the panel's line: what has begun is finished,
        # whoever hangs up in the meantime.
        self.hass.async_create_task(self._work(), "Lumio live tools")

    def tell_tool(
        self, turn: int, call: ToolCall, state: str, text: str | None
    ) -> None:
        event = {"live": "tool", "t": turn, "name": call.name, "state": state}
        vi = self._language == "vi"
        try:
            what = live_words.what(self.hass, call.name, call.args, vi=vi)
        except Exception:  # words for the eye only: Google may send what it likes
            what = None
        if what:
            event["what"] = what
        self.tell({**event, "text": text} if text else event)

    def ended(self, why: str, *, fallback: bool, show: bool) -> None:
        house, now = self._house, self.now()
        if self._task:
            del house.talks[self.entry.entry_id]
            if self.bridge.begun is not None:
                house.spend(now - self.bridge.begun)
            self._judge(why, now, failed=fallback or show)
        event: dict[str, Any] = {"live": "ended", "why": why, "fallback": fallback}
        if not fallback and (show or why in _SHOWN):
            words = _TEXTS.get(why, _TEXTS["google"])
            event["text"] = words[self._language != "vi"]
        if wait := house.resting(now):
            event["retry_s"] = wait
        self.tell(event)
        # For the diagnostics, like the turns of `voice_run`. No words in it.
        voice.async_turns(self.hass, self.entry.entry_id).append(
            {
                "at": dt_util.utcnow().isoformat(timespec="seconds"),
                "result": f"live_{why}",
                "answers": self.bridge.turn,
                "ended": round(now - self.begun, 2),
            }
        )
        self._show()
        # Frames that are on their way are no error.
        self.hass.loop.call_later(_LATE, self._unregister)
        if self._timer and self._task:
            self._timer.cancel()
            self._task.cancel()

    def _show(self) -> None:
        """The entity of the assistant follows (C-066)."""
        state = {
            State.LISTEN: "listening",
            State.ANSWER: "responding" if self.bridge.speaks else "processing",
        }.get(self.bridge.state, "idle")
        if self._task and state != self._shown:
            self._shown = state
            voice.show_assistant(self.hass, self.entry, state)

    def _judge(self, why: str, now: float, *, failed: bool) -> None:
        """Google that fails again and again is left alone for a while."""
        house = self._house
        if why == "quota":
            house.rest_until, house.rest_why = now + _QUOTA_REST, why
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                _QUOTA_ISSUE,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=_QUOTA_ISSUE,
            )
        elif failed and why in ("google", "setup"):
            house.failures += 1
            if house.failures >= _FAILURES:
                house.failures = 0
                house.rest_until, house.rest_why = now + _REST, why
        elif self.bridge.answered:
            house.failures = 0

    # ---------- The panel

    @callback
    def _frame(
        self, _hass: HomeAssistant, _from: ActiveConnection, data: bytes
    ) -> None:
        self.bridge.frame(self.now(), data)
        self._show()

    @callback
    def _left(self) -> None:
        """Somebody closed it, or the connection is gone: then this is still in the
        list of what the connection was subscribed to."""
        gone = self._msg_id in self._connection.subscriptions
        self.bridge.leave(by_user=not gone)

    # ---------- Google

    def start(self) -> None:
        self._house.talks[self.entry.entry_id] = self
        self._tick()
        self._task = self.entry.async_create_background_task(
            self.hass, self._run(), "Lumio live"
        )

    @callback
    def _tick(self) -> None:
        self._timer = self.hass.loop.call_later(_TICK, self._tick)
        if not voice.live_settings(self.entry.data.get(voice.VOICE, {}))["on"]:
            self.bridge.leave(by_user=True)  # turned off while somebody talks
        self.bridge.tick(self.now())

    async def _run(self) -> None:
        """The line to Google, from the first word to the last."""
        sender: asyncio.Task[None] | None = None
        try:
            model = await self._open()
            if not self.bridge.ready(self.now()):
                return
            ir.async_delete_issue(self.hass, DOMAIN, _QUOTA_ISSUE)
            self.tell({"live": "ready", "voice": self._voice(), "model": model})
            sender = self.entry.async_create_background_task(
                self.hass, self._send(), "Lumio live, to Google"
            )
            while True:
                self.bridge.news(self.now(), await self._line.news())
                self._show()
        except live_google.LiveError as err:
            self._lost(err)
        except asyncio.CancelledError:  # the panel is removed or loaded again
            self.bridge.leave(by_user=True)
            raise
        except HomeAssistantError, TemplateError:
            _LOGGER.warning("Gemini Live could not be set up", exc_info=True)
            self.bridge.end("setup")
        except Exception:
            _LOGGER.exception("A conversation with Gemini Live broke off")
            self.bridge.end("setup")
        finally:
            if sender:
                sender.cancel()
            await self._line.close()

    def _lost(self, err: live_google.LiveError) -> None:
        why = {
            live_google.QUOTA: "quota",
            live_google.KEY: "setup",
            live_google.MODEL: "setup",
        }.get(err.code, "google")
        if why == "setup":
            _LOGGER.warning("Gemini Live refused the %s", err.code)
        self.bridge.gone(self.now(), why)

    async def _send(self) -> None:
        """One after the other, so that Google hears it in the order it was said."""
        try:
            while True:
                await (await self._outbox.get())()
        except live_google.LiveError as err:
            self._lost(err)

    async def _open(self) -> str:
        """The newest model this key has, or has requests left for."""
        settings = {
            "voice": self._voice(),
            "language": voice.LANGUAGES[self._language],
            "silence_ms": self._silence_ms,
            **await self._instructions(),
        }
        house, models = self._house, live_google.MODELS
        for number in range(house.model, len(models)):
            limit = max(0.1, self.begun + OPEN - self.now())
            try:
                await self._line.open(
                    live_google.setup(model=models[number], **settings), limit
                )
            except live_google.LiveError as err:
                if err.code not in (
                    live_google.QUOTA,
                    live_google.MODEL,
                ) or number + 1 == len(models):
                    raise
            else:
                house.model = number
                return models[number]
        raise AssertionError

    def _voice(self) -> str:
        return voice.live_voice(self.hass, self._config)

    async def _instructions(self) -> dict[str, Any]:
        """The rules of this assistant, what Home Assistant says of the home, and its
        tools: the same the slower assistant has."""
        agent = voice.assistant_agent(self.hass, self._config)
        device = (
            dr.async_get(self.hass).async_get_device_by_identifier(
                (DOMAIN, self.entry.unique_id), self.entry.entry_id
            )
            if self.entry.unique_id
            else None
        )
        context = llm.LLMContext(
            platform=DOMAIN,
            context=self._context(),
            language=self._language,
            assistant="conversation",
            device_id=device.id if device else None,
        )
        if apis := agent.get("llm_hass_api"):
            self._api = await llm.async_get_api(self.hass, apis, context)
        parts = [self._render(agent.get("prompt") or "", context), _RULES]
        tools: list[dict[str, Any]] = []
        if self._api:
            parts.append(self._api.api_prompt)
            tools = live_google.declarations(
                self._api.tools, self._api.custom_serializer
            )
        now = dt_util.now()
        parts.append(f"It is {now:%H:%M} on {now:%A}, {now:%Y-%m-%d}.")
        return {"prompt": "\n".join(part for part in parts if part), "tools": tools}

    def _render(self, prompt: str, context: llm.LLMContext) -> str:
        """As Home Assistant does it for its own agents."""
        rendered: str = Template(prompt, self.hass).async_render(
            {
                "ha_name": self.hass.config.location_name,
                "user_name": None,
                "llm_context": context,
            },
            parse_result=False,
        )
        return rendered

    def _context(self) -> Context:
        return Context(user_id=self._connection.user.id)

    # ---------- The tools

    async def _work(self) -> None:
        await asyncio.sleep(_GRACE)
        try:
            while call := self.bridge.next_call(self.now()):
                tool = self.hass.async_create_task(
                    self._carry_out(call), "Lumio live tool"
                )
                await asyncio.wait({tool}, timeout=_TOOL_LIMIT)
                if tool.done():
                    done = tool.result()
                else:
                    done = _Done(_TOO_LONG, "late")
                    tool.add_done_callback(partial(self._after_all, call))
                self.bridge.ran(
                    self.now(),
                    call,
                    done.result,
                    done.state,
                    text=done.text,
                    phone=done.phone,
                )
        except Exception:
            # Nobody else ends a conversation that waits for its tools.
            _LOGGER.exception("The tools of a live conversation broke off")
            self.bridge.end("setup", show=True)

    @callback
    def _after_all(self, call: ToolCall, tool: asyncio.Task[_Done]) -> None:
        """It took too long for Google. The panel still gets to know."""
        self.bridge.ran_late(call)
        if not tool.cancelled() and self.bridge.state is not State.CLOSED:
            done = tool.result()
            self.tell_tool(self.bridge.turn, call, done.state, done.text)

    async def _carry_out(self, call: ToolCall) -> _Done:
        """One tool, and a voice turn of its own: C-038 knows it by this very task and
        by its context. A turn for the whole conversation would call it voice whatever
        happens at home for minutes."""
        context = self._context()
        run = voice_guard.async_start_run(self.hass, self.entry, context)
        state = "ok"
        try:
            if self._api is None:
                raise HomeAssistantError("No tools")
            api = replace(
                self._api, llm_context=replace(self._api.llm_context, context=context)
            )
            result = _plain(
                await api.async_call_tool(llm.ToolInput(call.name, call.args))
            )
            if result.get("response_type") == "error" or "error" in result:
                state = "error"
        except (HomeAssistantError, vol.Invalid) as err:
            result = {"error": type(err).__name__, "error_text": str(err)}
            state = "error"
        except Exception as err:
            _LOGGER.exception("The tool %s failed", call.name)
            result, state = {"error": type(err).__name__}, "error"
        finally:
            run.active = False
        if run.refused:
            say = voice_guard.refusal(run, self._language)
            return _Done({"error": "refused", "say": say}, "refused", say, run.call)
        return _Done(result, state, None, run.call)


def _refusal(hass: HomeAssistant, entry: LumioConfigEntry) -> str | None:
    """Why no conversation is begun, if so."""
    house, config = hass.data[_DATA], entry.data.get(voice.VOICE, {})
    if not voice.live_settings(config)["on"]:
        return "off"
    if not voice.assistant_key(hass, config):
        return "setup"
    if house.resting(hass.loop.time()):
        return house.rest_why
    if DAY - house.today() < _SHORTEST:
        return "day"
    others = [one for one in house.talks if one != entry.entry_id]
    return "busy" if len(others) >= MOST else None


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/live/open",
        vol.Optional("device_id"): str,
    }
)
@callback
def _ws_open(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """A panel wants to talk. It hears at once where to send its frames, and the rest
    as events: also that there is nobody, and it is to go the old way."""
    try:
        entry = voice.run_entry(hass, connection.user, msg)
    except HomeAssistantError:
        entry = None
    if entry is None:
        connection.send_error(msg["id"], "not_configured", "Lumio voice is not set up")
        return
    talk = _Talk(hass, entry, connection, msg["id"])
    connection.send_result(
        msg["id"],
        {
            "handler": talk.handler,
            "frame_ms": FRAME_MS,
            "window": WINDOW,
            "tail_ms": TAIL_MS,
            "open_ms": OPEN_MS,
            "first_s": talk.limits.first_s,
            "follow_up_s": talk.limits.follow_up_s,
        },
    )
    if why := _refusal(hass, entry):
        talk.bridge.end(why)
        return
    if old := hass.data[_DATA].talks.get(entry.entry_id):
        old.bridge.end("replaced")
    talk.start()


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/live/voices",
        vol.Optional("lang", default="vi"): vol.In(("vi", "en")),
        vol.Optional("device_id"): str,
    }
)
@callback
def _ws_voices(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """The voices of Gemini Live, the one of this panel, and the minutes used today.
    `reader` is the same voice in the list of C-054, where it can be listened to."""
    try:
        entry = voice.run_entry(hass, connection.user, msg)
    except HomeAssistantError:
        entry = None
    if entry is None:
        connection.send_error(msg["id"], "not_configured", "Lumio voice is not set up")
        return
    config = entry.data.get(voice.VOICE, {})
    engine = voice.gemini_reader(hass, config)
    connection.send_result(
        msg["id"],
        {
            "now": voice.live_voice(hass, config),
            "own": voice.live_settings(config)["voice"],
            "agreed": voice.live_settings(config)["agreed"],
            "same": voice.live_voice(hass, config, own=False),
            "used": round(hass.data[_DATA].today() / 60),  # minutes of today
            "day": round(DAY / 60),
            "voices": [
                {**one, "reader": f"{engine}|{one['id']}" if engine else None}
                for one in voice_readers.stars(int(msg["lang"] == "en"))
            ],
        },
    )


async def async_setup(hass: HomeAssistant) -> None:
    store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.live")
    saved = await store.async_load() or {}
    hass.data[_DATA] = _House(
        store, day=saved.get("day", ""), used=float(saved.get("seconds", 0))
    )
    websocket_api.async_register_command(hass, _ws_open)
    websocket_api.async_register_command(hass, _ws_voices)
