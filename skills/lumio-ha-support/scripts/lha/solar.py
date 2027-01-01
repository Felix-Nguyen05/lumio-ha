"""The Solar tile a customer arranges (style "custom", app 1.2.1): what it shows, what it lacks, and a new arrangement after the customer agreed.

The arrangement is in the id of the tile, `energy_solar@custom.soc-volt-amp`: the first number is the large one. With the
picture of a house one more code says how it looks, `energy_solar@custom.house-home-grid-soc-xc1h2`."""

from __future__ import annotations

import base64
import re

from .core import HA, Problem, hide, load, note, running, t
from .energy import _BATTERY, _CSS as _FIELDS, _rate, plain_words, settings
from .fixes import remember
from .house import LUMIO, House, panel_page, version
from .pages import esc, message, shell
from .update import SKILL
from .web import Page

FORM, CUSTOM = "energy_solar", "energy_solar@custom"
# code -> (name on the panel, the sensor it needs). Codes are saved on boards and never change.
PARTS = {
    "soc": (("Pin còn", "Battery left"), ("% của pin lưu trữ", "the % of the storage battery")),
    "volt": (("Điện áp pin", "Battery voltage"), ("điện áp của pin (V)", "the battery voltage (V)")),
    "amp": (("Dòng pin", "Battery current"), ("dòng điện của pin (A), hoặc đủ công suất và điện áp pin", "the battery current (A), or both its power and voltage")),
    "bat": (("Công suất pin", "Battery power"), ("công suất của mọi pin lưu trữ (W)", "the power of every storage battery (W)")),
    "sun": (("Mặt trời", "Solar"), ("công suất mặt trời (W)", "solar power (W)")),
    "home": (("Nhà dùng", "Home uses"), ("công suất của cả mặt trời, lưới và pin (W)", "the power of solar, grid and battery (W)")),
    "grid": (("Lưới điện", "Grid"), ("công suất lưới (W)", "grid power (W)")),
    "flow": (("Sơ đồ dòng điện", "Power flow"), ("công suất của ít nhất hai phần trong mặt trời, lưới, pin", "the power of at least two of solar, grid and battery")),
    "house": (("Ngôi nhà", "House"), ("nguồn mặt trời trong bảng Năng lượng", "a solar source in the Energy dashboard")),
    "made": (("Nắng hôm nay", "Solar today"), ("điện năng mặt trời (kWh)", "solar energy (kWh)")),
    "used": (("Dùng hôm nay", "Used today"), ("điện năng (kWh) của mọi phần đã khai", "the energy (kWh) of every part")),
    "buy": (("Mua hôm nay", "Bought today"), ("điện năng mua (kWh)", "energy bought (kWh)")),
    "sell": (("Bán hôm nay", "Sold today"), ("điện năng bán (kWh)", "energy sold (kWh)")),
    "chg": (("Sạc hôm nay", "Charged today"), ("điện năng sạc vào pin (kWh)", "energy into the battery (kWh)")),
    "dis": (("Xả hôm nay", "Discharged today"), ("điện năng pin xả ra (kWh)", "energy out of the battery (kWh)")),
    "self": (("Nhà tự lo", "Self-powered"), ("điện năng mặt trời, điện mua và các phần khác (kWh)", "solar energy, energy bought and the other parts (kWh)")),
}
READY = {  # the ready-made tiles of the panel, by the button that gives them
    "battery": (("Pin", "Battery"), "soc volt amp bat chg dis home sun grid"),
    "flow": (("Dòng điện", "Flow"), "flow soc volt amp made used buy sell self"),
    "sun": (("Mặt trời", "Solar"), "sun made home grid self used sell buy soc"),
    "house": (("Ngôi nhà", "House"), "house home grid soc"),
}
LARGE = ("flow", "house")  # pictures: only one, only as the large one, from 2×2
AUTO = "sun soc bat volt amp home grid made used self buy sell chg dis"
UNITS = {"volt": ("V", "mV"), "amp": ("A", "mA")}
ROOM = {"one": 1, "tall": 3, "half": 5, "square": 7, "wide": 9}  # how many numbers fit, the large one counted
HOUSES = {  # in the order of the panel, which only grows at its end: the place is the number in the id
    "nha-pho-3-tang": ("Nhà phố 3 tầng", "3-storey townhouse"),
    "biet-thu-mai-bang": ("Biệt thự mái bằng", "Modern villa"),
    "nha-mai-doc": ("Nhà mái dốc", "Sloped-roof house"),
    "nha-mot-tang": ("Nhà một tầng", "Single-storey house"),
    "can-ho": ("Căn hộ", "Apartment"),
    "nha-cua-hang": ("Nhà có cửa hàng", "Shophouse"),
    "nha-container": ("Nhà container", "Container house"),
    "nha-pho-2-tang": ("Nhà phố 2 tầng", "2-storey townhouse"),
}
NO_CAR, ONE_ROOF = ("can-ho",), ("can-ho", "nha-container", "nha-pho-2-tang")  # no place for it in the picture
_OWN, _SHOWN, _HIDDEN = ("Theo nhà bạn", "As in your home"), ("Hiện", "Shown"), ("Ẩn", "Hidden")
_BUILT, _BY_POWER = ("Màu gốc", "As built"), ("Theo công suất", "By power")
_LINE_COLORS = {"usual": ("Màu chuẩn", "Usual color"), "yellow": ("Vàng", "Yellow"), "orange": ("Cam", "Orange"), "red": ("Đỏ", "Red"), "purple": ("Tím", "Purple"), "blue": ("Xanh dương", "Blue"), "green": ("Xanh lá", "Green"), "white": ("Trắng", "White")}
LOOK = {  # what can be chosen for the house: letter in the id, name, then every choice by its number; 0 is the usual and not written
    "type": ("h", ("Kiểu nhà", "House type"), HOUSES),
    "panels": ("p", ("Tấm pin", "Solar panels"), {"own": _OWN, "one": ("Một dàn", "One array"), "two": ("Hai dàn", "Two arrays"), "hidden": _HIDDEN}),
    "battery": ("b", ("Tủ pin", "Battery box"), {"own": _OWN, "shown": _SHOWN, "hidden": _HIDDEN}),
    "grid": ("g", ("Cột điện", "Power pole"), {"own": _OWN, "shown": _SHOWN, "hidden": _HIDDEN}),
    "car": ("c", ("Xe điện", "Electric car"), {"hidden": _HIDDEN, "shown": _SHOWN}),
    "time": ("t", ("Ngày đêm", "Day and night"), {"sun": ("Theo mặt trời", "With the sun"), "day": ("Luôn ban ngày", "Always day"), "night": ("Luôn ban đêm", "Always night")}),
    "tone": ("m", ("Tông màu", "Tone"), {"natural": ("Tự nhiên", "Natural"), "warm": ("Ấm", "Warm"), "cool": ("Mát", "Cool"), "grey": ("Đen trắng", "Black and white")}),
    "lines": ("l", ("Đường điện", "Power lines"), {"shown": _SHOWN, "hidden": _HIDDEN}),
    "walls": ("w", ("Màu tường", "Walls"), {"built": _BUILT, "white": ("Trắng", "White"), "cream": ("Kem", "Cream"), "yellow": ("Vàng", "Yellow"), "terracotta": ("Cam đất", "Terracotta"), "green": ("Xanh lá nhạt", "Light green"), "blue": ("Xanh dương nhạt", "Light blue"), "grey": ("Xám", "Grey")}),
    "roof": ("r", ("Màu mái", "Roof"), {"built": _BUILT, "red": ("Đỏ ngói", "Tile red"), "terracotta": ("Cam đất", "Terracotta"), "brown": ("Nâu", "Brown"), "green": ("Xanh lá", "Green"), "blue": ("Xanh dương", "Blue"), "silver": ("Xám sáng", "Light grey"), "charcoal": ("Than", "Charcoal")}),
    "flow": ("a", ("Kiểu chạy", "Motion"), {"lights": ("Tia sáng", "Light trails"), "dots": ("Hạt tròn", "Dots"), "arrows": ("Mũi tên", "Arrows"), "dashes": ("Nét chạy", "Running dashes"), "still": ("Đứng yên", "Still")}),
    "speed": ("v", ("Tốc độ", "Speed"), {"power": _BY_POWER, "slow": ("Chậm", "Slow"), "medium": ("Vừa", "Medium"), "fast": ("Nhanh", "Fast")}),
    "stroke": ("k", ("Kiểu nét", "Line style"), {"glow": ("Phát sáng", "Glowing"), "plain": ("Nét trơn", "Plain"), "dashed": ("Nét đứt", "Dashed")}),
    "thickness": ("d", ("Độ dày", "Thickness"), {"power": _BY_POWER, "thin": ("Mảnh", "Thin"), "medium": ("Vừa", "Medium"), "thick": ("Dày", "Thick")}),
    "icons": ("i", ("Biểu tượng", "Icons"), {"shown": _SHOWN, "hidden": _HIDDEN}),
    "solar_color": ("y", ("Đường mặt trời", "Solar line"), _LINE_COLORS),
    "grid_color": ("e", ("Đường lưới", "Grid line"), _LINE_COLORS),
    "battery_color": ("q", ("Đường pin", "Battery line"), _LINE_COLORS),
}
LINES = ("lines", "flow", "speed", "stroke", "thickness", "icons", "solar_color", "grid_color", "battery_color")  # for the picture of the power flow too
NEEDS_APP = ("Kiểu Tự sắp cần ứng dụng Lumio Panel 1.2.1 trên màn. Hãy cập nhật màn trước.", "The style “Arrange it yourself” needs the Lumio Panel app 1.2.1 on the panel. Update the panel first.")


