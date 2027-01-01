"""Two things to look at: the summary for the customer, and the report for the makers of Lumio.

The report is for a problem nobody could fix here. It is shown first, the customer decides what goes
in, and it ends as a file on this computer. Nothing is sent."""

from __future__ import annotations

import json
import os
import platform
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

from . import VERSION, cable, checks, contact, energy, view
from .core import HOME, REPORTS, HA, Problem, hide, lang, load, note, running, t
from .design import home as rooms_of
from .design import icon
from .house import LUMIO, House
from .pages import esc, shell
from .rooms import simple
from .web import Page, show

OUT = REPORTS
LIMIT = 2900  # characters the feedback page takes

# ---- take the private parts out ----

_IP = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")
_MAC = re.compile(r"\b([0-9a-f]{2}[:-][0-9a-f]{2}[:-][0-9a-f]{2})(?:[:-][0-9a-f]{2}){3}\b", re.I)
_MAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_URL = re.compile(r"\b(https?|wss?|rtsps?|mqtts?)://[^\s\"'<>)]+", re.I)
_IP6 = re.compile(r"\b(?:[0-9a-f]{1,4}:){3,7}[0-9a-f]{1,4}\b", re.I)
_IP6S = re.compile(r"(?<![\w:])(?=[0-9a-f:]*::)(?=[0-9a-f:]*[0-9a-f])[0-9a-f:]{3,}(?:%\w+)?(?![\w:])", re.I)  # the short form, fe80::1
_PHONE = re.compile(r"(?<![\d.])(?:\+84|0)(?:[\s.-]?\d){9}(?!\d)|(?<!\d)84[35789]\d{8}(?!\d)|(?<![\w.])\+\d(?:[\s().-]{0,2}\d){7,13}(?!\d)|\(0\d{1,3}\)[\s.-]?\d{3,4}[\s.-]?\d{3,4}(?!\d)")
_BARE = re.compile(r"\b(?:0x[0-9a-f]{16}|(?=[0-9a-f]*[a-f])(?=[0-9a-f]*\d)[0-9a-f]{12})\b|\b[0-9a-f]{2}(?::[0-9a-f]{2}){7}\b", re.I)  # Zigbee and MAC addresses
_DYN = re.compile(r"\b(?:[\w-]+\.)+(?:duckdns\.org|nabu\.casa|ddns\.net|dynu\.(?:com|net)|ts\.net|no-ip\.\w+|hopto\.org|zapto\.org|synology\.me|myds\.me|cameraddns\.net|lan|local)\b", re.I)
_SAID = re.compile(r"\b((?:\w*[_-])?(?:password|passwd|pwd|token|key|secret|psk|ssid|user(?:name)?|mật khẩu|mat khau))(\s*[=:]\s*)[^\s,;\"']+", re.I)
_BEARER = re.compile(r"\bbearer\s+\S+", re.I)
_PLACE = re.compile(r"\b(?:lat|lon|lng|latitude|longitude|gps|coord\w*)\b|tọa độ|vị trí", re.I)
_COORD = re.compile(r"-?\b\d{1,3}\.\d{4,}\b")
_ID = re.compile(r"(?<![\w.])(?:0\d{11}|(?=[a-z]*\d)(?=\d*[a-z])[a-z0-9]{20,22}|(?=[A-Z]*\d)(?=\d*[A-Z])[A-HJ-NPR-Z0-9]{17})(?![\w.])")  # papers, cloud device ids, cars
_USERDIR = re.compile(r"(?:/home/|/Users/|[A-Za-z]:\\Users\\)[^/\\\s\"']+")
_KEYS = re.compile(r"token|passw|secret|api_?key|access|latitude|longitude|gps|ssid|bssid|serial|address|\bip\b|^ip|host|\bmac\b|mac_|phone|email|user|picture|url|uuid|unique|session|auth|pin$|^code$|location|owner|imei|iccid|account|credential|config_dir|key$|(?:^|_)(?:codes?|pins?|otp)$|psk|cookie|private|(?:^|_)(?:lat|lon|lng|sn|vin|did)(?:$|_)|coord|home_id|^media_(?:title|artist|album|content|series)", re.I)
# What may stay as it is. Everything else an entity says in words could be a message, a name or a code.
_WORDS = set("on off unavailable unknown none true false open opening closed closing locked unlocked locking unlocking jammed home not_home away idle playing paused standby buffering heat cool heat_cool auto dry fan_only heating cooling drying fan defrosting preheating cleaning docked returning error mowing armed_home armed_away armed_night armed_vacation armed_custom_bypass disarmed arming pending triggered above_horizon below_horizon ok problem low normal high medium recording streaming charging discharging not_charging full running stopped active inactive online offline eco comfort sleep boost sunny cloudy rainy partlycloudy clear-night fog hail lightning lightning-rainy pouring snowy snowy-rainy windy windy-variant exceptional".split())
_FACTS = re.compile(r"^(?:device_class|state_class|unit_of_measurement|native_unit_of_measurement|color_mode|supported_color_modes|hvac_(?:modes?|action)|(?:fan|swing|swing_horizontal|preset|available|operation|humidifier|sound)_modes?|(?:fan|speed|operation|effect|sound_mode|fan_speed)_list|modes?|options|effect|action|direction|current_direction|event_types?|icon|code_format|installed_version|latest_version|(?:sw|hw|app|rom|core|firmware)_version|version|manufacturer|model|model_name|brand|frontend_stream_type|codec|battery_state|temperature_unit|pressure_unit|wind_speed_unit|visibility_unit|precipitation_unit|integration|platform)$")
_NUMBER = re.compile(r"^-?(?:0|[1-9]\d*)(?:\.\d+)?$")
_VERSION = re.compile(r"^v?\d+(?:\.\d+){1,2}(?:[-+.]?[a-z]+\d*)?$", re.I)
_TIME = re.compile(r"^\d{4}-\d\d-\d\d[T ]\d\d:\d\d")
_DOMAINS = {"person", "device_tracker", "calendar", "todo", "notify", "input_text", "text", "conversation", "zone", "geo_location"}  # private by nature
_BODY = {"mobile_app", "withings", "fitbit", "garmin_connect", "oura", "whoop", "google_fit", "life360", "icloud", "icloud3", "traccar", "traccar_server", "owntracks", "ibeacon", "private_ble_device", "xiaomi_miscale"}  # integrations that follow a person
_PUBLIC = re.compile(r"^https?://(?:[\w-]+\.)*(?:github\.com|home-assistant\.io|felixnguyen\.tech)(?:[/?#]|$)", re.I)


