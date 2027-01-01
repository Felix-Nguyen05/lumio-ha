"""Look for problems. Only reads: nothing in the home changes here."""

from __future__ import annotations

import re
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit

from . import machine, start
from .core import HA, Problem, hide, note, request, save, secret, t
from .house import LUMIO, REPO, House, flat, of_panel, version
from .known import KNOWN

# (first safe version, vi, en, link): official security notices worth stopping for
SECURITY = [
    (
        (2026, 12, 2),
        "Các bản trước 2026.12.2 có lỗ hổng nghiêm trọng trong thư viện đọc dữ liệu (orjson).",
        "Versions before 2026.12.2 have critical flaws in the library that reads data (orjson).",
        "https://www.home-assistant.io/blog/2026/12/11/critical-security-update-in-home-assistant-2026-12-2/",
    )
]
LUMIO_NEEDS = (2026, 11, 0)
MAIN_UPDATES = {"home_assistant_core_update": "core", "home_assistant_operating_system_update": "os", "home_assistant_supervisor_update": "supervisor"}
CONTROLS = ("light", "switch", "cover", "climate", "fan", "lock", "media_player", "humidifier", "vacuum", "valve", "water_heater", "camera", "alarm_control_panel")


def auto(action: str, text: str, effect: str, risk: str = "safe", options=None, **args) -> dict:
    """A fix this tool can do. risk: safe (undo by hand in a second), restart, careful."""
    return {"kind": "auto", "action": action, "args": args, "text": text, "effect": effect, "risk": risk, **({"options": options} if options else {})}


def manual(text: str) -> dict:
    return {"kind": "manual", "text": text}


def _item(key, severity, title, why, fix, evidence=(), link=None) -> dict:
    return {"id": key, "severity": severity, "title": title, "why": why, "fix": fix, "evidence": [hide(row) for row in evidence][:40], "link": link}


NO_RESTART = ("Không phải khởi động lại.", "No restart.")
RESTART = ("Home Assistant khởi động lại một lần, khoảng 1 tới 3 phút.", "Home Assistant restarts once, about 1 to 3 minutes.")


def _base(h: House):
    if h.config.get("recovery_mode"):
        yield _item("ha.recovery", "critical", t("Home Assistant đang ở chế độ khôi phục", "Home Assistant is in recovery mode"), t("Cấu hình có lỗi nên phần lớn tính năng không chạy.", "The configuration has an error, so most features do not run."), manual(t("Sửa lỗi cấu hình nêu ở mục bên dưới rồi khởi động lại.", "Fix the configuration error named below, then restart.")), link=h.ha.page("/config/logs"))
    if h.config.get("safe_mode"):
        yield _item("ha.safe_mode", "warning", t("Home Assistant đang ở chế độ an toàn", "Home Assistant is in safe mode"), t("Tiện ích cộng đồng, gồm cả Lumio, không chạy ở chế độ này.", "Community integrations, Lumio included, do not run in this mode."), auto("restart", t("Khởi động lại bình thường.", "Restart normally."), t(*RESTART), "restart"))
    for safe, vi, en, link in SECURITY:
        if version(h.version) < safe:
            core = next((e for e, kind in _main_updates(h).items() if kind == "core"), None)
            want = ".".join(map(str, safe))
            fix = manual(t(f"Cập nhật Home Assistant lên {want} trở lên theo cách bạn đã cài (ví dụ kéo ảnh Docker mới). Sao lưu trước.", f"Update Home Assistant to {want} or later the way you installed it (for example pull the new Docker image). Back up first."))
            if core:
                fix = auto("update", t("Sao lưu rồi cập nhật Home Assistant lên bản mới nhất.", "Back up, then update Home Assistant to the newest version."), t("Mất khoảng 10 tới 30 phút, trong lúc đó nhà thông minh tạm dừng.", "Takes 10 to 30 minutes; the smart home pauses meanwhile."), "careful", entity_id=core)
            yield _item("ha.security", "critical", t(f"Home Assistant {h.version} có lỗ hổng bảo mật", f"Home Assistant {h.version} has a security hole"), t(vi, en), fix, link=link)
    try:
        found = h.ha.post("/api/config/core/check_config", timeout=120)
    except Problem:
        found = {}
    if found.get("result") == "invalid":
        yield _item("ha.config", "critical", t("Cấu hình có lỗi", "The configuration has errors"), t("Home Assistant sẽ không khởi động lại được cho tới khi sửa xong.", "Home Assistant will not restart until this is fixed."), manual(t("Sửa dòng được nêu trong configuration.yaml. Trợ lý có thể chỉ từng bước.", "Fix the line named in configuration.yaml. The assistant can guide you.")), str(found.get("errors") or "").splitlines(), h.ha.page("/config/server_control"))
    if h.delay > 2:
        yield _item("ha.slow", "info", t("Home Assistant trả lời chậm", "Home Assistant answers slowly"), t(f"Mất {h.delay:.1f} giây cho một câu hỏi nhỏ.", f"A small question took {h.delay:.1f} seconds."), manual(t("Xem máy có đang quá tải, Wi-Fi yếu hay ổ đĩa gần đầy.", "See whether the machine is overloaded, the Wi-Fi is weak or the disk is nearly full.")))
    external = str(h.config.get("external_url") or "")
    if external.startswith("http://"):
        yield _item("ha.external_http", "warning", t("Địa chỉ từ ngoài Internet không mã hóa", "The address used from outside is not encrypted"), t("Mật khẩu và lệnh điều khiển đi qua Internet ở dạng đọc được.", "Your password and commands cross the Internet in readable form."), manual(t("Chuyển sang https, hoặc dùng VPN, hoặc dịch vụ truy cập từ xa của Home Assistant.", "Switch to https, a VPN, or Home Assistant's own remote access.")), [external], h.ha.page("/config/network"))


