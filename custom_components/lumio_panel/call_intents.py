# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Calling a room with the voice (C-059).

"Gọi phòng bếp" is a turn of the assistant before the call. Home Assistant does not
call: it only finds the room and tells the panel that heard the sentence, on the very
connection the sentence came from, and the panel calls. Anybody with an account may
start the assistant in the name of any panel, and would hear another room that way.
"""

from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import intent

from . import house_call, panel_room, voice_guard
from .const import DOMAIN

if TYPE_CHECKING:
    from .coordinator import LumioConfigEntry

_SAYS = {
    "calling": ("Đang gọi {room}.", "Calling {room}."),
    "nobody": (
        "{room} chưa có màn Lumio nào để gọi.",
        "There is no Lumio panel to call in {room}.",
    ),
    "busy": ("{room} đang có cuộc gọi khác.", "{room} is in another call."),
    "off": ("{room} chưa bật gọi thoại.", "Calls are turned off in {room}."),
    "old": (
        "Màn ở {room} cần cập nhật để gọi được.",
        "The panel in {room} needs an update before it can be called.",
    ),
    "offline": ("Màn ở {room} đang mất kết nối.", "The panel in {room} is offline."),
    "here": (
        "Gọi thoại đang tắt trên màn này. Bạn bật trong Cài đặt.",
        "Calls are turned off on this panel. You can turn them on in Settings.",
    ),
    "panel": (
        "Hãy nói câu này với màn Lumio.",
        "Please say this to a Lumio panel.",
    ),
    "none": ("Hiện không có cuộc gọi nào.", "There is no call right now."),
    "done": ("Xong.", "Done."),
}


def _answer(intent_obj: intent.Intent, key: str, room: str = "") -> Any:
    response = intent_obj.create_response()
    vi = (intent_obj.language or "").startswith("vi")
    response.async_set_speech(_SAYS[key][0 if vi else 1].format(room=room))
    return response


def _plain(text: str) -> str:
    """Without "room", which one says and the other writes, or the other way round."""
    words = " ".join(text.casefold().split())
    return words.removeprefix("phòng ").removesuffix(" room")


class _Handler(intent.IntentHandler):
    """Of a sentence that only the panel which heard it can carry out."""

    def heard_by(
        self, intent_obj: intent.Intent
    ) -> tuple[voice_guard.VoiceRun, LumioConfigEntry] | None:
        run = voice_guard.current_run()
        if run is None or not run.active:
            return None
        entry = intent_obj.hass.config_entries.async_get_entry(run.entry_id)
        return (run, entry) if entry and entry.domain == DOMAIN else None


class CallRoom(_Handler):
    intent_type = "LumioCallRoom"
    description = "Calls the Lumio panel in another room from this one"

    @property
    def slot_schema(self) -> dict[Any, Any]:
        return {
            vol.Optional("area"): intent.non_empty_string,
            vol.Optional("room"): intent.non_empty_string,
        }

    async def async_handle(self, intent_obj: intent.Intent) -> intent.IntentResponse:
        hass = intent_obj.hass
        slots = self.async_validate_slots(intent_obj.slots)
        said = str((slots.get("area") or slots.get("room") or {}).get("value", ""))
        if (heard := self.heard_by(intent_obj)) is None:
            return _answer(intent_obj, "panel")
        run, entry = heard
        if not house_call.listens(hass, entry):
            return _answer(intent_obj, "here")
        found = _find(hass, entry, said)
        if found is None:
            return _answer(intent_obj, "nobody", said)
        panel, room = found
        if panel["state"] != "ready":
            return _answer(intent_obj, panel["state"], room)
        run.call = {"do": "call", "panel": panel}
        return _answer(intent_obj, "calling", room)


def _find(
    hass: HomeAssistant, entry: LumioConfigEntry, said: str
) -> tuple[dict[str, Any], str] | None:
    """The panel that was meant; of two in a room one that can be called."""
    want, found = _plain(said), []
    for panel, other in house_call.others(hass, entry):
        names = {panel["name"]}
        if area := panel_room.room(hass, other):
            names |= {area.name, *(a for a in area.aliases if isinstance(a, str))}
        if want in map(_plain, names):
            found.append((panel, panel["room"] or panel["name"]))
    found.sort(key=lambda pair: pair[0]["state"] != "ready")
    return found[0] if found else None


class _InCall(_Handler):
    do = ""

    async def async_handle(self, intent_obj: intent.Intent) -> intent.IntentResponse:
        heard = self.heard_by(intent_obj)
        if heard is None:
            return _answer(intent_obj, "panel")
        if not house_call.in_call(intent_obj.hass, heard[1]):
            return _answer(intent_obj, "none")
        heard[0].call = {"do": self.do}
        return _answer(intent_obj, "done")


class AnswerCall(_InCall):
    intent_type, do = "LumioAnswerCall", "answer"
    description = "Answers the call that rings at this Lumio panel"


class EndCall(_InCall):
    intent_type, do = "LumioEndCall", "end"
    description = "Ends or declines the call at this Lumio panel"


@callback
def async_setup(hass: HomeAssistant) -> None:
    for handler in (CallRoom(), AnswerCall(), EndCall()):
        intent.async_register(hass, handler)