class Mask:
    """Same thing, same stand-in, so a reader can still tell two cameras apart."""

    def __init__(self, h: House):
        self.names, self._ips = {}, {}
        place = h.config.get("location_name")
        people = [h.name(e) for e in h.states if e.startswith("person.")]
        people += [u["name"] for u in h.ha.try_ask("config/auth/list") or [] if u.get("name") and not u.get("system_generated")]
        self._near = []  # "Thành's iPhone", "phòng Thành": the short name, only next to such words
        for name in people:
            for word in {name.split()[-1], *([simple(name).split()[-1]] if simple(name) else [])} if name.split() else ():
                if len(word) > 2:
                    self._near.append(re.compile(rf"(?<!\w)(?:(?<=của )|(?<=cua )|(?<=phòng )|(?<=phong )|(?<=anh )|(?<=chị )|(?<=chi )|(?<=bé )|(?<=ông )|(?<=bà )){re.escape(word)}(?!\w)|(?<!\w){re.escape(word)}(?='s\b|’s\b|[-_])|(?:(?<=_cua_)|(?<=phong_)|(?<=iphone_)|(?<=ipad_)|(?<=thoai_)|(?<=galaxy_)){re.escape(word)}(?![a-z])", re.I))
        for url in (h.config.get("external_url"), h.config.get("internal_url"), h.ha.url):
            host = urlsplit(str(url or "")).hostname
            if host and host not in ("localhost", "homeassistant.local") and not _IP.fullmatch(host):
                self.names[host] = t("[địa chỉ]", "[address]")
        for entity, state in h.states.items():
            wifi = state.get("state")
            if re.search(r"ssid|wi_?fi_(?:connection|network|name)", entity) and wifi and wifi not in _WORDS and len(wifi) > 2 and not _NUMBER.match(wifi) and not _MAC.fullmatch(wifi):
                self.names[wifi] = "[Wi-Fi]"
        if len(platform.node()) > 3 and platform.node() not in ("localhost", "homeassistant"):
            self.names[platform.node()] = t("[máy tính]", "[computer]")
        if place and simple(place) not in ("home", "nha", "nha cua toi", "my home"):
            self.names[place] = t("[nhà]", "[home]")
        for number, name in enumerate(dict.fromkeys(people), 1):
            if len(name) > 1:
                self.names[name] = t(f"[người {number}]", f"[person {number}]")

    def _ip(self, match) -> str:
        return match[0] if match[0].startswith(("127.", "0.")) else self._ips.setdefault(match[0], f"[IP {len(self._ips) + 1}]")

    def text(self, text) -> str:
        text = hide(text)
        for name, mask in sorted(self.names.items(), key=lambda row: -len(row[0])):
            text = re.sub(rf"(?<!\w){re.escape(name)}(?!\w)", mask, text, flags=re.I)
        for near in self._near:
            text = near.sub(t("[tên]", "[name]"), text)
        text = _URL.sub(lambda m: m[0] if _PUBLIC.match(m[0]) else f"{m[1]}://[{t('địa chỉ', 'address')}]", text)
        text = _BEARER.sub("Bearer ***", _SAID.sub(r"\1\2***", _USERDIR.sub("~", text)))
        text = _DYN.sub(t("[địa chỉ]", "[address]"), _MAIL.sub("[email]", text))
        text = _BARE.sub("[MAC]", text)
        text = _MAC.sub(lambda m: f"{m[1]}:xx:xx:xx", text)
        text = _IP6.sub("[IPv6]", _IP6S.sub("[IPv6]", _IP.sub(self._ip, text)))
        if _PLACE.search(text):
            text = _COORD.sub(t("[vị trí]", "[place]"), text)
        text = _ID.sub(t("[mã]", "[id]"), text)
        return text if _NUMBER.match(text) else _PHONE.sub(t("[số điện thoại]", "[phone]"), text)

    def fact(self, value, options=()):
        """A state or attribute in words: kept when it is a known technical word, else only its length."""
        if isinstance(value, bool) or value is None or isinstance(value, (int, float)):
            return value
        text = str(value)
        if text.lower() in _WORDS or text in options or _NUMBER.match(text) or _VERSION.match(text):
            return text
        if _TIME.match(text):
            return t("[thời điểm]", "[time]")
        return t(f"[chữ, {len(text)} ký tự]", f"[text, {len(text)} characters]") if text else ""

    def _loose(self, value):
        """Digits written as text under a name we do not know may be a door code."""
        if isinstance(value, str) and re.fullmatch(r"\d{4,}", value):
            return t(f"[{len(value)} chữ số]", f"[{len(value)} digits]")
        return self.fact(value)

    def facts(self, attributes: dict) -> dict:
        """Attributes: numbers, yes or no, and words under technical names."""
        found = {}
        for key, value in attributes.items():
            key = str(key)
            if key in ("friendly_name", "entity_picture") or value in (None, "", [], {}):
                continue
            if _FACTS.match(key):
                found[key] = self.data(value)
            elif _KEYS.search(key):
                found[key] = value if isinstance(value, bool) else "***"
            elif isinstance(value, dict):
                found[key] = self.facts(value)
            elif isinstance(value, (list, tuple)):
                found[key] = [self.facts(v) if isinstance(v, dict) else self._loose(v) if not isinstance(v, (list, tuple)) else f"[{len(v)}]" for v in list(value)[:20]]
            else:
                found[key] = self._loose(value)
        return found

    def data(self, value, key=""):
        """The same for lists and dicts; what sits under a private name goes whole."""
        if key and _KEYS.search(key) and value not in (None, "", [], {}) and not isinstance(value, bool):
            return "***"
        if isinstance(value, dict):
            return {str(k): self.data(v, str(k)) for k, v in list(value.items())[:200]}
        if isinstance(value, (list, tuple, set)):
            return [self.data(v) for v in list(value)[:100]]
        return value if isinstance(value, (int, float, bool)) or value is None else self.text(value)[:400]