def name(code: str) -> str:
    return t(*PARTS[code][0]) if code in PARTS else code


def _is_look(code: str) -> bool:
    return bool(re.fullmatch(r"x([a-z][0-9]{1,3})+", code))


def codes(tile: str) -> list:
    """Every number of an arranged tile, those of a later app too; [] for another style."""
    _, _, parts = tile.partition(f"{CUSTOM}.")
    return list(dict.fromkeys(c for c in parts.split("-") if c and not _is_look(c)))


def look_of(tile: str) -> dict:
    """How the house of a tile looks, {letter: number}; what a later app wrote too."""
    _, _, house = tile.partition(f"{FORM}@house.")
    if house in HOUSES:
        return {"h": list(HOUSES).index(house)}
    code = next((c for c in tile.partition(f"{CUSTOM}.")[2].split("-") if _is_look(c)), "")
    return {letter: int(number) for letter, number in re.findall(r"([a-z])(\d+)", code)}


def look_code(look: dict) -> str:
    """For the id; "" when everything is as usual."""
    said = "".join(f"{letter}{number}" for letter, number in sorted(look.items()) if number)
    return said and f"x{said}"


def chosen_of(look: dict, item: str) -> str:
    """The choice by its name; a number of a later app is drawn as the usual."""
    letter, _, choices = LOOK[item]
    number = look.get(letter, 0)
    return list(choices)[number if number < len(choices) else 0]


def no_room(house: str, item: str, choice: str) -> bool:
    return (item, choice) == ("car", "shown") and house in NO_CAR or (item, choice) == ("panels", "two") and house in ONE_ROOF


