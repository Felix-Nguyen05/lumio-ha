"""A Lumio panel on a USB cable: how it is doing, and small jobs on it, each only after its own Agree.

It works when the panel is not in Home Assistant yet, which is when the cable helps most."""

from __future__ import annotations

import base64
import ipaddress
import json
import re
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from . import adb
from .core import REPORTS, Problem, load, note, save, t
from .fixes import remember
from .pages import _REVIEW, esc, message, shell
from .web import Page, show

LAST = "cable-last.json"
FRESH = 24 * 3600  # s the agreement to connect counts; every change is asked for each time
FOLDER = "/sdcard/Pictures/Lumio"  # where the panel's own picture chooser looks
MOST, BIGGEST = 24, 15 * 1024 * 1024  # what the panel takes
AGAIN = ("wifi", "app", "panel")
CLOCK_SET = 2020  # an earlier year means that nobody has set the clock yet
BOARDS = {"J2": "V1s Ver 1", "J3": "V1s Ver 2", "E1": "P1 (4G) Ver 1", "H1": "P1 (4G) Ver 2"}

# ---- how the panel is ----

_READ = """
echo @@props; for p in ro.lumio.rom.version ro.build.internal.display.id ro.product.model ro.build.version.release sys.boot_completed persist.sys.timezone; do echo "$p=$(getprop $p)"; done
echo @@clock; date +%s; cat /proc/uptime; date +here=%Y-%m-%dT%H:%M:%S
echo @@memory; cat /proc/meminfo
echo @@disk; df /data
echo @@power; dumpsys battery
echo @@heat; for z in /sys/class/thermal/thermal_zone*; do echo "$(cat $z/type)=$(cat $z/temp)"; done 2>/dev/null
echo @@apps; for p in vn.lumio.panel vn.lumio.updater; do echo "$p $(dumpsys package $p | grep versionName)"; done; ps | grep vn.lumio
echo @@wifi; dumpsys wifi | grep -E '^Wi-Fi is|^mWifiInfo'
echo @@route; r=$(ip route get 1.1.1.1 2>/dev/null); echo "$r"; g=$(echo "$r" | grep -o 'via [0-9.]*'); g=${g#via }
echo @@router; [ -n "$g" ] && ping -c 3 -w 6 $g
echo @@internet; ping -c 1 -w 4 1.1.1.1
echo @@home; HOME_PING
echo @@kiosk; dumpsys activity activities | grep mLockTaskModeState
echo @@events; dumpsys dropbox | grep -A1 -E ' (system_app_crash|data_app_crash|system_app_anr|data_app_anr|system_server_crash|system_server_watchdog|SYSTEM_BOOT|SYSTEM_TOMBSTONE) '
echo @@end
"""


def _ping(text: str) -> dict | None:
    got = re.search(r"(\d+) packets transmitted, (\d+) received", text)
    if not got:
        return None
    speed = re.search(r"= [\d.]+/([\d.]+)/", text)
    return {"sent": int(got[1]), "back": int(got[2]), **({"ms": round(float(speed[1]))} if speed else {})}


def _size(text: str) -> float:
    """3.5G, 812M, 4980736 (kB) -> GB"""
    got = re.fullmatch(r"([\d.]+)([KMG]?)", text)
    return float(got[1]) / {"G": 1, "M": 1024, "K": 1048576, "": 1048576}[got[2]] if got else 0.0


def _events(text: str, here: str, up: float) -> dict:
    """What went wrong in the last seven days. Both times are the panel's own, its time zone may differ from ours.

    A clock that lost its power wakes up in 2010, and Android then moves every older entry to that
    date as well. Those entries keep their order but not their day, so they are counted apart and
    never as today's. Seen on a P1 with a battery in it too, so this alone does not tell why."""
    now, rows, last = datetime.fromisoformat(here), text.splitlines(), None
    dated = {"app_crashes": 0, "app_hangs": 0, "system_crashes": 0, "starts_last_day": 0}
    undated = {"app_crashes": 0, "app_hangs": 0, "system_crashes": 0, "starts": 0}
    for at, row in enumerate(rows):
        got = re.match(r"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) (\w+)", row)
        if not got:
            continue
        when, kind = datetime.fromisoformat(got[1]), got[2]
        age, known = (now - when).total_seconds(), when.year >= CLOCK_SET
        out = dated if known else undated
        if kind == "SYSTEM_BOOT":
            last = known
            out["starts_last_day" if known else "starts"] += not known or 0 <= age < 86400
        elif not known or 0 <= age < 7 * 86400:
            if kind.startswith("system_server"):
                out["system_crashes"] += 1
            elif kind != "SYSTEM_TOMBSTONE" and "vn.lumio" in "".join(rows[at + 1 : at + 2]):
                out["app_crashes" if kind.endswith("crash") else "app_hangs"] += 1
    if not last and up < 86400:
        dated["starts_last_day"] += 1  # the start of this run: how long it runs tells its time
    return {"last_7_days": dated, "without_date": undated, "clock_reset": last is False and now.year >= CLOCK_SET}