# ---- what goes in ----


def _device(h: House, mask: Mask, row: dict, full: bool) -> dict:
    """Maker, model and versions; with full, every entity and attribute too."""
    entry = h.entries.get((row.get("config_entries") or [None])[0]) or {}
    integration = row.get("primary_config_entry") and (h.entries.get(row["primary_config_entry"]) or {}).get("domain") or entry.get("domain")
    found = {
        "name": h.device_name(row["id"]) if row["id"] in h.devices else row["name"], "maker": row.get("manufacturer"), "model": row.get("model"), "model_id": row.get("model_id"),
        "software": row.get("sw_version"), "hardware": row.get("hw_version"), "integration": integration, "room": (h.areas.get(row.get("area_id")) or {}).get("name"),
        "disabled": row.get("disabled_by"),
    }
    if full:
        via = h.devices.get(row.get("via_device_id"))
        found["through"] = via and " ".join(filter(None, (via.get("manufacturer"), via.get("model"))))
        found["connections"] = sorted({str(kind) for kind, _ in row.get("connections") or []})
        found["entry"] = {k: entry.get(k) for k in ("state", "reason", "source", "disabled_by")}
        if {integration, *((h.entries.get(e) or {}).get("domain") for e in row.get("config_entries") or [])} & _BODY:
            found["name"] = t("[thiết bị cá nhân]", "[personal device]")  # a phone, a watch: only what it is
        else:
            found["entities"] = [_entity(h, mask, e) for e, reg in h.entities.items() if reg.get("device_id") == row["id"] and e.split(".")[0] not in _DOMAINS]
    else:
        found = {k: found[k] for k in ("maker", "model", "model_id", "software", "hardware", "integration", "disabled")}
    entities = found.pop("entities", None)
    kept = mask.data({k: v for k, v in found.items() if v not in (None, "", [])})
    return {**kept, "entities": entities} if entities else kept


def _entity(h: House, mask: Mask, entity: str) -> dict:
    state, reg = h.states.get(entity) or {}, h.entities.get(entity) or {}
    domain, attributes = entity.split(".")[0], state.get("attributes") or {}
    row = {
        "entity": entity, "name": h.name(entity), "last_changed": state.get("last_changed"), "last_updated": state.get("last_updated"),
        "platform": reg.get("platform"), "kind": reg.get("translation_key"), "category": reg.get("entity_category"), "disabled": reg.get("disabled_by"), "hidden": reg.get("hidden_by"), "room": (h.areas.get(h.area_of(entity)) or {}).get("name"),
    }
    row = {k: mask.text(v) for k, v in row.items() if v is not None}
    if domain in _DOMAINS or reg.get("platform") in _BODY:
        return row
    known = [o for key in ("options", "hvac_modes", "available_modes", "operation_list") for o in attributes.get(key) or []]
    return {**row, "state": mask.fact(state.get("state"), known), "attributes": mask.facts(attributes)}


def _related(h: House, ids: list, words: str) -> tuple:
    """(devices, lone entities) the problem is about: named by the assistant, else found by name."""
    devices, lone = {}, []
    for item in ids:
        if item in h.devices:
            devices[item] = h.devices[item]
        elif item in h.entities or item in h.states:
            owner = (h.entities.get(item) or {}).get("device_id")
            if owner in h.devices:
                devices[owner] = h.devices[owner]
            else:
                lone.append(item)
        else:
            hits = [d for d in h.devices.values() if simple(item) and simple(item) in simple(f"{h.device_name(d['id'])} {d.get('manufacturer') or ''} {d.get('model') or ''}")]
            hits += [d for d in h.devices.values() if any((h.entries.get(e) or {}).get("domain") == item for e in d.get("config_entries") or [])]
            entry = next((e for e in h.entries.values() if simple(item) and simple(item) in simple(e.get("title") or "")), None)
            if entry and not hits:  # an integration that never started has no devices yet
                hits = [d for d in h.devices.values() if entry["entry_id"] in (d.get("config_entries") or [])] or [{"id": entry["entry_id"], "name": entry["title"], "config_entries": [entry["entry_id"]]}]
            if not hits:
                raise Problem("not_found", t(f"Không có thiết bị hay thực thể {item}.", f"There is no device or entity {item}."))
            devices.update({d["id"]: d for d in hits[:12]})
    if not devices and not lone:
        text = simple(words)
        devices = {d["id"]: d for d in h.devices.values() if len(simple(h.device_name(d["id"]))) > 3 and simple(h.device_name(d["id"])) in text}
    for device in h.devices.values():  # a Lumio panel is always of interest
        if any((h.entries.get(e) or {}).get("domain") == LUMIO for e in device.get("config_entries") or []):
            devices[device["id"]] = device
    return list(devices.values())[:30], lone[:40]