def described(look: dict, flow: bool = False) -> list:
    """The house in words: its type, then what is not as usual. flow: the lines alone, of the other picture."""
    house = chosen_of(look, "type")
    out = [] if flow else [t(*HOUSES[house])]
    for item, (_, title, choices) in LOOK.items():
        choice = chosen_of(look, item)
        if (item in LINES or not flow and item != "type") and choice != next(iter(choices)):
            out.append(f"{t(*title)}: {t('Không có chỗ', 'No room here') if no_room(house, item, choice) else t(*choices[choice])}")
    return out


def with_look(look: dict, asked: dict) -> dict:
    """asked: {"type": "can-ho", "car": "shown"}."""
    out = dict(look)
    for item, choice in asked.items():
        if item not in LOOK or choice not in LOOK[item][2]:
            raise Problem("unknown_look", t(f"Hình không có mục {item}={choice}.", f"The picture has no {item}={choice}."), known={k: list(v[2]) for k, v in LOOK.items()})
        out[LOOK[item][0]] = list(LOOK[item][2]).index(choice)
    house = chosen_of(out, "type")
    for item, choice in asked.items():
        if no_room(house, item, choice):
            raise Problem("no_room", t(f"Hình {HOUSES[house][0]} không có chỗ cho: {LOOK[item][1][0]}, {LOOK[item][2][choice][0]}. Chọn kiểu nhà khác.", f"The picture of {HOUSES[house][1]} has no room for: {LOOK[item][1][1]}, {LOOK[item][2][choice][1]}. Choose another house."))
    return out


def shape(w: int, h: int, grid: dict | None) -> str:
    """The drawing a tile of this size gets, as the panel decides it."""
    if grid:
        w, h = (max(1, min(top, int(span * top / max(1, total) + 0.5))) for span, total, top in ((w, grid.get("cols") or 4, 4), (h, grid.get("rows") or 3, 3)))
    if h >= 2:
        return "wide" if w >= 3 else "square" if w == 2 else "tall"
    return "half" if w >= 2 else "one"


def fits(code: str, form: str) -> bool:
    return code not in LARGE or form in ("square", "wide")


def shown(wanted: list, have: set, form: str) -> list:
    """What the panel draws of it: numbers with a sensor, as many as fit."""
    out = []
    for code in wanted:
        if len(out) < ROOM[form] and code in have and fits(code, form) and (code not in LARGE or not out):
            out.append(code)
    return out


# ---- the sensors ----


class Sensors:
    """The form "Energy sensors" of a panel, read without saving it. One choice for the whole home."""

    def __init__(self, ha: HA, entry: str):
        self.ha, self.path = ha, "/api/config/config_entries/options/flow"
        step = ha.post(self.path, {"handler": entry})
        self.flow = step["flow_id"]
        try:
            if "energy_roles" not in (step.get("menu_options") or ()):
                raise Problem("no_energy_form", t("Màn này chưa có mục Cảm biến năng lượng. Hãy cập nhật ứng dụng trên màn và tiện ích Lumio.", "This panel has no “Energy sensors” page. Update its app and the Lumio integration."))
            step = self._next({"next_step_id": "energy_roles"})
            self.source = next(f.get("default") for f in step["data_schema"] if f["name"] == "source")
            if self.source == "manual":
                step = self._next({"source": "manual"})
            self._read(step)
        except BaseException:
            self.close()
            raise

    def _next(self, data: dict) -> dict:
        return self.ha.post(f"{self.path}/{self.flow}", data)

    def _read(self, step: dict) -> None:
        self.fields = {f["name"] for f in step["data_schema"]}
        said = ((f["name"], (f.get("description") or {}).get("suggested_value", f.get("default"))) for f in step["data_schema"])
        self.chosen = {k: v for k, v in said if k != "source" and v not in (None, "", [])}
        now = step.get("description_placeholders") or {}
        self.now = {kind: value for kind, key in (("volt", "volt_now"), ("amp", "amp_now")) if (value := now.get(key)) and value != "—"}

    def save(self, chosen: dict) -> None:
        """chosen: every field of the form; one left out is no longer chosen."""
        step = self._next({**chosen, **({"source": self.source} if self.source != "manual" else {})})
        if step.get("type") == "form":
            self.close()
            raise Problem("sensor_refused", t("Home Assistant không nhận cảm biến này. Điện áp cần đơn vị V hoặc mV, dòng điện cần A hoặc mA.", "Home Assistant refused this sensor. Voltage needs V or mV, current needs A or mA."))
        self.flow = None  # saving ends the form

    def close(self) -> None:
        if self.flow:
            try:
                self.ha._http("DELETE", f"{self.path}/{self.flow}")
            except (Problem, OSError):
                pass
            self.flow = None


def lines(prefs: dict, form: Sensors) -> dict:
    """Solar, grid and battery as the panels get them: the sensor of each number, None where there is none."""
    if form.source != "manual":
        of = {kind: [s for s in prefs["energy_sources"] if s["type"] == kind] for kind in ("solar", "grid", "battery")}
        return {
            "solar": [{"w": _rate(s), "kwh": s.get("stat_energy_from")} for s in of["solar"]],
            "grid": [{"w": _rate(s), "buy": s.get("stat_energy_from"), "sell": s.get("stat_energy_to")} for s in of["grid"]],
            "battery": [{"w": _rate(s), "soc": s.get("stat_soc"), "dis": s.get("stat_energy_from"), "chg": s.get("stat_energy_to")} for s in of["battery"]],
            "home": {},
        }
    own = form.chosen.get
    power, energy = ([v] if isinstance(v, str) else v or [] for v in (own("solar_power"), own("solar_energy")))
    solar = [{"w": power[i] if i < len(power) else None, "kwh": energy[i] if i < len(energy) else None} for i in range(max(len(power), len(energy)))]
    grid = {"w": own("grid_power"), "buy": own("grid_import"), "sell": own("grid_export")}
    battery = {"w": own("battery_power"), "soc": own("battery_soc"), "dis": own("battery_discharge"), "chg": own("battery_charge")}
    return {"solar": solar, "grid": [grid] if any(grid.values()) else [], "battery": [battery] if any(battery.values()) else [], "home": {"w": own("home_power"), "kwh": own("home_energy")}}


