# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""One sentence for everybody at home: shown in large letters and read aloud (C-066).

Said to a panel, asked of the assistant, or sent by an automation. Home Assistant's own
broadcast reaches only satellites that "announce", and for every device with one its
frontend offers a setup that installs the first update it finds on that device, here a
ROM, without asking. So the panels are told from here, and the other satellites too.
"""

import asyncio
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import (
    Context,
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, Unauthorized
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import intent

from . import house_call, house_message, panel_room, voice, voice_guard
from .const import DOMAIN
from .services import fail

if TYPE_CHECKING:
    from .coordinator import LumioConfigEntry

SERVICE = "broadcast"
SATELLITE = "assist_satellite"
_ANNOUNCE = 1  # AssistSatelliteEntityFeature.ANNOUNCE
_NOT_IN_A_ROOM = ("voip",)  # Home Assistant leaves it out, too: it would ring a phone
_BUSY = ("listening", "processing", "responding")
_PATIENCE = 20.0  # s for somebody who is talking to that panel
_LOOK = 0.5
_ANSWER = 4.0  # s for a panel to take the text: the one that asks waits for it

_TOO_MANY = "too_many_messages"
_SAYS = {
    "told": ("Đã nhắn {who}.", "I told {who}."),
    "away": (
        "Đã nhắn {who}. Chưa nhắn được {missed} vì đang mất kết nối.",
        "I told {who}. {missed} is offline.",
    ),
    "nobody": (
        "Chưa có màn Lumio nào khác để nhắn.",
        "There is no other Lumio panel to tell.",
    ),
    "no_room": (
        "{room} chưa có màn Lumio nào để nhắn.",
        "There is no Lumio panel to tell in {room}.",
    ),
    "offline": (
        "Chưa nhắn được: {missed} đang mất kết nối.",
        "Nobody was told: {missed} is offline.",
    ),
    "too_long": (
        "Câu này dài quá, bạn nói ngắn lại nhé.",
        "That is too long. Please make it shorter.",
    ),
    "too_many": (
        "Bạn vừa nhắn nhiều lần quá, đợi một phút nhé.",
        "That was often. Please wait a minute.",
    ),
}
_EVERYBODY = ("cả nhà", "everybody")


@dataclass(slots=True)
class Told:
    """Who got it, by name; `missed` are panels that are there but did not."""

    told: list[str] = field(default_factory=list)
    missed: list[str] = field(default_factory=list)


@callback
def _spoken(hass: HomeAssistant, entry: LumioConfigEntry, text: str) -> str:
    """The text in the voice its assistant answers with."""
    from homeassistant.components import tts  # noqa: PLC0415 -- only when used

    settings = entry.data.get(voice.VOICE, {})
    pipeline = voice._pipeline(hass, settings.get("pipeline_id"))  # noqa: SLF001
    if pipeline is None or not pipeline.tts_engine:
        return tts.generate_media_source_id(hass, text)
    options = {"voice": pipeline.tts_voice} if pipeline.tts_voice else None
    return tts.generate_media_source_id(
        hass,
        text,
        engine=pipeline.tts_engine,
        language=pipeline.tts_language,
        options=options,
    )


@callback
def _talking(hass: HomeAssistant, entry: LumioConfigEntry) -> bool:
    entity_id = er.async_get(hass).async_get_entity_id(
        SATELLITE, DOMAIN, f"{entry.unique_id}_assistant"
    )
    state = hass.states.get(entity_id) if entity_id else None
    return state is not None and state.state in _BUSY


async def _read(
    hass: HomeAssistant, context: Context, entry: LumioConfigEntry, text: str
) -> None:
    """Aloud, after who is talking to this panel. What fails is still on the screen."""
    speaker = er.async_get(hass).async_get_entity_id(
        "media_player", DOMAIN, f"{entry.unique_id}_speaker"
    )
    if speaker is None or "tts" not in hass.config.components:
        return
    waited = 0.0
    while _talking(hass, entry) and waited < _PATIENCE:
        await asyncio.sleep(_LOOK)
        waited += _LOOK
    if house_call.in_call(hass, entry):
        return
    try:
        # Who may do this was checked with the text. The speaker itself refuses the
        # account of another panel, which could play any sound there.
        await hass.services.async_call(
            "media_player",
            "play_media",
            {
                "entity_id": speaker,
                "media_content_id": _spoken(hass, entry, text),
                "media_content_type": "music",
                "announce": True,
            },
            blocking=True,
            context=Context(parent_id=context.id),
        )
    except HomeAssistantError:
        return


@callback
def _satellites(
    hass: HomeAssistant, heard: str | None, area_id: str | None
) -> dict[str, str]:
    """Entity id -> name of the voice assistants of other makers that announce."""
    found, registry = {}, er.async_get(hass)
    for state in hass.states.async_all(SATELLITE):
        entry = registry.async_get(state.entity_id)
        if (
            entry is None
            or entry.platform in (DOMAIN, *_NOT_IN_A_ROOM)
            or not entry.supported_features & _ANNOUNCE
            or state.state == STATE_UNAVAILABLE
            or (heard and entry.device_id == heard)
        ):
            continue
        device = dr.async_get(hass).async_get(entry.device_id or "")
        if area_id in (None, entry.area_id or (device and device.area_id)):
            found[state.entity_id] = state.name
    return found


async def async_tell(  # noqa: PLR0913 -- by name, and most leave them out
    hass: HomeAssistant,
    context: Context,
    text: str,
    *,
    room: str | None = None,
    devices: list[str] | None = None,
    heard: str | None = None,
) -> Told:
    """Tell everybody, those in a room, or these panels; never the one that asks.

    `heard` is the device the sentence was said to. Comes back once the panels have the
    text, not when they have read it: an answer of the assistant waits for this.
    """
    text = house_message.one_line(text)
    user = await hass.auth.async_get_user(context.user_id) if context.user_id else None
    names = panel_room.full_names(hass)
    there = house_message.others(hass, user)
    if devices is not None:
        if set(devices) - there.keys():
            raise fail("device_not_found")
        there = {device_id: there[device_id] for device_id in devices}
    may = [i for i in there if await house_message.may_write(hass, context, i)]
    if there and not may:
        raise Unauthorized(context=context)
    to = {
        device_id: there[device_id]
        for device_id in may
        if device_id != heard
        and (
            room is None
            or panel_room.is_meant(
                hass, there[device_id], names[there[device_id].entry_id], room
            )
        )
    }
    area = ar.async_get(hass).async_get_area_by_name(room) if room else None
    others = (
        _satellites(hass, heard, area.id if area else None)
        if devices is None and (area or not room)
        else {}
    )
    if user and (to or others) and house_message.too_many(hass, user):
        raise fail(_TOO_MANY)
    name, sender = house_message.sender(hass, user)
    args = {"text": text, "from": name}
    if sender:
        args["from_device"] = sender
    went = await asyncio.gather(
        *(_deliver(hass, context, device_id, args) for device_id in to)
    )
    result = Told()
    for entry, how in zip(to.values(), went, strict=True):
        if how == "sent":
            result.told.append(names[entry.entry_id])
            entry.async_create_background_task(
                hass, _read(hass, context, entry, text), "Lumio broadcast"
            )
        else:
            result.missed.append(names[entry.entry_id])
    if others:
        await hass.services.async_call(
            SATELLITE,
            "announce",
            {"entity_id": list(others), "message": text},
            context=context,
        )
        result.told += others.values()
    return result


async def _deliver(
    hass: HomeAssistant, context: Context, device_id: str, args: dict[str, str]
) -> str:
    try:
        async with asyncio.timeout(_ANSWER):
            return await house_message.deliver(hass, context, device_id, args)
    except TimeoutError:
        return "offline"


def _list(names: list[str], vi: bool) -> str:
    *most, last = names
    return f"{', '.join(most)} {'và' if vi else 'and'} {last}" if most else last


class Broadcast(intent.IntentHandler):
    """ "Thông báo cả nhà xuống ăn cơm", "nhắn phòng bếp là tôi về muộn"."""

    intent_type = "LumioBroadcast"
    description = "Shows and reads a message on the other Lumio panels at home"

    @property
    def slot_schema(self) -> dict[Any, Any]:
        return {
            vol.Required("message"): intent.non_empty_string,
            vol.Optional("area"): intent.non_empty_string,
        }

    async def async_handle(self, intent_obj: intent.Intent) -> intent.IntentResponse:
        slots = self.async_validate_slots(intent_obj.slots)
        room = slots.get("area", {}).get("value")
        text = str(slots["message"]["value"]).strip()
        run, heard = voice_guard.current_run(), intent_obj.device_id
        if run and run.active and not heard:
            entry = intent_obj.hass.config_entries.async_get_entry(run.entry_id)
            device = entry and panel_room.device_of(intent_obj.hass, entry)
            heard = device.id if device else None
        vi = (intent_obj.language or "").startswith("vi")
        words = {"room": room, "who": "", "missed": ""}
        try:
            went = await async_tell(
                intent_obj.hass,
                intent_obj.context,
                text[:1].upper() + text[1:],
                room=room,
                heard=heard,
            )
        except vol.Invalid:
            key = "too_long"
        except HomeAssistantError as err:
            if err.translation_key != _TOO_MANY:
                raise
            key = "too_many"
        else:
            if went.missed:
                words["missed"] = _list(went.missed, vi)
            if went.told:
                key = "away" if went.missed else "told"
                everybody = not room and not went.missed
                words["who"] = (
                    _EVERYBODY[0 if vi else 1] if everybody else _list(went.told, vi)
                )
            elif went.missed:
                key = "offline"
            else:
                key = "no_room" if room else "nobody"
        response = intent_obj.create_response()
        response.async_set_speech(_SAYS[key][0 if vi else 1].format(**words))
        return response


async def _service(call: ServiceCall) -> ServiceResponse:
    went = await async_tell(
        call.hass,
        call.context,
        call.data["message"],
        devices=call.data.get("device_id"),
    )
    return {"told": list(went.told), "missed": list(went.missed)}


@callback
def async_setup(hass: HomeAssistant) -> None:
    intent.async_register(hass, Broadcast())
    hass.services.async_register(
        DOMAIN,
        SERVICE,
        _service,
        vol.Schema(
            {
                vol.Required("message"): house_message.one_line,
                vol.Optional("device_id"): vol.All(cv.ensure_list, [cv.string]),
            }
        ),
        supports_response=SupportsResponse.OPTIONAL,
    )
