"""What /lumio offers when the customer typed nothing after it: a look at the whole home first,
then ideas from the last look. Reads files on this computer only, so it answers at once."""

from __future__ import annotations

import json
import time

from .core import HOME, Problem, load, save, t
from .update import NAME, SKILL

FILE = "scan.json"
SHORT = "lumio"
FRESH = 7  # days; after that another look comes first again

ALIAS = f"""---
name: {SHORT}
description: "Use when the home owner types /{SHORT}, ${SHORT} or just {SHORT}, alone or with a request after it."
argument-hint: "[việc cần làm, hoặc để trống]"
---

# Lumio

Lối gọi ngắn của skill `{NAME}`. Đọc `../{NAME}/SKILL.md` (tính từ thư mục chứa tệp này) rồi làm theo, bắt đầu ở mục **Khách gọi /{SHORT}**, với những chữ khách gõ sau `/{SHORT}`. Mọi lệnh chạy từ thư mục của tệp đó.
"""


# ---- what the last look found ----


def keep(h, report: dict, parts: set, whole: bool) -> None:
    """A look at the whole home replaces scan.json; a look at some parts renews only those."""
    old = load(FILE) or {}
    if not whole and old.get("url") != h.ha.url:
        return
    rows = [{k: i[k] for k in ("id", "part", "severity", "title")} | {"auto": i["fix"]["kind"] == "auto"} for i in report["items"]]
    if whole:
        sources = {s["type"] for s in (h.ha.try_ask("energy/get_prefs") or {}).get("energy_sources", [])}
        old = {"url": h.ha.url, "at": report["at"], "home": report["home"], "rooms": report["counts"]["rooms"], "panels": sum(e["domain"] == "lumio_panel" for e in h.entries.values()), "solar": "solar" in sources, "tiles": any("card_look" in s["attributes"] for s in h.states.values())}
    else:
        rows += [i for i in old["items"] if i["part"] not in parts]
    rows.sort(key=lambda i: ("critical", "warning", "info").index(i["severity"]))
    save(FILE, {**old, "items": rows})


def _when(at: str) -> tuple[int, str]:
    """Days ago, and how people say it."""
    then, now = time.strptime(at, "%Y-%m-%d %H:%M"), time.localtime()
    days = round((time.mktime((*now[:3], 12, 0, 0, 0, 0, -1)) - time.mktime((*then[:3], 12, 0, 0, 0, 0, -1))) / 86400)
    clock = time.strftime("%H:%M", then)
    day = {0: t("hôm nay", "today"), 1: t("hôm qua", "yesterday")}.get(days, time.strftime("%d/%m/%Y", then))
    return days, f"{day} {clock}"


def _done() -> set:
    """Jobs the customer already had done here and did not take back."""
    path, done = HOME / "log.jsonl", set()
    for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else []:
        row = json.loads(line)
        if row["what"] == "undone":
            done.discard(row["action"])
        elif row["what"] in ("design", "solar", "panel", "rooms"):
            done.add(row["what"])
    return done


def _ask() -> dict:
    return {"id": "ask", "title": t("Hỏi về Lumio hoặc Home Assistant", "Ask about Lumio or Home Assistant"), "run": "ask"}


def _cable() -> dict:
    return {"id": "cable", "title": t("Kiểm màn Lumio cắm cáp vào máy tính này", "Check a Lumio panel on a cable to this computer"), "run": "cable --status, cable"}


def _first_ideas() -> list:
    """Nothing is known about the home yet."""
    return [
        {"id": "lumio", "title": t("Cài tiện ích Lumio, ghép màn Lumio", "Install the Lumio integration, pair a panel"), "run": "check --only lumio, review"},
        {"id": "energy", "title": t("Nối thẻ năng lượng, điện mặt trời", "Connect the energy and solar cards"), "run": "energy --status, energy"},
        _cable(),
        _ask(),
    ]


def _ideas(scan: dict) -> list:
    """Most useful first: what is broken, what is missing, then what makes the home nicer."""
    items, rows = scan["items"], []

    def of(*ids):
        return [i for i in items if i["id"].startswith(ids)]

    def add(key, title, run, why=""):
        rows.append({"id": key, "title": title, **({"why": why} if why else {}), "run": run})

    apart = of("lumio.install", "lumio.pair", "room.", "energy.")
    broken = [i for i in items if i not in apart]
    if broken:
        add("fix", t("Xem và sửa các lỗi đã tìm thấy", "Look at and fix what was found"), "check, review", "; ".join(i["title"] for i in broken[:2]))
    if of("lumio.install"):
        add("lumio", t("Cài tiện ích Lumio vào Home Assistant", "Install the Lumio integration in Home Assistant"), "check --only lumio, review")
    elif of("lumio.pair"):
        add("pair", t("Ghép màn Lumio với Home Assistant", "Pair a Lumio panel with Home Assistant"), "check --only lumio, show lumio.pair")
    for i in of("energy.")[:1]:
        add("energy", t("Nối lại thẻ năng lượng cho đúng", "Put the energy cards right") if i["severity"] != "info" else t("Nối thẻ năng lượng", "Connect the energy cards"), "energy --status, energy", i["title"])
    for i in of("room.")[:1]:
        add("rooms", t("Xếp thiết bị vào phòng, đặt tên dễ gọi", "Put devices in rooms, give them clear names"), "rooms --status, rooms", i["title"])
    nicer = []
    if scan["panels"] and scan["solar"]:
        nicer.append(("solar", t("Sắp thẻ Điện mặt trời trên màn", "Arrange the Solar tile on the panel"), "solar --status, solar"))
    if scan.get("tiles"):
        nicer.append(("tile", t("Chỉnh từng thẻ trên màn: hàng nút, hình, tên, màu", "Change single tiles: controls, picture, name, colour"), "tile --status, tile --tile <name>"))
    if scan["rooms"]:
        nicer.append(("design", t("Vẽ giao diện cho từng phòng", "Sketch a dashboard for every room"), "design --look, design"))
    if scan["panels"]:
        nicer.append(("panel", t("Chỉnh màn: sáng tối, màn chờ, âm lượng", "Set up the panel: brightness, screensaver, volume"), "panel --status, panel"))
    done = _done()
    for row in sorted(nicer, key=lambda row: row[0] in done):
        add(*row)
    add("summary", t("Xem trang tổng kết nhà", "See the summary of the home"), "summary")
    return [*rows[:4], _ask(), *rows[4:], _cable()]