def _clock(h: House):
    status, _, headers = request(h.ha.url, path="/manifest.json", cert=h.ha.cert)
    told = headers.get("Date")
    if status == 200 and told:
        gap = abs((parsedate_to_datetime(told) - datetime.now(timezone.utc)).total_seconds())
        if gap > 90:
            yield _item("ha.clock", "warning", t("Đồng hồ hai máy lệch nhau", "The two clocks differ"), t(f"Máy Home Assistant và máy tính này lệch {int(gap)} giây. Hẹn giờ và đăng nhập có thể sai.", f"Home Assistant and this computer differ by {int(gap)} seconds. Timers and sign-ins may fail."), manual(t("Bật tự chỉnh giờ qua mạng (NTP) ở máy bị lệch.", "Turn on network time (NTP) on the machine that is wrong.")))


def _main_updates(h: House) -> dict:
    """{entity_id: core | os | supervisor | app | community | device}"""
    kinds = {}
    for entity, row in h.entities.items():
        if not entity.startswith("update."):
            continue
        if row["platform"] == "hassio":
            kinds[entity] = MAIN_UPDATES.get(str(row.get("unique_id")), "app")
        else:
            kinds[entity] = "community" if row["platform"] in ("marketplace", "hacs") else "device"
    return kinds


def _updates(h: House):
    lists: dict = {}
    for entity, kind in _main_updates(h).items():
        state = h.states.get(entity)
        if not state or state["state"] != "on":
            continue
        a = state["attributes"]
        lists.setdefault(kind, []).append((entity, f"{a.get('title') or h.name(entity)}: {a.get('installed_version')} → {a.get('latest_version')}"))
    names = {
        "supervisor": t("Supervisor có bản mới", "The Supervisor has an update"),
        "app": t("Ứng dụng có bản mới", "Apps have updates"),
        "os": t("Hệ điều hành Home Assistant có bản mới", "Home Assistant OS has an update"),
        "core": t("Home Assistant có bản mới", "Home Assistant has an update"),
        "community": t("Tiện ích cộng đồng có bản mới", "Community integrations have updates"),
    }
    unsafe = any(version(h.version) < safe for safe, *_ in SECURITY)
    for kind, title in names.items():
        rows = [row for row in lists.get(kind, []) if not _is_lumio(h, row[0])]
        if not rows or (kind == "core" and unsafe):
            continue
        quick = kind in ("supervisor", "app")
        effect = t("Từng ứng dụng tạm dừng vài phút.", "Each app pauses for a few minutes.") if quick else t("Nên làm lúc vắng: nhà thông minh tạm dừng 5 tới 30 phút.", "Best at a quiet hour: the smart home pauses for 5 to 30 minutes.")
        if kind == "community":
            effect = t(*RESTART)
        text = t("Sao lưu rồi cài bản mới.", "Back up, then install the update.")
        yield _item(f"update.{kind}", "info", title, t("Bản mới sửa lỗi và vá bảo mật. Đọc mục thay đổi trước khi lên bản lớn.", "Updates fix bugs and security holes. Read the notes before a big version."), auto("update", text, effect, "restart" if quick or kind == "community" else "careful", entity_id=[row[0] for row in rows]), [row[1] for row in rows], h.ha.page("/config/updates"))
    if lists.get("device"):
        yield _item("update.device", "info", t("Thiết bị có firmware mới", "Devices have new firmware"), t("Nạp firmware giữa chừng mất điện có thể hỏng thiết bị, nên tôi không tự làm.", "Losing power during a firmware update can break a device, so this is never done for you."), manual(t("Cập nhật từng thiết bị khi bạn ở nhà.", "Update one device at a time while you are at home.")), [row[1] for row in lists["device"]], h.ha.page("/config/updates"))


def _is_lumio(h: House, entity: str) -> bool:
    row = h.entities.get(entity) or {}
    url = str((h.states.get(entity) or {}).get("attributes", {}).get("release_url") or "")
    return row.get("platform") == LUMIO or f"/{REPO.split('/')[1]}/" in url + "/"


