# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""The voices the assistant can read its answers with (C-054).

Whatever text-to-speech this Home Assistant has: Piper at home, the voices of the Gemini
key, Google Cloud, Home Assistant Cloud … One list, for the panel, the page of a panel
and the options page. A voice is named by `<tts entity>|<voice id>`; `auto` leaves it to
Lumio, which takes the fastest one there is.
"""

import asyncio
import logging
import re
from collections.abc import Collection, Iterator
from dataclasses import dataclass
from importlib import import_module
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.websocket_api.connection import ActiveConnection
from homeassistant.components.websocket_api.decorators import (
    async_response,
    websocket_command,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import language as language_util

from .const import DOMAIN

if TYPE_CHECKING:
    from .coordinator import LumioConfigEntry

_LOGGER = logging.getLogger(__name__)
AUTO = "auto"
MAX_ID = 200
_MOST = 300  # voices of one engine; the library of Google has thousands
_LISTEN_TIMEOUT = 50  # Piper fetches a voice, some 60 MB, when it is first used
# English has dozens of regions; these are the ones worth scrolling through.
_REGIONS = {"vi": ("vi", "vi-vn"), "en": ("en", "en-us", "en-gb")}
_WYOMING, _GEMINI = "wyoming", "google_generative_ai_conversation"
_TRANSLATE, _CLOUD = "google_translate", "google_cloud"
_ORDER = (_WYOMING, _GEMINI, _CLOUD, "cloud")  # then any other, Translate last
_TITLES = {
    _GEMINI: ("Gemini", "Gemini"),
    _TRANSLATE: ("Google Dịch", "Google Translate"),
    _CLOUD: ("Google Cloud", "Google Cloud"),
    "cloud": ("Home Assistant Cloud", "Home Assistant Cloud"),
}
_ABOUT = {
    _WYOMING: (
        "Chạy ngay trong nhà, trả lời nhanh nhất.",
        "Runs in your home and answers fastest.",
    ),
    _GEMINI: (
        "Giọng tự nhiên, nhiều lựa chọn. Mỗi câu trả lời chậm thêm vài giây và tính "
        "vào hạn mức của khóa Google.",
        "Natural voices, many to choose from. Each answer takes a few seconds longer "
        "and counts towards the quota of your Google key.",
    ),
    _TRANSLATE: (
        "Trả lời nhanh, chỉ có một giọng.",
        "Answers quickly, one voice only.",
    ),
}
# Google's own table of its prebuilt voices: woman?, and the word it has for each. The
# same names come back in Google Cloud's "Chirp 3 HD".
_STARS = {
    "zephyr": (True, "tươi sáng", "bright"),
    "puck": (False, "vui tươi", "upbeat"),
    "charon": (False, "như đọc tin", "informative"),
    "kore": (True, "chắc chắn", "firm"),
    "fenrir": (False, "hào hứng", "excitable"),
    "leda": (True, "trẻ trung", "youthful"),
    "orus": (False, "chắc chắn", "firm"),
    "aoede": (True, "nhẹ nhõm", "breezy"),
    "callirrhoe": (True, "thoải mái", "easy-going"),
    "autonoe": (True, "tươi sáng", "bright"),
    "enceladus": (False, "thủ thỉ", "breathy"),
    "iapetus": (False, "rõ ràng", "clear"),
    "umbriel": (False, "thoải mái", "easy-going"),
    "algieba": (False, "mượt mà", "smooth"),
    "despina": (True, "mượt mà", "smooth"),
    "erinome": (True, "rõ ràng", "clear"),
    "algenib": (False, "trầm khàn", "gravelly"),
    "rasalgethi": (False, "như đọc tin", "informative"),
    "laomedeia": (True, "vui tươi", "upbeat"),
    "achernar": (True, "mềm mại", "soft"),
    "alnilam": (False, "chắc chắn", "firm"),
    "schedar": (False, "điềm đạm", "even"),
    "gacrux": (True, "chững chạc", "mature"),
    "pulcherrima": (True, "mạnh dạn", "forward"),
    "achird": (False, "thân thiện", "friendly"),
    "zubenelgenubi": (False, "gần gũi", "casual"),
    "vindemiatrix": (True, "dịu dàng", "gentle"),
    "sadachbia": (False, "sôi nổi", "lively"),
    "sadaltager": (False, "am hiểu", "knowledgeable"),
    "sulafat": (True, "ấm áp", "warm"),
}
STAR, _HE = "Kore", "Charon"  # for Gemini Live, when nothing tells more
SAME = ("Theo giọng trợ lý ({name})", "Like the assistant ({name})")
_GENDERS = {"female": ("Nữ", "Woman"), "male": ("Nam", "Man")}
_QUALITY = {
    "high": ("chất lượng cao", "high quality"),
    "medium": ("chất lượng khá", "good quality"),
    "low": ("chất lượng thấp", "low quality"),
    "x-low": ("chất lượng rất thấp", "very low quality"),
}
_NATIVE = ("giọng bản xứ", "native speaker")
# The library of Google names its native speakers after the work they are made for.
_ROLES = {
    "Digital Assistant": "Trợ lý",
    "Authoritative Advisor": "Cố vấn",
    "Call Center Agent": "Tổng đài viên",
    "Concierge": "Lễ tân",
    "Training Voiceover": "Thuyết minh",
    "Tutor": "Gia sư",
}
_AUTO = (
    ("Tự động", "Automatic"),
    ("Giọng nhanh nhất đang có: {name}.", "The fastest voice there is: {name}."),
)
_SAMPLE = {
    "vi": "Xin chào, tôi là {name}. Tôi sẽ trả lời bạn bằng giọng này.",
    "en": "Hello, I am {name}. I will answer you in this voice.",
}


@dataclass(frozen=True, slots=True)
class Reader:
    """One voice of one engine, as the pipeline wants it and as people read it."""

    engine: str
    language: str
    voice: str | None
    name: str
    gender: str | None = None
    about: tuple[str, str] | None = None

    @property
    def id(self) -> str:
        return f"{self.engine}|{self.voice or ''}"

    def called(self, words: int) -> str:
        """Its name: that of a person stays, "Digital Assistant 2" is translated."""
        role, _, number = self.name.rpartition(" ")
        if words or self.about != _NATIVE or role not in _ROLES:
            return self.name
        return f"{_ROLES[role]} {number}"

    def shown(self, words: int) -> dict[str, Any]:
        """For a list. words: 0 Vietnamese, 1 English."""
        pairs = (_GENDERS.get(self.gender or ""), self.about)
        about = ", ".join(pair[words] for pair in pairs if pair)
        return {
            "id": self.id,
            "name": self.called(words),
            "about": about[:1].upper() + about[1:],
            "gender": self.gender,
        }


def _reader(engine: str, platform: str, tag: str, voice: str, name: str) -> Reader:
    """Every engine names its voices its own way; some tell who speaks, or how well."""
    gender = about = None
    bare = re.sub(r"^[a-z]{2,3}[-_][A-Za-z]{2}[-_]", "", name)
    last = re.split(r"[-\s]", bare if platform == _CLOUD else voice)[-1]
    star = _STARS.get(last.lower())
    if platform == _CLOUD:  # vi-VN-Chirp3-HD-Kore, vi-VN-Wavenet-A
        kind = bare.rpartition("-")[0]
        kind = kind.replace("Chirp3-HD", "Chirp 3 HD")
        name = last if star else f"{kind} {last}".strip()
        about = (kind, kind) if star else None
    if star and platform in (_GEMINI, _CLOUD):
        gender = "female" if star[0] else "male"
        about = star[1:]
        name = name.split(" (", 1)[0]
    elif known := re.fullmatch(r"(.+) \(([\w-]+)\)", name):
        last = known[2].lower().replace("_", "-")
        if last in _GENDERS or last == "neutral":
            # The library of Google: voices of people of that country.
            name, gender = known[1], last if last in _GENDERS else None
            about = _NATIVE if platform == _GEMINI else None
        elif last in _QUALITY and platform == _WYOMING:
            plain = known[1].replace("_", " ")
            name, about = plain[:1].upper() + plain[1:], _QUALITY[last]
    return Reader(engine, tag, voice, name, gender, about)


def stars(words: int) -> list[dict[str, Any]]:
    """The voices Google names for Gemini Live. words: 0 Vietnamese, 1 English."""
    found = []
    for name in _STARS:
        reader = _reader("", _GEMINI, "", name.capitalize(), name.capitalize())
        found.append({**reader.shown(words), "id": reader.voice})
    return found


def nearest(reader: Reader | None) -> str:
    """The voice of Gemini Live for somebody who picked this one to read answers: the
    same where Google has it in both, else a woman for a woman and a man for a man."""
    last = re.split(r"[-\s]", (reader and reader.voice) or "")[-1].lower()
    if last in _STARS:
        return last.capitalize()
    return _HE if reader and reader.gender == "male" else STAR


def _instance(hass: HomeAssistant, engine: str) -> Any:
    """The engine itself; None while it loads, and when it is turned off."""
    try:
        helper = import_module("homeassistant.components.tts.helper")
        return helper.get_engine_instance(hass, engine)
    except Exception:  # noqa: BLE001 -- not there yet
        return None


def _rank(reader: Reader) -> tuple[bool, bool, int]:
    """Voices of the country first, those made for an assistant before the others;
    then those that sound better."""
    qualities = list(_QUALITY.values())
    return (
        reader.about != _NATIVE,
        not reader.name.startswith("Digital Assistant"),
        qualities.index(reader.about) if reader.about in qualities else 0,
    )


def voices(hass: HomeAssistant, engine: str, language: str) -> list[Reader]:
    """What one engine has for the language; empty when it does not speak it."""
    entry, instance = er.async_get(hass).async_get(engine), _instance(hass, engine)
    if entry is None or entry.disabled or instance is None:
        return []
    found: dict[str, Reader] = {}
    try:
        tags = language_util.matches(language, instance.supported_languages)
        near = [t for t in tags if t.lower().replace("_", "-") in _REGIONS[language]]
        for tag in near or tags[:1]:
            for item in instance.async_get_supported_voices(tag) or ():
                name = getattr(item, "name", None) or item.voice_id
                reader = _reader(engine, entry.platform, tag, item.voice_id, name)
                found.setdefault(item.voice_id, reader)
    except Exception:  # noqa: BLE001 -- an engine of somebody else's
        _LOGGER.debug("Could not list the voices of %s", engine, exc_info=True)
        return []
    if not found and tags:  # one voice, without a name of its own
        name = _title(hass, entry, 0)
        return [Reader(engine, tags[0], None, name)]
    return sorted(found.values(), key=_rank)[:_MOST]


def _title(hass: HomeAssistant, entry: er.RegistryEntry, words: int) -> str:
    if title := _TITLES.get(entry.platform):
        return title[words]
    owner = hass.config_entries.async_get_entry(entry.config_entry_id or "")
    if entry.platform == _WYOMING and owner is not None:
        return str(owner.title).capitalize()
    return str(entry.name or entry.original_name or entry.platform)


def _engines(hass: HomeAssistant, mine: Collection[str]) -> list[er.RegistryEntry]:
    """In the order of the list. mine: the engines this assistant has to do with.

    Every Google AI engine has the same voices, and a home easily has three of them:
    only those of this assistant are shown, or the first one.
    """

    def place(entry: er.RegistryEntry) -> tuple[int, str]:
        last = len(_ORDER) + (entry.platform == _TRANSLATE)
        known = entry.platform in _ORDER
        return (_ORDER.index(entry.platform) if known else last, entry.entity_id)

    found = sorted(
        (
            entry
            for entry in er.async_get(hass).entities.values()
            if entry.domain == "tts" and not entry.disabled
        ),
        key=place,
    )
    same = [entry.entity_id for entry in found if entry.platform == _GEMINI]
    shown = {engine for engine in same if engine in mine} or set(same[:1])
    return [e for e in found if e.platform != _GEMINI or e.entity_id in shown]


def groups(
    hass: HomeAssistant, language: str, words: int, mine: Collection[str] = ()
) -> Iterator[tuple[dict[str, Any], list[Reader]]]:
    """The engines that speak the language, each with its voices."""
    titles: set[str] = set()
    for entry in _engines(hass, mine):
        if not (readers := voices(hass, entry.entity_id, language)):
            continue
        title = _title(hass, entry, words)
        if title in titles:
            title = f"{title} · {entry.name or entry.original_name or entry.entity_id}"
        titles.add(title)
        about = _ABOUT.get(entry.platform)
        group = {
            "id": entry.entity_id,
            "name": title,
            "about": about[words] if about else "",
        }
        yield group, readers


def usable(hass: HomeAssistant, engine: str | None) -> bool:
    entry = er.async_get(hass).async_get(engine or "")
    return entry is not None and not entry.disabled


def find(hass: HomeAssistant, reader_id: str, language: str) -> Reader | None:
    """The voice of this id, if its engine still has it for the language."""
    engine, _, voice = reader_id.partition("|")
    return next(
        (
            reader
            for reader in voices(hass, engine, language)
            # Typed by hand up to 0.7.0, "Zephyr" as often as "zephyr".
            if (reader.voice or "").lower() == voice.lower()
        ),
        None,
    )


def named(
    hass: HomeAssistant, engine: str | None, voice: str | None, language: str
) -> tuple[str, str]:
    """Id and name of what a pipeline reads with, also where the engine still loads."""
    if engine is None:
        return "", ""
    if voice is None and (instance := _instance(hass, engine)) is not None:
        voice = (getattr(instance, "default_options", None) or {}).get("voice")
    reader = find(hass, f"{engine}|{voice or ''}", language)
    if reader is not None:
        return reader.id, reader.called(int(language != "vi"))
    entry = er.async_get(hass).async_get(engine)
    name = voice or (_title(hass, entry, 0) if entry else engine)
    return f"{engine}|{voice or ''}", name


def listed(
    hass: HomeAssistant,
    language: str,
    words: int,
    quickest: str,
    mine: Collection[str] = (),
) -> list[dict[str, Any]]:
    """All of it, as the pages show it. quickest: the name of what `auto` reads with."""
    about = _AUTO[1][words].format(name=quickest) if quickest else ""
    auto = {"id": AUTO, "name": _AUTO[0][words], "about": about, "gender": None}
    return [
        {"id": AUTO, "name": "", "about": "", "readers": [auto]},
        *(
            {
                **group,
                "readers": [
                    # Without a name of its own a voice goes by that of its engine.
                    reader.shown(words)
                    | ({} if reader.voice else {"name": group["name"]})
                    for reader in readers
                ],
            }
            for group, readers in groups(hass, language, words, mine)
        ),
    ]


def options(
    hass: HomeAssistant,
    language: str,
    words: int,
    quickest: str,
    mine: Collection[str] = (),
) -> dict[str, str]:
    """All of it on one line each, for a form."""
    return {
        reader["id"]: " · ".join(
            part
            for part in (group["name"], reader["name"], reader["about"].rstrip("."))
            if part and (part != group["name"] or part != reader["name"])
        )
        for group in listed(hass, language, words, quickest, mine)
        for reader in group["readers"]
    }


async def async_sample(
    hass: HomeAssistant, reader: Reader, language: str, name: str
) -> str:
    """Address of a short greeting in this voice, made and kept before it is returned.

    The sentence is always the same, so that Home Assistant's own cache has it the next
    time: listening again costs nothing of the Google key.
    """
    tts = import_module("homeassistant.components.tts")
    source = import_module("homeassistant.components.media_source")
    media_id = tts.generate_media_source_id(
        hass,
        _SAMPLE[language].format(name=name),
        engine=reader.engine,
        language=reader.language,
        options={"voice": reader.voice} if reader.voice else None,
    )
    async with asyncio.timeout(_LISTEN_TIMEOUT):
        _, sound = await tts.async_get_media_source_audio(hass, media_id)
    if not sound:
        raise HomeAssistantError("No sound")
    media = await source.async_resolve_media(hass, media_id, None)
    return str(media.url)


def _asked(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> tuple[Any, LumioConfigEntry, dict[str, Any]] | None:
    """voice.py, the panel that is meant and its assistant; or None, and told so."""
    voice = import_module(f"{__package__}.voice")
    try:
        entry = voice.run_entry(hass, connection.user, msg)
    except HomeAssistantError:  # no such panel
        entry = None
    status = voice.async_status(hass, entry) if entry else {"reader": None}
    if status["reader"] is not None:
        return voice, entry, status
    connection.send_error(msg["id"], "not_configured", "Set up the assistant first")
    return None


_WHOSE: dict[str | vol.Marker, Any] = {vol.Optional("device_id"): str}


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/voice_readers",
        vol.Optional("lang", default="vi"): vol.In(("vi", "en")),
        **_WHOSE,
    }
)
@callback
def _ws_list(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Every voice for this panel, and the one it has now."""
    if (asked := _asked(hass, connection, msg)) is None:
        return
    voice, entry, status = asked
    language, words = voice.spoken(hass, entry), int(msg["lang"] == "en")
    quickest, mine = voice.quickest(hass, entry)[1], voice.engines(hass, entry)
    found = listed(hass, language, words, quickest, mine)
    connection.send_result(msg["id"], {"now": status["reader"]["id"], "groups": found})


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/voice_readers/listen",
        vol.Required("reader"): vol.All(str, vol.Length(min=1, max=MAX_ID)),
        **_WHOSE,
    }
)
@async_response
async def _ws_listen(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Where to get a greeting in this voice; whoever asked plays it."""
    if (asked := _asked(hass, connection, msg)) is None:
        return
    voice, entry, status = asked
    language = voice.spoken(hass, entry)
    wanted = voice.quickest(hass, entry)[0] if msg["reader"] == AUTO else msg["reader"]
    reader = find(hass, wanted, language)
    if reader is None:
        connection.send_error(msg["id"], "gone", "Home Assistant no longer has it")
        return
    try:
        url = await async_sample(hass, reader, language, status["name"] or "Lumio")
    except Exception as err:  # noqa: BLE001 -- the engine, its service or its quota
        # Only what kind: nobody knows what an engine writes into its errors.
        _LOGGER.warning("No sample from %s: %s", reader.id, type(err).__name__)
        connection.send_error(msg["id"], "no_sound", "The engine gave no sound")
        return
    connection.send_result(msg["id"], {"url": url})


@callback
def async_register_websocket(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, _ws_list)
    websocket_api.async_register_command(hass, _ws_listen)
