"""Where the customer looks at a page: beside the chat, in the assistant's own browser, or in theirs.

Three ways, and the customer chooses once:
chat     one HTML file the assistant shows in its artifact, canvas or widget frame. It holds no address and no
         key; the customer chooses there, copies a short code into the chat, and `pick` hands it over.
pane     the assistant's built-in browser opens the page this computer serves.
browser  the customer's own browser opens that same page. Works with every assistant."""

from __future__ import annotations

import base64
import json
import os
import re
import secrets
import time

from .core import REPORTS, Problem, drop, load, save, t

WAYS = ("chat", "pane", "browser")
WORDS = {
    "chat": ("Ngay trong khung trò chuyện. Tên phòng và tên thiết bị sẽ nằm trên dịch vụ của trợ lý AI này.", "Right here beside the chat. Room and device names will be kept by the service of this AI assistant."),
    "pane": ("Trong khung trình duyệt của trợ lý. Trang chỉ chạy trên máy này.", "In the browser pane of the assistant. The page runs on this computer only."),
    "browser": ("Trong trình duyệt bạn hay dùng. Trang chỉ chạy trên máy này.", "In the browser you always use. The page runs on this computer only."),
}
_NO_CHAT = "no frame for a finished HTML file"
# Environment variables an assistant sets for its commands -> (name, how it does each way). The best way comes first.
AGENTS = [
    ("claude", r"CLAUDECODE|CLAUDE_CODE", "Claude", {
        "chat": "publish the file as an Artifact (private to the customer; needs a signed-in plan with Artifacts)",
        "pane": "Claude desktop app only: open the address in the Browser pane. In a terminal choose browser",
    }),
    ("codex", r"CODEX_\w+", "Codex", {"pane": "Codex app only: open the address in the in-app browser (@Browser, or Ctrl/Cmd+Shift+B). In the terminal or an editor choose browser"}),
    ("antigravity", r"ANTIGRAVITY_\w+", "Antigravity", {
        "chat": "save the file as an HTML artifact, the way /generative_ui does, and open it in the side panel",
        "pane": "Antigravity app only: open the address in the built-in browser. In the IDE choose browser",
    }),
    ("cursor", r"CURSOR_(?:AGENT|TRACE_ID|EXTENSION_HOST_ROLE)", "Cursor", {"pane": "open the address with the browser tool, in the Browser pane"}),
    ("copilot", r"COPILOT_\w+", "GitHub Copilot", {"pane": "VS Code only: open the address in the integrated browser (openBrowserPage). In a terminal choose browser"}),
    ("gemini", r"GEMINI_CLI", "Gemini CLI", {}),
    ("opencode", r"OPENCODE\w*", "OpenCode", {}),
]
_ANY = {
    "chat": "only if you have a tool that shows a finished HTML file beside the chat (artifact, canvas, widget)",
    "pane": "only if you have a browser pane of your own that opens 127.0.0.1",
}
_ALWAYS = {"browser": "the tool opens it by itself"}


def assistant() -> tuple:
    """(key, name, {way: how}) of the assistant that runs this command."""
    for key, names, name, ways in AGENTS:
        if any(re.fullmatch(names, variable) for variable in os.environ):
            return key, name, {**ways, **_ALWAYS}
    return "other", None, {**_ANY, **_ALWAYS}


def chosen() -> str | None:
    """What the customer chose, once for all or for this page only."""
    once = load("view-once.json") or {}
    way = once.get("way") if time.time() - once.get("at", 0) < 60 else (load("settings.json") or {}).get("view")
    return way if way in WAYS else None


def once(way: str | None) -> None:
    drop("view-once.json")
    if way:
        save("view-once.json", {"way": way, "at": time.time()})


def _question(ways: dict) -> str:
    rows = "\n".join(f"{number}. {t(*WORDS[way])}" for number, way in enumerate(ways, 1))
    return t("Bạn muốn xem phác thảo và báo cáo ở đâu?\n", "Where would you like to see sketches and reports?\n") + rows


def tell() -> dict:
    """What this assistant can do, for the question to the customer."""
    key, name, ways = assistant()
    now = (load("settings.json") or {}).get("view")
    return {
        "assistant": name or "unknown", "ways": [{"way": way, "how": how} for way, how in ways.items()], "chosen": now,
        "say": t(f"Đang xem theo cách bạn đã chọn: {t(*WORDS[now])}", f"You chose: {t(*WORDS[now])}") if now in WAYS else _question(ways),
        "next": "leave out the ways you cannot do, ask the customer once, then: view --set <way>",
    }


def choose(way: str) -> dict:
    save("settings.json", {**(load("settings.json") or {}), "view": way})
    return {"chosen": way, "how": assistant()[2].get(way) or _ANY.get(way), "say": t("Đã nhớ. Từ nay tôi hiện ở đó: ", "Noted. From now on: ") + t(*WORDS[way])}


def tip() -> dict:
    """Until the customer chose, and only when there is something to choose."""
    ways = assistant()[2]
    return {} if chosen() or len(ways) == 1 else {"tip": "The customer has not chosen where to see pages. Ask once: `view`"}


# ---- the page beside the chat ----


def seal() -> str:
    return secrets.token_hex(3)


def write(name: str, text: str):
    """The file for the assistant's frame. Only this user can read it."""
    path = REPORTS / f"khung-{name}.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as file:
        file.write(text)
    return path


def read_code(text: str) -> tuple:
    """(job, seal, answer) of what the page gave the customer to copy."""
    found = re.search(r"LUMIO\.([a-z]+)\.([\w-]{8,60000})", re.sub(r"\s+", "", text))
    try:
        mark, data = json.loads(base64.urlsafe_b64decode(found[2] + "=" * (-len(found[2]) % 4)))
        if not isinstance(mark, str) or not isinstance(data, dict):
            raise ValueError
        return found[1], mark, data
    except (TypeError, ValueError):
        raise Problem("bad_code", t("Mã chưa đủ. Nhờ khách bấm Chép trên trang rồi dán lại cả dòng, bắt đầu bằng LUMIO.", "The code is not complete. Ask the customer to press Copy on the page and paste the whole line, starting with LUMIO.")) from None


def pick(text: str, seconds: float = 90) -> dict:
    """Hand the customer's choice to the page that waits for it."""
    from . import web

    name, mark, data = read_code(text)
    job = web.wait(name, 0)
    if job.get("state") != "waiting" or job.get("where") != "chat":
        raise Problem("not_waiting", t("Trang đó không còn chờ. Hãy mở lại trang.", "That page is no longer waiting. Open it again."), job=name)
    number = secrets.token_hex(4)
    save(f"jobs/{name}.answer.json", {"number": number, "seal": mark, "data": data})
    told = web.wait(name, seconds, lambda job: job["state"] == "running" or job.get("refused", {}).get("number") == number)
    if told.get("state") == "waiting":
        drop(f"jobs/{name}.answer.json")
        raise Problem("refused", (told.get("refused") or {}).get("say") or t("Trang chưa nhận. Thử lại.", "The page did not take it. Try again."), job=name)
    return web.wait(name, seconds)