def _repairs(h: House):
    issues = [i for i in (h.ha.try_ask("repairs/list_issues") or {}).get("issues", []) if not i["ignored"]]
    words = h.words({i["domain"] for i in issues}) if issues else {}
    levels = {"critical": "critical", "error": "warning", "warning": "warning"}
    for i in issues:
        if i["domain"] == "homeassistant" and i["issue_id"].startswith("config_entry_reauth"):
            continue  # said better below
        key = f"component.{i['domain']}.issues.{i['translation_key']}"
        fill = i.get("translation_placeholders") or {}
        title, text = (_fill(words.get(f"{key}.{part}", ""), fill) for part in ("title", "description"))
        if not text:
            text = _fill(words.get(f"{key}.fix_flow.step.confirm.description", ""), fill)
        ends = t(f"Ngừng chạy từ bản {i['breaks_in_ha_version']}. ", f"Stops working in {i['breaks_in_ha_version']}. ") if i.get("breaks_in_ha_version") else ""
        lines = [row.strip() for row in text.replace("\\n", "\n").splitlines() if row.strip()]
        yield _item(
            f"repair.{i['domain']}.{i['issue_id']}"[:120],
            levels.get(i["severity"], "warning"),
            title or t(f"Home Assistant báo lỗi ở {i['domain']}", f"Home Assistant reports a problem in {i['domain']}"),
            ends + (lines[0] if lines else t("Home Assistant ghi mục này trong phần Sửa chữa.", "Home Assistant lists this under Repairs.")),
            manual(t("Mở mục Sửa chữa và làm theo các bước ở đó.", "Open Repairs and follow the steps there.") if i["is_fixable"] else t("Làm theo hướng dẫn của mục này, trợ lý có thể chỉ từng bước.", "Follow the advice of this entry; the assistant can guide you.")),
            lines[1:],
            _known_link(h, i.get("learn_more_url")),
        )


def _known_link(h: House, link) -> str:
    """An integration chooses this link, and it becomes a button: only places the customer can trust."""
    parts = urlsplit(str(link or ""))
    known = parts.scheme == "https" and re.fullmatch(r"(?:[\w-]+\.)*(?:home-assistant\.io|github\.com)", parts.netloc)
    return link if known or str(link or "").startswith(h.ha.url + "/") else h.ha.page("/config/repairs")


def _fill(text: str, values: dict) -> str:
    for key, value in values.items():
        text = text.replace("{" + key + "}", str(value))
    return re.sub(r"[*`]|\[([^\]]*)\]\([^)]*\)", lambda m: m.group(1) or "", text)


def _entries(h: House):
    asked = {f["context"].get("entry_id") for f in h.flows if f["context"].get("source") == "reauth"}
    for key, row in h.entries.items():
        if row.get("disabled_by") or row["state"] in ("loaded", "not_loaded", "setup_in_progress", "unload_in_progress"):
            continue
        link, name = h.ha.page(f"/config/integrations/integration/{row['domain']}"), row["title"] or row["domain"]
        reason = [hide(row["reason"])] if row.get("reason") else []
        if key in asked:
            yield _item(f"entry.{key}", "warning", t(f"{name}: cần đăng nhập lại", f"{name}: needs a new sign-in"), t("Mật khẩu hoặc mã của dịch vụ này không còn đúng.", "The password or key of this service is no longer right."), manual(t("Mở trang này, bấm Xác thực lại rồi nhập tài khoản. Đừng gửi mật khẩu cho trợ lý.", "Open the page, choose Reauthenticate and sign in. Do not send the password to the assistant.")), reason, link)
        elif row["state"] == "migration_error":
            yield _item(f"entry.{key}", "warning", t(f"{name}: dữ liệu cũ không dùng được với bản này", f"{name}: its old data does not work with this version"), t("Thường do lùi bản hoặc tiện ích quá cũ.", "Often after going back a version, or with an integration that is too old."), manual(t("Cập nhật tiện ích này, hoặc khôi phục bản sao lưu trước khi đổi bản.", "Update the integration, or restore the backup from before the change.")), reason, link)
        else:
            yield _item(f"entry.{key}", "warning", t(f"{name}: không khởi động được", f"{name}: did not start"), t("Các thiết bị của mục này không điều khiển được.", "The devices of this entry cannot be controlled."), auto("reload", t("Tải lại mục này. Nếu vẫn lỗi, kiểm điện, mạng và địa chỉ của thiết bị.", "Reload this entry. If it still fails, check the power, network and address of the device."), t(*NO_RESTART), entry_id=key), reason, link)