def parse(text: str, now: float) -> dict:
    """The raw answers -> facts. No serial number, no Wi-Fi name, no hardware address."""
    part = {name: body.strip() for name, body in re.findall(r"^@@(\w+)\n(.*?)(?=^@@)", text, re.S | re.M)}
    if "events" not in part:
        raise Problem("cable_cut", t("Cáp bị ngắt giữa chừng. Cắm lại rồi thử lần nữa.", "The cable was interrupted halfway. Plug it in again and retry."))
    props = dict(row.split("=", 1) for row in part["props"].splitlines() if "=" in row)
    board = re.search(r"_([A-Z]\d)BOM", props.get("ro.build.internal.display.id", ""))
    seconds = [float(x) for x in re.findall(r"^\s*(\d+(?:\.\d+)?)", part["clock"], re.M)] + [0, 0]
    memory = {k: int(v) / 1024 for k, v in re.findall(r"^(\w+):\s+(\d+) kB", part["memory"], re.M)}
    disk = next((row.split() for row in part["disk"].splitlines() if "/data" in row), [])
    # A P1 lists two batteries, the real one first: the first answer to each name counts.
    power = dict(reversed(re.findall(r"^\s*([\w ]+): (\S+)", part["power"], re.M)))
    heat = [int(v) / (1000 if int(v) > 1000 else 1) for k, v in re.findall(r"^(\S*cpu\S*)=(\d+)$", part["heat"], re.M | re.I)]
    wifi = re.search(r"Supplicant state: (\w+), RSSI: (-?\d+), Link speed: (-?\d+)\s*Mbps, Frequency: (-?\d+)", part["wifi"])
    route = re.search(r"(?:via (\S+) )?dev (\S+) .*?src (\S+)", part["route"])
    apps = dict(re.findall(r"^(vn\.lumio\.\w+) +versionName=(\S+)", part["apps"], re.M))
    plugged = [name for name in ("AC", "USB") if power.get(f"{name} powered") == "true"]
    return {
        "model": BOARDS.get(board[1] if board else "", props.get("ro.product.model") or "?"),
        "rom": props.get("ro.lumio.rom.version"),
        "app": apps.get("vn.lumio.panel"),
        "core": apps.get("vn.lumio.updater"),
        "app_running": bool(re.search(r"\svn\.lumio\.panel\s*$", part["apps"], re.M)),
        "started": props.get("sys.boot_completed") == "1",
        "up_hours": round(seconds[1] / 3600, 1),
        "clock_off_s": round(seconds[0] - now),
        "time_zone": props.get("persist.sys.timezone"),
        "memory_free_mb": round(memory.get("MemAvailable") or memory.get("MemFree", 0) + memory.get("Cached", 0)),
        "memory_mb": round(memory.get("MemTotal", 0)),
        "disk_free_gb": round(_size(disk[3]), 1) if len(disk) > 3 else None,
        "chip_c": round(max(heat)) if heat and 0 < max(heat) < 130 else None,
        "power": plugged,
        "battery_percent": int(power["level"]) if power.get("present") == "true" and power.get("level", "").isdigit() else None,
        "wifi_on": "Wi-Fi is enabled" in part["wifi"],
        "wifi": {"joined": wifi[1] == "COMPLETED", "signal_dbm": int(wifi[2]), "speed_mbps": int(wifi[3]), "band": "5 GHz" if int(wifi[4]) > 4000 else "2.4 GHz"} if wifi and int(wifi[2]) > -127 else None,
        "ip": route[3] if route else None,
        "router": _ping(part["router"]),
        "internet": _ping(part["internet"]),
        "home_assistant": _ping(part["home"]),
        "locked_to_lumio": "LOCKED" in part["kiosk"],
        **_events(part["events"], re.search(r"here=(\S+)", part["clock"])[1], seconds[1]),
    }


def _home() -> str:
    """Can the panel reach Home Assistant? Only asked when its address is a plain number."""
    try:
        return f"ping -c 3 -w 6 {ipaddress.IPv4Address(urlsplit((load('connection.json') or {}).get('url') or '').hostname or '')}"
    except ValueError:
        return "true"


def read(line: adb.Cable) -> dict:
    now = time.time()
    return parse(line.run(_READ.replace("HOME_PING", _home()), 120), now)


