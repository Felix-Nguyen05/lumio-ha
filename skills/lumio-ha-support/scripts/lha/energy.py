"""The Energy dashboard: what is wrong with it, and one page where the customer connects it."""

from __future__ import annotations

import json
import re
import time
import unicodedata

from .core import HA, Problem, hide, note, running, t
from .fixes import remember
from .house import House
from .pages import esc, message, shell
from .web import Page

ENERGY, POWER = ("Wh", "kWh", "MWh", "GWh", "MJ", "GJ"), ("W", "kW", "MW")

# What Home Assistant says about a sensor in the Energy dashboard, in words a customer can act on
ISSUES = {
    "statistics_not_defined": ("Chưa có số liệu lâu dài. Cảm biến mới thì chờ 1 tới 2 giờ; cũ mà vẫn vậy thì nó thiếu state_class.", "No long-term statistics. A new sensor needs 1 to 2 hours; an old one lacks a state_class."),
    "recorder_untracked": ("Recorder đang bỏ qua cảm biến này. Gỡ nó khỏi phần exclude của recorder.", "The recorder leaves this sensor out. Take it out of the recorder's exclude list."),
    "entity_not_defined": ("Cảm biến không còn hoặc đã đổi tên. Chọn lại cảm biến khác.", "The sensor is gone or was renamed. Choose another one."),
    "entity_unavailable": ("Cảm biến đang mất kết nối. Kiểm biến tần hoặc đồng hồ điện còn mạng không.", "The sensor is offline. Check the network of the inverter or the meter."),
    "entity_state_non_numeric": ("Cảm biến không trả về số.", "The sensor does not give a number."),
    "entity_negative_state": ("Số đếm điện đang âm. Hay gặp khi chọn cảm biến hai chiều; chọn cảm biến chỉ đếm một chiều.", "The counter is negative, usually a two-way sensor. Choose one that counts a single direction."),
    "entity_unexpected_unit_energy": ("Sai đơn vị: ô điện năng cần kWh, không phải W.", "Wrong unit: energy needs kWh, not W."),
    "entity_unexpected_unit_power": ("Sai đơn vị: ô công suất cần W hoặc kW, không phải kWh.", "Wrong unit: power needs W or kW, not kWh."),
    "entity_unexpected_unit_energy_price": ("Giá điện phải tính theo mỗi kWh, ví dụ VND/kWh.", "The price must be per kWh, for example VND/kWh."),
    "entity_unexpected_device_class": ("Cảm biến không phải loại điện năng. Chọn cảm biến có loại Năng lượng.", "Not an energy sensor. Choose one with the device class Energy."),
    "entity_unexpected_state_class": ("Cảm biến không phải loại đếm tăng dần nên không cộng dồn được.", "Not a counter that keeps rising, so it cannot be added up."),
    "entity_state_class_measurement_no_last_reset": ("Cảm biến đo tức thời, không phải bộ đếm điện.", "It measures the moment; it is not an energy counter."),
}