def available(line: dict, now: dict) -> set:
    """The numbers this home has a sensor for, by the rules of the panel."""
    solar, grid, battery = line["solar"], line["grid"], line["battery"]
    used = [x for x in (solar, grid, battery) if x]
    power = all(s["w"] for x in used for s in x)

    def every(rows, key):
        return bool(rows) and all(s[key] for s in rows)

    counted = bool(line["home"].get("kwh")) or ((len(used) > 1 or bool(grid)) and (not solar or every(solar, "kwh")) and (not grid or every(grid, "buy")) and (not battery or (every(battery, "chg") and every(battery, "dis"))))
    have = {
        "soc": any(s["soc"] for s in battery), "volt": bool(battery) and "volt" in now, "bat": every(battery, "w"),
        "amp": bool(battery) and ("amp" in now or ("volt" in now and every(battery, "w"))),
        "sun": any(s["w"] for s in solar), "grid": every(grid, "w"), "home": bool(line["home"].get("w")) or (power and (bool(grid) or len(used) > 1)),
        "flow": len(used) > 1 and power, "house": bool(solar), "made": any(s["kwh"] for s in solar), "used": counted,
        "buy": any(s["buy"] for s in grid), "sell": any(s["sell"] for s in grid), "chg": any(s["chg"] for s in battery), "dis": any(s["dis"] for s in battery),
    }
    have["self"] = bool(solar) and counted and have["buy"]
    return {code for code, there in have.items() if there}


_SETTING = r"limit|cut ?off|float|absorp|equal|\bmax\b|\bmin\b|set ?point|\bcell\b|nguong|gioi han|toi da|toi thieu|cai dat|ngat|tha noi|backup|grid|\bluoi\b|\bpv\b|load"


def meters(h: House, line: dict) -> dict:
    """Sensors that may be the voltage and the current of the battery, the likely ones first. The customer decides."""
    mine = {(h.entities.get(e) or {}).get("device_id") for s in line["battery"] for e in s.values() if e} - {None}
    found = {"volt": [], "amp": []}
    for entity, state in h.states.items():
        a = state["attributes"]
        kind = {"voltage": "volt", "current": "amp"}.get(a.get("device_class"))
        if not kind or not entity.startswith("sensor.") or a.get("unit_of_measurement") not in UNITS[kind]:
            continue
        words, same = plain_words(f"{h.name(entity)} {entity.split('.')[1]}"), (h.entities.get(entity) or {}).get("device_id") in mine
        battery = bool(re.search(_BATTERY, words))
        if (same or battery) and not re.search(_SETTING, words):
            found[kind].append((not (same and battery), not battery, len(words), {"id": entity, "name": h.name(entity), "now": f"{state['state']} {a['unit_of_measurement']}"}))
    return {kind: [row[3] for row in sorted(rows, key=lambda r: r[:3])[:8]] for kind, rows in found.items()}


# ---- the panels ----


def panels(h: House) -> list:
    """Paired panels that answer, with every Solar tile on their boards."""
    found = []
    for entity, state in h.states.items():
        a, row = state["attributes"], h.entities.get(entity) or {}
        if row.get("platform") != LUMIO or not entity.startswith("select.") or not {"blocks", "revision", "layout_version"} <= set(a):
            continue
        grids, tiles = a.get("grids") or {}, []
        for page, rows in (a.get("pages") or {}).items():
            for tile in rows or []:
                if tile["id"].split("@")[0] == FORM:
                    tiles.append({"page": page, "where": page_name(h, page), "id": tile["id"], "size": f"{tile['w']}×{tile['h']}", "shape": shape(tile["w"], tile["h"], grids.get(page))})
        found.append({"id": row["device_id"], "name": h.device_name(row["device_id"]), "entity": entity, "entry": row.get("config_entry_id"), "can": CUSTOM in (a.get("energy_tiles") or {}), "tiles": tiles})
    return found


def page_name(h: House, page: str) -> str:
    return t("Trang chủ", "Home") if page == "home" else (h.areas.get(page) or {}).get("name") or page


def _look(ha: HA, only: str | None = None) -> tuple:
    h = House(ha)
    boards = panels(h)
    if not boards:
        raise Problem("no_panel", t("Chưa thấy màn Lumio nào đang nối. Hãy kiểm màn đang bật và đã ghép.", "No connected Lumio panel was found. Check that it is on and paired."))
    if only:
        boards = [p for p in boards if plain_words(only) in plain_words(p["name"]) or only == p["id"]]
        if not boards:
            raise Problem("no_panel", t("Không có màn nào tên như vậy.", "No panel has such a name."))
    boards.sort(key=lambda p: not p["can"])
    form = Sensors(ha, boards[0]["entry"])
    form.close()
    line = lines(settings(ha), form)
    return h, boards, form, line, available(line, form.now)


def _by_hand(h: House, panel: dict) -> dict:
    """The link that opens the editor of this tile in Home Assistant (integration 0.9.0), for who likes to drag."""
    page = panel_page(h, panel["id"])
    able = page and panel["can"] and panel["tiles"] and version(h.installed(LUMIO)) >= (0, 9)
    return {"edit_in_home_assistant": f"{page}?card={FORM}"} if able else {}