def _offline(h: House):
    """Devices that do not answer although their integration runs; entities nobody provides."""
    lost, orphans = {}, []
    for entity, state in h.states.items():
        if state["state"] != "unavailable":
            continue
        row = h.entities.get(entity)
        entry = h.entries.get((row or {}).get("config_entry_id"))
        if state["attributes"].get("restored"):
            if row and not row.get("disabled_by") and (entry is None or entry["state"] == "loaded"):
                orphans.append(entity)
            continue
        if entry and entry["state"] != "loaded":
            continue
        device = (row or {}).get("device_id")
        lost.setdefault(device or entity, set()).add(entity)
    gone = []
    for key, entities in lost.items():
        whole = [e for e, r in h.entities.items() if r.get("device_id") == key and e in h.states]
        if key in h.devices and len(entities) < len(whole):
            continue  # only part of the device: normal for many
        area = h.areas.get(h.area_of(next(iter(entities)))) or {}
        name = h.device_name(key) if key in h.devices else h.name(key)
        gone.append(f"{name}" + (f" ({area['name']})" if area else ""))
    if gone:
        yield _item("device.offline", "warning", t(f"{len(gone)} thiết bị mất kết nối", f"{len(gone)} devices are offline"), t("Tự động hóa dùng các thiết bị này sẽ không chạy đúng.", "Automations that use them will not work properly."), manual(t("Kiểm từng thiết bị: còn điện hoặc pin không, đèn báo mạng, khoảng cách tới bộ phát. Với Zigbee, thử thay pin trước.", "Check each one: power or battery, its network light, the distance to the router. For Zigbee, try a new battery first.")), sorted(gone), h.ha.page("/config/devices/dashboard"))
    if orphans:
        yield _item("entity.orphan", "info", t(f"{len(orphans)} mục không còn thiết bị", f"{len(orphans)} entries have no device any more"), t("Tiện ích tạo ra chúng không còn dùng nữa, thường là thiết bị đã tháo.", "The integration that made them no longer provides them, often a device that was removed."), auto("remove_entities", t("Xóa các mục trong danh sách khỏi Home Assistant.", "Delete the listed entries from Home Assistant."), t("Khó lùi lại: tên và phòng đã đặt cho chúng sẽ mất, nên Home Assistant được sao lưu trước.", "Hard to undo: their names and rooms are lost, so Home Assistant is backed up first."), "careful", entity_ids=orphans), [f"{h.name(e)} ({e})" for e in orphans], h.ha.page("/config/entities"))


def _batteries(h: House):
    low = []
    for entity, state in h.states.items():
        if state["attributes"].get("device_class") != "battery":
            continue
        if entity.startswith("binary_sensor.") and state["state"] == "on":
            low.append(h.name(entity))
        elif entity.startswith("sensor."):
            try:
                level = float(state["state"])
            except ValueError:
                continue
            if level <= 20:
                low.append(f"{h.name(entity)}: {level:.0f}%")
    if low:
        yield _item("battery.low", "warning", t(f"{len(low)} thiết bị sắp hết pin", f"{len(low)} batteries are low"), t("Cảm biến cửa, khói hay khóa hết pin thì nhà mất cảnh báo.", "A door sensor, smoke alarm or lock without battery leaves the home without warnings."), manual(t("Thay pin các thiết bị này.", "Replace these batteries.")), sorted(low))


def _rooms(h: House):
    """Devices people control that have no room, and the room their name already says."""
    names = sorted(((flat(a["name"]), key) for key, a in h.areas.items()), key=lambda row: -len(row[0]))
    found, others, seen = {}, [], set()
    for entity, row in h.entities.items():
        if entity.split(".")[0] not in CONTROLS or entity not in h.states or h.area_of(entity) or row.get("entity_category") or row.get("hidden_by") or of_panel(row):
            continue
        device = row.get("device_id")
        if (device or entity) in seen:
            continue
        seen.add(device or entity)
        name = h.device_name(device) if device else h.name(entity)
        area = next((key for room, key in names if room and f" {room} " in f" {flat(name)} "), None)
        if area:
            found[f"device:{device}" if device else f"entity:{entity}"] = area
            others.append((name, area))
        else:
            others.append((name, None))
    sure = [f"{name} → {h.areas[area]['name']}" for name, area in others if area]
    rest = [name for name, area in others if not area]
    if found:
        yield _item("room.by_name", "info", t(f"{len(found)} thiết bị chưa có phòng, nhưng tên đã nói rõ", f"{len(found)} devices have no room, but their name says it"), t("Có phòng thì bật tắt theo phòng, trợ lý giọng nói và màn Lumio mới xếp đúng.", "With a room, turning a room on or off, voice and the Lumio panel all work properly."), auto("assign_rooms", t("Gán phòng theo danh sách.", "Put them in the rooms listed."), t("Lùi lại được bằng lệnh undo. Không phải khởi động lại.", "The undo command takes it back. No restart."), rooms=found), sure, h.ha.page("/config/areas/dashboard"))
    if rest:
        yield _item("room.none", "info", t(f"{len(rest)} thiết bị chưa có phòng", f"{len(rest)} devices have no room"), t("Các thiết bị này không hiện trong trang phòng và trên màn Lumio.", "They do not show on the room pages nor on a Lumio panel."), manual(t("Nói cho trợ lý biết mỗi thiết bị ở phòng nào, hoặc tự chọn trong Home Assistant.", "Tell the assistant where each one is, or choose it in Home Assistant.")), rest, h.ha.page("/config/devices/dashboard"))