# role -> (title, what fits, what it is for)
ROLES = {
    "solar_energy": (("Điện mặt trời làm ra", "Solar production"), "energy"),
    "solar_power": (("Công suất mặt trời lúc này", "Solar power right now"), "power"),
    "grid_import": (("Điện mua từ lưới", "Taken from the grid"), "energy"),
    "grid_export": (("Điện bán lên lưới", "Returned to the grid"), "energy"),
    "grid_power": (("Công suất lưới lúc này", "Grid power right now"), "power"),
    "battery_out": (("Pin lưu trữ xả ra", "Out of the battery"), "energy"),
    "battery_in": (("Pin lưu trữ nạp vào", "Into the battery"), "energy"),
    "battery_power": (("Công suất pin lúc này", "Battery power right now"), "power"),
    "battery_soc": (("Phần trăm pin", "Battery level"), "percent"),
}
GROUPS = (
    ("solar", ("Mặt trời", "Solar"), ("solar_energy", "solar_power")),
    ("grid", ("Lưới điện", "Grid"), ("grid_import", "grid_export", "grid_power")),
    ("battery", ("Pin lưu trữ", "Home battery"), ("battery_out", "battery_in", "battery_power", "battery_soc")),
)
_SOLAR, _BATTERY = r"solar|\bpv\b|mat troi|quang dien|inverter|bien tan|photovolt", r"battery|\bbat\b|\bpin\b|ac ?quy|luu tru|\bess\b|powerwall"
_GRID = r"\bgrid\b|\bluoi\b|meter|cong to|utility|\bevn\b|dien tong|\bmains?\b"
_OUT, _IN = r"export|to grid|feed|return|\bban\b|phat len|xuat|inject|len luoi", r"import|from grid|\bmua\b|consum|tieu thu|bought|tu luoi|nhan"
_DISCHARGE, _CHARGE = r"discharg|\bxa\b|from battery", r"(?<!dis)charg|\bsac\b|\bnap\b|to battery"
_WORDS = {  # role -> (must have, must not have)
    "solar_energy": (_SOLAR, rf"{_BATTERY}|{_GRID}|{_OUT}|{_IN}|forecast|du bao|\bload\b"),
    "solar_power": (_SOLAR, rf"{_BATTERY}|{_GRID}|{_OUT}|{_IN}|forecast|du bao|\bload\b"),
    "grid_import": (rf"(?=.*(?:{_GRID}|dien mua|mua dien))(?!.*(?:{_OUT}))", _BATTERY),
    "grid_export": (rf"(?=.*(?:{_OUT}))", _BATTERY),
    "grid_power": (_GRID, _BATTERY),
    "battery_out": (rf"(?=.*(?:{_BATTERY}))(?=.*(?:{_DISCHARGE}))", r"$^"),
    "battery_in": (rf"(?=.*(?:{_BATTERY}))(?=.*(?:{_CHARGE}))", _DISCHARGE),
    "battery_power": (_BATTERY, rf"{_CHARGE}|{_DISCHARGE}"),
    "battery_soc": (rf"(?=.*(?:{_BATTERY}))(?=.*(?:\bsoc\b|level|state of charge|phan tram|muc))|(?=.*(?:bien tan|inverter|luu tru|\bess\b))(?=.*(?:\bsoc\b))", r"phone|dien thoai|cua|door|motion|remote"),
}

LUMIO_INVERTER = {  # the inverter a Lumio panel reads itself (app 1.2.1, integration 0.9.0): known by key, no guessing
    "solar_energy": "inverter_solar_total", "solar_power": "inverter_solar_power",
    "grid_import": "inverter_bought_total", "grid_export": "inverter_sold_total", "grid_power": "inverter_grid_power",
    "battery_out": "inverter_discharged_total", "battery_in": "inverter_charged_total", "battery_power": "inverter_battery_power", "battery_soc": "inverter_battery_level",
}


def plain_words(text: str) -> str:
    """Lower case, no accents, words apart: what the rules above read."""
    text = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in text if not unicodedata.combining(c)))


def sensors(h: House) -> dict:
    """Every sensor that could go into one of the boxes, by kind."""
    found = {"energy": [], "power": [], "percent": []}
    for entity, state in h.states.items():
        a = state["attributes"]
        unit, kind = a.get("unit_of_measurement"), a.get("device_class")
        if not entity.startswith("sensor."):
            continue
        where = "energy" if kind == "energy" and unit in ENERGY else "power" if kind == "power" and unit in POWER else "percent" if kind == "battery" and unit == "%" else None
        if where:
            row = h.entities.get(entity) or {}
            name = str(a.get("friendly_name") or entity)
            device = h.device_name(row["device_id"]) if row.get("device_id") else ""
            found[where].append({
                "id": entity, "name": name, "now": f"{state['state']} {unit}", "works": state["state"] not in ("unavailable", "unknown"),
                "counts": a.get("state_class") in ("total", "total_increasing") or where != "energy", "device": row.get("device_id"),
                "words": plain_words(f"{name} {entity.split('.')[1]} {device}"),
                "key": row.get("translation_key") if row.get("platform") == "lumio_panel" else None,
            })
    return found


