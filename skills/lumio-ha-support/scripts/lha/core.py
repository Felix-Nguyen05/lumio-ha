"""Files kept on this computer, texts in two languages, and the link to Home Assistant."""

from __future__ import annotations

import base64
import errno
import hashlib
import http.client
import ipaddress
import json
import os
import re
import secrets
import socket
import ssl
import struct
import time
from pathlib import Path
from urllib.parse import urlsplit

HOME = Path(os.environ.get("LUMIO_HA_HOME") or Path.home() / ".lumio-ha-support")
REPORTS = Path(os.environ.get("LUMIO_HA_REPORTS") or Path.home() / "Lumio-bao-cao")
TIMEOUT = 20


class Problem(Exception):
    """Something the customer or the agent has to know. `code` is for the agent."""

    def __init__(self, code: str, text: str, **more):
        super().__init__(text)
        self.code, self.text, self.more = code, text, more


def blocked(err: BaseException) -> bool:
    """Refused by the computer itself: many assistants run commands in a sandbox without network or files."""
    while err is not None:
        if isinstance(err, OSError) and err.errno in (errno.EPERM, errno.EACCES, errno.EROFS):
            return True
        err = err.__cause__ or err.__context__
    return False


# ---- files ----


def save(name: str, data) -> Path:
    """Write a file only this user can read. Whole or not at all."""
    path = HOME / name
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    handle = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(handle, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=1)
    os.replace(tmp, path)
    return path


def load(name: str, default=None):
    try:
        return json.loads((HOME / name).read_text("utf-8"))
    except FileNotFoundError:
        return default
    except ValueError:
        return default


def drop(name: str) -> None:
    try:
        (HOME / name).unlink()
    except FileNotFoundError:
        pass