def findings(f: dict) -> list:
    """What is worth doing, the most urgent first: (level, what, what to do, where to read more)"""
    rows, past, undated = [], f["last_7_days"], f["without_date"]

    def add(level, what, do, page=None):
        rows.append({"severity": level, "title": what, "do": do, **({"read": f"references/{page}"} if page else {})})

    lost = lambda row: row is not None and row["back"] < row["sent"]  # noqa: E731
    if not f["app_running"]:
        add("critical", t("Ứng dụng Lumio không chạy", "The Lumio app is not running"), t("Mở lại ứng dụng qua cáp. Vẫn không lên thì khởi động lại màn.", "Start the app again over the cable. If it stays off, restart the panel."))
    if not f["ip"] and not f["wifi_on"]:
        add("critical", t("Wi-Fi của màn đang tắt", "The panel's Wi-Fi is off"), t("Bật lại Wi-Fi qua cáp, hoặc bật trong Cài đặt của màn.", "Turn Wi-Fi on again over the cable, or in the panel's Settings."), "mang-homelab.md")
    elif not f["ip"]:
        add("critical", t("Màn chưa vào được Wi-Fi", "The panel is not on the Wi-Fi"), t("Chọn mạng và nhập mật khẩu trên màn. Mật khẩu dài thì tôi gõ hộ qua cáp được.", "Choose the network and enter its password on the panel. I can type a long password over the cable."), "mang-homelab.md")
    elif f["home_assistant"] and not f["home_assistant"]["back"]:
        add("warning", t("Màn không gọi tới được máy Home Assistant", "The panel cannot reach the Home Assistant machine"), t("Hay gặp khi màn ở Wi-Fi khách, mạng riêng, hoặc router bật cách ly thiết bị. Cho màn vào cùng mạng với Home Assistant.", "Common on a guest Wi-Fi, a separate network, or a router that isolates devices. Put the panel on the same network as Home Assistant."), "mang-homelab.md")
    elif lost(f["router"]):
        add("warning", t("Đường tới router bị rớt gói", "Packets to the router get lost"), t("Dời router lại gần, hoặc thêm điểm phát Wi-Fi gần màn.", "Move the router closer, or add an access point near the panel."), "mang-homelab.md")
    if f["ip"] and f["internet"] and not f["internet"]["back"]:
        add("info", t("Màn chưa ra được Internet", "The panel does not reach the Internet"), t("Điều khiển trong nhà vẫn chạy. Giờ, thời tiết, bản cập nhật và trợ lý giọng nói cần Internet. Router chặn lệnh ping thì bỏ qua dòng này.", "Control inside the home still works. Clock, weather, updates and the voice assistant need it. Ignore this if your router blocks ping."), "mang-homelab.md")
    if f["ip"] and f["wifi"] and f["wifi"]["signal_dbm"] < -72:
        add("warning", t(f"Sóng Wi-Fi yếu, {f['wifi']['signal_dbm']} dBm", f"Weak Wi-Fi, {f['wifi']['signal_dbm']} dBm"), t("Từ −65 trở lên mới chắc. Dời router hoặc thêm điểm phát gần màn.", "It should be −65 or better. Move the router or add an access point nearby."), "mang-homelab.md")
    if abs(f["clock_off_s"]) > 120:
        far = abs(f["clock_off_s"]) > 365 * 86400
        add("warning", t("Màn chưa có giờ đúng", "The panel's clock is not set") if far else t(f"Giờ của màn lệch {abs(f['clock_off_s']) // 60} phút", f"The panel's clock is off by {abs(f['clock_off_s']) // 60} minutes"), t("Giờ sai làm hỏng kết nối bảo mật và hẹn giờ. Màn tự lấy giờ khi có Internet.", "A wrong clock breaks secure connections and alarms. The panel sets it by itself once it has Internet."))
    if f["chip_c"] and f["chip_c"] >= 70:
        add("warning", t(f"Chip nóng {f['chip_c']} °C", f"The chip is at {f['chip_c']} °C"), t("Xem khe thoáng sau lưng, tránh nắng chiếu thẳng, tắt camera và cảnh động ở màn chờ.", "Check the vents at the back, keep it out of direct sun, turn off the camera and moving screensavers."), "nguon-dien.md")
    if f["disk_free_gb"] is not None and f["disk_free_gb"] < 1:
        add("warning", t(f"Bộ nhớ trong còn {f['disk_free_gb']} GB", f"{f['disk_free_gb']} GB of storage left"), t("Có thể không tải được bản mới. Bỏ bớt ảnh màn chờ, theme, gói thẻ đã tải.", "Updates may not fit. Remove some screensaver pictures, themes or tile packs."), "kiem-tra-may.md")
    if f["memory_free_mb"] < 120:
        add("warning", t(f"RAM còn trống {f['memory_free_mb']} MB", f"{f['memory_free_mb']} MB of memory free"), t("Mở lại ứng dụng qua cáp. Hay lặp lại thì làm báo cáo.", "Start the app again over the cable. If it keeps happening, make a report."))
    if past["starts_last_day"] >= 4:
        add("warning", t(f"Màn khởi động {past['starts_last_day']} lần trong 24 giờ", f"The panel started {past['starts_last_day']} times in 24 hours"), t("Nếu không phải bạn tự khởi động lại thì thường do nguồn yếu hoặc dây 5 V sụt áp.", "Unless you restarted it yourself, it is usually a weak power supply or a long thin 5 V cable."), "nguon-dien.md")
    if f["clock_reset"] and f["up_hours"] < 24:
        hours, before = round(f["up_hours"]), undated["starts"] - 1
        ago = t(f"khoảng {hours} giờ trước", f"about {hours} h ago") if hours else t("chưa tới một giờ trước", "less than an hour ago")
        if f["battery_percent"] is None:
            what = t(f"Màn đã mất hết điện rồi bật lại, {ago}", f"The panel lost all power and started again {ago}")
            do = t("Nếu không phải bạn rút điện hay nhà cúp điện thì xem bộ nguồn và dây 5 V.", "Unless you unplugged it or the power was out, look at the power supply and the 5 V cable.")
        else:  # the cable alone does not explain it, and a power board in the battery's place reports one too
            what = t(f"Màn báo có pin nhưng đồng hồ vẫn mất nguồn, bật lại {ago}", f"The panel reports a battery, yet its clock lost power; it started again {ago}")
            do = t("Bạn vừa tháo lắp pin thì bỏ qua dòng này. Không thì có thể pin từng cạn hẳn hoặc lỏng giắc, vì còn pin thì rút cáp hay cúp điện không làm mất giờ. Máy đã thay pin bằng mạch cấp nguồn thì xem bộ nguồn và dây 5 V.", "Ignore this if you just took the battery out and put it back. Otherwise the battery may have been empty or loose: while it holds, a pulled cable or a power cut does not lose the time. If a power board replaces the battery, look at the power supply and the 5 V cable.")
        add("info", what, do + t(" Nhật ký cũ mất ngày giờ, nên số lần bật trong 24 giờ có thể thiếu.", " Older entries of the log lost their date, so the starts in 24 hours may be too few.") + (t(f" Còn {before} lần bật không rõ ngày.", f" {before} more starts have no date.") if before else ""), "nguon-dien.md")
    if undated["app_crashes"] + undated["app_hangs"] + undated["system_crashes"]:
        add("warning", t(f"Không rõ ngày: ứng dụng dừng đột ngột {undated['app_crashes']} lần, treo {undated['app_hangs']} lần, hệ thống lỗi {undated['system_crashes']} lần", f"Date unknown: the app stopped {undated['app_crashes']} times, hung {undated['app_hangs']} times, the system failed {undated['system_crashes']} times"), t("Đồng hồ của màn từng mất nguồn nên nhật ký mất ngày giờ. Cập nhật màn lên bản mới nhất. Vẫn bị thì đóng gói báo cáo gửi đội Lumio.", "The panel's clock lost power, and its log the dates. Update the panel. If it goes on, pack a report for the Lumio team."), "cap-nhat-rom.md")
    if past["app_crashes"] + past["app_hangs"] + past["system_crashes"]:
        add("warning", t(f"7 ngày qua: ứng dụng dừng đột ngột {past['app_crashes']} lần, treo {past['app_hangs']} lần, hệ thống lỗi {past['system_crashes']} lần", f"Last 7 days: the app stopped {past['app_crashes']} times, hung {past['app_hangs']} times, the system failed {past['system_crashes']} times"), t("Cập nhật màn lên bản mới nhất. Vẫn bị thì đóng gói báo cáo gửi đội Lumio.", "Update the panel. If it goes on, pack a report for the Lumio team."), "cap-nhat-rom.md")
    order = ["critical", "warning", "info"]
    return sorted(rows, key=lambda row: order.index(row["severity"]))


# ---- what the customer is asked ----


def pictures(paths: list) -> list:
    """The files the panel can show, from files or folders the customer named."""
    found, odd = [], []
    for given in map(Path, paths):
        path = given.expanduser()
        for one in sorted(path.iterdir()) if path.is_dir() else [path]:
            if not one.is_file():
                if one == path:
                    raise Problem("no_picture", t(f"Không thấy tệp {path}.", f"There is no file {path}."))
                continue
            with one.open("rb") as file:
                head = file.read(12)
            kind = "jpg" if head[:3] == b"\xff\xd8\xff" else "png" if head[:4] == b"\x89PNG" else "webp" if head[:4] == b"RIFF" and head[8:] == b"WEBP" else None
            if kind and one.stat().st_size <= BIGGEST:
                found.append({"path": str(one.resolve()), "name": one.name, "kind": kind, "bytes": one.stat().st_size})
            elif kind or one.suffix.lower() in (".heic", ".heif", ".gif", ".bmp", ".tif", ".tiff", ".avif") or one == path:
                odd.append(one.name)
    if not found:
        raise Problem("no_picture", t("Không có ảnh nào màn dùng được. Màn nhận JPEG, PNG, WebP dưới 15 MB; ảnh HEIC của iPhone phải đổi sang JPEG.", "None of these pictures works on the panel. It takes JPEG, PNG and WebP under 15 MB; HEIC from an iPhone has to become JPEG."), skipped=odd)
    return [{**row, "skipped": odd} if n == 0 else row for n, row in enumerate(found[:MOST])]