def lumio_inverters(found: dict) -> dict:
    """Device -> the sensor for each box, of every inverter a Lumio panel reads and that answers now. Never mixed: each is one line of the dashboard."""
    own = {}
    for s in (s for kind in found.values() for s in kind):
        if s["works"] and str(s["key"]).startswith("inverter_"):
            own.setdefault(s["device"], {})[s["key"]] = s["id"]
    return {device: {role: keys[key] for role, key in LUMIO_INVERTER.items() if key in keys} for device, keys in own.items()}


def guess(found: dict) -> dict:
    """The sensor each box most likely needs. Only a suggestion: the customer looks at it."""
    picks, used = {}, set()
    own = list(lumio_inverters(found).values())
    if own:
        return own[0]
    for role, (must, without) in _WORDS.items():
        fits = [s for s in found[ROLES[role][1]] if s["id"] not in used and s["counts"] and not str(s["key"]).startswith("inverter_") and re.search(must, s["words"]) and not re.search(without, s["words"])]
        if fits:
            # a counter for life is better than one for today; a sensor that answers is better than a silent one
            best = min(fits, key=lambda s: (not s["works"], bool(re.search(r"today|daily|hom nay|ngay|month|thang|year|nam", s["words"])), len(s["words"])))
            picks[role] = best["id"]
            used.add(best["id"])
    return picks


def _first(prefs: dict, kind: str) -> dict | None:
    return next((s for s in prefs["energy_sources"] if s["type"] == kind), None)


def current(prefs: dict) -> dict:
    """What the dashboard uses now, in the same boxes."""
    solar, grid, battery = (_first(prefs, k) or {} for k in ("solar", "grid", "battery"))
    now = {
        "solar_energy": solar.get("stat_energy_from"), "solar_power": solar.get("stat_rate"),
        "grid_import": grid.get("stat_energy_from"), "grid_export": grid.get("stat_energy_to"), "grid_power": _rate(grid),
        "battery_out": battery.get("stat_energy_from"), "battery_in": battery.get("stat_energy_to"), "battery_power": _rate(battery), "battery_soc": battery.get("stat_soc"),
    }
    return {k: v for k, v in now.items() if v}


def _rate(source: dict) -> str | None:
    config = source.get("power_config") or {}
    return config.get("stat_rate") or config.get("stat_rate_inverted") or source.get("stat_rate")


def settings(ha: HA) -> dict:
    """The Energy preferences; empty ones for a home that never opened the Energy dashboard."""
    try:
        return ha.ask("energy/get_prefs")
    except Problem as err:
        if err.code == "not_found":
            return {"energy_sources": [], "device_consumption": []}
        raise Problem("no_energy", t("Home Assistant này chưa bật phần Năng lượng (default_config).", "This Home Assistant runs without the energy integration (default_config).")) from err


# ---- what is wrong ----


def _usage(h: House, prefs: dict) -> dict | None:
    """kWh of each flow over the last full week, None without statistics."""
    import datetime

    flows = {}
    for source in prefs["energy_sources"]:
        sign = {"solar": (1, 0), "grid": (1, -1), "battery": (1, -1)}.get(source["type"])
        if sign:
            for key, value in (("stat_energy_from", sign[0]), ("stat_energy_to", sign[1])):
                if source.get(key) and value:
                    flows[source[key]] = (source["type"], value)
    if not flows:
        return None
    start = datetime.datetime.now(datetime.timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) - datetime.timedelta(days=7)
    rows = h.ha.try_ask("recorder/statistics_during_period", start_time=start.isoformat(), statistic_ids=list(flows), period="day", types=["change"], units={"energy": "kWh"}) or {}
    total = {"solar": 0.0, "in": 0.0, "out": 0.0, "home": 0.0}
    for stat, days in rows.items():
        kind, sign = flows[stat]
        change = sum(day.get("change") or 0 for day in days)
        total["home"] += sign * change
        total["solar" if kind == "solar" else "in" if sign > 0 else "out"] += change
    return total if rows else None


