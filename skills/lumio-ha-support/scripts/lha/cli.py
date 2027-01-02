"""The commands. Each prints one JSON object: `say` is for the customer, the rest for the agent."""

from __future__ import annotations

import argparse
import json
import socket
import sys
import traceback
from pathlib import Path

from . import VERSION, arrange, cable, checks, consent, design, energy, fixes, login, pages, panel, report, solar, start, tile, update, view, web
from .ask import ask
from .core import Problem, blocked, connection, hide, load, running, save, set_lang, t
from .find import find
from .house import House


def _review_job(job):
    """The list with Agree and Decline on every line."""
    report = load("report.json")

    def answer(data):
        told = fixes.decide(data["report"], data["picks"], "page")
        return pages.message(told["say"] + " " + t("Bạn có thể đóng trang này.", "You can close this page."), good=True), told

    page = web.Page(lambda _: pages.review(report), answer)
    told = page.run(job, t("Đã mở danh sách. Hãy bấm Đồng ý hoặc Từ chối ở từng mục rồi gửi.", "The list is open. Press Agree or Decline on each line, then send."))
    if told:
        job.set(state="done", result=told, say=told["say"])


JOBS = {"login": login.job, "review": _review_job, "fix": fixes.job, "energy": energy.job, "design": design.job, "solar": solar.job, "tile": tile.job, "rooms": arrange.job, "panel": panel.job, "cable": cable.job, "report": report.job}


def _find(a):
    homes = find(a.scan)
    if homes:
        say = t("Tìm thấy Home Assistant: ", "Found Home Assistant: ") + ", ".join(row["url"] for row in homes)
    elif a.scan:
        say = t("Không thấy Home Assistant nào. Bạn cho tôi địa chỉ nhé, ví dụ http://192.168.1.10:8123.", "No Home Assistant found. Please give me its address, for example http://192.168.1.10:8123.")
    else:
        say = t("Chưa thấy. Bạn muốn tôi quét mạng nhà, hay bạn cho tôi địa chỉ?", "Not found yet. Shall I scan your home network, or will you give me the address?")
    return {"homes": homes, "say": say}


def _connect(a):
    if a.finish:
        return login.finish(a.finish)
    login.prepare(a.url, a.days, a.trust_cert)
    return login.elsewhere() if a.elsewhere else web.start("login", a.stay)


def _check(a):
    ha = running()
    try:
        return checks.short(checks.run(ha, a.devices, a.this_machine, a.only))
    finally:
        ha.close()


def _show(a):
    """One item in full, to explain it or to guide the customer."""
    report = load("report.json") or {"items": []}
    rows = [i for i in report["items"] if i["id"] in a.ids]
    if not rows:
        raise Problem("unknown_item", t("Không có mục này. Hãy chạy check trước.", "No such item. Run check first."))
    return {"items": [{k: i[k] for k in ("id", "title", "why", "evidence", "link", "fix")} for i in rows]}


def _review(a):
    if not load("report.json"):
        raise Problem("no_report", t("Chưa kiểm tra lần nào.", "Nothing was checked yet."), next="check")
    return web.start("review", a.stay)


def _decide(a):
    """The customer said yes or no in the chat: the same record as the page makes."""
    if a.code:
        ha = connection()
        try:
            return consent.confirm(ha, a.code)
        finally:
            ha.close()
    if not a.report:
        raise Problem("no_report_id", t("Cần --report: mã của danh sách vừa đọc cho khách.", "--report is needed: the id of the list the customer heard."))
    picks = {key: {"agree": True, "options": {}} for key in a.agree}
    for row in a.set:
        place, _, value = row.partition("=")
        key, _, option = place.rpartition(".")
        if key not in picks:
            raise Problem("unknown_item", t(f"Chưa đồng ý mục {key}.", f"{key} was not agreed to."))
        picks[key]["options"][option] = {"true": True, "false": False}.get(value, value)
    return consent.chat(a.report, picks)