def _diagnostics(h: House, devices: list) -> dict:
    """What the integrations themselves publish for support; they take secrets out first."""
    found, able = {}, {row["domain"] for row in h.ha.try_ask("diagnostics/list") or [] if (row.get("handlers") or {}).get("config_entry")}
    for entry in dict.fromkeys(e for d in devices for e in d.get("config_entries") or []):
        domain = (h.entries.get(entry) or {}).get("domain")
        if domain in able and domain not in _BODY and len(found) < 6:
            try:
                found[f"{domain} {len(found) + 1}"] = h.ha._http("GET", f"/api/diagnostics/config_entry/{entry}", timeout=30).get("data")
            except (Problem, OSError, AttributeError):
                h.ha.close()
    return found


def _models(rows: list) -> list:
    """Every model once, with how many there are."""
    seen: dict = {}
    for row in rows:
        seen.setdefault(json.dumps(row, sort_keys=True), {**row, "count": 0})["count"] += 1
    return sorted(seen.values(), key=lambda row: (str(row.get("maker")), str(row.get("model"))))[:400]


def gather(ha: HA, ask: dict) -> tuple:
    """Everything that may go in, private parts already out. Sections, so the customer can drop one."""
    h = House(ha)
    mask = Mask(h)
    words = " ".join([ask["title"], ask.get("problem", ""), *map(str, ask.get("tried", []))])
    devices, lone = _related(h, ask.get("about", []), words)
    health = h.health()
    system = {**(health.get("homeassistant") or {}), **{k: v for k, v in (health.get("hassio") or {}).items() if k in ("host_os", "supervisor_version", "board", "disk_total", "disk_used", "healthy", "supported")}}
    custom = ha.try_ask("manifest/list") or []
    logs = [r for r in ha.try_ask("system_log/list") or [] if r["level"] in ("ERROR", "CRITICAL", "WARNING", "FATAL")]
    domains = {e.get("domain") for d in devices for e in [h.entries.get(x) or {} for x in d.get("config_entries") or []]} | {LUMIO}
    logs.sort(key=lambda r: (not any(d and d in r["name"] for d in domains), r["level"] == "WARNING", -r["timestamp"]))
    past = load("report.json") or {"items": []}
    log_file = HOME / "log.jsonl"
    done = [json.loads(line) for line in log_file.read_text(encoding="utf-8").splitlines()[-60:]] if log_file.exists() else []
    parts = {
        "problem": {"title": ask["title"], "what_happens": ask.get("problem"), "expected": ask.get("expected"), "since": ask.get("since"), "steps": ask.get("steps"), "already_tried": ask.get("tried"), "assistant_thinks": ask.get("thinks")},
        "system": {"home_assistant": h.version, "lumio_integration": h.installed(LUMIO), "language": h.config.get("language"), "details": system, "custom_integrations": {m["domain"]: m.get("version") for m in custom if not m.get("is_built_in")}, "integrations": sorted({e["domain"] for e in h.entries.values()}), "counts": {"devices": len(h.devices), "entities": len(h.states), "rooms": len(h.areas)}, "support_skill": VERSION},
        "devices": [_device(h, mask, d, True) for d in devices] + [_entity(h, mask, e) for e in lone],
        "inventory": _models([_device(h, mask, d, False) for d in h.devices.values() if d.get("entry_type") != "service"]),
        "checks": [{"id": i["id"], "severity": i["severity"], "title": i["title"], "evidence": i.get("evidence", [])[:10]} for i in past["items"]],
        "changes": [r for r in done if r["what"] in ("fix", "decided", "undone", "energy", "solar", "design", "cable")],
        "logs": [{"at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(r["timestamp"])), "level": r["level"], "from": r["name"], "times": r["count"], "text": " ".join(map(str, r["message"])), "trace": "\n".join(str(r.get("exception") or "").strip().splitlines()[-12:])} for r in logs[:40]],
        "diagnostics": _diagnostics(h, devices),
    }
    if seen := cable.recent():
        parts["cable"] = seen
    return {k: v if k in ("devices", "inventory") else _clean(mask, k, v) for k, v in parts.items()}, mask


def _clean(mask: Mask, name: str, value):
    """Texts are searched everywhere; private keys only matter where Home Assistant names them."""
    if name in ("system", "diagnostics"):
        return mask.data(value)
    if isinstance(value, dict):
        return {k: _clean(mask, name, v) for k, v in value.items() if v not in (None, "", [], {})}
    if isinstance(value, list):
        return [_clean(mask, name, v) for v in value]
    return mask.text(value) if isinstance(value, str) else value


NAMES = {
    "problem": ("Vấn đề", "The problem"), "system": ("Phiên bản và hệ thống", "Versions and system"), "devices": ("Thiết bị liên quan, đủ thông số", "Devices involved, in full"), "inventory": ("Hãng và model của mọi thiết bị", "Maker and model of every device"),
    "checks": ("Kết quả kiểm tra", "What the check found"), "changes": ("Đã sửa gì", "What was changed"), "logs": ("Nhật ký lỗi", "Error log"), "diagnostics": ("Chẩn đoán của tiện ích", "Integration diagnostics"), "cable": ("Tình trạng màn, đọc qua cáp", "The panel, read over the cable"),
}
FIELDS = {
    "title": ("Tên vấn đề", "Title"), "what_happens": ("Hiện tượng", "What happens"), "expected": ("Mong muốn", "Expected"), "since": ("Bắt đầu từ", "Since"), "steps": ("Cách gặp lại", "How to see it"), "already_tried": ("Đã thử", "Already tried"), "assistant_thinks": ("Trợ lý đoán", "The assistant's guess"),
    "home_assistant": ("Home Assistant", "Home Assistant"), "lumio_integration": ("Tiện ích Lumio", "Lumio integration"), "name": ("Tên", "Name"), "maker": ("Hãng", "Maker"), "model": ("Model", "Model"), "model_id": ("Mã model", "Model ID"), "software": ("Phần mềm", "Software"), "hardware": ("Phần cứng", "Hardware"),
    "integration": ("Tiện ích", "Integration"), "room": ("Phòng", "Room"), "customer_note": ("Khách ghi thêm", "Note from the customer"), "custom_integrations": ("Tiện ích cộng đồng", "Custom integrations"), "details": ("Chi tiết", "Details"), "counts": ("Số lượng", "Counts"), "language": ("Ngôn ngữ", "Language"), "integrations": ("Các tiện ích", "Integrations"), "count": ("Số máy", "Count"),
}

# ---- how it looks ----

_CSS = """
main{max-width:1040px}.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:18px 0}.fact{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px}.fact b{display:block;font-size:26px;line-height:1.2}.fact span{color:var(--soft);font-size:14px}
table{border-collapse:collapse;width:100%;font-size:15px}th,td{text-align:left;padding:7px 10px 7px 0;border-bottom:1px solid var(--line);vertical-align:top;overflow-wrap:anywhere}th{color:var(--soft);font-weight:600}.scroll{overflow-x:auto}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px;margin:6px 0;max-height:420px;overflow:auto}
.ring{display:flex;gap:22px;align-items:center}.ring svg{width:132px;height:132px;flex:none}.ring h2{margin:0 0 4px;font-size:22px}.ok{color:var(--good)}.list{list-style:none;padding:0;margin:0}.list li{display:flex;gap:10px;padding:8px 0;border-bottom:1px solid var(--line);margin:0}.list li:last-child{border:0}.list svg,.h svg{width:22px;height:22px;fill:currentColor;flex:none}
.bars{display:grid;grid-template-columns:minmax(90px,auto) 1fr auto;gap:8px 12px;align-items:center;font-size:15px}.bars i{display:block;height:12px;border-radius:0 4px 4px 0;background:#c2660f;min-width:3px}.h{display:flex;gap:8px;align-items:center;margin:0 0 10px;font-size:18px}.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:0 16px}@media print{footer{display:none}}
.sect{display:flex;align-items:center;gap:12px;margin:0}.sect label{font-size:18px;font-weight:600}
"""


def _table(rows: list, columns: list) -> str:
    head = "".join(f"<th>{esc(t(*FIELDS[c]))}</th>" for c in columns)
    return f'<div class="scroll"><table><tr>{head}</tr>{"".join("<tr>" + "".join(f"<td>{esc(r.get(c))}</td>" for c in columns) + "</tr>" for r in rows)}</table></div>'


def _pairs(data: dict) -> str:
    rows = ""
    for key, value in data.items():
        if isinstance(value, dict):
            value = ", ".join(f"{k}: {v}" for k, v in value.items())
        text = "<br>".join(f"{n}. {esc(v)}" for n, v in enumerate(value, 1)) if isinstance(value, list) and key in ("steps", "already_tried") else esc(", ".join(map(str, value)) if isinstance(value, list) else value)
        rows += f"<tr><th>{esc(t(*FIELDS[key]) if key in FIELDS else key)}</th><td>{text}</td></tr>"
    return f'<div class="scroll"><table>{rows}</table></div>'


def _body(name: str, value) -> str:
    """One section for people. The full data is in the JSON file next to it."""
    if not value:
        return f'<p class="soft">{t("Không có.", "Nothing.")}</p>'
    if name in ("problem", "system"):
        return _pairs(value)
    if name == "inventory":
        return _table(value, ["maker", "model", "software", "hardware", "integration", "count"])
    if name == "devices":
        parts = []
        for d in value:
            if "entities" not in d and "entity" in d:
                parts.append(f'<h3>{esc(d.get("name"))}</h3><p>{esc(d["entity"])}: <b>{esc(d.get("state"))}</b></p>')
                continue
            facts = {k: d[k] for k in ("maker", "model", "model_id", "software", "hardware", "integration", "room") if d.get(k)}
            rows = "".join(f'<tr><td>{esc(e.get("name"))}<br><code class="soft">{esc(e["entity"])}</code></td><td>{esc(e.get("state"))} {esc((e.get("attributes") or {}).get("unit_of_measurement"))}</td><td>{esc(", ".join(f"{k}: {v}" for k, v in (e.get("attributes") or {}).items() if k not in ("unit_of_measurement", "icon")))}</td></tr>' for e in d.get("entities", []))
            parts.append(f'<h3 style="margin-top:14px">{esc(d.get("name"))}</h3>{_pairs(facts)}<details><summary>{t("Thực thể và thuộc tính", "Entities and attributes")} ({len(d.get("entities", []))})</summary><div class="scroll"><table>{rows}</table></div></details>')
        return "".join(parts)
    if name == "checks":
        return '<ul class="list">' + "".join(f"<li>{_mark(i['severity'])}<span>{esc(i['title'])}</span></li>" for i in value) + "</ul>"
    return f"<pre>{esc(json.dumps(value, ensure_ascii=False, indent=1))}</pre>"


_LEVEL = {"critical": ("water-alert", "critical", ("Cần sửa ngay", "Fix now")), "warning": ("bell", "warning", ("Nên sửa", "Should be fixed")), "info": ("check", "info", ("Gợi ý", "Suggestion"))}


def _mark(level: str) -> str:
    symbol, css, text = _LEVEL[level]
    return f'<span class="{css}" style="display:inline-flex;gap:6px;align-items:center;min-width:128px;font-size:14px;font-weight:600">{icon(symbol)}{esc(t(*text))}</span>'


def _static(title: str, body: str) -> str:
    return shell(title, body, css=_CSS)


def paper(parts: dict, made: str) -> str:
    """The report as one page that opens anywhere."""
    sections = "".join(f'<section class="card"><h2 style="margin-top:0">{esc(t(*NAMES[k]))}</h2>{_body(k, v)}</section>' for k, v in parts.items())
    return _static(t("Báo cáo Lumio", "Lumio report"), f'<main><h1>{t("Báo cáo gửi đội Lumio", "Report for the Lumio team")}</h1><p class="soft">{esc(made)} · {t("Đã che mật khẩu, token, địa chỉ mạng, vị trí và tên người.", "Passwords, tokens, network addresses, location and people are masked.")}</p>{sections}</main>')


def digest(parts: dict, file: str) -> str:
    """Short enough for the feedback page."""
    problem, system = parts["problem"], parts.get("system", {})
    rows = [problem["title"], "", problem.get("what_happens", "")]
    for key in ("expected", "since"):
        if problem.get(key):
            rows.append(f"{t(*FIELDS[key])}: {problem[key]}")
    for key in ("steps", "already_tried"):
        if problem.get(key):
            rows += [f"{t(*FIELDS[key])}:", *(f"- {s}" for s in problem[key])]
    if problem.get("customer_note"):
        rows.append(f"{t(*FIELDS['customer_note'])}: {problem['customer_note']}")
    if system:
        rows += ["", f"Home Assistant {system.get('home_assistant')} · Lumio {system.get('lumio_integration') or '-'} · {(system.get('details') or {}).get('installation_type', '')}"]
    for d in parts.get("devices", [])[:8]:
        rows.append("- " + " · ".join(str(d[k]) for k in ("name", "maker", "model", "software", "hardware", "integration") if d.get(k)))
    errors = [f"- {r['from']} ×{r['times']}: {r['text'][:160]}" for r in parts.get("logs", [])[:4]]
    rows += [t("Nhật ký:", "Log:"), *errors] if errors else []
    tail = "\n" + t(f"Tệp đầy đủ: {file}", f"Full file: {file}")
    return "\n".join(rows)[: LIMIT - len(tail)] + tail


# ---- the page where the customer decides ----

_JS = "document.querySelector('#go').onclick=()=>send({keep:[...document.querySelectorAll('[data-part]:checked')].map(i=>i.dataset.part),note:document.querySelector('#note').value});"


def _preview(parts: dict) -> str:
    cards = ""
    for name, value in parts.items():
        count = f" ({len(value)})" if isinstance(value, list) else ""
        fixed = " disabled" if name == "problem" else ""
        cards += f'<section class="card"><p class="sect"><label><input type="checkbox" data-part="{name}" checked{fixed}> {esc(t(*NAMES[name]))}{count}</label></p><details{" open" if name == "problem" else ""}><summary>{t("Xem nội dung", "See what is in it")}</summary>{_body(name, value)}</details></section>'
    return shell(t("Xem báo cáo", "Look at the report"), (
        f'<main><h1>{t("Xem trước báo cáo gửi đội Lumio", "Look at the report for the Lumio team")}</h1><p>{t("Chưa có gì được gửi đi. Bỏ chọn phần bạn không muốn đưa vào, rồi bấm Đóng gói để có một tệp trên máy này.", "Nothing has been sent. Untick what you do not want in it, then press Pack to get a file on this computer.")}</p>'
        f'<p class="soft">{t("Đã che sẵn mật khẩu, token, địa chỉ mạng, vị trí nhà, email, số điện thoại và tên thành viên. Điện thoại, đồng hồ chỉ còn hãng và model. Tên phòng, tên thiết bị và nhật ký lỗi vẫn còn, nên bạn hãy mở từng phần xem qua.", "Passwords, tokens, network addresses, the place of the home, email, phone numbers and names of members are masked. Phones and watches show only maker and model. Names of rooms and devices and the error log are still there, so please open each part and look.")}</p>{cards}'
        f'<section class="card"><h3>{t("Bạn muốn nói thêm gì?", "Anything to add?")}</h3><textarea id="note" rows="3" maxlength="1000"></textarea></section></main>'
        f'<footer><div class="row"><span id="say" role="alert" class="critical"></span><button type="button" class="main" id="go">{t("Đóng gói", "Pack")}</button></div></footer>'), _JS, _CSS)


def _ready(path: Path, short: str) -> str:
    """How to send it. The customer does."""
    from urllib.parse import quote

    def card(title, text, more):
        return f'<section class="card"><h3>{title}</h3><p>{text}</p>{more}</section>'

    page = card(t("Trang góp ý Lumio", "The Lumio feedback page"),
                t("Trang này nhận chữ và ảnh, không nhận tệp. Chép bản tóm tắt, mở trang, dán vào ô Mô tả rồi gửi. Trang trả về một mã LM, hãy giữ lại.", "It takes text and pictures, not the file. Copy the summary, open the page, paste it into the description and send. You get an LM code back; keep it."),
                f'<textarea id="short" rows="7" readonly>{esc(short)}</textarea><div class="row" style="margin-top:10px"><button type="button" data-copy="#short">{t("Chép bản tóm tắt", "Copy the summary")}</button><a class="btn" href="{contact.PAGE[lang()]}" target="_blank" rel="noreferrer">{t("Mở trang góp ý", "Open the feedback page")}</a></div>')
    steps = [page]
    if contact.EMAIL:
        subject = quote(t("Báo cáo Lumio", "Lumio report"))
        body = quote(t("Tôi gửi kèm tệp báo cáo ", "The report is attached: ") + path.name)
        steps.insert(0, card(t("Gửi email, kèm được tệp", "Email, with the file attached"),
                             t("Soạn thư tới địa chỉ dưới, đính kèm tệp ở trên rồi gửi.", "Write to the address below, attach the file above and send."),
                             f'<input id="mail" readonly value="{esc(contact.EMAIL)}"><div class="row" style="margin-top:10px"><button type="button" data-copy="#mail">{t("Chép địa chỉ", "Copy the address")}</button><a class="btn" href="mailto:{contact.EMAIL}?subject={subject}&amp;body={body}">{t("Mở thư mới", "New email")}</a></div>'))
        steps.insert(0, f'<p>{t("Gửi bằng một trong hai cách dưới đây.", "Send it in either of these two ways.")}</p>')
    script = f"for(const b of document.querySelectorAll('[data-copy]'))b.onclick=async()=>{{const a=document.querySelector(b.dataset.copy);a.select();try{{await navigator.clipboard.writeText(a.value)}}catch(x){{document.execCommand('copy')}}b.textContent={json.dumps(t('Đã chép', 'Copied'), ensure_ascii=False)}}};"
    return shell(t("Báo cáo đã sẵn sàng", "The report is ready"), f'<main><h1>{t("Báo cáo đã đóng gói", "The report is packed")}</h1><section class="card"><p>{t("Tệp nằm ở:", "The file is at:")}</p><p><b><code>{esc(path)}</code></b></p><p class="soft">{t("Tệp ở trên máy bạn, trợ lý không tự gửi đi đâu.", "It is on your computer; the assistant does not send it anywhere.")}</p></section>{"".join(steps)}</main>', script, _CSS)


def _folder(path: Path) -> None:
    command = {"win32": ["explorer", "/select,", str(path)], "darwin": ["open", "-R", str(path)]}.get(sys.platform, ["xdg-open", str(path.parent)])
    if not os.environ.get("LUMIO_HA_NO_BROWSER"):
        try:
            subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            pass


def pack(parts: dict, stamp: str) -> tuple:
    """(path of the zip, the short text)"""
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"Lumio-bao-cao-{stamp}.zip"
    short = digest(parts, path.name)
    made = time.strftime("%Y-%m-%d %H:%M %z")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as file:
        file.writestr("bao-cao.html", paper(parts, made))
        file.writestr("bao-cao.json", json.dumps({"format": 1, "made": made, **parts}, ensure_ascii=False, indent=1))
        file.writestr("tom-tat.txt", short)
    return path, short


def job(job) -> None:
    ask = load("report-ask.json")
    job.step(t("Gom thông tin, che phần riêng tư.", "Collecting, and masking what is private."))
    ha = running()
    parts, mask = gather(ha, ask)
    ha.close()
    stamp = time.strftime("%Y%m%d-%H%M%S")

    def answer(data):
        keep = {"problem", *data["keep"]}
        chosen = {k: dict(v) if k == "problem" else v for k, v in parts.items() if k in keep and v}
        if str(data.get("note") or "").strip():
            chosen["problem"]["customer_note"] = mask.text(str(data["note"]).strip()[:1000])
        path, short = pack(chosen, stamp)
        _folder(path)
        return _ready(path, short), {"file": str(path), "parts": list(chosen), "summary": short, "page": contact.PAGE[lang()], "email": contact.EMAIL}

    result = Page(lambda _: _preview(parts), answer).run(job, t("Đã mở bản xem trước báo cáo. Hãy xem, bỏ phần không muốn đưa vào rồi bấm Đóng gói.", "The report is open. Look at it, untick what should stay out, then press Pack."))
    if result:
        note("reported", file=Path(result["file"]).name, parts=result["parts"])
        job.set(state="done", result=result, say=t("Đã đóng gói báo cáo. Bạn tự gửi tệp này, tôi không gửi đi đâu: ", "The report is packed. You send this file yourself; I send nothing: ") + result["file"])


# ---- the summary for the customer ----


def _ring(score: int) -> str:
    colour = "var(--good)" if score >= 85 else "var(--warn)" if score >= 60 else "var(--bad)"
    return f'<svg viewBox="0 0 120 120" role="img" aria-label="{score}/100"><circle cx="60" cy="60" r="51" fill="none" stroke="var(--line)" stroke-width="9"/><circle cx="60" cy="60" r="51" fill="none" stroke="{colour}" stroke-width="9" stroke-linecap="round" stroke-dasharray="{score * 3.204:.1f} 400" transform="rotate(-90 60 60)"/><text x="60" y="70" text-anchor="middle" font-size="32" font-weight="700" fill="currentColor">{score}</text></svg>'


def _bars(rows: list, unit: str = "") -> str:
    top = max((v for _, v in rows), default=0) or 1
    return '<div class="bars">' + "".join(f'<span>{esc(n)}</span><i style="width:{max(1, v / top * 100):.0f}%"></i><b>{v:g}{unit}</b>' for n, v in rows) + "</div>"


def summary(ha: HA) -> dict:
    """A page for the customer: how the home is, what was done, what is next. No addresses in it."""
    h = House(ha)
    mask, now, rooms = Mask(h), checks.run(ha), rooms_of(h)
    count = {level: sum(i["severity"] == level for i in now["items"]) for level in ("critical", "warning", "info")}
    score = max(5, 100 - 20 * count["critical"] - min(45, 4 * count["warning"]) - min(10, count["info"]))
    word = t("Nhà đang khỏe", "Your home is well") if score >= 85 else t("Nhà chạy được, còn vài chỗ nên sửa", "It runs, a few things should be fixed") if score >= 60 else t("Có lỗi cần sửa sớm", "Some problems need fixing soon")
    log_file = HOME / "log.jsonl"
    rows = [json.loads(line) for line in log_file.read_text(encoding="utf-8").splitlines()] if log_file.exists() else []
    titles = load("titles.json") or {}
    done = []  # (action, when, what), without what was taken back later
    for r in rows:
        at = r["at"][:16]
        if r["what"] == "fix" and not r.get("error") and r["item"] in titles:
            done.append((r["action"], at, titles[r["item"]]))
        elif r["what"] == "design":
            done.append(("design", at, t(f"Làm giao diện: {', '.join(r['rooms'])}", f"Made the dashboard: {', '.join(r['rooms'])}") if r.get("rooms") else t("Tạo tự động hóa hoặc xếp màn Lumio", "Made automations or arranged a panel")))
        elif r["what"] == "energy":
            done.append(("energy", at, t("Nối bảng Năng lượng", "Connected the Energy dashboard")))
        elif r["what"] == "solar":
            done.append(("solar", at, t("Sắp lại thẻ Điện mặt trời trên màn ", "Arranged the Solar tile on ") + r["panel"]))
        elif r["what"] == "rooms":
            done.append(("rooms", at, t(f"Xếp phòng cho {r['moved']} thiết bị, đặt lại tên {r['renamed']}", f"Put {r['moved']} devices in rooms, renamed {r['renamed']}")))
        elif r["what"] == "panel":
            done.append(("panel", at, t("Chỉnh màn ", "Set up the panel ") + ", ".join(r["panels"])))
        elif r["what"] == "cable":
            done += [("cable" if d["id"] == "photos" else d["id"], at, t("Qua cáp: ", "Over the cable: ") + d["what"]) for d in r["done"]]
        elif r["what"] == "undone":
            last = next((i for i in range(len(done) - 1, -1, -1) if done[i][0] == r["action"]), None)
            if last is not None:
                done.pop(last)
    done = [row[1:] for row in done]
    facts = [(len(rooms), t("phòng có thiết bị", "rooms with devices")), (sum(len(v) for r in rooms for v in r["have"].values()), t("thiết bị điều khiển được", "things to control")), (h.version, "Home Assistant"), (h.installed(LUMIO) or t("Chưa cài", "Not installed"), t("Tiện ích Lumio", "Lumio integration"))]
    told = t(f"{count['critical']} cần sửa ngay, {count['warning']} nên sửa, {count['info']} gợi ý", f"{count['critical']} to fix now, {count['warning']} to fix, {count['info']} suggestions")
    parts = [f'<main><p class="soft" style="margin:0">{time.strftime("%d/%m/%Y %H:%M")}</p><h1>{t("Tổng kết nhà thông minh", "Your smart home at a glance")}</h1><section class="card ring">{_ring(score)}<div><h2>{esc(word)}</h2><p class="soft">{told}</p></div></section>']
    parts.append('<div class="facts">' + "".join(f'<div class="fact"><b>{esc(v)}</b><span>{esc(n)}</span></div>' for v, n in facts) + "</div>")
    parts.append(f'<section class="card"><h2 class="h">{icon("check")}{t("Đã làm", "Done")}</h2><ul class="list">' + ("".join(f'<li><span class="ok">{icon("check")}</span><span>{esc(mask.text(x))}<br><small class="soft">{esc(at)}</small></span></li>' for at, x in done[-20:][::-1]) or f'<li>{t("Chưa sửa gì.", "Nothing was changed yet.")}</li>') + "</ul></section>")
    if now["items"]:
        parts.append(f'<section class="card"><h2 class="h">{icon("bell")}{t("Còn lại", "Still open")}</h2><ul class="list">' + "".join(f'<li>{_mark(i["severity"])}<span>{esc(mask.text(i["title"]))}<br><small class="soft">{esc(mask.text(i["fix"]["text"]))}</small></span></li>' for i in now["items"][:25]) + "</ul></section>")
    parts.append('<div class="two">')
    if rooms:
        parts.append(f'<section class="card"><h2 class="h">{icon("home")}{t("Thiết bị theo phòng", "Devices by room")}</h2>{_bars([(mask.text(r["name"]), sum(map(len, r["have"].values()))) for r in rooms[:12]])}</section>')
    try:
        week = energy._usage(h, energy.settings(ha))
    except Problem:
        week = None
    if week and any(week.values()):
        names = (("solar", t("Mặt trời", "Solar")), ("in", t("Lấy vào", "Taken in")), ("out", t("Đưa ra", "Given out")), ("home", t("Nhà dùng", "Home used")))
        parts.append(f'<section class="card"><h2 class="h">{icon("flash")}{t("Điện 7 ngày qua", "Energy, last 7 days")}</h2>{_bars([(n, round(max(0, week[k]), 1)) for k, n in names], " kWh")}</section>')
    parts.append("</div></main>")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"Lumio-tong-ket-{time.strftime('%Y%m%d-%H%M%S')}.html"
    path.write_text(_static(t("Tổng kết nhà thông minh", "Your smart home at a glance"), "".join(parts)), encoding="utf-8")
    way = view.chosen() or "browser"
    more = {"where": way} if way == "browser" else {"where": way, "how": view.assistant()[2].get(way), "next": "show this file to the customer as it is; do not write its numbers again"}
    opened = way == "browser" and show(path.as_uri())
    where = t("Đã mở trang tổng kết.", "The summary is open.") if opened else "" if way != "browser" else t(f"Trang tổng kết: {path}", f"The summary: {path}")
    return {"file": str(path), "opened": opened, **more, **view.tip(), "score": score, "done": [x for _, x in done], "open": [i["title"] for i in now["items"]], "say": t(f"Nhà được {score}/100 điểm. {told}. {where}".strip(), f"Your home scores {score}/100. {told}. {where}".strip())}