def _mb(size: float) -> str:
    return f"{size / 1e6:.1f} MB".replace(".", t(",", "."))


def requests(ask: dict, offer: dict | None, known: bool) -> list:
    """Every step as one request: what, from where, what changes here and there, how to take it back."""
    what, source, here, there, back, private = t("Để làm gì", "What for"), t("Lấy từ đâu", "From where"), t("Đổi gì trên máy tính này", "What changes on this computer"), t("Đổi gì trên màn", "What changes on the panel"), t("Lùi lại", "To take it back"), t("Không đọc", "Not read")
    nothing, forget = t("Không đổi gì.", "Nothing."), t("Bảo trợ lý “gỡ phần cắm cáp”.", "Tell the assistant “remove the cable tools”.")
    rows = []
    if offer:
        rows.append({"id": "adb", "title": t("Cài bộ công cụ ADB của Google", "Install Google's ADB tools"), "table": [
            (what, t("Để máy tính này nói chuyện được với màn qua cáp.", "So that this computer can talk to the panel over the cable.")),
            (source, t(f"Google, dl.google.com. Bản {offer['version']}, tải {_mb(offer['size'])}. Chỉ dùng khi đúng cỡ và mã kiểm tra Google công bố.", f"Google, dl.google.com. Version {offer['version']}, {_mb(offer['size'])} to download. Used only when size and checksum match what Google states.")),
            (here, t(f"Thêm một thư mục riêng: {adb.PLACE}. Không cần quyền quản trị, không đụng chương trình khác.", f"One folder of its own: {adb.PLACE}. No administrator rights, no other program is touched.")),
            (there, nothing), (back, forget)], "link": (adb.TERMS, t("Điều khoản của Google, bấm Đồng ý là bạn nhận điều khoản này", "Google's terms, which you accept by pressing Agree"))})
    if not known:
        rows.append({"id": "link", "title": t("Nối với màn qua cáp và đọc tình trạng", "Connect to the panel over the cable and read how it is"), "table": [
            (what, t("Xem đời máy, số bản, Wi-Fi, nhiệt độ, bộ nhớ, nguồn điện và lỗi trong 7 ngày qua.", "To see model, versions, Wi-Fi, temperature, memory, power and the errors of the last 7 days.")),
            (private, t("Mật khẩu, mã truy cập Home Assistant, tên Wi-Fi, ảnh, hình camera.", "Passwords, the Home Assistant access token, the name of the Wi-Fi, pictures, the camera.")),
            (here, t("Chạy chương trình ADB trong lúc làm, xong thì tắt. Giữ một khóa nhận dạng để lần sau khỏi nhập PIN.", "Runs the ADB program while working and stops it afterwards. Keeps an identity key, so that the PIN is not needed next time.")),
            (there, t("Màn hỏi “Cho phép máy tính này kết nối gỡ lỗi?”. Bạn nhập PIN Cài đặt ngay trên màn, đừng nói PIN cho trợ lý. Từ đó màn nhận ra máy tính này.", "The panel asks whether to let this computer connect. You enter the Settings PIN on the panel itself, do not tell the assistant. From then on the panel knows this computer.")),
            (back, forget)]})
    if ask.get("shot"):
        rows.append({"id": "shot", "title": t("Chụp màn hình một lần", "Take one picture of the screen"), "table": [
            (what, t("Để bạn và trợ lý cùng nhìn màn đang hiện gì.", "So that you and the assistant see what the panel shows.")),
            (here, t(f"Một ảnh trong {REPORTS}. Ảnh có thể có tên phòng, tên thiết bị. Chỗ nhập PIN tự bị che.", f"One picture in {REPORTS}. It may show names of rooms and devices. PIN screens hide themselves.")),
            (there, nothing), (back, t("Xóa tệp ảnh.", "Delete the file."))]})
    if ask.get("photos"):
        total = sum(row["bytes"] for row in ask["photos"])
        rows.append({"id": "photos", "title": t(f"Chép {len(ask['photos'])} ảnh vào màn", f"Copy {len(ask['photos'])} pictures to the panel"), "pictures": ask["photos"], "table": [
            (what, t("Để bạn chọn làm màn chờ trên màn. Màn chờ chưa đổi cho tới khi bạn chọn.", "So that you can choose them for the screensaver on the panel. The screensaver does not change until you do.")),
            (source, t("Ảnh bạn đưa trên máy tính này. Ảnh đi thẳng qua cáp, không lên mạng.", "Your pictures on this computer. They go over the cable, not over the Internet.")),
            (here, nothing), (there, t(f"Thêm {_mb(total)} ảnh vào thư mục Pictures/Lumio.", f"Adds {_mb(total)} of pictures to the folder Pictures/Lumio.")),
            (back, t("Bảo trợ lý “lùi lại việc vừa làm”, đúng những ảnh này bị xóa khỏi màn.", "Tell the assistant “undo the last change” and exactly these pictures are removed."))]})
    if ask.get("type"):
        rows.append({"id": "type", "title": t("Gõ chữ hộ lên màn", "Type on the panel from this keyboard"), "table": [
            (what, t("Để bạn gõ mật khẩu Wi-Fi hay địa chỉ dài bằng bàn phím máy tính.", "So that you can enter a Wi-Fi password or a long address with this keyboard.")),
            (here, t("Mở thêm một trang có ô để gõ. Chữ đi thẳng qua cáp, không vào cuộc trò chuyện, không lưu lại.", "Opens one more page with a field. The text goes over the cable, not into the chat, and is not kept.")),
            (there, t("Chữ hiện vào ô đang mở trên màn.", "The text appears in the field that is open on the panel.")), (back, t("Xóa chữ trong ô đó trên màn.", "Delete the text in that field on the panel."))]})
    texts = {
        "wifi": (t("Tắt rồi bật lại Wi-Fi của màn", "Turn the panel's Wi-Fi off and on"), t("Hay giúp khi màn có Wi-Fi mà không vào được mạng.", "Often helps when the panel is on the Wi-Fi but gets nowhere."), t("Mất mạng khoảng 20 giây. Mạng đã lưu vẫn còn.", "About 20 seconds without network. Saved networks stay.")),
        "app": (t("Mở lại ứng dụng Lumio", "Start the Lumio app again"), t("Khi màn đứng hình, chậm, hoặc trống.", "When the panel hangs, is slow or stays blank."), t("Màn tối vài giây. Cài đặt và thẻ giữ nguyên.", "The screen goes dark for a few seconds. Settings and tiles stay.")),
        "panel": (t("Khởi động lại màn", "Restart the panel"), t("Khi mở lại ứng dụng chưa đủ.", "When starting the app again was not enough."), t("Mất 1 tới 3 phút. Đừng rút cáp, rút nguồn. Cài đặt và thẻ giữ nguyên.", "Takes 1 to 3 minutes. Do not unplug cable or power. Settings and tiles stay.")),
    }
    for key in AGAIN:
        if key in (ask.get("restart") or []):
            title, why, effect = texts[key]
            rows.append({"id": key, "title": title, "table": [(what, why), (here, nothing), (there, effect), (back, t("Không cần, việc này không đổi cài đặt.", "Not needed, no setting changes."))]})
    return rows