def _new(h: House, entity: str, kind: str) -> bool:
    """A sensor connected a moment ago: its first hour of statistics is still to come."""
    state = h.states.get(entity)
    if not state:
        return False
    counts = bool(state["attributes"].get("state_class")) or (h.entities.get(entity) or {}).get("platform") == "integration"
    return counts and (kind == "statistics_not_defined" or (kind == "entity_unavailable" and state["state"] == "unknown"))


def check(h: House, item, manual) -> list:
    """Problems of the Energy dashboard, for the same list as everything else."""
    prefs = settings(h.ha)
    found, link, rows = sensors(h), h.ha.page("/config/energy"), []
    open_page = manual(t("Nhờ trợ lý mở trang nối thẻ năng lượng: các cảm biến hợp nhất được chọn sẵn, bạn xem rồi bấm Lưu.", "Ask the assistant to open the energy page: the best sensors are chosen already, you look and press Save."))
    if not prefs["energy_sources"]:
        if any(s["counts"] for s in found["energy"]) or found["power"]:
            rows.append(item("energy.none", "info", t("Chưa nối bảng Năng lượng", "The Energy dashboard is not connected"), t("Nhà có cảm biến điện nhưng thẻ năng lượng chưa có số liệu để hiện.", "There are energy sensors, but the energy cards have nothing to show yet."), open_page, [f"{s['name']}: {s['now']}" for s in found["energy"][:8]], link))
        return rows
    known = h.ha.try_ask("energy/validate") or {}
    wrong = []
    for group in known.values():
        for issues in group:
            for issue in issues:
                about = ISSUES.get(issue["type"])
                if about and issue["type"] != "entity_state_class_measurement_no_last_reset":
                    wrong += [f"{h.name(e[0]) or e[0]} ({e[0]}): {t(*about)}" for e in issue["affected_entities"] if not _new(h, e[0], issue["type"])]
    if wrong:
        rows.append(item("energy.sensors", "warning", t(f"Bảng Năng lượng có {len(wrong)} cảm biến lỗi", f"{len(wrong)} sensors of the Energy dashboard have a problem"), t("Thẻ năng lượng sẽ trống hoặc sai số.", "The energy cards are empty or wrong."), open_page, sorted(set(wrong)), link))
    names = {"solar": ("mặt trời", "solar"), "grid": ("lưới điện", "the grid"), "battery": ("pin lưu trữ", "the battery")}
    no_power = [t(*names[s["type"]]) for s in prefs["energy_sources"] if s["type"] in names and not _rate(s)]
    if no_power:
        rows.append(item("energy.no_power", "info", t("Thẻ năng lượng thiếu công suất lúc này", "The energy cards lack the power right now"), t("Có số kWh trong ngày nhưng dòng điện chạy trên thẻ Lumio cần thêm cảm biến W: ", "There is kWh per day, but the live flow on the Lumio card also needs a W sensor: ") + ", ".join(dict.fromkeys(no_power)) + ".", open_page, link=link))
    week = _usage(h, prefs)
    if week and week["home"] < -0.5:
        rows.append(item("energy.swapped", "warning", t("Số điện nhà dùng ra số âm", "The home uses less than nothing"), t("Thường là đã chọn ngược chiều mua và bán, hoặc nạp và xả.", "Usually import and export, or charge and discharge, are the wrong way round."), open_page, [t(f"7 ngày: vào {week['in'] + week['solar']:.1f} kWh, ra {week['out']:.1f} kWh", f"7 days: in {week['in'] + week['solar']:.1f} kWh, out {week['out']:.1f} kWh")], link))
    return rows


# ---- connect it ----