def status(ha: HA, only: str | None = None) -> dict:
    """For the assistant: how the tiles are arranged, and why a number is missing."""
    h, boards, form, line, have = _look(ha, only)
    rows = []
    for p in boards:
        tiles = []
        for tile in p["tiles"]:
            own = codes(tile["id"])
            drawn = shown(own, have, tile["shape"]) or (shown(AUTO.split(), have, tile["shape"]) if tile["id"].startswith(CUSTOM) else [])
            tiles.append({
                "where": tile["where"], "size": tile["size"], "room": ROOM[tile["shape"]], "style": "custom" if tile["id"].startswith(CUSTOM) else tile["id"].partition("@")[2] or "minimal",
                "shows": [name(c) for c in drawn], "chosen_by": "customer" if own else "panel",
                **({"house": described(look_of(tile["id"]))} if "house" in drawn or tile["id"].startswith(f"{FORM}@house") else {"lines": described(look_of(tile["id"]), True)} if "flow" in drawn else {}),
                "waiting": [name(c) for c in own if c in have and c not in drawn], "no_sensor": [name(c) for c in own if c in PARTS and c not in have], "unknown": [c for c in own if c not in PARTS],
            })
        rows.append({"panel": p["name"], "can_arrange": p["can"], **({} if p["can"] else {"why": t(*NEEDS_APP)}), "tiles": tiles, **_by_hand(h, p)})
    return {
        "panels": rows, "sensors_from": "energy dashboard" if form.source != "manual" else "chosen by hand",
        "numbers": {code: {"name": name(code), **({"ready": True} if code in have else {"ready": False, "needs": t(*PARTS[code][1])})} for code in PARTS},
        "house_choices": {item: {"name": t(*title), "choices": {k: t(*v) for k, v in choices.items()}} for item, (_, title, choices) in LOOK.items()},
        "battery_reads": form.now, "battery_sensors": meters(h, line) if line["battery"] else {},
        "say": t("Số nào ready là sắp được. Màn đang đọc thẳng biến tần thì số lấy từ biến tần, không theo danh sách này.", "A number that is ready can be arranged. A panel that reads the inverter itself takes its numbers from there, not from this list."),
    }


def parse(text: str) -> list:
    """soc,volt,amp as the assistant gives it."""
    wanted = list(dict.fromkeys(c for c in re.split(r"[\s,;-]+", text.strip().lower()) if c))
    wrong = [c for c in wanted if c not in PARTS]
    if wrong or not wanted:
        raise Problem("unknown_number", t("Không có ô số: ", "No such number: ") + ", ".join(wrong or ["?"]), known=list(PARTS))
    pictures = [c for c in wanted if c in LARGE]
    if len(pictures) > 1:
        raise Problem("one_picture", t("Một thẻ chỉ có một hình lớn: hoặc ngôi nhà, hoặc sơ đồ dòng điện.", "A tile has one large picture: the house or the power flow."))
    return pictures + [c for c in wanted if c not in LARGE]


def parse_look(text: str) -> dict:
    """type=can-ho,car=shown as the assistant gives it; with_look checks the words."""
    pairs = [x.partition("=") for x in re.split(r"[\s,;]+", text.strip().lower()) if x]
    return {item: choice for item, _, choice in pairs}


# ---- what the customer sees ----


_WATTS = {"W": 1, "kW": 1000, "MW": 1_000_000}


def _number(h: House, entity: str) -> float:
    """Power in W, the rest as it is. ValueError: no number right now."""
    state = h.states.get(entity) or {"state": "", "attributes": {}}
    return float(state["state"]) * _WATTS.get(state["attributes"].get("unit_of_measurement"), 1)


def _says(h: House, code: str, line: dict, now: dict) -> str:
    """The reading right now; … for what only the panel works out."""
    if code in ("volt", "amp"):
        found = re.findall(r"-?\d+(?:[.,]\d+)?\s*m?[VA]\b", now.get(code, ""))
        return found[0].lstrip("-").replace(".", t(",", ".")) if len(found) == 1 else "… " + ("V" if code == "volt" else "A")
    if code == "self":
        return "… %"
    where = {"bat": "battery", "sun": "solar", "grid": "grid"}.get(code)
    if code not in ("soc", "home") and not where:
        return "… kWh"
    try:
        if code == "soc":
            levels = [_number(h, s["soc"]) for s in line["battery"] if s["soc"]]
            return f"{levels[0]:.0f} %" if len(levels) == 1 else "… %"
        rows = line[where] if where else [s for kind in ("solar", "grid", "battery") for s in line[kind]]
        value = abs(sum(_number(h, s["w"]) for s in rows if s["w"]))
    except ValueError:
        return "… W"
    return f"{value:.0f} W" if value < 1000 else f"{value / 1000:.1f}".replace(".", t(",", ".")) + " kW"