def menu() -> dict:
    """For /lumio alone. The look at the whole home is always the first line."""
    saved, scan = load("connection.json") or {}, load(FILE)
    connected = (saved.get("until") or "") >= time.strftime("%Y-%m-%d")
    if scan and connected and scan["url"] != saved["url"]:
        scan = None  # another home
    look = t("tìm lỗi, thiết bị mất kết nối, pin yếu, chỗ chưa hợp lý. Chỉ xem, không đổi gì", "finds errors, lost devices, low batteries and things to improve. It only looks and changes nothing")
    if scan:
        days, when = _when(scan["at"])
        broken = sum(i["severity"] != "info" for i in scan["items"])
        ideas = _ideas(scan)
        best = "scan" if days > FRESH else ideas[0]["id"]
        first = {"id": "scan", "title": t("Quét lại toàn bộ nhà", "Look at the whole home again"), "why": t("xem có gì mới hỏng. Chỉ xem, không đổi gì", "shows what broke since. It only looks and changes nothing")}
        found = t(f"còn {broken} điều nên sửa, {len(scan['items']) - broken} gợi ý", f"{broken} things to fix, {len(scan['items']) - broken} suggestions") if scan["items"] else t("nhà không có lỗi", "nothing was wrong")
        hello = t(f"Lần quét gần nhất: {when}, {found}. Bạn muốn làm gì?", f"Last look: {when}, {found}. What would you like to do?")
    else:
        ideas, best = _first_ideas(), "scan"
        first = {"id": "scan", "title": t("Quét toàn bộ nhà", "Look at the whole home"), "why": look}
        hello = t("Chào bạn, tôi là trợ lý nhà của Lumio. Bạn muốn làm gì? Tôi chưa quét nhà mình lần nào, nên quét toàn bộ trước.", "Hello, I am the Lumio home assistant. What would you like to do? I have not looked at your home yet, so I suggest that first.")
    first["run"] = "check, review" if connected else "find, connect, wait login, check, review"
    options = [first, *ideas[:5]]
    for row in options:
        row["recommended"] = row["id"] == best
    lines = [f"{n}. {row['title']}" + (t(" (nên làm trước)", " (do this first)") if row["recommended"] else "") + (f": {row['why']}" if row.get("why") else "") + "." for n, row in enumerate(options, 1)]
    return {
        "connected": connected,
        "scanned": {"at": scan["at"], "days_ago": days, "home": scan["home"], "found": len(scan["items"])} if scan else None,
        "options": options,
        "more": ideas[5:],
        **({"shortcut": offer} if (offer := _shortcut()) else {}),
        "next": "ask the customer with these options, in this order; then do what is in run" + ("" if connected else ". Not connected: find and connect come first"),
        "say": "\n".join([hello, *lines]),
    }


# ---- /lumio for those who installed the skill under its old name ----


def _shortcut() -> dict | None:
    here = SKILL.parent
    if SKILL.name == SHORT or (here / SHORT).exists() or (here.parent / "hacs.json").exists() or (load("settings.json") or {}).get("slash") == "no":
        return None
    return {"say": t(f"Bạn có muốn gọi tôi bằng /{SHORT} cho nhanh không?", f"Would you like to call me with /{SHORT}?"), "next": "ask once; yes: slash --on, no: slash --off"}


def slash(on: bool) -> dict:
    """A second, tiny skill next to this one. The name of a skill is the command that calls it."""
    if not on:
        save("settings.json", {**(load("settings.json") or {}), "slash": "no"})
        return {"say": t("Được, tôi để nguyên.", "All right, I leave it as it is.")}
    ready = t(f"Mở cuộc trò chuyện mới rồi gõ /{SHORT} là gọi được tôi.", f"Start a new chat and type /{SHORT} to call me.")
    if SKILL.name == SHORT:
        return {"say": ready}
    place = SKILL.parent / SHORT
    if place.exists():
        raise Problem("name_taken", t(f"Đã có một skill khác tên {SHORT} ở đó, tôi không ghi đè.", f"Another skill is called {SHORT} there; I do not overwrite it."), folder=str(place))
    place.mkdir()
    (place / "SKILL.md").write_text(ALIAS.replace(NAME, SKILL.name), encoding="utf-8", newline="\n")
    return {"file": str(place / "SKILL.md"), "say": ready}