def _flow(ha: HA, handler: str, *steps: dict) -> str:
    """Create one helper the way the screens of Home Assistant do. Returns its config entry."""
    step = ha.post("/api/config/config_entries/flow", {"handler": handler})
    for data in steps:
        step = ha.post(f"/api/config/config_entries/flow/{step['flow_id']}", data)
    if step.get("type") != "create_entry":
        ha._http("DELETE", f"/api/config/config_entries/flow/{step['flow_id']}")
        raise Problem("helper_failed", t("Home Assistant không tạo được bộ đếm: ", "Home Assistant could not create the counter: ") + hide(str(step.get("errors")))[:200])
    return step["result"]["entry_id"]


def _entity_of(ha: HA, entry: str) -> str:
    for _ in range(20):
        found = next((r["entity_id"] for r in ha.ask("config/entity_registry/list") if r["config_entry_id"] == entry), None)
        if found:
            return found
        time.sleep(0.5)
    raise Problem("helper_failed", t("Bộ đếm mới chưa xuất hiện.", "The new counter did not appear."))


def make_counter(ha: HA, power: str, side: str, name: str, made: list) -> str:
    """kWh out of W. side: all, plus (only above zero) or minus (only below zero)."""
    source = power
    if side != "all":
        unit = ha.get(f"/api/states/{power}")["attributes"].get("unit_of_measurement", "W")
        sign = "" if side == "plus" else "-1 * "
        made.append(_flow(ha, "template", {"next_step_id": "sensor"}, {
            "name": f"{name} ({unit})", "state": f"{{{{ [0, {sign}(states('{power}') | float(0))] | max }}}}", "unit_of_measurement": unit, "device_class": "power", "state_class": "measurement",
            "additional_options": {"availability": f"{{{{ has_value('{power}') }}}}"},
        }))
        source = _entity_of(ha, made[-1])
    kilo = ha.get(f"/api/states/{source}")["attributes"].get("unit_of_measurement") == "W"
    made.append(_flow(ha, "integration", {"name": name, "source": source, "method": "left", "round": 2, "unit_time": "h", "max_sub_interval": {"minutes": 1}, **({"unit_prefix": "k"} if kilo else {})}))
    return _entity_of(ha, made[-1])


def merged(prefs: dict, picks: dict, price: float | None) -> dict:
    """The new sources. What the page does not show (prices, more panels, gas) stays as it is."""
    sources = json.loads(json.dumps(prefs["energy_sources"]))

    def source(kind, blank):
        row = next((s for s in sources if s["type"] == kind), None)
        if row is None:
            row = {"type": kind, **blank}
            sources.append(row)
        return row

    def rate(row, entity, inverted):
        row.pop("power_config", None)
        row.pop("stat_rate", None)
        if entity:
            row["power_config"] = {"stat_rate_inverted" if inverted else "stat_rate": entity}

    if picks.get("solar_energy"):
        row = source("solar", {"config_entry_solar_forecast": None})
        row["stat_energy_from"] = picks["solar_energy"]
        row.pop("stat_rate", None)
        if picks.get("solar_power"):
            row["stat_rate"] = picks["solar_power"]
    if picks.get("grid_import") or picks.get("grid_export") or picks.get("grid_power"):
        row = source("grid", {"stat_cost": None, "stat_compensation": None, "entity_energy_price": None, "number_energy_price": None, "entity_energy_price_export": None, "number_energy_price_export": None, "cost_adjustment_day": 0.0})
        row["stat_energy_from"], row["stat_energy_to"] = picks.get("grid_import"), picks.get("grid_export")
        rate(row, picks.get("grid_power"), picks.get("grid_inverted"))
        if price is not None and not row.get("stat_cost") and not row.get("entity_energy_price"):
            row["number_energy_price"] = price
        for key in ("stat_cost", "entity_energy_price", "number_energy_price"):
            row[key] = row.get(key) if row["stat_energy_from"] else None
    if picks.get("battery_out") and picks.get("battery_in"):
        row = source("battery", {})
        row["stat_energy_from"], row["stat_energy_to"] = picks["battery_out"], picks["battery_in"]
        rate(row, picks.get("battery_power"), picks.get("battery_inverted"))
        row.pop("stat_soc", None)
        if picks.get("battery_soc"):
            row["stat_soc"] = picks["battery_soc"]
    return {"energy_sources": sources}


