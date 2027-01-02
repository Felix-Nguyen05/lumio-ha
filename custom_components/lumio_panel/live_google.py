# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""One open line to Gemini Live: speech goes in, speech comes out (C-076).

Only the line itself. Who may speak when, what a tool may do and when it all ends is
decided in `live.py`. The key goes into one header and into nothing else: no address, no
log, no error text. Google's own library is not used, as Home Assistant changes its
version with every release.
https://aistudio.google.com/api-reference/live
"""

import asyncio
import base64
import binascii
import json
import logging
from contextlib import suppress
from dataclasses import dataclass, field
from importlib import import_module
from typing import TYPE_CHECKING, Any

from aiohttp import (
    ClientError,
    ClientWSTimeout,
    WSMsgType,
    WSServerHandshakeError,
)
from homeassistant.helpers.json import json_dumps

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from aiohttp import ClientSession, ClientWebSocketResponse
    from homeassistant.helpers import llm

_LOGGER = logging.getLogger(__name__)
HOST = "https://generativelanguage.googleapis.com"
PATH = "/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"
# The newest one first. The free quota of the second has no limit for the day.
MODELS = ("gemini-live-1", "gemini-4-live")
RATE_IN, RATE_OUT = 16_000, 24_000
_CLOSE_LIMIT = 2.0
_MOST = 16 << 20  # bytes in one message
# A session keeps what was said as sound, and each turn pays for all of it again.
_COMPRESS_AT, _COMPRESS_TO = 24_000, 12_000  # tokens

# What went wrong, for `live.py` and the panel.
KEY = "key"  # Google does not take the key
QUOTA = "quota"  # no requests left, or too many at once
MODEL = "model"  # this key has no such model, or it refuses these settings
OFFLINE = "offline"  # no way to Google
CLOSED = "closed"  # the line is gone

_UNAUTHORIZED = (401, 403)
_TOO_MANY = 429
_BAD_DATA = 1007


class LiveError(Exception):
    """The line could not be opened, or it broke. `code` is one of those above."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class ToolCall:
    """Google wants something done, and waits for the answer under this id."""

    id: str
    name: str
    args: dict[str, Any]


@dataclass(slots=True)
class News:
    """One message from Google; several things can come in the same one."""

    sound: bytes = b""  # PCM16LE, RATE_OUT
    heard: str = ""  # what the user said, piece by piece
    says: str = ""  # what the answer says, piece by piece
    interrupted: bool = False  # the user spoke: what is still to be played is void
    generated: bool = False  # all of the answer has been sent
    done: bool = False  # the turn is over
    calls: list[ToolCall] = field(default_factory=list)
    cancelled: list[str] = field(default_factory=list)  # ids of calls
    leaving: bool = False  # Google closes this line soon
    tokens: int = 0  # of this turn, in and out


def _sound(content: dict[str, Any]) -> bytes:
    pcm = b""
    for part in (content.get("modelTurn") or {}).get("parts") or ():
        blob = part.get("inlineData") or {}
        if str(blob.get("mimeType", "")).startswith("audio/pcm"):
            with suppress(binascii.Error, TypeError, ValueError):
                pcm += base64.b64decode(blob.get("data") or "")
    return pcm


def read(message: dict[str, Any]) -> News:
    """Google's message in our words. What is not known is left out."""
    content = message.get("serverContent") or {}
    return News(
        sound=_sound(content),
        heard=(content.get("inputTranscription") or {}).get("text") or "",
        says=(content.get("outputTranscription") or {}).get("text") or "",
        interrupted=content.get("interrupted") is True,
        generated=content.get("generationComplete") is True,
        done=content.get("turnComplete") is True,
        calls=[
            ToolCall(call["id"], call["name"], call.get("args") or {})
            for call in (message.get("toolCall") or {}).get("functionCalls") or ()
            if call.get("id") and call.get("name")
        ],
        cancelled=list((message.get("toolCallCancellation") or {}).get("ids") or ()),
        leaving="goAway" in message,
        tokens=(message.get("usageMetadata") or {}).get("totalTokenCount") or 0,
    )