_ID = re.compile(r"^[a-z_]+\.[a-z0-9_]+$")


def _used(config, key="") -> set:
    """Every entity_id an automation names outright; templates are left alone."""
    if isinstance(config, dict):
        return set().union(*(_used(v, k) for k, v in config.items())) if config else set()
    if isinstance(config, list):
        return set().union(*(_used(v, key) for v in config)) if config else set()
    if key == "entity_id" and isinstance(config, str):
        return {part.strip() for part in config.split(",") if _ID.match(part.strip())}
    return set()


def _automations(h: House):
    for entity, state in h.states.items():
        if entity.split(".")[0] not in ("automation", "script"):
            continue
        kind, name = entity.split(".")[0], h.name(entity)
        number = state["attributes"].get("id") or (h.entities.get(entity) or {}).get("unique_id")
        link = h.ha.page(f"/config/{kind}/edit/{number}") if number else h.ha.page(f"/config/{kind}/dashboard")
        if state["state"] == "unavailable" and not state["attributes"].get("restored"):
            yield _item(f"automation.{entity}", "warning", t(f"Tự động hóa \"{name}\" bị lỗi, không chạy", f"Automation \"{name}\" is broken and does not run"), t("Home Assistant không đọc được nội dung của nó.", "Home Assistant cannot read it."), manual(t("Mở ra xem bước nào báo đỏ.", "Open it and look for the step in red.")), link=link)
            continue
        config = (h.ha.try_ask(f"{kind}/config", entity_id=entity) or {}).get("config") or {}
        missing = sorted(e for e in _used(config) if e not in h.states and e not in h.entities and e.split(".")[0] in {x.split(".")[0] for x in h.states} | set(CONTROLS) | {"sensor", "binary_sensor"})
        if missing:
            yield _item(f"missing.{entity}", "warning", t(f"\"{name}\" dùng thiết bị không còn", f"\"{name}\" uses something that is gone"), t("Có bước trong đó không bao giờ chạy.", "Some of its steps never run."), manual(t("Chọn lại thiết bị đúng. Trợ lý có thể tìm giúp thiết bị có tên gần giống.", "Choose the right device again. The assistant can look for one with a similar name.")), missing, link)


def _log(h: House):
    groups: dict = {}
    for row in h.ha.try_ask("system_log/list") or []:
        if row["level"] not in ("ERROR", "CRITICAL", "FATAL") or row["name"] == "homeassistant.config_entries":
            continue  # entries that did not start are said one by one already
        text = " ".join(map(str, row["message"])) + " " + str(row.get("exception") or "").strip().rsplit("\n", 1)[-1]
        match = next(((n, vi, en) for n, (rule, vi, en) in enumerate(KNOWN) if re.search(rule, text, re.I)), None)
        groups.setdefault(match, []).append((row["count"], f"{row['name']} ×{row['count']}: {hide(str(row['message'][0]))[:220]}"))
    for match, rows in groups.items():
        rows.sort(reverse=True)
        if match:
            number, vi, en = match
            full = number in (0, 1)
            title, _, rest = t(vi, en).partition(". ")
            yield _item(f"log.{number}", "critical" if full else "info", title.rstrip("."), t("Nhật ký có lỗi này. ", "The log has this error. ") + rest, manual(t("Trợ lý đọc các dòng bên dưới và chỉ tiếp.", "The assistant reads the lines below and guides you.")), [row[1] for row in rows], h.ha.page("/config/logs"))
        else:
            yield _item("log.other", "info", t(f"Nhật ký có {len(rows)} lỗi khác", f"The log has {len(rows)} other errors"), t("Phần lớn không ảnh hưởng. Chỉ cần xem khi có thứ không chạy.", "Most do no harm. Look at them only when something does not work."), manual(""), [row[1] for row in rows], h.ha.page("/config/logs"))


