"""Pages for the customer, served on this computer only, and jobs that go on in the background.

An agent's command often has a time limit, while a customer may need ten minutes to read. So a
page or a long job runs as a process of its own and keeps its state in jobs/<name>.json."""

from __future__ import annotations

import hmac
import html
import json
import os
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .core import REPORTS, Problem, drop, load, save, secret, t

LIFE = 45 * 60  # s a page waits for the customer
_SAFE = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'nonce-{nonce}'; img-src data:; connect-src 'self'; base-uri 'none'; form-action 'none'",
}


class Job:
    """The state of one background job, for the agent to read."""

    def __init__(self, name: str):
        self.name, self.data = name, {"state": "running", "steps": [], "pid": os.getpid()}

    def set(self, **fields) -> None:
        self.data.update(fields)
        save(f"jobs/{self.name}.json", self.data)

    def step(self, text: str) -> None:
        self.data["steps"].append(text)
        self.set()


def _alive(pid: int) -> bool:
    if os.name == "nt":
        rows = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True, check=False)
        return str(pid) in rows.stdout
    try:
        os.kill(pid, 0)
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def start(name: str, stay: bool = False) -> dict:
    """Run `_job <name>` in the background. Returns once it says something useful."""
    old = load(f"jobs/{name}.json")
    if old and old["state"] == "running" and _alive(old["pid"]):  # a page that only waits makes room
        raise Problem("busy", t("Việc này đang chạy rồi.", "This is already running."), job=name)
    drop(f"jobs/{name}.json")
    script = str(Path(__file__).resolve().parent.parent / "lumio_ha.py")
    command = [sys.executable, "-I", script, "_job", name]
    if stay:
        subprocess.run(command, check=False)
        return load(f"jobs/{name}.json") or {"state": "failed"}
    more = {"creationflags": 0x00000008 | 0x00000200} if os.name == "nt" else {"start_new_session": True}
    quiet = subprocess.DEVNULL
    subprocess.Popen(command, stdin=quiet, stdout=quiet, stderr=quiet, **more)
    return wait(name, 15, lambda job: job["state"] != "running" or job["steps"])


def wait(name: str, seconds: float, enough=None) -> dict:
    """The state of a job, as soon as it ends, or when the time is over."""
    end = time.monotonic() + seconds
    while True:
        job = load(f"jobs/{name}.json")
        if job:
            if job["state"] in ("running", "waiting") and not _alive(job["pid"]):
                job.update(state="failed", say=t("Việc này đã dừng giữa chừng. Hãy chạy lại.", "This stopped halfway. Run it again."))
                save(f"jobs/{name}.json", job)
            if job["state"] not in ("running", "waiting") or (enough and enough(job)):
                return job
        if time.monotonic() > end:
            return job or {"state": "unknown", "say": t("Chưa có việc nào tên này.", "There is no such job.")}
        time.sleep(0.4)


def show(url: str) -> bool:
    """Open the customer's browser. False: no screen here, the agent gives the link instead."""
    if os.environ.get("LUMIO_HA_NO_BROWSER"):
        return False
    if sys.platform.startswith("linux") and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        if "WSL_DISTRO_NAME" not in os.environ:
            return False
        done = subprocess.run(["rundll32.exe", "url.dll,FileProtocolHandler", url], capture_output=True, check=False)
        return done.returncode == 0
    try:
        return webbrowser.open(url)
    except webbrowser.Error:
        return False


def _door(name: str, link: str) -> Path:
    """A file only this user can read that leads to the page. The link holds the key of the page: on a
    shared Linux computer the command line of the browser would show it to others. The customer can
    also open the file by hand when no window came up."""
    path = REPORTS / f"mo-trang-{name}.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as file:
        safe = html.escape(link)
        file.write(f'<!DOCTYPE html><meta charset="utf-8"><meta name="referrer" content="no-referrer"><meta http-equiv="refresh" content="0;url={safe}"><p><a href="{safe}">Lumio</a></p>')
    return path