# ---------- Tools ----------

_KEYS = frozenset(
    {
        "anyOf",
        "description",
        "enum",
        "format",
        "items",
        "maxItems",
        "maxLength",
        "maximum",
        "minItems",
        "minLength",
        "minimum",
        "nullable",
        "pattern",
        "properties",
        "required",
        "title",
        "type",
    }
)
_FORMATS = {
    "string": ("enum", "date-time"),
    "number": ("float", "double"),
    "integer": ("int32", "int64"),
}


def _schema(schema: dict[str, Any]) -> dict[str, Any]:
    """An OpenAPI schema in the smaller form that Gemini takes."""
    if several := schema.get("allOf"):
        return _schema(next((one for one in several if "type" in one), several[0]))
    kind = schema.get("type")
    out: dict[str, Any] = {}
    for key, value in schema.items():
        if key not in _KEYS:
            continue
        if key == "type":
            out[key] = str(value).upper()
        elif key == "format":
            if value in _FORMATS.get(str(kind), ()):
                out[key] = value
        elif key == "items":
            out[key] = _schema(value)
        elif key == "properties":
            out[key] = {name: _schema(one) for name, one in value.items()}
        elif key == "anyOf":
            out[key] = [_schema(one) for one in value]
        else:
            out[key] = value
    if out.get("enum") and out.get("type") != "STRING":
        out |= {"type": "STRING", "enum": [str(one) for one in out["enum"]]}
    if out.get("type") == "OBJECT" and not out.get("properties"):
        # Gemini refuses an object that says nothing of what is in it.
        out |= {"properties": {"json": {"type": "STRING"}}, "required": []}
    return out


def _to_openapi() -> Callable[..., dict[str, Any]]:
    try:
        convert: Callable[..., dict[str, Any]] = import_module("probatio").to_openapi
    except ImportError, AttributeError:  # before Home Assistant 2026.9
        convert = import_module("voluptuous_openapi").convert
    return convert


def declarations(
    tools: Iterable[llm.Tool], serializer: Callable[[Any], Any] | None
) -> list[dict[str, Any]]:
    """Home Assistant's tools as Gemini wants to read them.

    BLOCKING: nothing is said about a light before the light has answered.
    """
    convert, found = _to_openapi(), []
    for tool in tools:
        one: dict[str, Any] = {"name": tool.name, "behavior": "BLOCKING"}
        if tool.description:
            one["description"] = tool.description
        if tool.parameters.schema:
            one["parameters"] = _schema(
                convert(tool.parameters, custom_serializer=serializer)
            )
        found.append(one)
    return found


# ---------- The line ----------


def setup(  # noqa: PLR0913 -- what Google wants to know before the first word
    *,
    model: str,
    voice: str | None,
    language: str,
    prompt: str,
    tools: list[dict[str, Any]],
    silence_ms: int,
) -> dict[str, Any]:
    """The first message of a line."""
    speech: dict[str, Any] = {"languageCode": language}
    if voice:
        speech["voiceConfig"] = {"prebuiltVoiceConfig": {"voiceName": voice}}
    return {
        "model": f"models/{model}",
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": speech,
            "thinkingConfig": {"thinkingLevel": "MINIMAL"},
        },
        "systemInstruction": {"parts": [{"text": prompt}]},
        **({"tools": [{"functionDeclarations": tools}]} if tools else {}),
        "realtimeInputConfig": {
            "automaticActivityDetection": {"silenceDurationMs": silence_ms}
        },
        "inputAudioTranscription": {},
        "outputAudioTranscription": {},
        "contextWindowCompression": {
            "triggerTokens": _COMPRESS_AT,
            "slidingWindow": {"targetTokens": _COMPRESS_TO},
        },
    }