def _backups(h: House):
    info = h.ha.try_ask("backup/info")
    if info is None:
        return
    config = (h.ha.try_ask("backup/config/info") or {}).get("config") or {}
    link = h.ha.page("/config/backup")
    dates = [datetime.fromisoformat(b["date"].replace("Z", "+00:00")) for b in info["backups"] if b.get("date")]
    age = (datetime.now(timezone.utc) - max(dates).astimezone(timezone.utc)).days if dates else None
    if not config.get("next_automatic_backup") and not info.get("next_automatic_backup"):
        old = t("Chưa có bản sao lưu nào.", "There is no backup at all.") if age is None else t(f"Bản gần nhất cách đây {age} ngày.", f"The newest one is {age} days old.")
        yield _item("backup.schedule", "warning", t("Chưa bật sao lưu tự động", "Automatic backup is off"), old + " " + t("Máy hỏng là mất hết cài đặt.", "If the machine fails, every setting is lost."), auto("backup_schedule", t("Bật sao lưu tự động hằng ngày, giữ 7 bản gần nhất, và tạo một bản ngay.", "Turn on a daily backup, keep the newest 7, and make one now."), t("Không phải khởi động lại. Bản sao lưu nằm trên máy Home Assistant, nên thêm một nơi lưu khác sau.", "No restart. The backups stay on the Home Assistant machine; add another place later."), options=[{"id": "time", "type": "time", "default": "04:30", "label": t("Giờ sao lưu", "Time of the backup")}]), link=link)
        return
    if age is None or age > 8:
        yield _item("backup.old", "warning", t("Sao lưu tự động không chạy", "Automatic backup is not running"), t("Đã bật nhưng không có bản nào trong 8 ngày qua.", "It is on, but made nothing in the last 8 days."), auto("backup_now", t("Tạo một bản sao lưu ngay và xem có lỗi không.", "Make a backup now and see whether it fails."), t(*NO_RESTART)), [str(v) for v in info.get("agent_errors", {}).values()], link)
    places = (config.get("create_backup") or {}).get("agent_ids") or []
    if places and all(place in ("backup.local", "hassio.local") for place in places):
        yield _item("backup.one_place", "info", t("Bản sao lưu chỉ nằm trên chính máy này", "Backups are only on this machine"), t("Ổ đĩa hỏng thì mất cả bản sao lưu.", "If its disk fails, the backups go with it."), manual(t("Thêm nơi lưu thứ hai: ổ mạng, Google Drive hoặc dịch vụ của Home Assistant.", "Add a second place: a network drive, Google Drive or Home Assistant's own service.")), link=link)


def _system(h: House):
    host, health = h.supervisor("/host/info") or {}, h.health()
    free, total = host.get("disk_free"), host.get("disk_total")
    if free is not None and total and (free < 4 or free / total < 0.1):
        yield _item("host.disk", "critical" if free < 1.5 else "warning", t(f"Ổ đĩa sắp đầy: còn {free:.1f} GB", f"The disk is nearly full: {free:.1f} GB left"), t("Hết chỗ thì Home Assistant dừng và có thể hỏng dữ liệu.", "Without space Home Assistant stops and may damage its data."), manual(t("Xóa bản sao lưu cũ, video camera cũ, ứng dụng không dùng.", "Delete old backups, old camera videos and apps you do not use.")), link=h.ha.page("/config/storage"))
    worn = host.get("disk_life_time")
    if worn is not None and worn >= 80:
        yield _item("host.disk_worn", "warning", t(f"Ổ đĩa đã mòn {worn:.0f}%", f"The disk is {worn:.0f}% worn"), t("Ổ có thể hỏng bất cứ lúc nào.", "It may fail at any time."), manual(t("Sao lưu ra nơi khác và thay ổ sớm.", "Keep a backup elsewhere and replace the disk soon.")), link=h.ha.page("/config/storage"))
    size = re.match(r"([\d.]+)", str((health.get("recorder") or {}).get("estimated_db_size") or ""))
    if size and float(size.group(1)) > 4096:
        gb = float(size.group(1)) / 1024
        yield _item("recorder.big", "info", t(f"Lịch sử chiếm {gb:.1f} GB", f"History takes {gb:.1f} GB"), t("Làm sao lưu to và trang lịch sử chậm.", "It makes backups large and history slow."), auto("purge", t("Xóa lịch sử cũ hơn 10 ngày và nén lại. Thống kê dài hạn (năng lượng) vẫn giữ.", "Delete history older than 10 days and compact it. Long-term statistics (energy) stay."), t("Không lấy lại được phần lịch sử đã xóa. Có thể chạy chậm trong 10 tới 60 phút.", "The deleted history cannot be brought back. Things may be slow for 10 to 60 minutes."), "careful", keep_days=10))
    recorder = h.ha.try_ask("recorder/info")
    if recorder and not recorder.get("recording") and not recorder.get("migration_in_progress"):
        yield _item("recorder.off", "warning", t("Home Assistant không ghi lịch sử", "Home Assistant records no history"), t("Biểu đồ và thống kê năng lượng bị trống.", "Graphs and energy statistics stay empty."), manual(t("Xem nhật ký phần recorder. Hay gặp nhất là ổ đầy.", "Look at the recorder lines in the log. Most often the disk is full.")), link=h.ha.page("/config/logs"))
    apps = (h.supervisor("/addons") or {}).get("addons", [])
    for row in apps:
        if row.get("state") not in ("error", "stopped", "unknown"):
            continue
        more = h.supervisor(f"/addons/{row['slug']}/info") or {}
        if row["state"] == "error" or more.get("boot") == "auto":
            yield _item(f"app.{row['slug']}", "warning", t(f"Ứng dụng {row['name']} không chạy", f"The app {row['name']} is not running"), t("Ứng dụng này được đặt tự chạy cùng máy nhưng đang dừng.", "It is set to start with the machine, but it is stopped."), auto("start_app", t("Khởi động ứng dụng này.", "Start this app."), t(*NO_RESTART), slug=row["slug"]), link=h.ha.page(f"/hassio/addon/{row['slug']}/logs"))