def read_answer(data: dict, found: dict) -> dict:
    """What came back from the page, checked against the sensors the page offered."""
    ids = {kind: {s["id"] for s in rows} for kind, rows in found.items()}
    picks, clean = data["picks"], {}
    for role, (title, kind) in ROLES.items():
        value = str(picks.get(role) or "")
        made = re.fullmatch(r"make:(all|plus|minus):(.+)", value)
        if value and not (value in ids[kind] or (made and kind == "energy" and made[2] in ids["power"]) or value == data["now"].get(role)):
            raise Problem("unknown_sensor", t(f"Không có cảm biến này ở ô {title[0]}.", f"No such sensor under {title[1]}."))
        if value:
            clean[role] = value
    for name in ("grid_inverted", "battery_inverted"):
        clean[name] = picks.get(name) is True
    if bool(clean.get("battery_out")) != bool(clean.get("battery_in")):
        raise Problem("battery_half", t("Pin lưu trữ cần đủ hai ô: xả ra và nạp vào.", "The battery needs both boxes: out and in."))
    if clean.get("solar_power") and not clean.get("solar_energy"):
        raise Problem("solar_half", t("Mặt trời cần ô điện làm ra (kWh). Chưa có thì chọn dòng \"Tính từ …\".", "Solar needs its production (kWh). Without one, choose a \"Calculate from …\" line."))
    if (clean.get("battery_power") or clean.get("battery_soc")) and not clean.get("battery_out"):
        raise Problem("battery_half", t("Pin lưu trữ cần đủ hai ô kWh: xả ra và nạp vào.", "The battery needs both kWh boxes: out and in."))
    used = [clean[r] for r in ROLES if r in clean]
    if len(set(used)) < len(used):
        raise Problem("twice", t("Một cảm biến đang được chọn ở hai ô.", "One sensor is chosen in two boxes."))
    price = str(data.get("price") or "").strip().replace(",", ".")
    try:
        clean["price"] = float(price) if price else None
    except ValueError:
        raise Problem("bad_price", t("Giá điện phải là một số, ví dụ 2500.", "The price must be a number, for example 0.25.")) from None
    clean["devices"] = [d for d in data.get("devices", []) if d in ids["energy"]]
    return clean


def apply(ha: HA, choice: dict, job) -> dict:
    """Make the counters that are missing, save, and ask Home Assistant what it thinks of it."""
    before, made = settings(ha), []
    try:
        for role in ROLES:
            want = re.fullmatch(r"make:(all|plus|minus):(.+)", choice.get(role) or "")
            if want:
                job.step(t(f"Tạo bộ đếm kWh: {ROLES[role][0][0]}.", f"Creating a kWh counter: {ROLES[role][0][1]}."))
                choice[role] = make_counter(ha, want[2], want[1], t(*ROLES[role][0]), made)
        new = merged(before, choice, choice["price"])
        have = {d["stat_consumption"] for d in before["device_consumption"]}
        new["device_consumption"] = before["device_consumption"] + [{"stat_consumption": d} for d in choice["devices"] if d not in have]
        ha.ask("energy/save_prefs", **new)
    except Problem:
        for entry in reversed(made):
            ha._http("DELETE", f"/api/config/config_entries/entry/{entry}")
        raise
    remember("energy", t("bảng Năng lượng", "the Energy dashboard"), {"prefs": {k: before[k] for k in new}, "made": made})
    job.step(t("Đã lưu bảng Năng lượng.", "The Energy dashboard is saved."))
    return {"sources": [s["type"] for s in new["energy_sources"]], "counters_made": len(made), "devices": len(new["device_consumption"])}


def take_back(ha: HA, data: dict) -> None:
    ha.ask("energy/save_prefs", **data["prefs"])
    for entry in reversed(data["made"]):
        ha._http("DELETE", f"/api/config/config_entries/entry/{entry}")