def _why(code: int | None, reason: str) -> str:
    """Google names the cause only in English words next to a general number."""
    words = reason.lower()
    if "api key" in words or "api_key" in words or "permission" in words:
        return KEY
    if "quota" in words or "exhausted" in words or "rate limit" in words:
        return QUOTA
    if "not found" in words or "not supported" in words or "invalid" in words:
        return MODEL
    return MODEL if code == _BAD_DATA else CLOSED


class Line:
    """Open from `open` to `close`; one reader, any number of senders."""

    def __init__(self, session: ClientSession, key: str, host: str = HOST) -> None:
        self._session, self._key, self._host = session, key, host
        self._socket: ClientWebSocketResponse | None = None

    async def open(self, first: dict[str, Any], limit: float = 6.0) -> None:
        """Connect and agree on the settings in `limit` seconds, or raise LiveError."""
        try:
            async with asyncio.timeout(limit):
                self._socket = await self._session.ws_connect(
                    self._host + PATH,
                    headers={"x-goog-api-key": self._key},
                    max_msg_size=_MOST,
                    timeout=ClientWSTimeout(ws_close=_CLOSE_LIMIT),
                )
                await self._send({"setup": first})
                while "setupComplete" not in await self._next():
                    pass
        except LiveError:
            await self.close()
            raise
        except WSServerHandshakeError as err:
            # Only its number: the error carries the request with the key in it.
            code = {_TOO_MANY: QUOTA, **dict.fromkeys(_UNAUTHORIZED, KEY)}.get(
                err.status, OFFLINE
            )
            raise LiveError(code) from None
        except (TimeoutError, ClientError, OSError) as err:
            await self.close()
            _LOGGER.debug("No line to Gemini Live: %s", type(err).__name__)
            raise LiveError(OFFLINE) from None

    async def speech(self, pcm: bytes) -> None:
        """What the microphone heard, PCM16LE at RATE_IN."""
        blob = {
            "data": base64.b64encode(pcm).decode(),
            "mimeType": f"audio/pcm;rate={RATE_IN}",
        }
        await self._send({"realtimeInput": {"audio": blob}})

    async def pause(self) -> None:
        """The microphone is closed for now: what came so far is all there is."""
        await self._send({"realtimeInput": {"audioStreamEnd": True}})

    async def answer(self, answers: list[tuple[ToolCall, dict[str, Any]]]) -> None:
        """What the tools have to say, all that were asked for in one message."""
        said = [
            {"id": call.id, "name": call.name, "response": response}
            for call, response in answers
        ]
        await self._send({"toolResponse": {"functionResponses": said}})

    async def news(self) -> News:
        """The next message. LiveError once the line is gone."""
        return read(await self._next())

    async def close(self) -> None:
        """Hang up. Nothing comes after it, and it may be done twice."""
        socket, self._socket = self._socket, None
        if socket is not None:
            with suppress(ClientError, OSError, RuntimeError):
                await socket.close()

    async def _send(self, message: dict[str, Any]) -> None:
        if self._socket is None or self._socket.closed:
            raise LiveError(CLOSED)
        try:
            await self._socket.send_str(json_dumps(message))
        except ClientError, OSError, RuntimeError:
            raise LiveError(CLOSED) from None

    async def _next(self) -> dict[str, Any]:
        while (socket := self._socket) is not None:
            message = await socket.receive()
            # Google sends its JSON in binary messages.
            if message.type in (WSMsgType.TEXT, WSMsgType.BINARY):
                try:
                    data = json.loads(message.data)
                except ValueError:
                    continue
                if isinstance(data, dict):
                    return data
                continue
            reason = message.extra if message.type is WSMsgType.CLOSE else ""
            code = socket.close_code
            _LOGGER.debug("Gemini Live closed the line: %s", code)
            raise LiveError(_why(code, reason or ""))
        raise LiveError(CLOSED)