def newest_lumio() -> str | None:
    """The newest release of the integration, from GitHub. None: no Internet here."""
    import json
    from urllib.request import Request, urlopen

    ask = Request(f"https://api.github.com/repos/{REPO}/releases/latest", headers={"Accept": "application/vnd.github+json", "User-Agent": "lumio-ha-support"})
    try:
        with urlopen(ask, timeout=15) as answer:
            return json.loads(answer.read())["tag_name"].lstrip("v")
    except (OSError, ValueError, KeyError):
        return None


def lumio_update_entity(h: House) -> str | None:
    """The update entity that belongs to the integration itself, not to a panel."""
    return next((e for e, row in h.entities.items() if e.startswith("update.") and row["platform"] in ("marketplace", "hacs") and _is_lumio(h, e)), None)


def auto_update_automation(h: House, entity: str) -> str | None:
    """An automation that already installs updates of this entity, ours or the customer's own."""
    for name in (h.ha.try_ask("search/related", item_type="entity", item_id=entity) or {}).get("automation", []):
        if "update.install" in str(h.ha.try_ask("automation/config", entity_id=name)):
            return name
    return None


def _lumio(h: House):
    here, newest = h.installed(LUMIO), newest_lumio()
    store = h.ha.page(f"/_my_redirect/marketplace_repository?owner={REPO.split('/')[0]}&repository={REPO.split('/')[1]}&category=integration")
    if here is None:
        title = t("Chưa cài tiện ích Lumio", "The Lumio integration is not installed")
        why = t("Tiện ích này nối màn Lumio với Home Assistant và thêm trang điều khiển nhà.", "It connects Lumio panels to Home Assistant and adds a page for the home.")
        if version(h.version) < LUMIO_NEEDS:
            yield _item("lumio.install", "info", title, why, manual(t("Cần Home Assistant 2026.11 trở lên. Cập nhật Home Assistant trước rồi kiểm tra lại.", "It needs Home Assistant 2026.11 or later. Update Home Assistant first, then check again.")))
        else:
            yield _item("lumio.install", "info", title, why, auto("install_lumio", t(f"Cài Lumio Panel {newest or ''} từ kho công khai trên GitHub, qua Marketplace của Home Assistant.".replace("  ", " "), f"Install Lumio Panel {newest or ''} from its public GitHub repository, through Home Assistant's Marketplace.".replace("  ", " ")), t("Lần đầu, bạn có thể phải đọc cảnh báo của Marketplace và nối tài khoản GitHub, ngay trong Home Assistant.", "The first time you may have to read the Marketplace warning and connect a GitHub account, inside Home Assistant."), "restart"), link=store)
        return
    entity = lumio_update_entity(h)
    if newest and version(here) < version(newest):
        facts = [t(f"Đang dùng {here}, mới nhất {newest}", f"Running {here}, newest {newest}")]
        if entity:
            fix = auto("update_lumio", t(f"Cài bản {newest} rồi khởi động lại Home Assistant.", f"Install {newest}, then restart Home Assistant."), t(*RESTART), "restart", entity_id=entity, version=newest)
        else:
            fix = manual(t("Bản này cài tay từ tệp ZIP nên không tự cập nhật được. Cài lại qua Marketplace, cài đặt cũ vẫn giữ.", "It was installed by hand from a ZIP file, so it cannot update itself. Install it again through the Marketplace; your settings stay."))
        yield _item("lumio.update", "warning", t("Tiện ích Lumio có bản mới", "The Lumio integration has an update"), t("Bản mới sửa lỗi và thêm tính năng.", "New releases fix bugs and add features."), fix, facts, store)
    if entity and not auto_update_automation(h, entity):
        options = [
            {"id": "time", "type": "time", "default": "03:00", "label": t("Giờ cập nhật mỗi đêm", "Time of night")},
            {"id": "restart", "type": "check", "default": True, "label": t("Khởi động lại Home Assistant sau khi cài", "Restart Home Assistant afterwards")},
        ]
        yield _item("lumio.auto_update", "info", t("Tự cập nhật tiện ích Lumio ban đêm?", "Update the Lumio integration by itself at night?"), t("Chỉ chạy khi có bản mới. Không chạy khi đang sao lưu hoặc đang cập nhật thứ khác.", "Runs only when there is a new release, and never during a backup or another update."), auto("auto_update", t("Tạo một tự động hóa cài bản mới vào giờ bạn chọn.", "Create an automation that installs new releases at the time you choose."), t("Đêm có bản mới, Home Assistant khởi động lại 1 tới 3 phút. Tắt được bất cứ lúc nào trong mục Tự động hóa.", "On a night with a new release Home Assistant restarts for 1 to 3 minutes. Turn it off any time under Automations."), options=options, entity_id=entity))
    panels = [e for e in h.entries.values() if e["domain"] == LUMIO]
    found = [f for f in h.flows if f["handler"] == LUMIO and f["context"].get("source") == "zeroconf"]
    if found or not panels:
        yield _item("lumio.pair", "info", t("Có màn Lumio đang chờ ghép", "A Lumio panel is waiting to be paired") if found else t("Chưa ghép màn Lumio nào", "No Lumio panel is paired yet"), t("Ghép xong mới điều khiển nhà từ màn được.", "A panel controls the home only after pairing."), manual(t("Trên màn: Cài đặt › Kết nối › Ghép với Home Assistant để hiện mã 6 số. Rồi mở trang này và nhập mã.", "On the panel: Settings › Connections › Pair with Home Assistant shows a 6-digit code. Then open this page and type it.")), link=h.ha.page(f"/config/integrations/dashboard/add?domain={LUMIO}"))


