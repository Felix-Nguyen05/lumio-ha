# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""What a tool does, in a few words for the screen (C-076).

Google names a tool and its arguments. Whoever talks with it wants to read "bật đèn
phòng khách" and then a tick. A tool that only looks something up has no words: the
panel shows nothing for it.
"""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

_KINDS = {
    "light": ("đèn", "the lights"),
    "switch": ("công tắc", "the switches"),
    "fan": ("quạt", "the fans"),
    "cover": ("rèm, cửa", "the covers"),
    "climate": ("điều hòa", "the air conditioning"),
    "media_player": ("loa, TV", "the players"),
    "lock": ("khóa", "the locks"),
    "valve": ("van", "the valves"),
    "vacuum": ("robot hút bụi", "the vacuum"),
    "scene": ("cảnh", "the scene"),
}
_OPENS = ("cover", "valve")  # "on" is open there
_ALL = ("thiết bị", "the devices")

# {x}: the device, {v}: the value
_VERBS = {
    "HassTurnOn": ("bật {x}", "turn on {x}"),
    "HassTurnOff": ("tắt {x}", "turn off {x}"),
    "HassToggle": ("đổi {x}", "toggle {x}"),
    "HassLightSet": ("chỉnh {x}", "adjust {x}"),
    "HassSetPosition": ("chỉnh {x} tới {v}%", "set {x} to {v}%"),
    "HassStopMoving": ("dừng {x}", "stop {x}"),
    "HassClimateSetTemperature": ("đặt {x} {v} độ", "set {x} to {v} degrees"),
    "HassHumidifierSetpoint": ("đặt {x} {v}%", "set {x} to {v}%"),
    "HassHumidifierMode": ("đổi chế độ {x}", "change the mode of {x}"),
    "HassFanSetSpeed": ("chỉnh {x} {v}%", "set {x} to {v}%"),
    "HassSetVolume": ("đặt âm lượng {v}%", "set the volume to {v}%"),
    "HassSetVolumeRelative": ("chỉnh âm lượng", "change the volume"),
    "HassMediaPause": ("tạm dừng {x}", "pause {x}"),
    "HassMediaUnpause": ("phát tiếp {x}", "resume {x}"),
    "HassMediaNext": ("chuyển bài sau", "skip to the next track"),
    "HassMediaPrevious": ("quay lại bài trước", "go back to the previous track"),
    "HassMediaPlayerMute": ("tắt tiếng {x}", "mute {x}"),
    "HassMediaPlayerUnmute": ("mở tiếng {x}", "unmute {x}"),
    "HassMediaSearchAndPlay": ("mở {v}", "play {v}"),
    "HassVacuumStart": ("chạy {x}", "start {x}"),
    "HassVacuumReturnToBase": ("cho {x} về trạm", "send {x} back"),
    "HassListAddItem": ("thêm {v} vào danh sách", "add {v} to the list"),
    "HassListCompleteItem": ("đánh dấu xong {v}", "tick off {v}"),
    "HassShoppingListAddItem": ("thêm {v} vào danh sách", "add {v} to the list"),
    "HassBroadcast": ("báo cho cả nhà", "tell the whole house"),
    "HassStartTimer": ("hẹn giờ", "start a timer"),
    "HassCancelTimer": ("hủy hẹn giờ", "cancel the timer"),
}
_OPENING = {
    "HassTurnOn": ("mở {x}", "open {x}"),
    "HassTurnOff": ("đóng {x}", "close {x}"),
}
_VALUES = (
    "position",
    "temperature",
    "humidity",
    "percentage",
    "volume_level",
    "search_query",
    "item",
)
_LONGEST = 60


def what(
    hass: HomeAssistant, name: str, args: dict[str, Any], *, vi: bool
) -> str | None:
    """The words for one call, or None."""
    language = 0 if vi else 1
    if script := hass.states.get(f"script.{name}"):
        return _short(f"{('chạy', 'run')[language]} {script.name}")
    if not (verb := _VERBS.get(name)):
        return None
    if name in _OPENING and _opens(hass, args):
        verb = _OPENING[name]
    value = next((args[key] for key in _VALUES if args.get(key) not in (None, "")), "")
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return _short(verb[language].format(x=_device(args, language), v=value))


def _device(args: dict[str, Any], language: int) -> str:
    place = _first(args.get("area")) or _first(args.get("floor"))
    if name := _first(args.get("name")):
        thing = name
    else:
        kind = _KINDS.get(_first(args.get("domain")), _ALL)
        if kind is _ALL and not place:
            return ("thiết bị", "the device")[language]
        thing = kind[language]
    if place and place.casefold() not in thing.casefold():
        thing = f"{thing} {('ở', 'in')[language]} {place}"
    return thing


def _opens(hass: HomeAssistant, args: dict[str, Any]) -> bool:
    if domain := _first(args.get("domain")):
        return domain in _OPENS
    name = _first(args.get("name")).casefold()
    return bool(name) and any(
        state.name.casefold() == name for state in hass.states.async_all(_OPENS)
    )


def _first(value: Any) -> str:
    """Google gives one thing or a list of them."""
    if isinstance(value, list):
        value = value[0] if value else ""
    return value.strip() if isinstance(value, str) else ""


def _short(words: str) -> str:
    return words if len(words) <= _LONGEST else words[: _LONGEST - 1].rstrip() + "…"