def _energy(a):
    if not a.status:
        view.once(a.where)
        return web.start("energy", a.stay)
    ha = running()
    try:
        return energy.status(House(ha))
    finally:
        ha.close()


def _design(a):
    """Sketches for the rooms. --plan: ideas the assistant made with the customer, as JSON."""
    only = [r.strip() for r in (a.rooms or "").split(",") if r.strip()]
    if a.look:
        ha = running()
        try:
            return design.short(design.look(ha, only))
        finally:
            ha.close()
    plan = json.loads(sys.stdin.read() if a.plan == "-" else Path(a.plan).read_text(encoding="utf-8")) if a.plan else {}
    view.once(a.where)
    save("design-ask.json", {"rooms": only, "plan": plan})
    return web.start("design", a.stay)


def _solar(a):
    """The Solar tile the customer arranges. Nothing changes before Agree on the page."""
    if a.status:
        ha = running()
        try:
            return solar.status(ha, a.panel)
        finally:
            ha.close()
    view.once(a.where)
    save("solar-ask.json", {"parts": solar.parse(a.parts) if a.parts else [], "look": solar.parse_look(a.look) if a.look else {}, "panel": a.panel, "where": a.page, "volt": a.volt, "amp": a.amp})
    return web.start("solar", a.stay)


def _tile(a):
    """One tile of a panel, drawn by the panel. --plan: ideas of the assistant, as JSON."""
    if a.status:
        ha = running()
        try:
            return tile.status(ha, a.panel, a.tile)
        finally:
            ha.close()
    if not a.tile:
        raise Problem("no_tile", t("Cần --tile: tên thiết bị hoặc mã thẻ. Xem tile --status.", "--tile is needed: the name of the device or the id of the tile. See tile --status."))
    plan = json.loads(sys.stdin.read() if a.plan == "-" else Path(a.plan).read_text(encoding="utf-8")) if a.plan else {}
    view.once(a.where)
    save("tile-ask.json", {"panel": a.panel, "tile": a.tile, "set": tile.parse(a.set), "plain": a.plain, "ideas": plan.get("ideas", [])})
    return web.start("tile", a.stay)


def _rooms(a):
    """Every device in its room, with a name people use. --plan: what the assistant suggests, as JSON."""
    if a.status:
        ha = running()
        try:
            return arrange.short(House(ha))
        finally:
            ha.close()
    view.once(a.where)
    save("rooms-ask.json", json.loads(sys.stdin.read() if a.plan == "-" else Path(a.plan).read_text(encoding="utf-8")) if a.plan else {})
    return web.start("rooms", a.stay)


def _panel(a):
    """Brightness, screensaver, colours and sounds of one panel."""
    if a.status:
        ha = running()
        try:
            return panel.status(ha, a.panel)
        finally:
            ha.close()
    view.once(a.where)
    save("panel-ask.json", {"panel": a.panel, "recipe": a.recipe, "set": panel.parse(a.set)})
    return web.start("panel", a.stay)


def _cable(a):
    """A panel on a USB cable. Nothing is installed, read or changed before Agree on the page."""
    if a.status:
        return cable.status()
    if a.forget:
        return cable.forget()
    cable.adb.where_am_i()
    save("cable-ask.json", {"shot": a.shot, "photos": cable.pictures(a.photos) if a.photos else [], "type": a.type, "restart": a.restart})
    return web.start("cable", a.stay)


def _view(a):
    return view.choose(a.set) if a.set else view.tell()


def _report(a):
    """A file for the makers of Lumio, about a problem that could not be fixed here."""
    ask = json.loads(sys.stdin.read() if a.ask == "-" else Path(a.ask).read_text(encoding="utf-8"))
    if not str(ask.get("title") or "").strip() or not str(ask.get("problem") or "").strip():
        raise Problem("no_problem", t("Báo cáo cần title và problem.", "The report needs title and problem."))
    save("report-ask.json", ask)
    return web.start("report", a.stay)


def _summary(a):
    ha = running()
    try:
        return report.summary(ha)
    finally:
        ha.close()