_CSS = _FIELDS + (
    ".tile{display:flex;flex-direction:column;gap:8px;background:#14171d;color:#fff;border-radius:18px;padding:12px;max-width:330px;min-height:150px}.tile.half,.tile.wide{flex-direction:row}"
    ".big{flex:1.1;display:flex;flex-direction:column;justify-content:center;padding:6px 8px;min-width:0}.big b{font-size:30px;line-height:1.15}.small{flex:1;display:grid;grid-template-columns:repeat(auto-fit,minmax(78px,1fr));gap:6px;min-width:0}"
    ".small div{background:#262a33;border-radius:10px;padding:6px 8px;min-width:0}.tile span{display:block;font-size:12px;color:#b9c0cc;overflow-wrap:anywhere}.small b{font-size:15px;white-space:nowrap}"
    ".ideas{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:12px}.ideas label{display:block;cursor:pointer}.ideas .card{margin:0;height:100%}.ideas input:checked~.card{outline:3px solid var(--act)}.ideas input{position:absolute;opacity:0}.ideas input:focus-visible~.card{outline:3px dashed var(--act)}"
    "[hidden]{display:none!important}.big img{display:block;width:100%;max-width:200px;height:auto;margin-top:4px}"
    ".homes{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin-top:10px}.homes label{display:block;cursor:pointer;text-align:center;font-size:14px}.homes input{position:absolute;opacity:0}"
    ".homes img{display:block;width:100%;height:auto;background:#14171d;border-radius:12px;margin-bottom:4px}.homes input:checked~img{outline:3px solid var(--act)}.homes input:focus-visible~img{outline:3px dashed var(--act)}"
)
_JS = """
const $=q=>document.querySelector(q),all=q=>[...document.querySelectorAll(q)],pick=()=>$('[name=idea]:checked'),home=$('#home');
const look=()=>{const out={type:$('[name=home]:checked').value};all('#home select').forEach(s=>out[s.dataset.item]=s.value);return out};
const draw=()=>{if(!home)return;const has=pick().dataset;home.hidden=!('house' in has||'flow' in has);all('#home .house').forEach(e=>e.hidden=!('house' in has));const now=$('[name=home]:checked');
all('.big img').forEach(i=>i.src=now.parentNode.querySelector('img').src);
for(const [item,choice,key] of [['car','shown','nocar'],['panels','two','oneroof']]){const s=$(`#home [data-item=${item}]`),o=s.querySelector(`[value=${choice}]`);
o.disabled=key in now.dataset;if(o.disabled&&o.selected)s.selectedIndex=0}};
all('input').forEach(i=>i.onchange=draw);draw();
$('#go').onclick=()=>send({agree:true,idea:pick().value,...(home&&!home.hidden?{look:look()}:{})});$('#no').onclick=()=>send({agree:false});
"""


def _picture(house: str) -> str:
    """The small picture of a house, inside the page."""
    return "data:image/webp;base64," + base64.b64encode((SKILL / f"assets/houses/{house}.webp").read_bytes()).decode()


def _house(look: dict) -> str:
    """What the customer can choose for the picture; of the power flow only its lines."""
    now = chosen_of(look, "type")
    homes = "".join(
        f'<label><input type="radio" name="home" value="{house}"{" checked" if house == now else ""}{" data-nocar" if house in NO_CAR else ""}{" data-oneroof" if house in ONE_ROOF else ""}>'
        f'<img src="{_picture(house)}" alt="" width="160" height="100">{esc(t(*title))}</label>'
        for house, title in HOUSES.items()
    )
    rows = "".join(
        f'<label class="field{"" if item in LINES else " house"}"><span>{esc(t(*title))}</span><select data-item="{item}">'
        + "".join(f'<option value="{k}"{" selected" if k == chosen_of(look, item) else ""}>{esc(t(*v))}</option>' for k, v in choices.items())
        + "</select></label>"
        for item, (_, title, choices) in LOOK.items()
        if item != "type"
    )
    return f"<section id='home' hidden><h2>{t('Hình trên thẻ', 'The picture')}</h2><p class='soft house'>{t('Ảnh nhỏ chỉ là mẫu. Trên màn, hình vẽ to và theo đúng các mục chọn dưới đây.', 'The small pictures are samples. The panel draws it large, with what you choose below.')}</p><div class='homes house'>{homes}</div><div class='card'><div class='grid2'>{rows}</div></div></section>"


def _sketch(h: House, parts: list, form: str, line: dict, now: dict, look: dict) -> str:
    def cell(code, tag):
        if code == "house":
            return f'<div{tag}><span>{esc(name(code))}</span><img src="{_picture(chosen_of(look, "type"))}" alt="" width="160" height="100"></div>'
        says = {"flow": "☀ ⇄ ▮ ⇄ ⌂"}.get(code) or _says(h, code, line, now)
        return f"<div{tag}><span>{esc(name(code))}</span><b>{esc(says)}</b></div>"

    small = "".join(cell(c, "") for c in parts[1:])
    return f'<div class="tile {form}">{cell(parts[0], " class=big")}{f"<div class=small>{small}</div>" if small else ""}</div>'


def ideas(wanted: list, have: set, tile: dict, look: dict) -> list:
    """What the page offers: the assistant's own first, then the ready-made ones this home can show. No two alike."""

    def same(drawn, house):
        return (*drawn, look_code(house) if set(LARGE) & set(drawn) else "")

    own = codes(tile["id"])
    rows, seen = [], {same(shown(own, have, tile["shape"]), look_of(tile["id"]))} if own else set()
    offers = [("own", t("Theo ý bạn", "As you asked"), wanted)] if wanted else []
    offers += [(key, t(f"Mẫu {title[0]}", f"Ready-made: {title[1]}"), parts.split()) for key, (title, parts) in READY.items() if parts.split()[0] in have and fits(parts.split()[0], tile["shape"])]
    for key, title, parts in offers:
        drawn = shown(parts, have, tile["shape"])
        if drawn and same(drawn, look) not in seen:
            seen.add(same(drawn, look))
            # a number the customer asked for stays in the id while it waits for room or a sensor; of a ready-made tile only what shows
            rows.append({"id": key, "title": title, "drawn": drawn, "keep": parts if key == "own" else drawn, "waits": [c for c in parts if c not in drawn] if key == "own" else []})
    return rows


