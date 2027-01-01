"""The customer signs in on Home Assistant's own page; this tool gets a token of its own.

The password is typed only into Home Assistant. The token goes straight into a file."""

from __future__ import annotations

import base64
import hashlib
import platform
import time
from urllib.parse import parse_qs, urlencode, urlsplit

from .core import HOME, Problem, Socket, at_home, clean_url, connection, drop, load, note, read_cert, request, save, secret, t
from .find import identify
from .pages import message
from .web import Job, Page


def prepare(url: str, days: int, trust: str | None) -> dict:
    """Check the address before the customer is sent to it."""
    url, cert = clean_url(url), None
    home_net = at_home(url)
    if url.startswith("http://") and not home_net:
        raise Problem("not_private", t("Địa chỉ này nằm ngoài mạng nhà mà không mã hóa, người khác đọc được mã truy cập. Hãy dùng địa chỉ https://, hoặc địa chỉ trong mạng nhà.", "This address is outside the home network and not encrypted, so others could read the access token. Use an https:// address, or the address inside the home network."))
    if trust and url.startswith("https://"):
        if not home_net:
            raise Problem("not_private", t("Chỉ chấp nhận chứng chỉ tự tạo cho địa chỉ trong mạng nhà. Hãy dùng địa chỉ trong mạng nhà.", "A self-signed certificate is accepted only for an address inside the home network. Use that address."))
        cert = read_cert(url)
        if cert != trust.lower():
            raise Problem("certificate_changed", t("Chứng chỉ không phải cái khách vừa xác nhận, nên đã dừng.", "This is not the certificate the customer confirmed, so it stopped."))
    home = identify(url, 10, cert)
    if not home:
        raise Problem(
            "not_home_assistant",
            t(
                f"Không thấy Home Assistant ở {url}. Hãy kiểm: máy tính đang chung mạng nhà, Home Assistant đang bật, địa chỉ và cổng (thường là 8123) đúng.",
                f"No Home Assistant at {url}. Check that this computer is on the home network, Home Assistant is on, and the address and port (usually 8123) are right.",
            ),
        )
    if not home["set_up"]:
        raise Problem("not_set_up", t("Home Assistant này chưa tạo tài khoản. Mở địa chỉ đó, tạo tài khoản rồi quay lại.", "This Home Assistant has no account yet. Open the address, create one, then come back."), url=url)
    plan = {"url": url, "cert": cert, "days": days, "verifier": secret() + secret(), "state": secret(), "at": time.time()}
    save("login.json", plan)
    return plan


def _authorize(plan: dict, redirect: str) -> str:
    """The sign-in page of Home Assistant that answers to `redirect` (OAuth with PKCE)."""
    parts = urlsplit(redirect)
    plan["client"] = f"{parts.scheme}://{parts.netloc}/"
    save("login.json", plan)
    digest = hashlib.sha256(plan["verifier"].encode()).digest()
    fields = {
        "response_type": "code",
        "client_id": plan["client"],
        "redirect_uri": redirect,
        "state": plan["state"],
        "code_challenge": base64.urlsafe_b64encode(digest).rstrip(b"=").decode(),
        "code_challenge_method": "S256",
    }
    return f"{plan['url']}/auth/authorize?{urlencode(fields)}"


def _finish(plan: dict, query: dict) -> dict:
    """Trade the one-time code for a token of our own, then give the sign-in back."""
    if query.get("state") != plan["state"]:
        raise Problem("state", t("Liên kết này không thuộc lần đăng nhập đang chờ. Hãy chạy lại connect.", "This link does not belong to the sign-in that is waiting. Run connect again."))
    if not query.get("code"):
        raise Problem("no_code", t("Chưa đăng nhập xong. Hãy thử lại.", "The sign-in was not finished. Try again."))
    body = urlencode({"grant_type": "authorization_code", "code": query["code"], "client_id": plan["client"], "code_verifier": plan["verifier"]})
    status, login, _ = request(plan["url"], "POST", "/auth/token", body, form=True, cert=plan["cert"])
    if status != 200:
        raise Problem("code_refused", t("Mã đăng nhập đã hết hạn. Hãy chạy lại connect.", "The sign-in code has expired. Run connect again."))
    socket = Socket(plan["url"], login["access_token"], plan["cert"])
    try:
        user = socket.ask("auth/current_user")
        name = f"Lumio AI · {platform.node() or 'PC'} · {time.strftime('%Y-%m-%d %H:%M:%S')}"
        token = socket.ask("auth/long_lived_access_token", client_name=name, lifespan=plan["days"])
    finally:
        socket.close()
    request(plan["url"], "POST", "/auth/revoke", urlencode({"token": login["refresh_token"]}), form=True, cert=plan["cert"])
    _revoke()  # signed in again: the earlier token must not stay behind
    return keep(plan, token, user, name)


def keep(plan: dict, token: str, user: dict, name: str | None) -> dict:
    saved = {
        "url": plan["url"],
        "cert": plan["cert"],
        "token": token,
        "token_name": name,
        "until": time.strftime("%Y-%m-%d", time.localtime(time.time() + plan["days"] * 86400)) if name else None,
        "user": user.get("name"),
        "admin": bool(user.get("is_admin")),
    }
    save("connection.json", saved)
    drop("login.json")
    note("connected", url=plan["url"])
    return about(saved)