_CSS = """
.req table{border-collapse:collapse;width:100%;margin:8px 0}.req th,.req td{text-align:left;vertical-align:top;padding:7px 12px 7px 0;border-bottom:1px solid var(--line);overflow-wrap:anywhere}.req th{width:210px;color:var(--soft);font-weight:600}.num{display:inline-grid;place-items:center;flex:none;width:28px;height:28px;border-radius:50%;background:var(--act);color:var(--on);font-weight:700;font-size:15px}
.pics{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}.pics img{width:112px;height:63px;object-fit:cover;border-radius:8px;border:1px solid var(--line)}.pics span{font-size:13px;color:var(--soft);align-self:center}@media(max-width:620px){.req th,.req td{display:block;width:auto;border:0;padding:2px 0}.req td{border-bottom:1px solid var(--line);padding-bottom:8px}}
"""


def _thumbs(rows: list) -> str:
    """Small files are shown, the rest only named: the page carries everything itself."""
    shown, room = "", 12_000_000
    for row in rows:
        if row["bytes"] <= min(room, 3_000_000):
            room -= row["bytes"]
            kind = {"jpg": "jpeg"}.get(row["kind"], row["kind"])
            shown += f'<img alt="{esc(row["name"])}" title="{esc(row["name"])}" src="data:image/{kind};base64,{base64.b64encode(Path(row["path"]).read_bytes()).decode()}">'
        else:
            shown += f"<span>{esc(row['name'])}</span>"
    odd = rows[0].get("skipped") if rows else None
    return f'<div class="pics">{shown}</div>' + (f'<p class="soft">{t("Bỏ qua vì màn không đọc được hoặc quá 15 MB: ", "Left out, not readable by the panel or over 15 MB: ")}{esc(", ".join(odd))}</p>' if odd else "")


def request_page(rows: list) -> str:
    cards = ""
    for number, row in enumerate(rows, 1):
        table = "".join(f"<tr><th>{esc(k)}</th><td>{esc(v)}</td></tr>" for k, v in row["table"])
        link = f'<p class="soft"><a href="{esc(row["link"][0])}" target="_blank" rel="noreferrer">{esc(row["link"][1])}</a></p>' if row.get("link") else ""
        cards += (
            f'<section class="card req" data-id="{row["id"]}" data-risk="safe"><div class="row" style="flex-wrap:nowrap"><span class="num">{number}</span><h3>{esc(row["title"])}</h3></div><table>{table}</table>{_thumbs(row["pictures"]) if row.get("pictures") else ""}{link}'
            f'<div class="row" style="margin-top:12px"><button type="button" class="pick yes" aria-pressed="false">{t("Đồng ý", "Agree")}</button><button type="button" class="pick no" aria-pressed="false">{t("Từ chối", "Decline")}</button></div></section>'
        )
    first = [str(n) for n, row in enumerate(rows, 1) if row["id"] in ("adb", "link")]
    hint = t(f"Các việc khác cần mục {' và '.join(first)} trước. ", f"The other steps need {' and '.join(first)} first. ") if first and len(first) < len(rows) else ""
    every = f'<button type="button" id="safe">{t("Đồng ý tất cả", "Agree to all")}</button>' if len(rows) > 1 else ""
    body = (
        f'<main><h1>{t("Yêu cầu: cắm cáp với màn Lumio", "Request: a Lumio panel on the cable")}</h1><p>{t("Chưa có gì được cài hay đổi. Đọc từng mục rồi bấm Đồng ý hoặc Từ chối. Chỉ mục bạn đồng ý mới được làm.", "Nothing was installed or changed yet. Read each step, then press Agree or Decline. Only what you agree to is done.")} {hint}</p>'
        f'<p class="soft">{t("Công cụ này không nạp ROM, không xóa dữ liệu, không cài hay gỡ ứng dụng trên màn.", "This tool never writes firmware, wipes data, or installs or removes apps on the panel.")}</p>{every}{cards}</main>'
        '<footer><div class="row"><span id="count" class="soft"></span><span id="say" role="alert" class="critical"></span><button type="button" class="main" id="go"></button></div></footer>'
    )
    words = f"const REPORT='cable',CARDS={len(rows)},NONE={json.dumps(t('Xong, không làm gì', 'Done, do nothing'), ensure_ascii=False)},FIX=n=>`{t('Làm ${n} việc đã đồng ý', 'Do the ${n} I agreed to')}`,WORDS=(y,l)=>`{t('${y} đồng ý, ${l} chưa chọn (chưa chọn thì không làm)', '${y} agreed, ${l} not chosen (not done)')}`;"
    return shell(t("Yêu cầu cắm cáp", "Cable request"), body, words + _REVIEW, _CSS)


def read_answer(data: dict, rows: list) -> list:
    """The ids the customer agreed to, nothing the page did not offer."""
    return [row["id"] for row in rows if (data["picks"].get(row["id"]) or {}).get("agree") is True]


# ---- typing ----