def page(h: House, panel: dict, tile: dict, rows: list, line: dict, now: dict, have: set, chosen: dict, look: dict) -> str:
    old = shown(codes(tile["id"]), have, tile["shape"])
    head = t("Sắp lại thẻ Điện mặt trời", "Arrange the Solar tile")
    parts = [f"<main><h1>{head}</h1><p>{esc(panel['name'])} · {esc(tile['where'])} · {t('cỡ thẻ', 'size')} {esc(tile['size'])}. {t('Chọn một cách rồi bấm Đồng ý. Trên màn vẫn kéo thả tiếp được, và lùi lại được. Chỗ ghi … là số màn tự tính.', 'Choose one and press Agree. You can still drag the numbers on the panel, and this can be undone. The panel works out a number shown as … here.')}</p>"]
    if old:
        parts.append(f"<h2>{t('Đang là', 'Now')}</h2>{_sketch(h, old, tile['shape'], line, now, look_of(tile['id']))}")
    elif not tile["id"].startswith(CUSTOM):
        parts.append(f"<p>{t('Thẻ đang dùng kiểu hiển thị khác. Kiểu đó sẽ đổi sang Tự sắp.', 'The tile uses another style now. It changes to the style you arrange yourself.')}</p>")
    parts.append(f"<h2>{t('Đổi thành', 'Change to')}</h2><div class='ideas'>")
    for i, row in enumerate(rows):
        waits = f'<p class="soft">{t("Chưa hiện được", "Not shown yet")}: {esc(", ".join(name(c) + (t(" (thiếu cảm biến)", " (no sensor)") if c not in have else t(" (chờ thẻ to hơn)", " (needs a larger tile)")) for c in row["waits"]))}</p>' if row["waits"] else ""
        parts.append(f'<label><input type="radio" name="idea" value="{esc(row["id"])}"{" checked" if not i else ""}{" data-house" if "house" in row["drawn"] else " data-flow" if "flow" in row["drawn"] else ""}><div class="card"><h3>{esc(row["title"])}</h3><div style="margin-top:10px">{_sketch(h, row["drawn"], tile["shape"], line, now, look)}</div>{waits}</div></label>')
    parts.append("</div>")
    if any(set(LARGE) & set(row["drawn"]) for row in rows):
        parts.append(_house(look))
    if chosen:
        items = "".join(f"<li>{esc(t('Điện áp pin', 'Battery voltage') if k == 'battery_voltage' else t('Dòng pin', 'Battery current'))}: {esc(h.name(v))} · {esc(h.states[v]['state'])} {esc(h.states[v]['attributes'].get('unit_of_measurement'))}</li>" for k, v in chosen.items())
        parts.append(f"<h2>{t('Cảm biến sẽ dùng', 'Sensors to use')}</h2><section class='card'><ul>{items}</ul><p class='soft'>{t('Dùng chung cho mọi màn Lumio trong nhà.', 'For every Lumio panel in the home.')}</p></section>")
    parts.append(f'</main><footer><div class="row"><span id="say" role="alert" class="critical"></span><span class="row"><button type="button" id="no">{t("Từ chối", "Decline")}</button><button type="button" class="main" id="go">{t("Đồng ý, đổi thẻ này", "Agree, change this tile")}</button></span></div></footer>')
    return shell(head, "".join(parts), _JS, _CSS)


# ---- do it ----


def _write(ha: HA, panel: dict, page: str, old: str, new: str) -> None:
    """Swap the id of one tile. Everything else of the board stays as it is right now."""
    a = ha.get(f"/api/states/{panel['entity']}")["attributes"]
    tiles = (a.get("pages") or {}).get(page) or []
    if old not in {x["id"] for x in tiles}:
        raise Problem("tile_gone", t("Thẻ này vừa bị đổi hoặc gỡ trên màn. Hãy làm lại.", "This tile was just changed or removed on the panel. Start again."))
    if new != old and new in {x["id"] for x in tiles}:
        raise Problem("twice", t("Trang này đã có một thẻ sắp y như vậy.", "This page already has a tile arranged like that."))
    version = 3 if a.get("grids") and a["layout_version"] >= 3 else 2
    ha.call("lumio_panel.set_layout", {"device_id": panel["id"], "layout": {"version": version, "revision": a["revision"], "pages": {page: [{**x, "id": new} if x["id"] == old else x for x in tiles]}}})


def apply(ha: HA, panel: dict, tile: dict, new: str, chosen: dict) -> None:
    undo = {"panel": {k: panel[k] for k in ("id", "entity", "entry")}, "page": tile["page"], "old": tile["id"], "new": new, "sensors": None}
    try:
        if chosen:
            form = Sensors(ha, panel["entry"])
            before = dict(form.chosen)
            form.save({**before, **chosen})
            undo["sensors"] = before
        if new != tile["id"]:
            _write(ha, panel, tile["page"], tile["id"], new)
        else:
            undo["new"] = None
    except Problem:
        if undo["sensors"] is not None:  # all or nothing
            Sensors(ha, panel["entry"]).save(undo["sensors"])
        raise
    remember("solar", t("thẻ Điện mặt trời", "the Solar tile"), undo)


def take_back(ha: HA, data: dict) -> None:
    if data["new"]:
        _write(ha, data["panel"], data["page"], data["new"], data["old"])
    if data["sensors"] is not None:
        Sensors(ha, data["panel"]["entry"]).save(data["sensors"])


