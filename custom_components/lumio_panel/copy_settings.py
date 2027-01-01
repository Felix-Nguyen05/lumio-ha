# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Copy the look of one panel to others, with a preview and one way back (C-031).

Home Assistant already holds what every panel shows and may change it, so this sends the
commands the panels know and they never talk to each other. The parts replace what was
there. The plan of a copy is what the preview shows; undoing is a copy from what
copy_undo.py kept.
"""

import asyncio
import json
import logging
import re
import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.websocket_api.decorators import (
    async_response,
    require_admin,
    websocket_command,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util.hass_dict import HassKey
from homeassistant.util.json import JsonValueType

from . import copy_undo, panel_room, saver_config, screensaver, wallpaper
from .client import FRAME_LIMIT, LinkCommandError
from .const import DOMAIN
from .home_rule import HOME, house_rule, is_automatic
from .protocol import CAP_ACCENT, CAP_SAVER, CAP_SAVER_CLOCK, LAYOUT_V3
from .services import entry_for_device, fail, panel_caps

if TYPE_CHECKING:
    from homeassistant.components.websocket_api.connection import ActiveConnection

    from .coordinator import LumioConfigEntry

_LOGGER = logging.getLogger(__name__)
_LOCK: HassKey[asyncio.Lock] = HassKey(f"{DOMAIN}_copy")
MAX_TARGETS = 8
# The panel sends its whole state in one frame after every connect, and drops the Link
# over 64 KiB (LinkSocket.LIMIT). The rest is room for what a panel reports later on.
STATE_LIMIT = 48 * 1024
PICTURE_LIMIT = 16 * 1024 * 1024  # SaverImages.STORE_LIMIT_BYTES, both libraries
SETTLE_S = 3.0  # a panel reports what it changed well within this

SAME, WOULD, OK = "same", "would_apply", "ok"
SKIPPED, BLOCKED, FAILED = "skipped", "blocked", "failed"


class _Part(NamedTuple):
    state: str  # its key in the panel's state
    cap: str
    command: str


# In the order they are sent; the layout, which may be large, comes last.
PARTS = {
    "screensaver": _Part("saver_config", CAP_SAVER, "set_saver_config"),
    "wallpaper": _Part("wallpaper", wallpaper.CAP_WALLPAPER, wallpaper.COMMAND),
    "accent": _Part("accent", CAP_ACCENT, "set_accent"),
    "layout": _Part("layout_config", "set_layout", "set_layout"),
}
# LayoutConfig.Rail.DEFAULT: a panel leaves the default rail out of its state.
DEFAULT_RAIL = {"mode": "show", "main": "home", "scroll_bar": False, "boards": []}
_ERRORS = {
    "disconnected": "panel_offline",
    "frame_too_large": "layout_too_large",
    **{
        code: code
        for code in (
            "layout_v3_unsupported",
            "library_full",
            "stale_revision",
            "storage_full",
            "timeout",
            "unsupported",
        )
    },
}
# Every code a part or a warning may carry; each has a text copy_<code>.
CODES = frozenset(
    {
        *_ERRORS.values(),
        "changed_since_copy",
        "command_failed",
        "device_images_lost",
        "device_images_skipped",
        "disk_error",
        "entities_missing",
        "entities_other_area",
        "model_differs",
        "not_found",
        "scene_kept",
        "scene_missing",
        "target_device_images",
        "undo_missing",
    }
)
_ENTITY = re.compile(r"[a-z_]+\.[a-z0-9_]+")


@dataclass(slots=True)
class Step:
    """What becomes of one part on one panel."""

    status: str
    code: str | None = None
    count: int = 0
    warnings: list[tuple[str, int]] = field(default_factory=list)
    state: dict[str, Any] | None = None  # what the panel should report then
    args: dict[str, Any] = field(default_factory=dict)  # of the command
    size: dict[str, int] | None = None  # the bytes of the layout, there and back
    seen: dict[str, Any] | None = None  # what the panel then reported


@dataclass(slots=True)
class Look:
    """What a panel looks like: now, or before a copy."""

    states: dict[str, dict[str, Any]]  # by part
    home_auto: bool  # its Home page is the one Home Assistant writes (C-044)
    folders: dict[str, Path]  # of its pictures, by their key in the panel's state
    source: LumioConfigEntry | None = None  # None: from an undo point or a backup
    size: int = 0  # bytes of a state frame that is known to work
    back: bool = False  # the panel returns to what it showed itself


def _online(entry: LumioConfigEntry) -> bool:
    return (
        entry.state is ConfigEntryState.LOADED
        and entry.runtime_data.coordinator.available
    )


def _state(entry: LumioConfigEntry, part: str) -> dict[str, Any] | None:
    """What the panel reports about this part, None when its app has no such part."""
    if PARTS[part].cap not in panel_caps(entry):
        return None
    state: dict[str, Any] | None = entry.runtime_data.coordinator.data.get(
        PARTS[part].state
    )
    return state


def _content(part: str, state: dict[str, Any]) -> dict[str, Any]:
    """The state without what says nothing about the look, defaults filled in."""
    if part == "accent":
        return {key: state[key] for key in ("id", "shade", "tone")}
    if part == "wallpaper":
        return {**state, "color": state["color"].upper()}
    if part == "screensaver":
        labels = ("version", "revision", "preset")
        return {"clock": saver_config.DEFAULT_CLOCK} | {
            key: value for key, value in state.items() if key not in labels
        }
    return {
        **{key: state[key] for key in ("style", "density", "default_page", "blocks")},
        "pages": dict(state.get("pages", {})),
        "rail": {**DEFAULT_RAIL, **state.get("rail", {})},
        "grids": dict(state.get("grids", {})),
    }


def _frame(data: Mapping[str, Any]) -> int:
    """Bytes of the state frame a panel sends after it connects (MiniJson)."""
    text = json.dumps(
        {"type": "state", "full": True, "data": data},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    escaped = sum(char > "\uffff" for char in text)  # an emoji takes 12 bytes, not 4
    return len(text.encode("utf-8", "surrogatepass")) + 8 * escaped


def _look(hass: HomeAssistant, entry: LumioConfigEntry) -> Look:
    states = {part: state for part in PARTS if (state := _state(entry, part))}
    return Look(
        states,
        "layout" in states and is_automatic(hass, entry, states["layout"]),
        _folders(hass, entry),
        entry,
    )


def _folders(hass: HomeAssistant, entry: LumioConfigEntry) -> dict[str, Path]:
    return {
        kind: screensaver.panel_dir(library.root(hass), _id(entry))
        for kind, library in screensaver.LIBRARIES.items()
    }


class _Copy:
    """One look on its way to one panel."""

    def __init__(
        self,
        hass: HomeAssistant,
        look: Look,
        entry: LumioConfigEntry,
        *,
        lose: bool,
        again: bool = True,
    ) -> None:
        self._hass, self._look, self._entry = hass, look, entry
        self._lose = lose  # photos added on the panel may go
        self._again = again  # over what somebody changes meanwhile
        self._coordinator = entry.runtime_data.coordinator
        self._client = entry.runtime_data.client
        self._here: dict[str, dict[str, int]] = {}  # pictures, by library: bytes
        self._there: dict[str, dict[str, int]] = {}

    # ---- the plan ----

    async def async_plan(self, parts: list[str]) -> dict[str, Step]:
        def measure(folders: dict[str, Path]) -> dict[str, dict[str, int]]:
            return {key: screensaver.sizes(folder) for key, folder in folders.items()}

        run = self._hass.async_add_executor_job
        self._there = await run(measure, self._look.folders)
        self._here = await run(measure, _folders(self._hass, self._entry))
        steps = {part: self._step(part) for part in PARTS if part in parts}
        self._check_pictures(steps)
        return steps

    def _step(self, part: str) -> Step:
        old, now = self._look.states.get(part), _state(self._entry, part)
        if old is None or now is None:
            return Step(SKIPPED, "unsupported")
        step: Step = getattr(self, f"_plan_{part}")(old, now)
        if step.status == WOULD and self._unknown(part, step, now):
            return Step(BLOCKED, "not_found")
        return step

    @staticmethod
    def _plan_accent(old: dict[str, Any], now: dict[str, Any]) -> Step:
        want = _content("accent", old)
        if want == _content("accent", now):
            return Step(SAME)
        return Step(WOULD, state=want, args=want)

    @staticmethod
    def _plan_wallpaper(old: dict[str, Any], now: dict[str, Any]) -> Step:
        want = _content("wallpaper", old)
        if want == _content("wallpaper", now):
            return Step(SAME)
        return Step(WOULD, state=want, args={"config": want})

    def _plan_screensaver(self, old: dict[str, Any], now: dict[str, Any]) -> Step:
        want, mine = _content("screensaver", old), now["background"]
        step = Step(WOULD, state=want)
        back = want["background"] = self._photos(want, now, step)
        if back["scene"] not in self._coordinator.data.get("screensaver_themes", ()):
            if back["type"] == "scene":
                return Step(BLOCKED, "scene_missing")
            back["scene"] = mine["scene"]
            step.warnings.append(("scene_kept", 0))
        lost = {i for i in mine["images"] if i.startswith("d-")} - set(back["images"])
        if lost and not self._lose:
            return Step(BLOCKED, "target_device_images", len(lost))
        if lost and not self._look.back:
            step.warnings.append(("device_images_lost", len(lost)))
        self._clock(want, now)
        if want == _content("screensaver", now):
            step.status = SAME
        patch = {"revision": now["revision"], **want}
        if CAP_SAVER_CLOCK not in panel_caps(self._entry):
            del patch["clock"]
        step.args = {"config": patch}
        return step

    def _photos(
        self, want: dict[str, Any], now: dict[str, Any], step: Step
    ) -> dict[str, Any]:
        """The background with the photos this panel can have.

        A photo added on a panel (`d-`) never leaves it, and Home Assistant has no copy.
        """
        back, mine = dict(want["background"]), now["background"]
        photos = [
            i for i in back["images"] if i.startswith("h-") or i in mine["images"]
        ]
        left_out = len(back["images"]) - len(photos)
        if left_out and not self._look.back:
            step.warnings.append(("device_images_skipped", left_out))
        shown = back["image"] in photos if back["type"] == "image" else bool(photos)
        if back["type"] in ("image", "album") and not shown:
            if not self._look.back:
                # Nothing to show here: the panel keeps its background, and with it
                # the arrangement that goes with one (C-019 §1.2).
                if (mine["type"] == "scene") != (want["layout"] == "stack"):
                    want["layout"] = now["layout"]
                return dict(mine)
            # An undo: what was shown went with the copy.
            back["type"] = "image" if photos else "color"
            back["image"] = photos[0] if photos else None
        elif back["image"] not in photos:
            back["image"] = None
        back["images"] = photos
        return back

    def _clock(self, want: dict[str, Any], now: dict[str, Any]) -> None:
        style = want["clock"]["style"]
        if style not in self._coordinator.data.get("screensaver_clocks", ()):
            style = saver_config.clock_style(now)  # a face this panel cannot draw
        want["clock"] = {"style": style}

    def _plan_layout(self, old: dict[str, Any], now: dict[str, Any]) -> Step:
        want, mine = _content("layout", old), _content("layout", now)
        hello = self._coordinator.hello
        if want["grids"] and hello.layout_version < LAYOUT_V3:
            return Step(BLOCKED, "layout_v3_unsupported")
        if self._look.home_auto and is_automatic(self._hass, self._entry, now):
            # Home Assistant writes both, each for what its panel can draw.
            for side in (want, mine):
                side["pages"].pop(HOME, None)
        if want == mine:
            return Step(SAME)
        # The panel replaces only the pages and grids a command names.
        pages = {**{page: [] for page in mine["pages"]}, **want["pages"]}
        grids = {**{page: {} for page in mine["grids"]}, **want["grids"]}
        args = {**want, "version": 2, "revision": now["revision"], "pages": pages}
        if grids:
            args |= {"version": LAYOUT_V3, "grids": grids}
        else:
            del args["grids"]
        data = self._coordinator.data
        size = {
            "command": self._client.frame_size("set_layout", args),
            "state": _frame({**data, "layout_config": {**now, **want}}),
        }
        known_to_work = max(STATE_LIMIT, _frame(data), self._look.size)
        if size["command"] > FRAME_LIMIT or size["state"] > known_to_work:
            return Step(BLOCKED, "layout_too_large", size=size)
        return Step(
            WOULD, warnings=self._cards(want["pages"]), state=want, args=args, size=size
        )

    def _cards(self, pages: dict[str, list[dict[str, Any]]]) -> list[tuple[str, int]]:
        """What the owner should know about the cards; none of it stops the copy."""
        hass, source = self._hass, self._look.source
        ids = {tile["id"] for tiles in pages.values() for tile in tiles}
        ids = {i for i in ids if _ENTITY.fullmatch(i)}
        here = {i for i in ids if hass.states.get(i)}
        found = [("entities_missing", len(ids - here))]
        if source:
            if room := panel_room.room(hass, self._entry):
                away = [i for i in here if _area(hass, i) not in (None, room.id)]
                found.append(("entities_other_area", len(away)))
            other, own = source.runtime_data.coordinator.hello, self._coordinator.hello
            if (other.model, other.layout_version) != (own.model, own.layout_version):
                found.append(("model_differs", 1))
        return [warning for warning in found if warning[1]]

    def _new_pictures(
        self, part: str, step: Step, now: dict[str, Any]
    ) -> tuple[str, set[str]] | None:
        """The library of this part and the pictures the panel does not name yet."""
        kind = PARTS[part].state
        library = screensaver.LIBRARIES.get(kind)
        if library is None or step.state is None:
            return None
        return kind, library.ids(step.state) - library.ids(now)

    def _unknown(self, part: str, step: Step, now: dict[str, Any]) -> bool:
        """Does it need a picture nobody has any more?"""
        if not (new := self._new_pictures(part, step, now)):
            return False
        kind, names = new
        return bool(names - self._there[kind].keys() - self._here[kind].keys())

    def _check_pictures(self, steps: dict[str, Step]) -> None:
        """A panel has one limit for both libraries and refuses more."""
        total, adding = 0, []
        for kind, library in screensaver.LIBRARIES.items():
            part = next(name for name, about in PARTS.items() if about.state == kind)
            now, step = _state(self._entry, part), steps.get(part)
            if now is None:
                continue
            state = now
            if step and step.status == WOULD and step.state:
                state = step.state
                if library.ids(state) - library.ids(now):
                    adding.append(part)
            known = {**self._there[kind], **self._here[kind]}
            total += sum(known.get(name, 0) for name in library.ids(state))
        if total > PICTURE_LIMIT:
            for part in adding:
                steps[part] = Step(BLOCKED, "storage_full")

    # ---- doing it ----

    async def async_send(self, part: str, step: Step) -> Step:
        """Send one planned part. A panel that just changed gets a second try."""
        again = self._again
        while True:
            before = _state(self._entry, part)
            try:
                await self._prepare(part, step)
                await self._client.command(PARTS[part].command, step.args)
            except OSError as err:
                _LOGGER.warning("Could not store the pictures of a copy: %s", err)
                return Step(FAILED, "disk_error", size=step.size)
            except LinkCommandError as err:
                code = _ERRORS.get(err.code, "command_failed")
                if code != "stale_revision" or not again:
                    return Step(FAILED, code, size=step.size)
                again = False
                if not await self._news(part, before):
                    return Step(FAILED, code, size=step.size)
                step = self._step(part)
                if step.status != WOULD:
                    return step
                continue
            step.status = OK
            if await self._news(part, before) and (state := _state(self._entry, part)):
                step.seen = _content(part, state)
            return step

    async def _prepare(self, part: str, step: Step) -> None:
        kind = PARTS[part].state
        if (library := screensaver.LIBRARIES.get(kind)) and step.state:
            # Right before the command: the cleanup spares a file for ten minutes.
            names = [i for i in library.ids(step.state) if i.startswith("h-")]
            await self._hass.async_add_executor_job(
                screensaver.adopt,
                library.root(self._hass),
                _id(self._entry),
                self._look.folders[kind],
                names,
            )
        home = step.args.get("pages", {}).get(HOME)
        if self._look.home_auto and home:
            # Home Assistant wrote this page, so it goes on keeping it here (C-044).
            await house_rule(self._hass).async_note(self._entry.entry_id, home)

    async def _news(self, part: str, before: dict[str, Any] | None) -> bool:
        """Wait until the panel reports something else than `before`."""
        changed = asyncio.Event()
        unsubscribe = self._coordinator.async_add_listener(changed.set)
        try:
            async with asyncio.timeout(SETTLE_S):
                while _state(self._entry, part) == before:
                    changed.clear()
                    await changed.wait()
        except TimeoutError:
            return False
        finally:
            unsubscribe()
        return True


@callback
def _area(hass: HomeAssistant, entity_id: str) -> str | None:
    row = er.async_get(hass).async_get(entity_id)
    if row is None or row.area_id or not row.device_id:
        return row.area_id if row else None
    device = dr.async_get(hass).async_get(row.device_id)
    return device.area_id if device else None


class _Undo:
    """The way back of one panel, on disk."""

    def __init__(self, hass: HomeAssistant, entry: LumioConfigEntry) -> None:
        self._hass, self.entry, self._id = hass, entry, _id(entry)
        self._root = copy_undo.store_root(hass)
        self.point: copy_undo.Point | None = None

    async def async_load(self) -> None:
        self.point = await self._hass.async_add_executor_job(
            copy_undo.load, self._root, self._id, time.time()
        )

    async def _async_save(self) -> None:
        assert self.point is not None
        await self._hass.async_add_executor_job(
            copy_undo.save, self._root, self._id, self.point
        )

    async def async_update(self) -> None:
        """Keep how it ended. Without that the point on disk still leads back."""
        try:
            await self._async_save()
        except OSError as err:
            _LOGGER.warning("Could not note how a copy ended: %s", err)

    async def async_drop(self) -> None:
        self.point = None
        await self._hass.async_add_executor_job(copy_undo.drop, self._root, self._id)

    async def async_begin(self, source: str, parts: list[str]) -> None:
        """Keep what the panel looks like, before anything is sent.

        A copy that did not finish left the panel half changed: what was kept then is
        still what the owner wants back.
        """
        unknown: dict[str, dict[str, Any] | None] = dict.fromkeys(parts)
        if self.point and not self.point["done"]:
            self.point["after"] |= unknown
            await self._async_save()
            return
        look = _look(self._hass, self.entry)
        pictures = {
            kind: (look.folders[kind], library.ids(state))
            for kind, library in screensaver.LIBRARIES.items()
            for part, state in look.states.items()
            if PARTS[part].state == kind
        }
        self.point = copy_undo.Point(
            at=int(time.time()),
            source=source,
            done=False,
            home_auto=look.home_auto,
            size=_frame(self.entry.runtime_data.coordinator.data),
            before=look.states,
            after=unknown,
        )
        await self._hass.async_add_executor_job(
            copy_undo.create, self._root, self._id, self.point, pictures
        )

    def changed(self) -> list[str]:
        """The parts that somebody has changed since the copy."""
        found = []
        for part, seen in (self.point or {"after": {}})["after"].items():
            state = _state(self.entry, part)
            if seen is None or state is None:
                continue
            then, now = seen, _content(part, state)
            if part == "layout" and is_automatic(self._hass, self.entry, state):
                # Home Assistant has gone on writing this page; nobody arranged it.
                then = {**seen, "pages": {**seen["pages"], HOME: None}}
                now["pages"][HOME] = None
            if now != then:
                found.append(part)
        return found

    def look(self) -> Look:
        assert self.point is not None
        folder = screensaver.panel_dir(self._root, self._id)
        return Look(
            {
                part: state
                for part, state in self.point["before"].items()
                if part in self.point["after"]
            },
            self.point["home_auto"],
            {kind: folder / kind for kind in screensaver.LIBRARIES},
            size=self.point["size"],
            back=True,
        )


# ---- answers ----


def _id(entry: LumioConfigEntry) -> str:
    assert entry.unique_id is not None  # config_flow gives every entry one
    return entry.unique_id


async def _texts(hass: HomeAssistant) -> dict[str, str]:
    """Code -> its text in the language of the house, English without one."""
    texts = await async_get_translations(
        hass, hass.config.language, "exceptions", {DOMAIN}
    )
    return {
        code: texts.get(f"component.{DOMAIN}.exceptions.copy_{code}.message", code)
        for code in CODES
    }


def _said(texts: dict[str, str], code: str, count: int) -> dict[str, Any]:
    text = texts[code].replace("{days}", str(copy_undo.KEEP_DAYS))
    said = {"code": code, "message": text.replace("{count}", str(count))}
    return {**said, "count": count} if count else said


def _answer(texts: dict[str, str], steps: dict[str, Step]) -> dict[str, Any]:
    return {
        part: {
            "status": step.status,
            **(_said(texts, step.code, step.count) if step.code else {}),
            **({"bytes": step.size} if step.size else {}),
            "warnings": [_said(texts, *warning) for warning in step.warnings],
        }
        for part, step in steps.items()
    }


# ---- for backup_panel.py, which restores a look from a file (C-060) ----


@callback
def lock(hass: HomeAssistant) -> asyncio.Lock:
    """One change of a whole look at a time, in the house."""
    return hass.data[_LOCK]


@callback
def frame_bytes(entry: LumioConfigEntry) -> int:
    return _frame(entry.runtime_data.coordinator.data)


@callback
def look_of(
    states: Mapping[str, dict[str, Any]],
    home_auto: bool,
    pictures: Path,
    size: int,
    *,
    back: bool,
) -> Look:
    """A look from the states of a panel, as far as they are whole."""
    parts = {}
    for part, about in PARTS.items():
        if state := states.get(about.state):
            try:
                _content(part, state)
            except KeyError:
                continue
            parts[part] = state
    folders = dict.fromkeys(screensaver.LIBRARIES, pictures)
    return Look(parts, home_auto, folders, size=size, back=back)


async def async_apply(
    hass: HomeAssistant,
    look: Look,
    entry: LumioConfigEntry,
    *,
    lose: bool,
    dry_run: bool,
) -> dict[str, Step]:
    """Everything `look` has, to one panel. The caller holds the lock."""
    copy = _Copy(hass, look, entry, lose=lose)
    steps = await copy.async_plan(list(look.states))
    for part, step in steps.items():
        if step.status == WOULD and not dry_run:
            steps[part] = await copy.async_send(part, step)
    return steps


async def async_answer(hass: HomeAssistant, steps: dict[str, Step]) -> dict[str, Any]:
    return _answer(await _texts(hass), steps)


# ---- the two actions ----


async def _copy_to(
    undo: _Undo, look: Look, source: str, call: ServiceCall
) -> dict[str, Step]:
    """@returns what became of each part on one panel."""
    hass, entry, parts = call.hass, undo.entry, call.data["parts"]
    if not _online(entry):
        return {p: Step(BLOCKED, "panel_offline") for p in PARTS if p in parts}
    copy = _Copy(hass, look, entry, lose=call.data["allow_device_image_loss"])
    steps = await copy.async_plan(parts)
    todo = [part for part, step in steps.items() if step.status == WOULD]
    if call.data["dry_run"] or not todo:
        return steps
    try:
        await undo.async_begin(source, todo)
    except OSError as err:
        _LOGGER.warning("Nothing copied, the way back could not be kept: %s", err)
        await undo.async_load()
        return steps | dict.fromkeys(todo, Step(FAILED, "disk_error"))
    assert undo.point is not None  # async_begin made it
    for part in todo:
        steps[part] = await copy.async_send(part, steps[part])
        undo.point["after"][part] = steps[part].seen
    undo.point["done"] = all(steps[part].status in (OK, SAME) for part in todo)
    await undo.async_update()
    return steps


async def _undo_on(undo: _Undo, call: ServiceCall) -> dict[str, Step]:
    """@returns what became of each part that the last copy had changed."""
    entry, force = undo.entry, call.data["force"]
    if undo.point is None:
        return {part: Step(BLOCKED, "undo_missing") for part in PARTS}
    parts = [part for part in PARTS if part in undo.point["after"]]
    if not _online(entry):
        return {part: Step(BLOCKED, "panel_offline") for part in parts}
    if not force and undo.changed():
        return {part: Step(BLOCKED, "changed_since_copy") for part in parts}
    copy = _Copy(call.hass, undo.look(), entry, lose=True, again=force)
    steps = await copy.async_plan(parts)
    for part in parts:
        if steps[part].status == WOULD:
            steps[part] = await copy.async_send(part, steps[part])
        if steps[part].status in (OK, SAME):
            del undo.point["after"][part]
        else:
            undo.point["after"][part] = None
    if undo.point["after"]:
        undo.point["done"] = False  # still the way back to before the copy
        await undo.async_update()
    else:
        await undo.async_drop()
    return steps


async def _copy_settings(call: ServiceCall) -> ServiceResponse:
    hass, data = call.hass, call.data
    if data["source_device_id"] in data["target_device_id"]:
        raise fail("invalid_args")
    source = entry_for_device(hass, data["source_device_id"])
    targets = [(i, entry_for_device(hass, i)) for i in data["target_device_id"]]
    async with hass.data[_LOCK]:
        if not _online(source):
            raise fail("panel_offline")
        labels, texts = panel_room.labels(hass), await _texts(hass)
        look = _look(hass, source)
        answers: list[JsonValueType] = []
        for device_id, entry in targets:
            undo = _Undo(hass, entry)
            await undo.async_load()
            steps = await _copy_to(
                undo, look, str(labels[source.entry_id]["label"]), call
            )
            answers.append(
                {
                    "device_id": device_id,
                    **labels[entry.entry_id],
                    "parts": _answer(texts, steps),
                    "undo_available": undo.point is not None,
                }
            )
    return {
        "source": {"device_id": data["source_device_id"], **labels[source.entry_id]},
        "targets": answers,
    }


async def _undo_copy(call: ServiceCall) -> ServiceResponse:
    hass, device_id = call.hass, call.data["target_device_id"]
    entry = entry_for_device(hass, device_id)
    async with hass.data[_LOCK]:
        undo = _Undo(hass, entry)
        await undo.async_load()
        steps = await _undo_on(undo, call)
    return {
        "targets": [
            {
                "device_id": device_id,
                **panel_room.labels(hass)[entry.entry_id],
                "parts": _answer(await _texts(hass), steps),
                "undo_available": undo.point is not None,
            }
        ]
    }


@websocket_command({vol.Required("type"): f"{DOMAIN}/copy_undo"})
@require_admin
@async_response
async def _ws_copy_undo(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """The panels with a way back, by device."""
    found = {}
    for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False):
        undo = _Undo(hass, entry)
        await undo.async_load()
        if (device := panel_room.device_of(hass, entry)) and (point := undo.point):
            found[device.id] = {
                "at": point["at"],
                "source": point["source"],
                "parts": [part for part in PARTS if part in point["after"]],
                "done": point["done"],
            }
    connection.send_result(msg["id"], found)


COPY_SCHEMA = vol.Schema(
    {
        vol.Required("source_device_id"): str,
        vol.Required("target_device_id"): vol.All(
            cv.ensure_list, [str], vol.Length(min=1, max=MAX_TARGETS), vol.Unique()
        ),
        vol.Optional("parts", default=list(PARTS)): vol.All(
            cv.ensure_list, [vol.In(PARTS)], vol.Length(min=1)
        ),
        vol.Optional("dry_run", default=True): bool,
        vol.Optional("allow_device_image_loss", default=False): bool,
    }
)
UNDO_SCHEMA = vol.Schema(
    {
        vol.Required("target_device_id"): str,
        vol.Optional("force", default=False): bool,
    }
)


async def async_setup(hass: HomeAssistant) -> None:
    lock = hass.data[_LOCK] = asyncio.Lock()
    for name, handler, schema in (
        ("copy_settings", _copy_settings, COPY_SCHEMA),
        ("undo_copy", _undo_copy, UNDO_SCHEMA),
    ):
        # ONLY: the answer says what was not copied, so no caller goes without it.
        async_register_admin_service(
            hass, DOMAIN, name, handler, schema, SupportsResponse.ONLY
        )
    websocket_api.async_register_command(hass, _ws_copy_undo)

    async def sweep(_now: datetime | None = None) -> None:
        async with lock:
            entries = hass.config_entries.async_entries(DOMAIN, include_ignore=False)
            await hass.async_add_executor_job(
                copy_undo.sweep,
                copy_undo.store_root(hass),
                {_id(entry) for entry in entries},
                time.time(),
            )

    await sweep()
    async_track_time_interval(hass, sweep, timedelta(days=1), cancel_on_shutdown=True)