def typing(line: adb.Cable, text: str) -> None:
    """Into the field that is open on the panel. Never on a command line, never in the log."""
    if not text or len(text) > 200 or not all(" " <= letter <= "~" for letter in text):
        raise Problem("cannot_type", t("Chỉ gõ hộ được chữ không dấu, số và ký hiệu, tối đa 200 ký tự. Chữ có dấu thì gõ trên màn.", "Only plain letters, digits and signs, up to 200. Other letters have to be typed on the panel."))
    if "mInputShown=true" not in line.run("dumpsys input_method | grep mInputShown", 20):
        raise Problem("no_field", t("Trên màn chưa mở ô nào để gõ. Chạm vào ô cần điền cho bàn phím hiện lên, rồi bấm lại.", "No field is open on the panel. Touch the field so that its keyboard appears, then press again."))
    command = "export CLASSPATH=/system/framework/input.jar\n"  # the script /system/bin/input does the same
    for piece in re.split(r"(?<=%)(?=s)", text):  # Android reads %s as a space
        command += "app_process /system/bin com.android.commands.input.Input text '" + piece.replace("'", "'\\''") + "'\n"
    line.whisper(command, 60)


def _typing_page(told: str = "") -> str:
    body = (
        f'<main><h1>{t("Gõ chữ hộ lên màn", "Type on the panel")}</h1><ol><li>{t("Trên màn, chạm vào ô cần điền cho bàn phím hiện lên.", "On the panel, touch the field so that its keyboard appears.")}</li><li>{t("Gõ vào ô dưới đây rồi bấm Gõ lên màn.", "Enter the text below and press Type on the panel.")}</li></ol>'
        f'<section class="card"><label for="text"><b>{t("Chữ cần gõ", "Text")}</b></label><p><input id="text" type="password" autocomplete="off" spellcheck="false" maxlength="200" style="width:100%"></p><p><label><input type="checkbox" id="seen"> {t("Hiện chữ", "Show the text")}</label></p>'
        f'<p class="soft">{t("Chữ đi thẳng từ trang này qua cáp. Trợ lý không thấy, không lưu. Gõ được chữ không dấu, số và ký hiệu.", "The text goes from this page over the cable. The assistant does not see it and nothing is kept. Plain letters, digits and signs only.")}</p></section>'
        f'<p role="status" class="yes" style="color:var(--good);font-weight:600">{esc(told)}</p></main><footer><div class="row"><span id="say" role="alert" class="critical"></span><span class="row"><button type="button" id="end">{t("Xong", "Done")}</button><button type="button" class="main" id="go">{t("Gõ lên màn", "Type on the panel")}</button></span></div></footer>'
    )
    script = "const BUSY=" + json.dumps(t("Đang gõ…", "Typing…"), ensure_ascii=False) + """;const text=document.querySelector('#text'),go=document.querySelector('#go');document.querySelector('#seen').onchange=e=>text.type=e.target.checked?'text':'password';
go.onclick=async()=>{const said=go.textContent;go.disabled=true;go.textContent=BUSY;await send({text:text.value});go.disabled=false;go.textContent=said};text.onkeydown=e=>{if(e.key==='Enter')go.click()};document.querySelector('#end').onclick=()=>send({end:true});text.focus();"""
    return shell(t("Gõ chữ hộ lên màn", "Type on the panel"), body, script)


# ---- do it ----


def _step(job, text: str) -> None:
    job.data["say"] = text if text.endswith(".") else text + "."
    job.step(text)


def _tell(job):
    """What the customer has to do now, for the assistant to say at once."""
    words = {
        "pin": t("Nhìn lên màn Lumio: màn hỏi có cho máy tính này kết nối không. Nhập PIN Cài đặt ngay trên màn, đừng nói PIN cho tôi.", "Look at the Lumio panel: it asks whether to let this computer connect. Enter the Settings PIN on the panel, do not tell me."),
        "cable": t("Cắm cáp USB-C từ máy tính này vào màn Lumio. Dùng cáp truyền được dữ liệu, cắm thẳng, không qua bộ chia.", "Plug a USB-C cable from this computer into the Lumio panel. It has to carry data; no hub in between."),
        "wait": t("Đang chờ màn trả lời qua cáp.", "Waiting for the panel to answer over the cable."),
    }

    def tell(key):
        if key in words:
            _step(job, words[key])

    return tell


def _copy(line: adb.Cable, rows: list) -> list:
    stamp, sent = time.strftime("%Y%m%d-%H%M%S"), []
    line.run(f"mkdir -p {FOLDER}")
    try:
        for number, row in enumerate(rows, 1):
            target = f"{FOLDER}/lumio-{stamp}-{number:02d}.{row['kind']}"
            sent.append(target)
            line.push(Path(row["path"]), target)
    finally:
        remember("cable", t(f"Chép {len(sent)} ảnh vào màn qua cáp", f"Copied {len(sent)} pictures to the panel over the cable"), {"files": sent})
    return sent


def take_back(data: dict) -> None:
    """Remove exactly the pictures that were copied."""
    files = [f for f in data["files"] if re.fullmatch(re.escape(FOLDER) + r"/lumio-[\d-]+\.(?:jpg|png|webp)", f)]
    with adb.Cable() as line:
        line.find(lambda _: None, 60)
        line.run("rm -f " + " ".join(files))
        if any(f.rsplit("/", 1)[1] in line.run(f"ls {FOLDER}") for f in files):
            raise Problem("not_removed", t("Chưa xóa được ảnh khỏi màn. Cắm cáp lại rồi thử.", "The pictures could not be removed. Plug the cable in again and retry."))


def _shot(line: adb.Cable) -> Path | None:
    data = line.picture()
    if not data:
        return None
    REPORTS.mkdir(parents=True, exist_ok=True)
    path = REPORTS / f"Lumio-man-{time.strftime('%Y%m%d-%H%M%S')}.png"
    path.write_bytes(data)
    return path