def _undo(a):
    if ((load("undo.json") or [{}])[-1]).get("action") == "cable":
        return fixes.undo(None)  # the cable is enough
    ha = connection()
    try:
        return fixes.undo(ha)
    finally:
        ha.close()


def _update(a):
    """The skill itself, not Home Assistant."""
    if a.yes:
        return update.install()
    if a.back:
        return update.back()
    if a.skip or a.off or a.on:
        return update.remember(a.skip, a.off, a.on)
    return update.look()


def _wait(a):
    return web.wait(a.job, a.seconds)


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "_job":
        return _run_job(sys.argv[2])
    p = argparse.ArgumentParser(prog="lumio_ha.py", description=__doc__)
    p.add_argument("--lang", choices=("vi", "en"), help="language of `say` and of the pages; remembered")
    p.add_argument("--version", action="version", version=VERSION)
    sub = p.add_subparsers(dest="command", required=True)

    def add(name, run, text, sketch=False):
        q = sub.add_parser(name, help=text)
        q.set_defaults(run=run)
        if sketch:
            q.add_argument("--where", choices=view.WAYS, help="show this page there, this once; see view")
        return q

    add("start", lambda a: start.menu(), "the customer typed /lumio and nothing else: what to offer, from the last look at the home")
    q = add("find", _find, "look for Home Assistant")
    q.add_argument("--scan", action="store_true", help="try every address of the home network; only after the customer agreed")
    q = add("connect", _connect, "the customer signs in, a token goes into a file")
    q.add_argument("--url", help="address of Home Assistant")
    q.add_argument("--days", type=int, default=7, choices=range(1, 366), metavar="1-365", help="how long the access lasts (7)")
    q.add_argument("--trust-cert", metavar="FINGERPRINT", help="the self-signed certificate the customer confirmed; home addresses only")
    q.add_argument("--elsewhere", action="store_true", help="the customer's browser is on another device")
    q.add_argument("--finish", metavar="LINK", help="the address the browser ended at, after --elsewhere")
    q.add_argument("--stay", action="store_true", help="do not go to the background")
    add("status", lambda a: login.status(), "is it still connected")
    q = add("wait", _wait, "state of a background job")
    q.add_argument("job", choices=JOBS)
    q.add_argument("--seconds", type=float, default=60)
    q = add("check", _check, "look for problems; changes nothing")
    q.add_argument("--devices", action="store_true", help="also knock on device addresses in the home; only after the customer agreed")
    q.add_argument("--this-machine", action="store_true", help="also check this computer and its containers")
    q.add_argument("--only", help="parts, comma separated: " + ",".join(part.__name__.strip("_") for part in checks.PARTS))
    q = add("show", _show, "items of the last check in full")
    q.add_argument("ids", nargs="+")
    q = add("review", _review, "open the list with Agree and Decline buttons")
    q.add_argument("--stay", action="store_true")
    q = add("decide", _decide, "when no page can open: record what the customer answered in the chat")
    q.add_argument("--report", metavar="ID", help="`report` in the answer of check")
    q.add_argument("--agree", nargs="*", default=[], metavar="ID")
    q.add_argument("--code", help="the six digits the customer read in Home Assistant")
    q.add_argument("--set", nargs="*", default=[], metavar="ID.OPTION=VALUE")
    q = add("fix", lambda a: web.start("fix", a.stay), "do what was agreed to, then check again")
    q.add_argument("--stay", action="store_true")
    q = add("energy", _energy, "connect the energy cards: a page with the best sensors chosen already", sketch=True)
    q.add_argument("--status", action="store_true", help="only tell what is connected and which sensors there are")
    q.add_argument("--stay", action="store_true")
    q = add("solar", _solar, "arrange the numbers of the Solar tile on a panel; a sketch with Agree and Decline opens first", sketch=True)
    q.add_argument("--status", action="store_true", help="only tell how it is arranged, which numbers are ready and what the others need")
    q.add_argument("--parts", help="numbers in order, the first is the large one: " + ",".join(solar.PARTS))
    q.add_argument("--look", help="how the house looks, such as type=nha-mai-doc,car=shown; see house_choices in --status")
    q.add_argument("--panel", help="name of the panel, when there are several")
    q.add_argument("--page", help="name of the page, when several have a Solar tile")
    q.add_argument("--volt", metavar="SENSOR", help="the battery voltage sensor the customer confirmed")
    q.add_argument("--amp", metavar="SENSOR", help="the battery current sensor the customer confirmed")
    q.add_argument("--stay", action="store_true")
    q = add("tile", _tile, "change one tile of a panel: controls, what it shows, picture, name, colour; the panel draws it, a page with Agree and Decline opens first", sketch=True)
    q.add_argument("--status", action="store_true", help="only tell which tiles there are and what each kind can be asked for")
    q.add_argument("--tile", help="name of the device (with its room if needed) or the id of the tile, such as climate.living or clock")
    q.add_argument("--panel", help="name of the panel, when there are several")
    q.add_argument("--set", nargs="*", default=[], metavar="FIELD=VALUE", help="what the customer asked for, already on the page: " + ",".join(tile.FIELDS))
    q.add_argument("--plain", action="store_true", help="start from how Lumio has it")
    q.add_argument("--plan", help='JSON file (or -): {"ideas": [{"name": "…", "why": "…", "look": {"rows": ["target"]}}]}')
    q.add_argument("--stay", action="store_true")
    q = add("design", _design, "sketch the dashboard room by room and let the customer choose", sketch=True)
    q.add_argument("--look", action="store_true", help="only tell the rooms, devices and how each room is used")
    q.add_argument("--rooms", help="only these, comma separated")
    q.add_argument("--plan", help="JSON file (or - for stdin) with extra ideas")
    q.add_argument("--stay", action="store_true")
    q = add("rooms", _rooms, "put devices into rooms and give them names people use; a page with Agree and Decline opens first", sketch=True)
    q.add_argument("--status", action="store_true", help="only tell what has no room and which names say nothing")
    q.add_argument("--plan", help='JSON file (or -): {"rooms": {"<key or name>": "<room>"}, "names": {"<key or name>": "<new name>"}}')
    q.add_argument("--stay", action="store_true")
    q = add("panel", _panel, "set up one panel: brightness, screensaver, colours, sounds, simple mode; a page with Agree and Decline opens first", sketch=True)
    q.add_argument("--status", action="store_true", help="only tell how every panel is set and what can be chosen")
    q.add_argument("--panel", help="name of the panel or its room, when there are several")
    q.add_argument("--recipe", choices=panel.RECIPES, help="start from a ready-made set")
    q.add_argument("--set", nargs="*", default=[], metavar="SETTING=VALUE", help="what the customer asked for, already chosen on the page")
    q.add_argument("--stay", action="store_true")
    q = add("cable", _cable, "a Lumio panel on a USB cable: how it is, and small jobs on it; a request with Agree and Decline opens first")
    how = q.add_mutually_exclusive_group()
    how.add_argument("--status", action="store_true", help="only tell whether ADB is there and something is plugged in")
    how.add_argument("--forget", action="store_true", help="remove what this command installed on this computer")
    q.add_argument("--shot", action="store_true", help="also ask for one picture of the screen")
    q.add_argument("--photos", nargs="+", metavar="PATH", help="also ask to copy these pictures or folders, for the screensaver")
    q.add_argument("--type", action="store_true", help="also ask to type for the customer: a Wi-Fi password, a long address")
    q.add_argument("--restart", nargs="+", choices=cable.AGAIN, default=[], help="also ask to restart this")
    q.add_argument("--stay", action="store_true")
    q = add("view", _view, "where pages are shown: beside the chat, in the assistant's browser, or in the customer's")
    q.add_argument("--set", choices=view.WAYS, help="what the customer chose; remembered")
    q = add("pick", lambda a: view.pick(" ".join(a.code)), "hand over the line starting with LUMIO that the customer copied from a page beside the chat")
    q.add_argument("code", nargs="+")
    q = add("ask", lambda a: ask(" ".join(a.question), a.limit), "find the part of references/ that answers a question; works without Home Assistant")
    q.add_argument("question", nargs="+")
    q.add_argument("--limit", type=int, default=4)
    add("summary", _summary, "a page for the customer: how the home is, what was done, what is left")
    q = add("report", _report, "pack a report the customer can send to the makers of Lumio")
    q.add_argument("--ask", required=True, help="JSON file (or -): title, problem, expected, since, steps[], tried[], thinks, about[]")
    q.add_argument("--stay", action="store_true")
    add("undo", _undo, "take back the newest change that has a way back")
    add("forget", lambda a: login.forget(), "revoke the token and delete it")

    q = add("update", _update, "is there a newer version of this skill; changes nothing without --yes")
    how = q.add_mutually_exclusive_group()
    how.add_argument("--yes", action="store_true", help="the customer agreed: update now")
    how.add_argument("--skip", action="store_true", help="do not ask about this version again")
    how.add_argument("--off", action="store_true", help="never ask")
    how.add_argument("--on", action="store_true", help="ask again")
    how.add_argument("--back", action="store_true", help="return to the version before the last update")

    q = add("slash", lambda a: start.slash(a.on), "let the customer call a skill installed under its old name with /lumio")
    how = q.add_mutually_exclusive_group(required=True)
    how.add_argument("--on", action="store_true", help="the customer agreed: put a small skill called lumio next to this one")
    how.add_argument("--off", action="store_true", help="do not offer it again")

    a = p.parse_args()
    if a.command == "connect" and not (a.url or a.finish):
        p.error("connect needs --url or --finish")
    return _print(lambda: set_lang(a.lang) or a.run(a), a.command in ("start", "status", "find", "check", "ask"))