def job(job) -> None:
    ha, ask = running(), load("solar-ask.json") or {}
    h, boards, form, line, have = _look(ha, ask.get("panel"))
    able = [p for p in boards if p["can"]]
    if not able:
        raise Problem("app_too_old", t(*NEEDS_APP))
    places = [(p, tile) for p in able for tile in p["tiles"]]
    if not places:
        raise Problem("no_tile", t("Màn chưa có thẻ Điện mặt trời. Trên màn: giữ một thẻ bất kỳ, bấm Thêm thẻ, chọn Điện mặt trời, rồi làm lại.", "There is no Solar tile on the panel yet. On the panel: hold any tile, choose Add tile, then Solar, and start again."))
    if ask.get("where"):  # a page that is not there: the question below lists the real ones
        places = [(p, tile) for p, tile in places if plain_words(ask["where"]) in plain_words(tile["where"])] or places
    if len(places) != 1:
        raise Problem("which_tile", t("Có nhiều thẻ Điện mặt trời, hãy hỏi khách muốn sắp thẻ nào.", "There are several Solar tiles; ask the customer which one."), places=[{"panel": p["name"], "where": tile["where"]} for p, tile in places])
    panel, tile = places[0]
    chosen = {}
    for key, kind in (("battery_voltage", "volt"), ("battery_current", "amp")):
        if ask.get(kind):
            unit = (h.states.get(ask[kind]) or {"attributes": {}})["attributes"].get("unit_of_measurement")
            if key not in form.fields or unit not in UNITS[kind]:
                raise Problem("unknown_sensor", t(f"Không dùng được cảm biến {ask[kind]}. Xem battery_sensors trong solar --status.", f"{ask[kind]} cannot be used. See battery_sensors in solar --status."))
            chosen[key] = ask[kind]
            form.now[kind] = f"{h.states[ask[kind]]['state']} {unit}"
    have = available(line, form.now)
    before = look_of(tile["id"])
    look, wanted = with_look(before, ask.get("look") or {}), ask.get("parts") or []
    if ask.get("look") and not wanted:
        own = codes(tile["id"])
        keeps = "house" in own or "flow" in own and set(ask["look"]) <= set(LINES)
        wanted = [c for c in own if c in PARTS] if keeps else READY["house"][1].split()
    if wanted and not fits(wanted[0], tile["shape"]):
        raise Problem("tile_too_small", t(f"{PARTS[wanted[0]][0][0]} cần thẻ từ 2 × 2, thẻ này đang {tile['size']}. Nhờ khách phóng to thẻ trên màn rồi làm lại.", f"{PARTS[wanted[0]][0][1]} needs a tile of 2 × 2 or more, this one is {tile['size']}. Ask the customer to enlarge it on the panel, then start again."))
    rows = ideas(wanted, have, tile, look)
    if not rows and chosen and tile["id"].startswith(CUSTOM):  # only the sensors change
        drawn = shown(codes(tile["id"]), have, tile["shape"]) or shown(AUTO.split(), have, tile["shape"])
        rows = [{"id": "same", "title": t("Giữ cách sắp", "Keep the arrangement"), "drawn": drawn, "keep": None, "waits": []}] if drawn else []
    if not rows:
        raise Problem("nothing_to_arrange", t("Nhà chưa có cảm biến cho các ô này, hoặc thẻ đang sắp đúng như vậy. Xem solar --status.", "The home has no sensor for these numbers, or the tile is arranged like this already. See solar --status."))
    ha.close()

    def answer(data):
        if data.get("agree") is not True:
            return message(t("Đã nhận. Thẻ giữ nguyên.", "Got it. The tile stays as it is.")), {"agree": False}
        row = next((r for r in rows if r["id"] == data["idea"]), None)
        if not row:
            raise Problem("unknown_idea", t("Lựa chọn này không còn. Hãy mở lại trang.", "That choice is gone. Open the page again."))
        said = {k: v for k, v in (data.get("look") or {}).items() if k not in LOOK or v != chosen_of(look, k)}
        if "house" not in row["drawn"]:
            said = {k: v for k, v in said.items() if k in LINES and "flow" in row["drawn"]}
        house = with_look(look, said)
        return message(t("Đã nhận. Đang đổi thẻ trên màn.", "Got it. The tile on the panel is being changed."), good=True), {"agree": True, **row, "look": house}

    said = Page(lambda _: page(h, panel, tile, rows, line, form.now, have, chosen, look), answer).run(job, t("Đã mở bản phác thảo thẻ Điện mặt trời. Hãy chọn rồi bấm Đồng ý hoặc Từ chối.", "The sketch of the Solar tile is open. Choose, then press Agree or Decline."), sketch=True)
    if not said:
        return
    if not said["agree"]:
        job.set(state="done", result={"changed": False}, say=t("Khách đã từ chối. Thẻ giữ nguyên.", "The customer declined. The tile stays as it is."))
        return
    later = [c for c in codes(tile["id"]) if c not in PARTS]  # of a later app: never drop them
    keep = [c for c in codes(tile["id"]) if c in PARTS] if said["keep"] is None else said["keep"]
    same = said["keep"] is None and said["look"] == before
    new = tile["id"] if same else f"{CUSTOM}.{'-'.join(filter(None, [*keep, *later, look_code(said['look'])]))}"
    job.step(t("Đổi thẻ trên màn ", "Changing the tile on ") + panel["name"])
    ha = running()
    try:
        apply(ha, panel, tile, new, chosen)
    except Problem as err:
        if err.code.startswith("http_") or err.code == "home_assistant_error":
            raise Problem("panel_refused", t("Màn không nhận. Kiểm màn đang bật, không ai đang sửa màn hình, rồi thử lại: ", "The panel refused. Check that it is on and nobody is editing it, then try again: ") + hide(err.text)[:200]) from err
        raise
    finally:
        ha.close()
    note("solar", panel=panel["name"], numbers=said["drawn"], sensors=len(chosen))
    job.set(state="done", result={"changed": True, "shows": [name(c) for c in said["drawn"]], **({"house": described(said["look"])} if "house" in said["drawn"] else {"lines": described(said["look"], True)} if "flow" in said["drawn"] else {})}, say=t("Đã đổi thẻ. Nhìn lên màn xem vừa ý chưa; muốn lùi lại thì nói.", "The tile is changed. Look at the panel; say so to take it back."))