# ---- the page ----

_CSS = "select{font:inherit;color:inherit;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:9px 10px;min-height:44px;width:100%}.field{display:block;margin:12px 0 0}.field span{display:block;font-weight:600;margin-bottom:4px}.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:0 18px}.dev{display:flex;margin:2px 0}"
_JS = """
document.querySelector('#go').onclick=()=>{const picks={};for(const s of document.querySelectorAll('[data-role]'))picks[s.dataset.role]=s.type==='checkbox'?s.checked:s.value;
send({picks,price:document.querySelector('#price').value,devices:[...document.querySelectorAll('[data-device]:checked')].map(i=>i.dataset.device)})};
"""


def page(h: House, found: dict, now: dict, ideas: dict, prefs: dict) -> str:
    def box(role):
        title, kind = ROLES[role]
        chosen = now.get(role) or ideas.get(role)
        options = [f'<option value="">{t("Không có", "None")}</option>']
        rows = sorted((s for s in found[kind] if s["counts"] or s["id"] == chosen), key=lambda s: (s["id"] != chosen, not re.search(_WORDS[role][0], s["words"]), s["name"]))
        if chosen and chosen not in {s["id"] for s in rows}:
            options.append(f'<option value="{esc(chosen)}" selected>{esc(chosen)} ({t("đang dùng, không tìm thấy", "in use, not found")})</option>')
        options += [f'<option value="{esc(s["id"])}"{" selected" if s["id"] == chosen else ""}>{esc(s["name"])} · {esc(s["now"])}</option>' for s in rows]
        if kind == "energy" and found["power"]:
            both = role not in ("solar_energy",)
            make = []
            for s in sorted(found["power"], key=lambda s: (not re.search(_WORDS[role][0].replace("(?=.*(?:" + _DISCHARGE + "))", "").replace("(?=.*(?:" + _CHARGE + "))", ""), s["words"]), s["name"]))[:30]:
                sides = (("plus", t(" khi số dương", " while above zero")), ("minus", t(" khi số âm", " while below zero"))) if both else (("plus", ""),)
                make += [f'<option value="make:{side}:{esc(s["id"])}">{t("Tính từ", "Calculate from")} {esc(s["name"])}{text} · {esc(s["now"])}</option>' for side, text in sides]
            options.append(f'<optgroup label="{t("Chưa có bộ đếm kWh: tạo mới từ công suất", "No kWh counter: make one from power")}">{"".join(make)}</optgroup>')
        tag = f' <span class="tag info" style="display:inline">{t("gợi ý", "suggested")}</span>' if chosen and not now.get(role) else ""
        return f'<label class="field"><span>{esc(t(*title))}{tag}</span><select data-role="{role}">{"".join(options)}</select></label>'

    def flip(kind, text):
        on = "stat_rate_inverted" in ((_first(prefs, kind) or {}).get("power_config") or {})
        return f'<p><label><input type="checkbox" data-role="{kind}_inverted"{" checked" if on else ""}> {esc(text)}</label></p>'

    parts = [f"<main><h1>{t('Nối thẻ năng lượng', 'Connect the energy cards')}</h1><p>{t('Xem từng ô, đổi nếu chưa đúng rồi bấm Lưu. Ô không có thiết bị thì để “Không có”. Lùi lại được.', 'Look at each box, change what is wrong, then press Save. Leave “None” where you have no device. This can be undone.')}</p>"]
    notes = {
        "grid": flip("grid", t("Công suất lưới bị ngược: số dương là đang bán điện", "Grid power is the other way round: above zero means returning")),
        "battery": flip("battery", t("Công suất pin bị ngược: số dương là đang nạp", "Battery power is the other way round: above zero means charging")),
    }
    for kind, title, roles in GROUPS:
        parts.append(f'<section class="card"><h3>{esc(t(*title))}</h3><div class="grid2">{"".join(map(box, roles))}</div>{notes.get(kind, "")}</section>')
    price = (_first(prefs, "grid") or {}).get("number_energy_price")
    unit = h.config.get("currency") or ""
    parts.append(f'<section class="card"><h3>{t("Giá điện", "Price")}</h3><label class="field"><span>{t("Một giá cho mỗi kWh", "One price per kWh")} ({esc(unit)})</span><input id="price" inputmode="decimal" value="{esc(price)}"></label><p class="soft">{t("Để trống cũng được. Giá bậc thang EVN chọn trong mục Cấu hình của màn Lumio.", "May stay empty.")}</p></section>')
    have = {d["stat_consumption"] for d in prefs["device_consumption"]}
    taken = set(now.values()) | set(ideas.values())
    rest = [s for s in found["energy"] if s["counts"] and s["id"] not in taken and not re.search(rf"{_SOLAR}|{_BATTERY}|{_GRID}|{_OUT}", s["words"])]
    if rest:
        rows = "".join(f'<label class="dev"><input type="checkbox" data-device="{esc(s["id"])}"{" checked disabled" if s["id"] in have else ""}> {esc(s["name"])} · {esc(s["now"])}</label>' for s in rest[:40])
        parts.append(f'<section class="card"><h3>{t("Từng thiết bị dùng điện", "Single devices")}</h3><p class="soft">{t("Chọn thiết bị muốn xem riêng trong bảng Năng lượng.", "Choose the devices to see on their own.")}</p>{rows}</section>')
    parts.append(f'</main><footer><div class="row"><span id="say" role="alert" class="critical"></span><button type="button" class="main" id="go">{t("Lưu", "Save")}</button></div></footer>')
    return shell(t("Nối thẻ năng lượng", "Connect the energy cards"), "".join(parts), _JS, _CSS)