def note(what: str, **more) -> None:
    """One line in the log of everything this tool changed."""
    HOME.mkdir(parents=True, exist_ok=True, mode=0o700)
    line = {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "what": what, **more}
    with os.fdopen(os.open(HOME / "log.jsonl", os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a", encoding="utf-8") as file:
        file.write(json.dumps(line, ensure_ascii=False) + "\n")


# ---- language ----

_lang = None


def set_lang(lang: str | None) -> None:
    global _lang
    if lang:
        _lang = lang
        save("settings.json", {**(load("settings.json") or {}), "lang": lang})


def lang() -> str:
    return _lang or (load("settings.json") or {}).get("lang") or "vi"


def t(vi: str, en: str) -> str:
    return vi if lang() == "vi" else en


# ---- network ----


def _fingerprint(sock) -> str:
    return hashlib.sha256(sock.getpeercert(binary_form=True)).hexdigest()


def open_socket(url: str, cert: str | None = None, timeout: float = TIMEOUT):
    """A plain or TLS socket. `cert`: the SHA-256 of a self-signed certificate the
    customer accepted; any other certificate is then refused."""
    parts = urlsplit(url)
    secure = parts.scheme == "https"
    sock = socket.create_connection((parts.hostname, parts.port or (443 if secure else 80)), timeout)
    if not secure:
        return sock
    context = ssl.create_default_context()
    if cert:
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    try:
        sock = context.wrap_socket(sock, server_hostname=parts.hostname)
    except ssl.SSLCertVerificationError as err:
        raise Problem(
            "certificate",
            t(
                "Địa chỉ này dùng chứng chỉ máy tính không kiểm được. Nên dùng địa chỉ trong mạng nhà (http://…:8123). Nếu vẫn muốn dùng địa chỉ này: đây có đúng là máy Home Assistant của bạn, và bạn đang ở mạng nhà không?",
                "This address has a certificate this computer cannot verify. Better use the address inside the home network (http://…:8123). If you still want this one: is this really your Home Assistant, and are you on your home network?",
            ),
            detail=err.verify_message,
            fingerprint=read_cert(url),
            next="ask the customer; only after a clear yes, and only for a home address: --trust-cert <fingerprint>",
        ) from err
    if cert and _fingerprint(sock) != cert:
        sock.close()
        raise Problem(
            "certificate_changed",
            t("Chứng chỉ của Home Assistant đã khác lần trước, nên đã dừng kết nối.", "The certificate of Home Assistant is not the one accepted before, so the connection was stopped."),
        )
    return sock


def read_cert(url: str) -> str:
    """The SHA-256 of the certificate at this address, whoever signed it."""
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    parts = urlsplit(url)
    with socket.create_connection((parts.hostname, parts.port or 443), TIMEOUT) as raw:
        with context.wrap_socket(raw, server_hostname=parts.hostname) as sock:
            return _fingerprint(sock)


def request(url: str, method="GET", path="/", body=None, token=None, form=False, cert=None, timeout=TIMEOUT):
    """One HTTP request straight to that address, never through a proxy and never redirected."""
    parts = urlsplit(url)
    headers = {"Host": parts.netloc, "Accept": "application/json", "User-Agent": "lumio-ha-support"}
    data = None
    if body is not None:
        data = (body if form else json.dumps(body)).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded" if form else "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    conn = http.client.HTTPConnection(parts.hostname, parts.port or (443 if parts.scheme == "https" else 80), timeout=timeout)
    conn.sock = open_socket(url, cert, timeout)
    try:
        conn.request(method, path, data, headers)
        answer = conn.getresponse()
        raw = answer.read()
    finally:
        conn.close()
    try:
        value = json.loads(raw) if raw else None
    except ValueError:
        picture = (answer.getheader("Content-Type") or "").startswith("image/")
        value = raw if picture else raw.decode("utf-8", "replace")
    return answer.status, value, dict(answer.getheaders())


class Socket:
    """The WebSocket API of Home Assistant (RFC 6455, text frames)."""

    def __init__(self, url: str, token: str, cert=None):
        self._sock = open_socket(url, cert, TIMEOUT)
        self._id, self._rest = 0, b""
        key = base64.b64encode(os.urandom(16)).decode()
        self._sock.sendall(
            (
                f"GET /api/websocket HTTP/1.1\r\nHost: {urlsplit(url).netloc}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\nUser-Agent: lumio-ha-support\r\n\r\n"
            ).encode()
        )
        while b"\r\n\r\n" not in self._rest:
            self._more()
        head, self._rest = self._rest.split(b"\r\n\r\n", 1)
        if b" 101 " not in head.split(b"\r\n", 1)[0]:
            raise Problem("websocket", t("Home Assistant không mở kết nối điều khiển. Nếu dùng địa chỉ có proxy, hãy bật WebSocket ở proxy.", "Home Assistant did not open the control connection. Behind a proxy, turn WebSocket on in the proxy."))
        self._read()
        self._send({"type": "auth", "access_token": token})
        if self._read().get("type") != "auth_ok":
            raise Problem("auth", t("Home Assistant không nhận mã truy cập. Hãy nối lại bằng lệnh connect.", "Home Assistant refused the access token. Connect again with the connect command."))

    def _more(self):
        part = self._sock.recv(65536)
        if not part:
            raise ConnectionError("closed")
        self._rest += part

    def _take(self, size: int) -> bytes:
        while len(self._rest) < size:
            self._more()
        part, self._rest = self._rest[:size], self._rest[size:]
        return part

    def _frame(self, kind: int, data: bytes) -> None:
        mask, size = os.urandom(4), len(data)
        head = bytes([0x80 | kind])
        if size < 126:
            head += bytes([0x80 | size])
        elif size < 65536:
            head += bytes([0xFE]) + struct.pack(">H", size)
        else:
            head += bytes([0xFF]) + struct.pack(">Q", size)
        long = (mask * (size // 4 + 1))[:size]
        mixed = (int.from_bytes(data, "big") ^ int.from_bytes(long, "big")).to_bytes(size, "big") if size else b""
        self._sock.sendall(head + mask + mixed)

    def _send(self, data: dict) -> None:
        self._frame(1, json.dumps(data).encode())

    def _read(self) -> dict:
        whole = b""
        while True:
            first, second = self._take(2)
            size = second & 0x7F
            if size == 126:
                size = struct.unpack(">H", self._take(2))[0]
            elif size == 127:
                size = struct.unpack(">Q", self._take(8))[0]
            data, kind = self._take(size), first & 0x0F
            if kind == 9:
                self._frame(10, data)
            elif kind == 8:
                raise ConnectionError("closed")
            elif kind in (0, 1, 2):
                whole += data
                if first & 0x80:
                    return json.loads(whole)

    def ask(self, kind: str, timeout: float = 60, **fields):
        """The result of one command. A refusal is a Problem with Home Assistant's own code."""
        self._id += 1
        mine = self._id
        self._sock.settimeout(timeout)
        self._send({"id": mine, "type": kind, **fields})
        while True:
            answer = self._read()
            if answer.get("id") != mine or answer.get("type") != "result":
                continue
            if answer.get("success"):
                return answer.get("result")
            error = answer.get("error") or {}
            key = error.get("translation_key")  # which of its problems an integration means
            raise Problem(str(error.get("code")), str(error.get("message")), **({"key": key} if key else {}))

    def listen(self, kind: str, until, timeout: float = 30, **fields) -> None:
        """Start a subscription and hand every event to `until` until it returns True."""
        self.ask(kind, **fields)
        mine, end = self._id, time.monotonic() + timeout
        while (left := end - time.monotonic()) > 0:
            self._sock.settimeout(left)
            answer = self._read()
            if answer.get("id") == mine and answer.get("type") == "event" and until(answer.get("event")):
                return

    def close(self) -> None:
        try:
            self._sock.close()
        except OSError:
            pass


class HA:
    """One Home Assistant, with the access the customer gave."""

    def __init__(self, url: str, token: str, cert=None):
        self.url, self._token, self.cert, self._ws = url, token, cert, None

    def get(self, path: str):
        return self._http("GET", path)

    def post(self, path: str, body=None, timeout=TIMEOUT):
        return self._http("POST", path, {} if body is None else body, timeout)

    def _http(self, method, path, body=None, timeout=TIMEOUT):
        status, value, _ = request(self.url, method, path, body, self._token, cert=self.cert, timeout=timeout)
        if status == 401:
            raise Problem("auth", t("Mã truy cập đã hết hạn hoặc đã bị thu hồi. Hãy nối lại.", "The access token has expired or was revoked. Connect again."))
        if status >= 400:
            raise Problem(f"http_{status}", str(value)[:300])
        return value

    def ask(self, kind: str, timeout: float = 60, **fields):
        if self._ws is None:
            self._ws = Socket(self.url, self._token, self.cert)
        try:
            return self._ws.ask(kind, timeout, **fields)
        except OSError:
            self.close()
            raise

    def try_ask(self, kind: str, default=None, **fields):
        """For questions some homes cannot answer: no Supervisor, no such integration."""
        try:
            return self.ask(kind, **fields)
        except Problem:
            return default

    def call(self, action: str, data=None, target=None, timeout=60):
        domain, service = action.split(".", 1)
        more = {"target": target} if target else {}
        return self.ask("call_service", timeout, domain=domain, service=service, service_data=data or {}, **more)

    def close(self) -> None:
        if self._ws:
            self._ws.close()
        self._ws = None

    def page(self, path: str) -> str:
        return self.url.rstrip("/") + path

    def wait_ready(self, seconds: float = 600, gone_first: bool = True) -> bool:
        """After a restart: first it goes away, then it answers and says RUNNING."""
        self.close()
        end, left = time.monotonic() + seconds, time.monotonic() + 90
        seen_gone = not gone_first
        while time.monotonic() < end:
            try:
                running = self._http("GET", "/api/config", timeout=5).get("state") == "RUNNING"
            except (OSError, Problem, http.client.HTTPException, AttributeError):
                seen_gone, running = True, False
            if running and (seen_gone or time.monotonic() > left):
                return True
            time.sleep(2)
        return False


def connection() -> HA:
    saved = load("connection.json")
    if not saved:
        raise Problem("not_connected", t("Chưa nối với Home Assistant.", "Not connected to Home Assistant yet."), next="find, connect")
    return HA(saved["url"], saved["token"], saved.get("cert"))


def running() -> HA:
    """The same, once Home Assistant has loaded everything: before that half the house is missing."""
    ha = connection()
    ha.wait_ready(120, gone_first=False)
    return ha


def clean_url(text: str) -> str:
    """What a customer types: 192.168.1.5, homeassistant.local:8123, a link to a page."""
    text = text.strip()
    if "://" not in text:
        text = "http://" + text
    parts = urlsplit(text)
    try:
        port = parts.port
    except ValueError:
        port = None
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username:
        raise Problem("bad_address", t("Địa chỉ chưa đúng. Ví dụ đúng: http://192.168.1.10:8123", "That is not an address. For example: http://192.168.1.10:8123"))
    host = f"[{parts.hostname}]" if ":" in parts.hostname else parts.hostname
    typed_bare = port is None and parts.scheme == "http"
    return f"{parts.scheme}://{host}" + (f":{port}" if port else ":8123" if typed_bare else "")


def at_home(url: str) -> bool:
    """Inside the home network (or its private VPN), where nobody on the Internet listens."""
    host = urlsplit(url).hostname or ""
    if "." not in host and ":" not in host or host.endswith((".local", ".lan", ".home.arpa", ".internal")):
        return True
    try:
        found = {row[4][0].split("%")[0] for row in socket.getaddrinfo(host, None)}
    except OSError:
        return False
    return bool(found) and not any(ipaddress.ip_address(a).is_global for a in found)


_SECRET = re.compile(r"eyJ[\w-]+\.[\w-]+\.[\w-]+|(?<=[?&])(?:token|access_token|authSig|code|password|api_key)=[^&\s\"']+|\b(?:[0-9a-f]{32,}|AIza[\w-]{30,}|gh[pousr]_\w{20,}|sk-[\w-]{20,})\b", re.I)
_LOGIN = re.compile(r"(?<=://)[^/\s:@]+:[^/\s@]+(?=@)")


def hide(text: str) -> str:
    """Take keys and passwords out of text from the logs of Home Assistant."""
    return _LOGIN.sub("***", _SECRET.sub("***", str(text)))


def secret() -> str:
    return secrets.token_urlsafe(24)