def _guard(run):
    try:
        return {"ok": True, **run()}
    except Problem as err:
        return {"ok": False, "error": err.code, "say": err.text, **err.more}
    except (socket.timeout, TimeoutError):
        return {"ok": False, "error": "timeout", "say": t("Home Assistant không trả lời kịp. Hãy kiểm mạng rồi thử lại.", "Home Assistant did not answer in time. Check the network and try again.")}
    except OSError as err:
        if blocked(err):
            return {"ok": False, "error": "sandbox", "say": t("Phần mềm trợ lý đang chặn lệnh này. Hãy cho phép nó chạy ngoài hộp cát: nó cần vào mạng nhà và ghi tệp trên máy này.", "The assistant's software blocks this command. Please allow it to run outside the sandbox: it needs your home network and files on this computer."), "next": "run the same command again outside the sandbox and ask the customer to approve it", "detail": hide(err)}
        return {"ok": False, "error": "network", "say": t("Không nối được tới Home Assistant. Hãy kiểm máy đang bật và chung mạng.", "Cannot reach Home Assistant. Check that it is on and on the same network."), "detail": hide(err)}
    except Exception as err:  # noqa: BLE001 - the agent must get JSON, whatever happened
        where = traceback.extract_tb(err.__traceback__)[-1]
        return {"ok": False, "error": "crash", "say": t("Công cụ gặp lỗi ngoài dự kiến ở bước này. Các bước khác vẫn dùng được.", "The tool hit an unexpected error here. Other steps still work."), "detail": hide(f"{type(err).__name__}: {err} ({Path(where.filename).name}:{where.lineno})")}


def _print(run, offer=False) -> int:
    answer = _guard(run)
    if offer:
        new = _guard(lambda: {"new": update.offer()}).get("new")
        if new:
            answer["skill_update"] = new
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(answer, ensure_ascii=False, indent=1))
    return 0 if answer["ok"] else 1


def _run_job(name: str) -> int:
    job = web.Job(name)
    answer = _guard(lambda: JOBS[name](job) or {})
    if not answer["ok"]:
        job.set(state="failed", **{k: v for k, v in answer.items() if k != "ok"})
    return 0 if answer["ok"] else 1