def _energy(h: House):
    from . import energy

    yield from energy.check(h, _item, manual)


def _devices(h: House):
    """Only with the customer's word: knock on the addresses Home Assistant has on file."""
    silent = machine.silent_devices(h)
    if silent:
        yield _item("net.silent", "info", t(f"{len(silent)} địa chỉ thiết bị không trả lời", f"{len(silent)} device addresses do not answer"), t("Thiết bị tắt, đổi địa chỉ, hoặc không mở trang web riêng.", "The device is off, has a new address, or has no web page of its own."), manual(t("Nếu thiết bị vẫn chạy thì bỏ qua. Nếu không, đặt địa chỉ cố định cho nó ở router.", "Ignore it if the device works. If not, reserve an address for it in the router.")), silent)


PARTS = [_base, _clock, _repairs, _entries, _offline, _batteries, _automations, _backups, _system, _lumio, _updates, _energy, _rooms, _log]


def run(ha: HA, devices: bool = False, this_machine: bool = False, only: str | None = None) -> dict:
    """Every check; one that fails is named in `skipped` and does not stop the others."""
    h, items, skipped = House(ha), [], []
    parts = [*PARTS, *([_devices] if devices else [])]
    if only:
        parts = [part for part in parts if part.__name__.strip("_") in only.split(",")]
    if h.config.get("recovery_mode"):
        parts = [_base, _log]  # the rest of the house is not loaded: anything else would be a false alarm
    whole = not only and not h.config.get("recovery_mode")
    for part in parts:
        name = part.__name__.strip("_")
        try:
            items += [{**i, "part": name} for i in part(h)]
        except (Problem, OSError, KeyError, TypeError, ValueError, AttributeError) as err:
            skipped.append(f"{name}: {type(err).__name__} {hide(err)}"[:200])
            ha.close()
    if this_machine:
        items += [{**i, "part": "machine"} for i in machine.problems(_item, manual)]
    order = {"critical": 0, "warning": 1, "info": 2}
    items.sort(key=lambda i: (order[i["severity"]], i["fix"]["kind"] != "auto"))
    counts = {"entities": len(h.states), "devices": len(h.devices), "rooms": len(h.areas), "integrations": len({e["domain"] for e in h.entries.values()})}
    report = {"id": secret(), "at": time.strftime("%Y-%m-%d %H:%M"), "home": h.config.get("location_name") or "Home Assistant", "version": h.version, "supervised": h.supervised, "only": only, "counts": counts, "items": items, "skipped": skipped}
    save("report.json", report)
    start.keep(h, report, {part.__name__.strip("_") for part in parts}, whole)
    note("checked", found=len(items))
    return report


def short(report: dict) -> dict:
    """What the agent needs to talk about it."""
    rows = [{"id": i["id"], "severity": i["severity"], "title": i["title"], "fix": i["fix"]["kind"], **({"risk": i["fix"]["risk"]} if i["fix"]["kind"] == "auto" else {})} for i in report["items"]]
    able = sum(row["fix"] == "auto" for row in rows)
    say = t(f"Đã kiểm {report['counts']['devices']} thiết bị, {report['counts']['entities']} mục: có {len(rows)} điều cần xem, tôi sửa giúp được {able}.", f"Checked {report['counts']['devices']} devices and {report['counts']['entities']} entities: {len(rows)} things to look at, {able} of them I can fix.")
    return {"report": report["id"], "home": report["home"], "version": report["version"], "counts": report["counts"], "items": rows, "skipped": report["skipped"], "say": say}