def about(saved: dict) -> dict:
    """What may be told about the connection: everything but the token."""
    return {**{k: saved.get(k) for k in ("url", "user", "admin", "token_name", "until")}, "token_file": str(HOME / "connection.json")}


def job(job: Job) -> None:
    """Sign-in on this computer: Home Assistant sends the customer back to a page here."""
    plan = load("login.json")

    def arrived(query):
        if "state" not in query:
            return message(t("Đang chờ bạn đăng nhập ở Home Assistant.", "Waiting for you to sign in to Home Assistant."))
        found = _finish(plan, query)
        return message(t("Đã nối xong. Bạn có thể đóng trang này và quay lại cửa sổ trợ lý.", "Connected. You can close this page and go back to the assistant."), good=True), found

    page = Page(arrived)
    result = page.run(job, t("Đã mở trang đăng nhập Home Assistant. Hãy đăng nhập bằng tài khoản quản trị.", "The Home Assistant sign-in page is open. Sign in with an administrator account."), _authorize(plan, page.url))
    if result:
        job.set(state="done", result=result, say=_hello(result))


def _hello(result: dict) -> str:
    if result["admin"]:
        return t(f"Đã nối với Home Assistant bằng tài khoản {result['user']}.", f"Connected to Home Assistant as {result['user']}.")
    return t(
        f"Tài khoản {result['user']} không phải quản trị nên chỉ xem được một phần. Hãy nối lại bằng tài khoản quản trị.",
        f"{result['user']} is not an administrator, so only part can be checked. Connect again with an administrator account.",
    )


def elsewhere() -> dict:
    """The browser is on another machine: the customer brings the last address back."""
    plan = load("login.json")
    status, able, _ = request(plan["url"], path="/.well-known/oauth-authorization-server", cert=plan["cert"])
    if status != 200 or not isinstance(able, dict) or "S256" not in (able.get("code_challenge_methods_supported") or []):
        # Without PKCE whoever reads the chat could use the code before this tool does
        raise Problem("too_old_for_this", t("Bản Home Assistant này chưa hỗ trợ đăng nhập an toàn từ máy khác. Hãy cập nhật Home Assistant, hoặc chạy trợ lý trên máy có trình duyệt.", "This version of Home Assistant has no safe way to sign in from another device. Update Home Assistant, or run the assistant on a computer with a browser."))
    link = _authorize(plan, "http://127.0.0.1:1/done")
    return {
        "url": link,
        "say": t(
            "Mở liên kết này, đăng nhập. Xong, trình duyệt báo không mở được trang 127.0.0.1: đó là bình thường. Chép nguyên địa chỉ trên thanh địa chỉ gửi lại đây. Địa chỉ đó chỉ dùng được một lần và chỉ trên máy này.",
            "Open this link and sign in. The browser then says it cannot open 127.0.0.1, which is fine. Copy the whole address from the address bar and send it here. It works once, and only on this machine.",
        ),
    }


def finish(link: str) -> dict:
    plan = load("login.json")
    if not plan or "client" not in plan:
        raise Problem("no_login", t("Không có lần đăng nhập nào đang chờ. Hãy chạy connect trước.", "No sign-in is waiting. Run connect first."))
    result = _finish(plan, {k: v[0] for k, v in parse_qs(urlsplit(link.strip()).query).items()})
    return {"result": result, "say": _hello(result)}


def status() -> dict:
    """Does the saved access still work?"""
    saved = load("connection.json")
    home = connection()
    try:
        config = home.get("/api/config")
        user = home.ask("auth/current_user")
    finally:
        home.close()
    return {**about(saved), "admin": user["is_admin"], "home": config.get("location_name"), "version": config.get("version"), "state": config.get("state")}


def _revoke() -> bool:
    """Delete the token in use from Home Assistant."""
    if not load("connection.json"):
        return False
    gone, home = False, None
    try:
        home = connection()
        mine = next((row for row in home.ask("auth/refresh_tokens") if row["is_current"]), None)
        if mine:
            gone = True
            home.ask("auth/delete_refresh_token", refresh_token_id=mine["id"])
    except (Problem, OSError):
        pass  # Home Assistant may close the connection of a token it just deleted
    finally:
        if home:
            home.close()
    return gone


def forget() -> dict:
    """Take the token back in Home Assistant, then delete it here."""
    saved = load("connection.json")
    gone = _revoke()
    for name in ("connection.json", "login.json"):
        drop(name)
    note("forgotten", revoked=gone)
    if gone or not saved:
        return {"revoked": gone, "say": t("Đã thu hồi quyền truy cập và xóa tệp mã trên máy này.", "The access was revoked and the token file deleted from this computer.")}
    return {
        "revoked": False,
        "say": t(
            f"Đã xóa tệp mã trên máy này, nhưng chưa thu hồi được trong Home Assistant. Hãy mở {saved['url']}/profile/security và xóa mã \"{saved.get('token_name')}\".",
            f"The token file is deleted from this computer, but it could not be revoked in Home Assistant. Open {saved['url']}/profile/security and delete \"{saved.get('token_name')}\".",
        ),
    }