class Page:
    """One page on 127.0.0.1, behind an address nobody can guess, until it is answered.

    get(query) -> html, or (html, result) when opening the page already is the answer.
    answer(data) -> (html, result); a Problem is shown on the page, which stays open."""

    def __init__(self, get, answer=None):
        self._get, self._answer, self.result = get, answer, None
        self._over = threading.Event()
        page, key, nonce = self, secret(), secret()

        class Handler(BaseHTTPRequestHandler):
            timeout = 30  # s for a connection that says nothing

            def log_message(self, *_):
                pass

            def _mine(self) -> bool:
                # The Host check stops a website that points its own name at 127.0.0.1
                path = urlsplit(self.path).path.encode("utf-8", "replace")
                right = hmac.compare_digest(path, f"/{key}".encode()) and self.headers.get("Host") == page.host
                if not right:
                    self.send_error(404)
                return right

            def _reply(self, text: str, status=200, kind="text/html") -> None:
                data = text.encode()  # only the scripts of this tool carry the nonce, so no other runs
                self.send_response(status)
                self.send_header("Content-Type", f"{kind}; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                for name, value in _SAFE.items():
                    self.send_header(name, value.replace("{nonce}", nonce))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                if not self._mine():
                    return
                query = {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
                try:
                    shown = page._get(query)
                except Problem as err:
                    shown = plain(err.text)
                done = isinstance(shown, tuple)
                self._reply(_sign(shown[0] if done else shown, nonce))
                if done:
                    page._end(shown[1])

            def do_POST(self):
                if not self._mine() or not page._answer:
                    return
                if self.headers.get("Origin") != f"http://{page.host}":
                    self.send_error(403)
                    return
                size = int(self.headers.get("Content-Length") or 0)
                if not 0 <= size <= 1_000_000:
                    self.send_error(413)
                    return
                try:
                    shown, result = page._answer(json.loads(self.rfile.read(size)))
                except Problem as err:
                    self._reply(json.dumps({"error": err.text}), 400, "application/json")
                    return
                except (ValueError, KeyError, TypeError):
                    self.send_error(400)
                    return
                self._reply(json.dumps({"html": _sign(shown, nonce)}), kind="application/json")
                page._end(result)

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.host = f"127.0.0.1:{self._server.server_address[1]}"
        self.url = f"http://{self.host}/{key}"

    def _end(self, result) -> None:
        self.result = result
        self._over.set()

    def run(self, job: Job, say: str, open_url: str | None = None):
        """Show it and wait. None: the customer never answered."""
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        link = open_url or self.url
        door = _door(job.name, link)
        linux = sys.platform.startswith("linux") and "WSL_DISTRO_NAME" not in os.environ
        opened = show(door.as_uri() if linux else link)
        # The link holds the key that the Agree button needs, so the assistant gets it only when it
        # has to hand it to the customer.
        if not opened:
            say = t("Máy này không tự mở được trình duyệt. Hãy đưa khách liên kết này để mở trên chính máy này.", "No browser could be opened here. Give the customer this link, to open on this very computer.")
        job.set(state="waiting", say=say, opened=opened, file=str(door), **({} if opened else {"url": link}))
        end = time.monotonic() + LIFE
        while not (answered := self._over.wait(1)) and time.monotonic() < end:
            if (load(f"jobs/{job.name}.json") or {}).get("pid") != os.getpid():
                self._server.shutdown()  # a newer page took over, and wrote its own file
                return None
        door.unlink(missing_ok=True)
        if answered:
            job.data.pop("url", None)
            job.set(state="running", file=None)
        time.sleep(0.5)  # the last answer is still on its way to the browser
        self._server.shutdown()
        if not answered:
            job.set(state="expired", say=t("Trang đã đóng vì chưa có câu trả lời. Khi khách sẵn sàng thì mở lại.", "The page closed without an answer. Open it again when the customer is ready."))
        return self.result


def _sign(text: str, nonce: str) -> str:
    return text.replace("<script>", f'<script nonce="{nonce}">')


def plain(text: str) -> str:
    from .pages import message

    return message(text)