def _work(job, line: adb.Cable, ask: dict, yes: list) -> tuple:
    """(what was done, what was not and why, the picture)"""
    done, failed, shot = [], [], None

    def step(key, text, run, wait=""):
        if key not in yes:
            return None
        _step(job, text + wait)
        try:
            out = run()
        except Problem as err:
            failed.append({"id": key, "what": text, "why": err.text})
            return None
        done.append({"id": key, "what": text})
        return out

    shot = step("shot", t("Chụp màn hình", "Take a picture of the screen"), lambda: _shot(line) or _raise("no_shot", t("Màn đang tắt hoặc đang hiện chỗ nhập PIN nên không chụp được.", "The screen is off or shows a PIN field, so there is no picture.")))
    step("photos", t(f"Chép {len(ask.get('photos') or [])} ảnh vào màn", f"Copy {len(ask.get('photos') or [])} pictures to the panel"), lambda: _copy(line, ask["photos"]))
    if "type" in yes:
        if count := _typing_job(job, line):
            done.append({"id": "type", "what": t(f"Gõ hộ lên màn {count} lần", f"Typed on the panel {count} times")})
        else:
            failed.append({"id": "type", "what": t("Gõ hộ lên màn", "Type on the panel"), "why": t("chưa gõ chữ nào", "nothing was typed")})
    step("wifi", t("Tắt rồi bật lại Wi-Fi", "Turn Wi-Fi off and on"), lambda: _wifi(line))
    step("app", t("Mở lại ứng dụng Lumio", "Start the Lumio app again"), lambda: _app(line))
    step("panel", t("Khởi động lại màn", "Restart the panel"), lambda: line.reboot() or _raise("not_back", t("Màn chưa lên lại sau 5 phút. Nhìn màn: còn logo thì chờ thêm, tắt hẳn thì xem nguồn điện.", "The panel was not back after 5 minutes. Look at it: still a logo, wait longer; dark, check its power.")), t(", chờ 1 tới 3 phút", ", 1 to 3 minutes"))
    return done, failed, shot


def _raise(code: str, text: str):
    raise Problem(code, text)


def _wifi(line: adb.Cable) -> None:
    line.run("svc wifi disable; sleep 3; svc wifi enable", 40)
    end = time.monotonic() + 45
    while time.monotonic() < end:
        time.sleep(3)
        if " src " in line.run("ip route get 1.1.1.1 2>/dev/null", 20):
            return
    _raise("no_wifi", t("Wi-Fi đã bật lại nhưng màn chưa vào được mạng. Xem mật khẩu Wi-Fi trên màn.", "Wi-Fi is on again but the panel is not on the network. Check the Wi-Fi password on the panel."))


def _app(line: adb.Cable) -> None:
    line.run("am force-stop vn.lumio.panel; am start -a android.intent.action.MAIN -c android.intent.category.HOME", 60)
    end = time.monotonic() + 40
    while time.monotonic() < end:
        time.sleep(3)
        if re.search(r"\svn\.lumio\.panel\s*$", line.run("ps | grep vn.lumio.panel", 20), re.M):
            return
    _raise("app_off", t("Ứng dụng chưa chạy lại. Hãy khởi động lại màn.", "The app did not come back. Restart the panel."))


def _typing_job(job, line: adb.Cable) -> int:
    count = 0

    def answer(data):
        nonlocal count
        if data.get("end"):
            return message(t("Xong. Bạn có thể đóng trang này.", "Done. You can close this page."), good=True), count
        typing(line, str(data["text"]))
        count += 1
        return _typing_page(t("Đã gõ. Nhìn lên màn xem đúng chưa. Cần gõ ô khác thì chạm vào ô đó rồi gõ tiếp.", "Typed. Look at the panel to see whether it is right. For another field, touch it and go on.")), None

    Page(lambda _: _typing_page(), answer).run(job, t("Đã mở trang gõ chữ. Chạm vào ô cần điền trên màn, gõ trên trang đó rồi bấm Gõ lên màn. Xong thì bấm Xong.", "The typing page is open. Touch the field on the panel, enter the text on that page and press Type on the panel. Press Done at the end."))
    return count


def _report(facts: dict, rows: list, done: list, failed: list, shot: Path | None) -> Path:
    """What the customer looks at."""
    from .design import icon
    from .report import _CSS as look
    from .report import _mark

    wifi = facts["wifi"]
    tiles = [
        (facts["model"], t("Đời máy", "Model")), (facts["rom"] or "?", t("Bản ROM", "Firmware")), (facts["app"] or "?", t("Ứng dụng Lumio", "Lumio app")),
        (f"{wifi['signal_dbm']} dBm" if wifi and facts["ip"] else t("Chưa nối", "Not connected"), t("Sóng Wi-Fi", "Wi-Fi signal")),
        (f"{facts['chip_c']} °C" if facts["chip_c"] else t("Không có số", "No reading"), t("Nhiệt độ chip", "Chip temperature")), (f"{facts['memory_free_mb']} MB", t("RAM còn trống", "Memory free")),
        (f"{facts['disk_free_gb']} GB".replace(".", t(",", ".")) if facts["disk_free_gb"] is not None else "?", t("Bộ nhớ còn trống", "Storage free")), (f"{facts['up_hours']:g} {t('giờ', 'h')}".replace(".", t(",", ".")) if facts["up_hours"] >= 0.1 else t("Vừa bật", "Just now"), t("Đã chạy liên tục", "Since last start")),
    ]
    parts = [f'<main><p class="soft" style="margin:0">{datetime.now():%d/%m/%Y %H:%M}</p><h1>{t("Tình trạng màn Lumio", "How the Lumio panel is")}</h1><p>{t("Đọc qua cáp USB.", "Read over the USB cable.")} {t("Không thấy lỗi.", "Nothing is wrong.") if all(r["severity"] == "info" for r in rows) else t("Có chỗ cần xem bên dưới.", "There is something to look at below.")}</p>']
    parts.append('<div class="facts">' + "".join(f'<div class="fact"><b style="font-size:22px">{esc(v)}</b><span>{esc(n)}</span></div>' for v, n in tiles) + "</div>")
    if rows:
        parts.append(f'<section class="card"><h2 class="h">{icon("bell")}{t("Nên xem", "To look at")}</h2><ul class="list">' + "".join(f'<li>{_mark(r["severity"])}<span>{esc(r["title"])}<br><small class="soft">{esc(r["do"])}</small></span></li>' for r in rows) + "</ul></section>")
    if done or failed:
        parts.append(f'<section class="card"><h2 class="h">{icon("check")}{t("Đã làm", "Done")}</h2><ul class="list">' + "".join(f'<li><span class="ok">{icon("check")}</span><span>{esc(x["what"])}</span></li>' for x in done) + "".join(f'<li><span class="warning">{icon("bell")}</span><span>{t("Chưa được", "Did not work")}: {esc(x["what"])}<br><small class="soft">{esc(x["why"])}</small></span></li>' for x in failed) + "</ul></section>")
    if shot:
        parts.append(f'<section class="card"><h2 class="h">{t("Màn đang hiện", "What the panel shows")}</h2><img alt="{t("Ảnh chụp màn", "Picture of the panel")}" style="width:100%;border-radius:12px" src="data:image/png;base64,{base64.b64encode(shot.read_bytes()).decode()}"></section>')
    REPORTS.mkdir(parents=True, exist_ok=True)
    path = REPORTS / f"Lumio-tinh-trang-man-{time.strftime('%Y%m%d-%H%M%S')}.html"
    path.write_text(shell(t("Tình trạng màn Lumio", "How the Lumio panel is"), "".join(parts) + "</main>", css=look + "@media(min-width:760px){.facts{grid-template-columns:repeat(4,1fr)}}"), encoding="utf-8")
    return path


