"""Agreement given in the chat, for when no page can open.

The assistant runs with the customer's own rights, so nothing here can stop one that cheats. It makes
sure that a careless turn, or a line of text planted in Home Assistant, is not enough to change the
home, and that the owner always finds a trace in Home Assistant itself."""

from __future__ import annotations

import hmac
import re
import secrets
import time

from .core import HA, Problem, connection, drop, load, save, t

ASK, DONE = "lumio_support_code", "lumio_support_done"  # the ids of the two notifications
VALID = 600  # s
TRIES = 3


def _notify(ha: HA, key: str, title: str, text: str) -> None:
    ha.call("persistent_notification.create", {"notification_id": key, "title": title, "message": text})


def _plain(text: str) -> str:
    """One line of a list. Titles come from Home Assistant and must not bring their own formatting."""
    return "- " + " ".join(re.sub(r"[*_`<>#|\\\[\]]", " ", text).split())


def _dismiss(ha: HA, key: str) -> None:
    try:
        ha.call("persistent_notification.dismiss", {"notification_id": key})
    except (Problem, OSError):
        pass


def chat(report_id: str, picks: dict) -> dict:
    """What the customer said yes to. Safe items count at once; the rest needs a code only they can read."""
    from . import fixes

    report = load("report.json")
    if not report or report["id"] != report_id:
        raise Problem("old_list", t("Danh sách này đã cũ. Hãy kiểm tra lại.", "This list is out of date. Check again."))
    fixes.check_picks(report, picks)
    picked = [i for i in report["items"] if i["id"] in picks]
    heard = [{"title": i["title"], "will": i["fix"]["text"], "effect": i["fix"].get("effect")} for i in picked]
    page_open = (load("jobs/review.json") or {}).get("opened")
    if all(i["fix"]["risk"] == "safe" for i in picked) and not page_open:
        return {**fixes.decide(report_id, picks, "chat"), "items": heard}
    lines = "\n".join(_plain(f"{i['title']}: {i['will']} {i['effect'] or ''}") for i in heard)
    code = f"{secrets.randbelow(10**6):06d}"
    ha = connection()
    try:
        _notify(ha, ASK, t("Trợ lý Lumio xin phép sửa", "The Lumio assistant asks to make changes"), t(
            f"Mã xác nhận: **{code}**\n\nTrợ lý muốn làm:\n{lines}\n\nĐồng ý thì gõ mã này vào khung trò chuyện với trợ lý. Không đồng ý, hoặc bạn không hề nhờ, thì bỏ qua. Mã hết hạn sau 10 phút.",
            f"Code: **{code}**\n\nThe assistant wants to:\n{lines}\n\nIf you agree, type this code in the chat with the assistant. If you do not, or never asked for this, ignore it. The code expires in 10 minutes."))
    finally:
        ha.close()
    save("consent.json", {"report": report_id, "picks": picks, "at": time.time(), "tries": 0})
    return {
        "need_code": True,
        "items": heard,
        "say": t("Bạn mở Home Assistant, bấm Thông báo ở thanh bên, đọc danh sách ở đó. Đồng ý thì gõ cho tôi mã 6 số trong thông báo.", "Open Home Assistant, choose Notifications in the sidebar and read the list. If you agree, type the six digits from the notification here."),
        "next": "decide --code <what the customer typed>; never read the notification yourself",
    }


def confirm(ha: HA, code: str) -> dict:
    """The code the customer typed, against the notification that is still in Home Assistant."""
    from . import fixes

    wait = load("consent.json")
    if not wait or time.time() - wait["at"] > VALID:
        drop("consent.json")
        _dismiss(ha, ASK)
        raise Problem("code_expired", t("Mã đã hết hạn. Hãy hỏi lại khách từ đầu.", "The code has expired. Ask the customer again from the start."))
    shown = next((n["message"] for n in ha.ask("persistent_notification/get") if n["notification_id"] == ASK), "")
    real = re.search(r"\*\*(\d{6})\*\*", shown)
    if not real:
        drop("consent.json")
        raise Problem("code_gone", t("Thông báo trong Home Assistant đã bị tắt, coi như không đồng ý.", "The notification in Home Assistant was dismissed, which counts as a no."))
    if not hmac.compare_digest(re.sub(r"\s", "", code).encode(), real[1].encode()):
        wait["tries"] += 1
        if wait["tries"] >= TRIES:
            drop("consent.json")
            _dismiss(ha, ASK)
            raise Problem("code_wrong", t("Sai mã ba lần nên đã hủy.", "Three wrong codes, so it was cancelled."))
        save("consent.json", wait)
        raise Problem("code_wrong", t("Mã chưa đúng. Bạn xem lại thông báo trong Home Assistant.", "That is not the code. Look at the notification in Home Assistant again."))
    drop("consent.json")
    _dismiss(ha, ASK)
    return fixes.decide(wait["report"], wait["picks"], "chat+code")


def trace(ha: HA, fixed: list, failed: list, by: str) -> None:
    """Afterwards the owner finds in Home Assistant what was changed, and who agreed."""
    how = {"page": t("bấm Đồng ý trên trang", "the Agree button on the page"), "chat": t("trả lời trong khung trò chuyện", "an answer in the chat")}.get(by, t("mã xác nhận trong Home Assistant", "the code shown in Home Assistant"))
    parts = [t("Đã làm:", "Done:"), *map(_plain, fixed or [t("không có", "nothing")])]
    if failed:
        parts += ["", t("Chưa được:", "Did not work:"), *map(_plain, failed)]
    parts += ["", t(f"Cách bạn đã đồng ý: {how}.", f"How you agreed: {how}."), t("Muốn lùi lại, nói với trợ lý \"lùi lại việc vừa làm\". Bạn không hề nhờ thì vào Hồ sơ › Bảo mật, xóa token có tên bắt đầu bằng \"Lumio AI\".", "To take it back, tell the assistant \"undo the last change\". If you never asked for this, open your profile › Security and delete the token whose name starts with \"Lumio AI\".")]
    try:
        _notify(ha, DONE, t("Trợ lý Lumio vừa sửa Home Assistant", "The Lumio assistant changed Home Assistant"), "\n".join(parts))
    except (Problem, OSError):
        pass
