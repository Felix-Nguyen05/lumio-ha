"""Notices a newer skill once a day, and puts it in place after the customer agreed."""

from __future__ import annotations

import hashlib
import http.client
import io
import json
import shutil
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from . import VERSION
from .core import HOME, Problem, lang, load, note, save, t
from .web import _alive

SKILL = Path(__file__).resolve().parents[2]
NAME = "lumio-ha-support"
SOURCE = "https://raw.githubusercontent.com/Felix-Nguyen05/lumio-ha/main/skills/"
NEWS = f"https://github.com/Felix-Nguyen05/lumio-ha/blob/main/skills/{NAME}/CHANGELOG.md"
STATE = "skill-update.json"
MOST = 20_000_000  # bytes, packed and unpacked
_UNREACHABLE = (OSError, http.client.HTTPException, ValueError, KeyError, TypeError)


def _get(url: str, timeout: float) -> bytes:
    ask = urllib.request.Request(url, headers={"User-Agent": NAME})
    try:
        with urllib.request.urlopen(ask, timeout=timeout) as answer:
            return answer.read(MOST + 1)
    except urllib.error.URLError as err:
        if not isinstance(err.reason, ssl.SSLError) or not shutil.which("curl"):
            raise
    # Python from python.org on a Mac brings no certificates; curl checks with the system's.
    done = subprocess.run(["curl", "-q", "-fsSL", "--proto", "=https", "--proto-redir", "=https", "--max-time", str(int(timeout)), url], capture_output=True, check=False)
    if done.returncode:
        raise OSError(f"curl {done.returncode}")
    return done.stdout


def _number(version: str) -> tuple:
    return tuple(int(part) for part in version.split("."))


def _latest(timeout: float) -> dict:
    told = json.loads(_get(f"{SOURCE}{NAME}.json", timeout))
    _number(told["version"])
    return {"version": told["version"], "sha256": str(told["sha256"]), "news": dict(told["news"])}


def _tell(new: dict) -> dict:
    """What the customer hears about a newer version."""
    news = [line for version, text in new["news"].items() if _number(version) > _number(VERSION) for line in text[lang()]]
    return {
        "version": new["version"],
        "now": VERSION,
        "news": news,
        "link": NEWS,
        "say": t(f"Trợ lý Lumio có bản {new['version']} (đang dùng {VERSION}). Bạn cho tôi cập nhật không?", f"The Lumio assistant has version {new['version']} (this is {VERSION}). May I update it?"),
        "next": "ask the customer; yes: update --yes, not this one: update --skip, never ask: update --off",
    }


def offer() -> dict | None:
    """Looks once a day and tells once a day. Offline or blocked: silence, and again tomorrow."""
    state, today = load(STATE) or {}, time.strftime("%Y-%m-%d")
    if state.get("off"):
        return None
    if state.get("looked") != today:
        state["looked"] = today
        try:
            state["new"] = _latest(3)
        except _UNREACHABLE:
            pass
        save(STATE, state)
    new = state.get("new")
    if not new or _number(new["version"]) <= _number(VERSION) or new["version"] == state.get("skipped") or state.get("told") == today:
        return None
    save(STATE, {**state, "told": today})
    return _tell(new)


def look() -> dict:
    """The customer asks for it: look now, whatever was said before."""
    try:
        new = _latest(15)
    except _UNREACHABLE as err:
        raise Problem("no_update_server", t("Chưa xem được bản mới trên GitHub. Hãy kiểm mạng rồi thử lại.", "Could not look for a new version on GitHub. Check the network and try again."), link=NEWS) from err
    save(STATE, {**(load(STATE) or {}), "new": new, "looked": time.strftime("%Y-%m-%d")})
    if _number(new["version"]) <= _number(VERSION):
        return {"version": VERSION, "newer": False, "say": t(f"Trợ lý Lumio đang là bản mới nhất, {VERSION}.", f"The Lumio assistant is up to date, {VERSION}.")}
    return {**_tell(new), "newer": True}


def remember(skip: bool = False, off: bool = False, on: bool = False) -> dict:
    """The customer's answer to the question."""
    state = load(STATE) or {}
    if skip:
        state["skipped"] = (state.get("new") or {}).get("version")
        say = t("Được, tôi bỏ qua bản này. Có bản sau tôi sẽ hỏi lại.", "All right, I skip this version and ask again at the next one.")
    else:
        state["off"] = off and not on
        say = t("Tôi sẽ không hỏi về bản mới nữa. Muốn xem thì bạn cứ bảo tôi.", "I will not ask about new versions any more. Just tell me when you want to look.") if state["off"] else t("Có bản mới tôi sẽ hỏi bạn.", "I will ask you when there is a new version.")
    save(STATE, state)
    return {"say": say}