def job(job) -> None:
    ha = running()
    h = House(ha)
    prefs = settings(ha)
    found, now = sensors(h), current(prefs)
    if not found["energy"] and not found["power"]:
        raise Problem("no_sensors", t("Chưa có cảm biến điện nào. Cần thêm biến tần, đồng hồ điện hoặc ổ cắm đo điện vào Home Assistant trước.", "There is no energy sensor yet. Add the inverter, a meter or a measuring plug to Home Assistant first."))
    ideas = {} if now else guess(found)
    if now:
        ideas = {r: s for r, s in guess(found).items() if r.endswith(("_power", "_soc")) and r not in now and any(k.startswith(r.split("_")[0]) for k in now)}
    ha.close()

    def answer(data):
        choice = read_answer({**data, "now": now}, found)
        return message(t("Đã nhận. Đang nối bảng Năng lượng, bạn có thể đóng trang này.", "Got it. Connecting the Energy dashboard, you can close this page."), good=True), choice

    choice = Page(lambda _: page(h, found, now, ideas, prefs), answer).run(job, t("Đã mở trang nối thẻ năng lượng. Hãy xem từng ô rồi bấm Lưu.", "The energy page is open. Look at each box, then press Save."), sketch=True)
    if not choice:
        return
    result = apply(ha, choice, job)
    note("energy", **result)
    ha.close()
    job.set(state="done", result=result, say=t("Đã nối bảng Năng lượng. Số kWh hiện dần sau 1 tới 2 giờ; thẻ năng lượng Lumio tự lấy theo bảng này.", "The Energy dashboard is connected. kWh appear within 1 to 2 hours; the Lumio energy card follows this dashboard."))


def status(h: House) -> dict:
    """What the agent needs to answer a question about the energy cards."""
    prefs = settings(h.ha)
    found = sensors(h)
    return {
        "connected": current(prefs), "devices": [d["stat_consumption"] for d in prefs["device_consumption"]], "suggested": guess(found),
        "lumio_inverters": {h.device_name(device): boxes for device, boxes in lumio_inverters(found).items()},
        "sensors": {kind: [{k: s[k] for k in ("id", "name", "now", "counts")} for s in rows[:40]] for kind, rows in found.items()}, "week_kwh": _usage(h, prefs),
    }