def status() -> dict:
    """Is there ADB, is something plugged in. Starts nothing, installs nothing."""
    adb.where_am_i()
    exe, seen, last = adb.program(), adb.plugged(), load(LAST)
    say = {
        "ready": t("Máy tính đã thấy một thiết bị cắm cáp.", "The computer sees a device on the cable."),
        "driver": t("Windows thấy thiết bị nhưng chưa có trình điều khiển.", "Windows sees the device but has no driver for it."),
        "no": t("Chưa thấy màn nào cắm vào máy tính này.", "No panel is plugged into this computer."),
    }.get(seen, t("Chưa biết màn đã cắm chưa.", "It is not clear whether a panel is plugged in."))
    say += " " + (t("Đã có bộ ADB.", "ADB is there.") if exe else t("Chưa có bộ ADB, tôi sẽ xin phép trước khi cài.", "ADB is missing; I will ask before installing it."))
    return {"adb": {"found": bool(exe), "installed_by_us": bool(exe and adb.PLACE in exe.parents)}, "plugged": seen, "last": last and {"at": last["at"], **last["facts"]}, "say": say, "next": "cable"}


def recent() -> dict | None:
    """The last reading, for a report. None when it is older than a day."""
    last = load(LAST)
    if not last or time.time() - time.mktime(time.strptime(last["at"], "%Y-%m-%d %H:%M:%S")) > FRESH:
        return None
    return {"read_at": last["at"], **last["facts"], "findings": last["findings"]}


def forget() -> dict:
    gone = adb.remove()
    note("cable_removed", gone=gone)
    say = t("Đã gỡ phần cắm cáp khỏi máy tính này.", "The cable tools are gone from this computer.") if gone else t("Máy tính này không có gì do tôi cài để gỡ.", "There is nothing of mine to remove on this computer.")
    return {"removed": gone, "say": say + (t(" Lần sau cắm lại, màn sẽ hỏi PIN.", " Next time the panel asks for its PIN again.") if "key" in gone else "")}


def job(job) -> None:
    ask, state = load("cable-ask.json") or {}, load(adb.STATE) or {}
    offer = None if adb.program() else adb.on_offer()
    known = not offer and time.time() - (state.get("agreed") or 0) < FRESH
    rows = requests(ask, offer, known)
    yes = []
    if rows:

        def answer(data):
            said = read_answer(data, rows)
            stop = [r["id"] for r in rows if r["id"] in ("adb", "link") and r["id"] not in said]
            if not said or stop:
                return message(t("Đã nhận. Không cài, không đổi gì.", "Got it. Nothing is installed or changed.")), []
            return message(t("Đã nhận. Bây giờ nhìn lên màn Lumio, màn có thể hỏi PIN.", "Got it. Now look at the Lumio panel, it may ask for its PIN."), good=True), said

        yes = Page(lambda _: request_page(rows), answer).run(job, t("Đã mở bảng yêu cầu. Đọc từng mục rồi bấm Đồng ý hoặc Từ chối.", "The request is open. Read each step, then press Agree or Decline."))
        if yes is None:
            return
        note("cable_decided", yes=yes, no=[r["id"] for r in rows if r["id"] not in yes])
        if not yes:
            job.set(state="done", result={"agreed": []}, say=t("Khách không đồng ý, tôi không cài và không đổi gì.", "The customer declined; nothing was installed or changed."))
            return
    if "adb" in yes:
        _step(job, t("Tải bộ ADB từ Google", "Downloading ADB from Google"))
        adb.install(offer)
        note("adb_installed", version=offer["version"])
    with adb.Cable() as line:
        _step(job, t("Tìm màn qua cáp", "Looking for the panel on the cable"))
        line.find(_tell(job))
        if "link" in yes:
            save(adb.STATE, {**(load(adb.STATE) or {}), "agreed": time.time()})
        _step(job, t("Đọc tình trạng màn", "Reading how the panel is"))
        facts = read(line)
        done, failed, shot = _work(job, line, ask, yes)
        if set(AGAIN) & set(yes):
            _step(job, t("Đọc lại sau khi làm", "Reading once more"))
            try:
                facts = read(line)
            except Problem as err:  # the first reading still tells something
                failed.append({"id": "read", "what": t("Đọc lại sau khi làm", "Reading once more"), "why": err.text})
    found = findings(facts)
    save(LAST, {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "facts": facts, "findings": [r["title"] for r in found]})
    if done:
        note("cable", done=done, failed=[f["id"] for f in failed])
    page = _report(facts, found, done, failed, shot)
    opened = show(page.as_uri())
    serious = [r for r in found if r["severity"] != "info"]
    say = t(f"Màn {facts['model']}, ROM {facts['rom']}. ", f"{facts['model']}, firmware {facts['rom']}. ")
    say += t(f"Có {len(serious)} điều cần xem, trước hết: {serious[0]['title']}.", f"{len(serious)} things to look at, first: {serious[0]['title']}.") if serious else t("Không thấy lỗi.", "Nothing is wrong.")
    if done:
        say += t(" Đã xong: ", " Done: ") + ", ".join(d["what"][0].lower() + d["what"][1:] for d in done) + "."
    if any(d["id"] == "photos" for d in done):
        say += t(" Ảnh đã nằm trong màn. Trên màn vào phần Màn chờ, bấm + Thêm ảnh, chọn Bộ nhớ trong.", " The pictures are on the panel. On the panel open the screensaver settings, press + Add photo and choose Internal storage.")
    if failed:
        say += t(" Chưa được: ", " Did not work: ") + "; ".join(f"{f['what']} ({f['why']})" for f in failed)
    job.set(state="done", result={"facts": facts, "findings": found, "done": done, "failed": failed, "page": str(page), "opened": opened, **({"picture": str(shot)} if shot else {})}, say=say)