def _unpack(data: bytes, place: Path) -> None:
    """Only plain files, only inside the skill's own folder."""
    with zipfile.ZipFile(io.BytesIO(data)) as pack:
        rows = [row for row in pack.infolist() if not row.is_dir()]
        if sum(row.file_size for row in rows) > MOST:
            raise ValueError("too large")
        for row in rows:
            parts = row.filename.split("/")
            if parts[0] != NAME or len(parts) < 2 or any(p in ("", ".", "..") or "\\" in p or ":" in p for p in parts) or (row.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError(f"bad name {row.filename!r}")
            path = place.joinpath(*parts[1:])
            path.parent.mkdir(parents=True, exist_ok=True)
            data = pack.read(row)
            if parts[1:] == ["SKILL.md"] and SKILL.name == "lumio":  # a skill's name must be its folder's
                data = data.replace(f"name: {NAME}".encode(), b"name: lumio", 1)
            path.write_bytes(data)


def _fill(source: Path) -> None:
    """Replace the parts the package has. Anything else in the folder is the customer's."""
    for path in source.iterdir():
        old = SKILL / path.name
        if old.is_dir():
            shutil.rmtree(old)
        elif old.exists():
            old.unlink()
        if path.is_dir():
            shutil.copytree(path, old)
        else:
            shutil.copyfile(path, old)


def _swap(new: Path) -> None:
    """`new` takes the place of this version, which is kept in HOME/skill-old."""
    old = HOME / "skill-old"
    shutil.rmtree(old, ignore_errors=True)
    old.mkdir(parents=True)
    for path in new.iterdir():
        mine = SKILL / path.name
        if mine.is_dir():
            shutil.copytree(mine, old / path.name, ignore=shutil.ignore_patterns("__pycache__"))
        elif mine.exists():
            shutil.copyfile(mine, old / path.name)
    try:
        _fill(new)
    except OSError as err:
        _fill(old)
        raise Problem("not_writable", t("Không ghi được vào thư mục của skill, nên tôi giữ nguyên bản cũ.", "The skill's folder cannot be written, so the old version stays."), folder=str(SKILL)) from err
    finally:
        shutil.rmtree(new, ignore_errors=True)


def _free() -> None:
    """Not while something runs, and not in the source repository."""
    if (SKILL.parent.parent / "hacs.json").exists():
        raise Problem("source_folder", t("Skill này nằm trong kho mã nguồn, hãy cập nhật bằng git pull.", "This skill is inside its source repository; update it with git pull."))
    for path in (HOME / "jobs").glob("*.json"):
        job = load(f"jobs/{path.name}") or {}
        if job.get("state") in ("running", "waiting") and _alive(job["pid"]):
            raise Problem("busy", t("Đang có một việc chạy dở. Xong việc đó rồi cập nhật.", "Something is still running. Update when it is done."), job=path.stem)


def install() -> dict:
    """The customer said yes."""
    _free()
    told = look()
    if not told["newer"]:
        return told
    new, place = (load(STATE) or {})["new"], HOME / "skill-new"
    shutil.rmtree(place, ignore_errors=True)
    place.mkdir(parents=True)
    try:
        data = _get(f"{SOURCE}{NAME}.zip", 60)
        if hashlib.sha256(data).hexdigest() != new["sha256"]:
            raise ValueError("checksum")
        _unpack(data, place)
        starts = subprocess.run([sys.executable, "-I", "-B", str(place / "scripts/lumio_ha.py"), "--version"], capture_output=True, text=True, timeout=30, check=False)
        if starts.stdout.strip() != new["version"] or not (place / "SKILL.md").is_file():
            raise ValueError("does not start")
    except (*_UNREACHABLE, zipfile.BadZipFile, subprocess.SubprocessError) as err:
        shutil.rmtree(place, ignore_errors=True)
        raise Problem("bad_download", t("Bản tải về chưa dùng được nên tôi giữ nguyên bản cũ. Hãy thử lại sau ít phút.", "The download is not usable, so the old version stays. Try again in a few minutes."), detail=str(err)[:120]) from err
    _swap(place)
    note("skill_updated", before=VERSION, now=new["version"])
    return {
        "version": new["version"],
        "before": VERSION,
        "news": told["news"],
        "say": t(f"Đã cập nhật trợ lý Lumio lên {new['version']}. Bản {VERSION} vẫn được giữ để lùi lại khi cần.", f"The Lumio assistant is now {new['version']}. Version {VERSION} is kept in case you want it back."),
        "next": "read SKILL.md again before going on",
    }


def back() -> dict:
    """The version before the last update, once more."""
    _free()
    old, place = HOME / "skill-old", HOME / "skill-new"
    if not (old / "SKILL.md").is_file():
        raise Problem("no_old_version", t("Chưa có bản cũ nào để lùi về.", "There is no older version to go back to."))
    shutil.rmtree(place, ignore_errors=True)
    old.rename(place)
    _swap(place)
    save(STATE, {**(load(STATE) or {}), "skipped": VERSION})
    note("skill_back", before=VERSION)
    return {"say": t(f"Đã trả trợ lý Lumio về bản trước. Tôi sẽ không hỏi lại về bản {VERSION}.", f"The Lumio assistant is back at the version before. I will not ask about {VERSION} again."), "next": "read SKILL.md again before going on"}
