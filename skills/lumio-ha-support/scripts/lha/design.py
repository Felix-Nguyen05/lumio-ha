"""Ideas for the dashboard, room by room: sketched first, made only after the customer chose."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from .core import HA, Problem, load, note, running, save, t
from .fixes import remember
from .house import LUMIO, House, of_panel
from .pages import esc, message, shell
from .rooms import KINDS, SENSES, about, habits, kind_of, kind_of_room
from .web import Page

_ICONS = json.loads((Path(__file__).parent / "icons.json").read_text(encoding="utf-8"))
_MANY = {"light": 5, "cover": 3, "camera": 2, "plug": 4}  # cards of one kind in one group, others 2
_LEAVING = ("moon-waning-crescent", "exit-run", "broom", "movie-open")  # moments when the lights go off
BASE, TITLE = "lumio-nha", ("Nhà của tôi", "My home")


def icon(name: str) -> str:
    return f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{_ICONS.get(name) or _ICONS["devices"]}"/></svg>'


# ---- the home ----


def home(h: House) -> list:
    """Every room with what can be shown there."""
    rooms = {}
    for entity, state in h.states.items():
        row, a = h.entities.get(entity) or {}, state["attributes"]
        area = h.area_of(entity)
        if not area or area not in h.areas or row.get("hidden_by") or row.get("entity_category") or of_panel(row):
            continue
        name = h.name(entity)
        domain, shape = entity.split(".")[0], a.get("device_class")
        room = rooms.setdefault(area, {"id": area, "name": h.areas[area]["name"], "have": {}, "senses": {}})
        if domain == "sensor":
            if shape in SENSES and shape not in room["senses"]:
                room["senses"][shape] = {"entity": entity, "text": f"{state['state']} {a.get('unit_of_measurement') or ''}".strip()}
            continue
        kind = kind_of(entity, a, name)
        if kind:
            short = re.sub(rf"\s*[·\-:]?\s*{re.escape(room['name'])}\s*", " ", name, flags=re.I).strip() or name
            room["have"].setdefault(kind, []).append({"entity": entity, "name": short[0].upper() + short[1:], "kind": kind, "state": state["state"], "a": a})
    for room in rooms.values():
        room["kind"] = kind_of_room(room["name"])
    return sorted((r for r in rooms.values() if r["have"]), key=lambda r: -sum(map(len, r["have"].values())))


def _cards(room: dict, kinds, used: set) -> list:
    rows = []
    for kind in kinds:
        for device in [d for d in room["have"].get(kind, []) if d["entity"] not in used][: _MANY.get(kind, 2)]:
            rows.append({"entity": device["entity"], "big": kind == "camera"})
            used.add(device["entity"])
    return rows


def ideas(room: dict) -> list:
    """Up to three ways to lay this room out. The same shape is what an assistant may hand in."""
    moments = about(room["kind"])[2]
    lights = room["have"].get("light", [])
    off = [{"button": "lights_off"}] if len(lights) > 1 else []
    # 1. by moment: the same lamp may be needed at two of them
    shown, groups = set(), []
    for title, mark, kinds in moments:
        cards = (off if "light" in kinds and mark in _LEAVING else []) + _cards(room, kinds, set())[:5]
        if cards and cards not in [g["cards"] for g in groups]:
            groups.append({"title": t(*title), "icon": mark, "cards": cards})
            shown |= {c.get("entity") for c in cards}
    rest = _cards(room, KINDS, shown)
    if rest and groups:
        groups.append({"title": t("Còn lại", "The rest"), "icon": "devices", "cards": rest})
    found = [{"id": "moments", "name": t("Theo lúc dùng", "By moment"), "why": t("Xếp theo việc bạn làm trong phòng, cần gì có nấy.", "Grouped by what you do in the room."), "groups": groups}]
    # 2. few and big: one light, one of everything else, side by side
    order, groups = list(dict.fromkeys(k for _, _, kinds in moments for k in kinds)), {}
    for device in [room["have"][k][0] for k in order if room["have"].get(k)][:6]:
        group = KINDS[device["kind"]][2]
        row = groups.setdefault(group, {"title": t(*group), "icon": KINDS[device["kind"]][0], "cards": []})
        row["cards"] += (off if device["kind"] == "light" else []) + [{"entity": device["entity"], "big": bool(_features(device)) or device["kind"] == "camera"}]
    found.append({"id": "simple", "name": t("Ít nút, nút to", "Few and big"), "why": t("Chỉ thứ hay dùng nhất, chỉnh ngay trên thẻ. Hợp người lớn tuổi và trẻ em.", "Only what is used most, set right on the card. Good for children and older people."), "groups": list(groups.values())})
    # 3. everything by kind of device
    groups = {}
    for kind, (mark, _, group) in KINDS.items():
        cards = [{"entity": d["entity"], "big": kind == "camera"} for d in room["have"].get(kind, [])]
        if cards:
            groups.setdefault(group, {"title": t(*group), "icon": mark, "cards": []})["cards"] += cards
    full = list(groups.values())
    if off and full:
        full[0]["cards"] = full[0]["cards"] + off
    if room["senses"]:
        full.append({"title": t("Không khí", "Air"), "icon": "thermometer", "cards": [{"entity": s["entity"], "graph": True} for s in list(room["senses"].values())[:4]]})
    found.append({"id": "full", "name": t("Đủ mọi thứ", "Everything"), "why": t("Mọi thiết bị của phòng, xếp theo loại, kèm biểu đồ.", "Every device of the room by kind, with graphs."), "groups": full})
    seen, different = set(), []
    for idea in found:  # a small room gives the same cards three times
        key = json.dumps([[c.get("entity") or c.get("button") for c in g["cards"]] for g in idea["groups"]]) + str([c.get("big") for g in idea["groups"] for c in g["cards"]])
        if idea["groups"] and key not in seen:
            seen.add(key)
            different.append(idea)
    return different


def own_ideas(rooms: list, plan: dict) -> dict:
    """Ideas the assistant made with the customer, checked: real rooms, real devices."""
    found = {}
    for name, rows in plan.items():
        room = next((r for r in rooms if name in (r["id"], r["name"])), None)
        if not room:
            raise Problem("no_room", t(f"Không có phòng {name}.", f"There is no room {name}."))
        mine = {d["entity"] for v in room["have"].values() for d in v} | {s["entity"] for s in room["senses"].values()}
        for number, idea in enumerate(rows):
            groups = []
            for group in idea["groups"]:
                cards = []
                for card in group["cards"]:
                    card = {"entity": card} if isinstance(card, str) else card
                    if card.get("button") != "lights_off" and card.get("entity") not in mine:
                        raise Problem("no_device", t(f"{card.get('entity')} không thuộc {room['name']}.", f"{card.get('entity')} is not in {room['name']}."))
                    cards.append({k: card[k] for k in ("entity", "button", "big", "graph") if k in card})
                groups.append({"title": str(group["title"])[:60], "icon": group.get("icon") if group.get("icon") in _ICONS else "home", "cards": cards})
            found.setdefault(room["id"], []).append({"id": f"own{number}", "name": str(idea["name"])[:40], "why": str(idea.get("why", ""))[:200], "groups": groups})
    return found


# ---- what Home Assistant gets ----


def _features(device: dict) -> list:
    kind, a, domain = device["kind"], device["a"], device["entity"].split(".")[0]
    can = int(a.get("supported_features") or 0)
    if domain == "light":
        return [{"type": "light-brightness"}] if set(a.get("supported_color_modes") or []) - {"onoff", "unknown"} else []
    if domain == "climate":
        return [{"type": "target-temperature"}, {"type": "climate-hvac-modes"}] if can & 1 else [{"type": "climate-hvac-modes"}]
    if domain == "cover":
        return [{"type": "cover-open-close"}] if can & 3 else []
    if domain == "fan":
        return [{"type": "fan-speed"}] if can & 1 else []
    if domain == "lock":
        return [{"type": "lock-commands"}]
    if domain == "media_player":
        return ([{"type": "media-player-playback"}] if can & 16385 else []) + ([{"type": "media-player-volume-slider"}] if can & 4 else [])
    if domain == "vacuum":
        return [{"type": "vacuum-commands", "commands": ["start_pause", "return_home"]}]
    if domain == "valve":
        return [{"type": "valve-open-close"}] if can & 3 else []
    return [{"type": "toggle"}] if domain in ("switch", "humidifier") and kind != "plug" else []


def _find(room: dict, entity: str) -> dict | None:
    return next((d for v in room["have"].values() for d in v if d["entity"] == entity), None)


def _ha_card(room: dict, card: dict) -> dict:
    if card.get("button") == "lights_off":
        return {"type": "button", "name": t("Tắt hết đèn", "All lights off"), "icon": "mdi:lightbulb-off", "show_state": False, "icon_height": "24px", "grid_options": {"columns": 6, "rows": 2}, "tap_action": {"action": "perform-action", "perform_action": "light.turn_off" if all(d["entity"].startswith("light.") for d in room["have"]["light"]) else "homeassistant.turn_off", "target": {"entity_id": [d["entity"] for d in room["have"]["light"]]}}}
    entity, device = card["entity"], _find(room, card["entity"])
    if device is None:
        return {"type": "sensor", "entity": entity, "graph": "line", "grid_options": {"columns": 6}} if card.get("graph") else {"type": "tile", "entity": entity}
    if device["kind"] == "camera":
        return {"type": "picture-entity", "entity": entity, "show_state": False, "camera_view": "auto", "grid_options": {"columns": 12}}
    tile = {"type": "tile", "entity": entity, "name": device["name"]}
    if card.get("big"):
        features = _features(device)
        return {**tile, "grid_options": {"columns": 12}, **({"features": features, "features_position": "bottom"} if features else {})}
    return tile


def view(room: dict, idea: dict) -> dict:
    symbol = about(room["kind"])[0]
    return {
        "type": "sections", "title": room["name"], "path": re.sub(r"[^a-z0-9]+", "-", room["id"].lower()).strip("-") or "phong", "icon": f"mdi:{symbol}", "max_columns": 3, "dense_section_placement": True,
        "badges": [{"type": "entity", "entity": s["entity"]} for s in list(room["senses"].values())[:4]],
        "sections": [{"type": "grid", "cards": [{"type": "heading", "heading": g["title"], "icon": f"mdi:{g['icon']}"}, *(_ha_card(room, c) for c in g["cards"])]} for g in idea["groups"]],
    }


def front(h: House, rooms: list) -> dict:
    """The first page: the whole home at a glance, each room one tap away."""
    look = [d for r in rooms for k in ("lock", "gate", "door", "smoke", "gas", "leak", "alarm", "camera") for d in r["have"].get(k, [])]
    lights = [d["entity"] for r in rooms for d in r["have"].get("light", [])]
    sections = [{"type": "grid", "cards": [{"type": "heading", "heading": t("Các phòng", "Rooms"), "icon": "mdi:home"}, *(
        {"type": "area", "area": r["id"], "display_type": "compact", "navigation_path": view(r, {"groups": []})["path"], "grid_options": {"columns": 6}, **({"sensor_classes": [s for s in ("temperature", "humidity") if s in r["senses"]]} if r["senses"] else {})} for r in rooms)]}]
    if lights:
        sections[0]["cards"].append({"type": "button", "name": t("Tắt đèn cả nhà", "All lights off"), "icon": "mdi:lightbulb-off", "icon_height": "24px", "grid_options": {"columns": 12, "rows": 2}, "tap_action": {"action": "perform-action", "perform_action": "homeassistant.turn_off", "target": {"entity_id": lights}, "confirmation": {"text": t("Tắt hết đèn trong nhà?", "Turn off every light?")}}})
    if look:
        room_of = {d["entity"]: r for r in rooms for v in r["have"].values() for d in v}
        sections.append({"type": "grid", "cards": [{"type": "heading", "heading": t("An ninh và an toàn", "Security and safety"), "icon": "mdi:shield-home"}, *({**_ha_card(room_of[d["entity"]], {"entity": d["entity"]}), **({"name": h.name(d["entity"])} if d["kind"] != "camera" else {})} for d in look[:10])]})
    weather = next((e for e in h.states if e.startswith("weather.")), None)
    extra = [{"type": "tile", "entity": weather, "grid_options": {"columns": 12}}] if weather else []
    try:
        if h.ha.ask("energy/get_prefs")["energy_sources"]:
            extra.append({"type": "energy-distribution", "link_dashboard": True})
    except Problem:
        pass
    if extra:
        sections.append({"type": "grid", "cards": [{"type": "heading", "heading": t("Hôm nay", "Today"), "icon": "mdi:weather-partly-cloudy"}, *extra]})
    return {"type": "sections", "title": t("Nhà", "Home"), "path": "nha", "icon": "mdi:home", "max_columns": 3, "sections": sections, "badges": [{"type": "entity", "entity": e, "show_name": True} for e in h.states if e.startswith("person.")][:6]}


# ---- the sketch ----

_WORDS = {
    "on": ("Bật", "On"), "off": ("Tắt", "Off"), "open": ("Mở", "Open"), "closed": ("Đóng", "Closed"), "locked": ("Đã khóa", "Locked"), "unlocked": ("Chưa khóa", "Unlocked"), "playing": ("Đang phát", "Playing"), "paused": ("Tạm dừng", "Paused"), "idle": ("Chờ", "Idle"),
    "unavailable": ("Mất kết nối", "Offline"), "unknown": ("Chưa rõ", "Unknown"), "cool": ("Làm mát", "Cooling"), "heat": ("Sưởi", "Heating"), "heat_cool": ("Tự động", "Auto"), "auto": ("Tự động", "Auto"), "dry": ("Hút ẩm", "Dry"), "fan_only": ("Quạt", "Fan"), "docked": ("Ở đế sạc", "Docked"), "cleaning": ("Đang dọn", "Cleaning"),
}
_ALERT = {"smoke": ("Có khói", "Smoke"), "gas": ("Có ga", "Gas"), "leak": ("Rò nước", "Leak"), "motion": ("Có người", "Motion"), "door": ("Mở", "Open"), "window": ("Mở", "Open")}
_CALM = {"smoke": ("An toàn", "Clear"), "gas": ("An toàn", "Clear"), "leak": ("Khô", "Dry"), "motion": ("Không có người", "Clear"), "door": ("Đóng", "Closed"), "window": ("Đóng", "Closed")}


def _says(device: dict) -> tuple:
    """(what the card says, whether it is lit)"""
    state, kind, a = device["state"], device["kind"], device["a"]
    if kind in _ALERT and state in ("on", "off"):
        return t(*(_ALERT if state == "on" else _CALM)[kind]), state == "on"
    text, lit = t(*_WORDS[state]) if state in _WORDS else state, state not in ("off", "closed", "unavailable", "unknown", "idle", "docked", "standby", "0")
    if a.get("brightness") and state == "on":
        text = f"{round(a['brightness'] / 2.55)}%"
    if kind == "ac" and a.get("temperature") and lit:
        text += f" · {a['temperature']}°"
    return text, lit


def _sketch_card(room: dict, card: dict) -> str:
    if card.get("button"):
        return f'<div class="t"><i style="--c:#8a93a3">{icon("lightbulb-off")}</i><b>{t("Tắt hết đèn", "All lights off")}</b></div>'
    device = _find(room, card["entity"])
    if device is None:
        kind, sense = next((k, s) for k, s in room["senses"].items() if s["entity"] == card["entity"])
        return f'<div class="t g"><i style="--c:#2f8fe0">{icon(SENSES[kind])}</i><b>{esc(sense["text"])}</b><svg class="w" viewBox="0 0 100 24" preserveAspectRatio="none"><path d="M0 17C12 17 16 9 28 10S46 19 58 15 76 5 86 8 96 11 100 9"/></svg></div>'
    mark, colour, _ = KINDS[device["kind"]]
    if device["kind"] == "camera":
        return f'<div class="t cam">{icon("cctv")}<b>{esc(device["name"])}</b></div>'
    text, lit = _says(device)
    extra = ""
    if card.get("big"):
        for feature in _features(device):
            kind = feature["type"]
            if kind in ("light-brightness", "fan-speed", "media-player-volume-slider"):
                full = round((device["a"].get("brightness") or 0) / 2.55) if kind == "light-brightness" else device["a"].get("percentage") or 40
                extra += f'<div class="bar"><u style="width:{max(6, full if lit else 6)}%"></u></div>'
            elif kind == "target-temperature":
                extra += f'<div class="seg"><s>−</s><s>{esc(device["a"].get("temperature") or "--")}°</s><s>+</s></div>'
            else:
                marks = {"cover-open-close": "↑ ■ ↓", "climate-hvac-modes": "⏻ ❄ ☀", "lock-commands": t("Khóa Mở", "Lock Unlock"), "media-player-playback": "⏮ ⏯ ⏭", "vacuum-commands": "▶ ⌂", "valve-open-close": "↑ ↓"}.get(kind, "○ ●")
                extra += f'<div class="seg">{"".join(f"<s>{esc(m)}</s>" for m in marks.split())}</div>'
    return f'<div class="t{" big" if card.get("big") else ""}{" lit" if lit else ""}" style="--c:{colour}"><i>{icon(mark)}</i><b>{esc(device["name"])}</b><em>{esc(text)}</em>{extra}</div>'


def sketch(room: dict, idea: dict) -> str:
    """The same cards as the real page, drawn small, with the real names and states."""
    senses = "".join(f"<span>{icon(SENSES[k])}{esc(s['text'])}</span>" for k, s in list(room["senses"].items())[:4])
    groups = "".join(f'<div class="c"><h6>{icon(g["icon"])}{esc(g["title"])}</h6><div class="ts">{"".join(_sketch_card(room, c) for c in g["cards"])}</div></div>' for g in idea["groups"])
    return f'<div class="screen"><div class="in"><div class="top"><strong>{icon(about(room["kind"])[0])}{esc(room["name"])}</strong><p>{senses}</p></div><div class="cs" style="--n:{min(3, len(idea["groups"]))}">{groups}</div></div></div>'


_CSS = """
.ideas{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,400px),1fr));gap:16px;margin-top:12px}main{max-width:1320px}footer .row{max-width:1280px}
.idea{display:block;border:2px solid var(--line);border-radius:16px;padding:12px;background:var(--card);cursor:pointer;min-height:0}.idea:has(input:checked){border-color:var(--act)}.idea:focus-within{outline:3px solid var(--act);outline-offset:2px}.idea .row{gap:8px;flex-wrap:nowrap;align-items:flex-start;margin-bottom:10px}.idea p{margin:0;font-size:15px}.idea input{flex:none}
.none{display:inline-flex;margin-top:12px}.habit{display:flex;align-items:flex-start;margin:8px 0}.habit small{display:block;color:var(--soft);font-size:14px}.zoom{min-height:36px;padding:4px 12px;font-size:14px;margin-top:10px}
dialog{width:min(1180px,96vw);border:0;border-radius:18px;padding:14px;background:var(--card);color:var(--ink)}dialog::backdrop{background:#000a}
.screen{container-type:inline-size;aspect-ratio:16/9.6;background:#12151b;border-radius:3.5%/5.8%;padding:1.6%;overflow:hidden;color:#16181d;text-align:left}
.in{height:100%;overflow:hidden;background:linear-gradient(160deg,#eef1f6,#e4e8f0);border-radius:2.4cqw;padding:2.2cqw;font-size:2.1cqw;line-height:1.25}.in svg{width:1.25em;height:1.25em;fill:currentColor;flex:none}
.top{display:flex;justify-content:space-between;align-items:center;margin-bottom:1.5cqw}.top strong{display:flex;gap:.4em;align-items:center;font-size:3cqw}.top p{display:flex;gap:1cqw;margin:0;font-size:1.9cqw}.top span{display:flex;gap:.3em;align-items:center;background:#fff;border-radius:9cqw;padding:.5cqw 1.2cqw}
.cs{display:grid;grid-template-columns:repeat(var(--n),1fr);gap:2cqw}.c h6{display:flex;gap:.4em;align-items:center;font-size:2cqw;margin:0 0 .9cqw;color:#4b5261}.ts{display:grid;grid-template-columns:1fr 1fr;gap:1cqw}
.t{background:#fff;border-radius:1.5cqw;padding:.9cqw 1cqw;display:grid;grid-template-columns:auto 1fr;column-gap:1cqw;align-items:center;min-width:0;min-height:6.4cqw;box-shadow:0 .2cqw .6cqw #2a344014}.t i{grid-row:1/3;width:4.2cqw;height:4.2cqw;border-radius:50%;display:grid;place-items:center;color:#8a93a3;background:#8a93a326;font-size:2.2cqw}
.t.lit i{color:var(--c);background:color-mix(in srgb,var(--c) 20%,transparent)}.t b{font-size:1.85cqw;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;align-self:end;line-height:1.3}.t b:last-of-type:nth-last-child(1){grid-row:1/3;align-self:center}.t em{font-style:normal;font-size:1.6cqw;color:#5b6270;align-self:start;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.big{grid-column:1/-1}.bar,.seg{grid-column:1/-1;height:3.6cqw;margin-top:.8cqw;border-radius:1.1cqw;overflow:hidden}.bar{background:color-mix(in srgb,var(--c) 18%,#fff)}.bar u{display:block;height:100%;background:var(--c);border-radius:1.1cqw}.seg{display:flex;gap:.5cqw}.seg s{flex:1;text-decoration:none;background:#8a93a322;border-radius:1cqw;display:grid;place-items:center;font-size:1.7cqw}
.cam{grid-column:1/-1;aspect-ratio:16/7;background:linear-gradient(#33405a,#1a2030);color:#fff;place-items:center;grid-template-columns:1fr;align-content:center}.cam b{align-self:auto;grid-row:auto!important}.g{position:relative}.g .w{position:absolute;inset:auto 0 0 0;width:100%;height:45%;fill:none;stroke:#2f8fe0;stroke-width:1.6;opacity:.55}.g i{color:var(--c)}
"""
_JS = """
const q=s=>[...document.querySelectorAll(s)],big=document.querySelector('dialog'),go=document.querySelector('#go'),count=document.querySelector('#count');
for(const b of q('.zoom'))b.onclick=e=>{e.preventDefault();big.querySelector('div').replaceChildren(b.closest('.idea').querySelector('.screen').cloneNode(true));big.showModal()};big.onclick=()=>big.close();
const draw=()=>{const n=q('input[type=radio]:checked').filter(i=>i.value).length,h=q('[data-habit]:checked').length;count.textContent=COUNT(n,h);go.textContent=n||h?MAKE:NONE};document.addEventListener('change',draw);draw();
go.onclick=()=>{const rooms={};for(const i of q('input[type=radio][data-room]:checked'))if(i.value)rooms[i.dataset.room]=i.value;const panels={};for(const i of q('input[type=radio][data-panel]:checked'))if(i.value)panels[i.dataset.panel]=i.value;
send({rooms,panels,habits:q('[data-habit]:checked').map(i=>i.dataset.habit),replace:!!document.querySelector('#replace:checked'),wish:document.querySelector('#wish').value})};
"""


def _idea(name: str, group: str, idea: dict, picture: str) -> str:
    return (
        f'<label class="idea"><span class="row"><input type="radio" name="{group}-{esc(name)}" data-{group}="{esc(name)}" value="{esc(idea["id"])}"><span><b>{esc(idea["name"])}</b><p class="soft">{esc(idea["why"])}</p></span></span>'
        f'{picture}<button type="button" class="zoom">{t("Xem to", "Look closer")}</button></label>'
    )


def page(rooms: list, choices: dict, offers: dict, panels: list, old: str | None) -> str:
    parts = [f"<main><h1>{t('Chọn giao diện cho nhà bạn', 'Choose how your home looks')}</h1><p>{t('Bản phác thảo dùng đúng tên và trạng thái thiết bị thật. Chọn một ý cho mỗi phòng, chưa chọn thì phòng đó để nguyên. Giao diện cũ của bạn không bị sửa.', 'The sketches use your real devices and their state now. Choose one idea per room; rooms without a choice stay out. Your own dashboards are not touched.')}</p>"]
    for room in rooms:
        symbol, use, _ = about(room["kind"])
        parts.append(f'<section class="card"><h2 style="margin:0">{esc(room["name"])}</h2><p>{esc(t(*use))}</p><div class="ideas">{"".join(_idea(room["id"], "room", i, sketch(room, i)) for i in choices[room["id"]])}</div>')
        parts.append(f'<label class="none"><input type="radio" name="room-{esc(room["id"])}" data-room="{esc(room["id"])}" value="" checked> {t("Chưa làm phòng này", "Leave this room out")}</label>')
        if offers[room["id"]]:
            parts.append(f'<h3 style="margin-top:16px">{t("Để nhà tự làm giúp", "Let the home do it")}</h3>')
            parts += [f'<label class="habit"><input type="checkbox" data-habit="{esc(room["id"])}/{esc(o["key"])}"><span>{esc(o["text"][0].upper() + o["text"][1:])}<small>{esc(o["why"])}</small></span></label>' for o in offers[room["id"]]]
        parts.append("</section>")
    for panel in panels:
        parts.append(f'<section class="card"><h2 style="margin:0">{t("Màn Lumio", "Lumio panel")}: {esc(panel["name"])}</h2><p>{t("Xếp lại Trang chính của màn cho phòng nó đang treo. Lùi lại được.", "Arrange the Home page of the panel for the room it hangs in. This can be undone.")}</p><div class="ideas">{"".join(_idea(panel["id"], "panel", i, i["picture"]) for i in panel["ideas"])}</div>')
        parts.append(f'<label class="none"><input type="radio" name="panel-{esc(panel["id"])}" data-panel="{esc(panel["id"])}" value="" checked> {t("Giữ nguyên Trang chính đang có", "Keep the Home page as it is")}</label></section>')
    parts.append(f'<section class="card"><h3>{t("Muốn khác đi?", "Something different?")}</h3><p class="soft">{t("Ghi điều bạn muốn, trợ lý sẽ vẽ lại theo ý đó.", "Write what you would like and the assistant draws it again.")}</p><textarea id="wish" rows="2" maxlength="500"></textarea></section>')
    if old:
        parts.append(f'<label><input type="checkbox" id="replace" checked> {t("Thay giao diện Lumio đã tạo lần trước", "Replace the Lumio dashboard made last time")}</label>')
    parts.append(f'</main><dialog aria-label="{t("Xem to", "Look closer")}"><div></div></dialog><footer><div class="row"><span id="count" class="soft"></span><span id="say" role="alert" class="critical"></span><button type="button" class="main" id="go"></button></div></footer>')
    count = t("${n} phần đã chọn, ${h} việc tự động", "${n} chosen, ${h} automations")
    script = f"const COUNT=(n,h)=>`{count}`,MAKE={json.dumps(t('Làm giao diện này', 'Make this dashboard'), ensure_ascii=False)},NONE={json.dumps(t('Gửi', 'Send'), ensure_ascii=False)};"
    return shell(t("Chọn giao diện", "Choose a look"), "".join(parts), script + _JS, _CSS)


# ---- Lumio panels ----

_WIDE = {"ac": (2, 2), "camera": (2, 2), "speaker": (2, 1), "tv": (2, 1), "cover": (2, 1), "gate": (2, 1)}


def panels_of(h: House, rooms: list) -> list:
    """Paired panels whose Home page can be written, each with ideas for the room it is in."""
    found, weather = [], any(e.startswith("weather.") for e in h.states)
    for entity, state in h.states.items():
        a, row = state["attributes"], h.entities.get(entity) or {}
        if row.get("platform") != LUMIO or not entity.startswith("select.") or not {"blocks", "revision", "layout_version"} <= set(a):
            continue
        here = h.area_of(entity)
        order = sorted(rooms, key=lambda r: r["id"] != here)
        choices = []
        for room in order[:3]:
            tiles, used = [{"id": "clock", "w": 2, "h": 2}, *([{"id": "weather", "w": 2, "h": 2}] if weather else [])], set()
            kinds = list(dict.fromkeys(k for _, _, ks in about(room["kind"])[2] for k in ks))
            for card in _cards(room, kinds, used) + _cards(room, [k for k in KINDS if k not in kinds], used):
                device = _find(room, card["entity"])
                w, height = _WIDE.get(device["kind"], (1, 1))
                tiles.append({"id": card["entity"], "w": w, "h": height})
            tiles += [{"id": s["entity"], "w": 1, "h": 1} for s in list(room["senses"].values())[:2]]
            name = t(f"Cho {room['name']}", f"For {room['name']}")
            why = t("Phòng màn đang treo.", "The room the panel hangs in.") if room["id"] == here else t("Nếu màn đặt ở phòng này.", "If the panel is in this room.")
            choices.append({"id": room["id"], "name": name, "why": why, "tiles": tiles, "picture": _panel_sketch(room, tiles)})
        if choices:
            found.append({"id": row["device_id"], "name": h.device_name(row["device_id"]), "revision": a["revision"], "home": (a.get("pages") or {}).get("home"), "entity": entity, "ideas": choices})
    return found


def _panel_sketch(room: dict, tiles: list) -> str:
    cells = ""
    for tile in tiles:
        device = _find(room, tile["id"])
        if tile["id"] == "clock":
            body = f'<b style="font-size:10cqw;margin:auto">{time.strftime("%H:%M")}</b>'
        elif tile["id"] == "weather":
            body = f'<i class="on" style="--c:#4aa3f0;width:9cqw;height:9cqw;font-size:5cqw">{icon("weather-partly-cloudy")}</i><b>{t("Thời tiết", "Weather")}</b>'
        elif device:
            text, lit = _says(device)
            body = f'<i class="{"on" if lit else ""}" style="--c:{KINDS[device["kind"]][1]}">{icon(KINDS[device["kind"]][0])}</i><b>{esc(device["name"])}</b><em>{esc(text)}</em>'
        else:
            kind, sense = next((k, s) for k, s in room["senses"].items() if s["entity"] == tile["id"])
            body = f'<i class="on" style="--c:#4aa3f0">{icon(SENSES[kind])}</i><b>{esc(sense["text"])}</b>'
        cells += f'<div style="grid-column:span {tile["w"]};grid-row:span {tile["h"]}">{body}</div>'
    return f'<div class="screen"><div class="in pn">{cells}</div></div>'


_CSS += """.pn{background:linear-gradient(150deg,#1b2233,#10141d)!important;color:#eef1f6;display:grid;grid-template-columns:repeat(4,1fr);grid-auto-rows:16cqw;grid-auto-flow:dense;gap:1.4cqw}.pn>div{background:#ffffff14;border-radius:2cqw;padding:1.4cqw;min-width:0;overflow:hidden;display:flex;flex-direction:column}
.pn i{width:5cqw;height:5cqw;border-radius:50%;background:#ffffff1c;display:grid;place-items:center;font-size:2.8cqw;margin-bottom:auto}.pn i.on{background:var(--c)}.pn b{font-size:2cqw;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.pn em{font-style:normal;font-size:1.7cqw;opacity:.75}
"""


# ---- make it ----


def apply(ha: HA, rooms: list, choices: dict, offers: dict, panels: list, answer: dict, job) -> dict:
    """Create the dashboard, the automations and the panel pages. Everything can be taken back."""
    h, undo, made = House(ha), {"automations": [], "panels": []}, {}
    picked = [(r, next(i for i in choices[r["id"]] if i["id"] == answer["rooms"][r["id"]])) for r in rooms if r["id"] in answer["rooms"]]
    try:
        if picked:
            job.step(t(f"Tạo giao diện cho {len(picked)} phòng.", f"Making the dashboard for {len(picked)} rooms."))
            config = {"views": [front(h, [r for r, _ in picked]), *(view(r, i) for r, i in picked)]}
            boards = {d["url_path"]: d["id"] for d in ha.ask("lovelace/dashboards/list")}
            last = (load("design.json") or {}).get("path")
            if answer["replace"] and last in boards:
                undo["path"], undo["config"] = last, ha.ask("lovelace/config", url_path=last)
            else:
                path = next(p for p in (BASE, *(f"{BASE}-{n}" for n in range(2, 99))) if p not in boards)
                undo["path"], undo["created"] = path, ha.ask("lovelace/dashboards/create", url_path=path, title=t(*TITLE), icon="mdi:home-heart", show_in_sidebar=True, require_admin=False, mode="storage")["id"]
            ha.ask("lovelace/config/save", url_path=undo["path"], config=config)
            save("design.json", {"path": undo["path"]})
            made["link"] = ha.page(f"/{undo['path']}/nha")
        taken = {s["attributes"].get("id") for s in h.states.values() if s["entity_id"].startswith("automation.")}
        for key in answer["habits"]:
            area, _, name = key.partition("/")
            offer = next(o for o in offers[area] if o["key"] == name)
            job.step(t("Tạo tự động hóa: ", "Automation: ") + offer["config"]["alias"])
            ident = f"lumio_{name}_{area}"
            if ident not in taken:
                undo["automations"].append(ident)
            ha.post(f"/api/config/automation/config/{ident}", {**offer["config"], "description": t("Do trợ lý Lumio tạo theo lựa chọn của chủ nhà.", "Made by the Lumio assistant, as the owner chose.")})
        for panel in panels:
            if panel["id"] in answer["panels"]:
                idea = next(i for i in panel["ideas"] if i["id"] == answer["panels"][panel["id"]])
                job.step(t("Xếp Trang chính của màn ", "Arranging the Home page of ") + panel["name"])
                ha.call("lumio_panel.set_layout", {"device_id": panel["id"], "layout": {"version": 2, "revision": panel["revision"], "pages": {"home": idea["tiles"]}}})
                undo["panels"].append({"id": panel["id"], "entity": panel["entity"], "home": panel["home"]})
    finally:
        if undo.get("path") or undo["automations"] or undo["panels"]:
            remember("design", t("giao diện và tự động hóa vừa tạo", "the dashboard and automations just made"), undo)
    made.update(rooms=[r["name"] for r, _ in picked], automations=len(answer["habits"]), panels=len(undo["panels"]))
    return made


def take_back(ha: HA, data: dict) -> None:
    if data.get("created"):
        ha.ask("lovelace/dashboards/delete", dashboard_id=data["created"])
    elif data.get("path"):
        ha.ask("lovelace/config/save", url_path=data["path"], config=data["config"])
    for ident in data["automations"]:
        ha._http("DELETE", f"/api/config/automation/config/{ident}")
    for panel in data["panels"]:
        now = ha.get(f"/api/states/{panel['entity']}")["attributes"]
        ha.call("lumio_panel.set_layout", {"device_id": panel["id"], "layout": {"version": 2, "revision": now["revision"], "pages": {"home": panel["home"] or []}}})


def read_answer(data: dict, rooms: list, choices: dict, offers: dict, panels: list) -> dict:
    """Only what the page offered."""
    good = {r["id"]: {i["id"] for i in choices[r["id"]]} for r in rooms}
    boards = {p["id"]: {i["id"] for i in p["ideas"]} for p in panels}
    keys = {f"{area}/{o['key']}" for area, rows in offers.items() for o in rows}
    answer = {"rooms": data["rooms"], "panels": data["panels"], "habits": [k for k in data["habits"] if k in keys], "replace": data.get("replace") is True, "wish": str(data.get("wish") or "").strip()[:500]}
    if any(i not in good.get(r, ()) for r, i in answer["rooms"].items()) or any(i not in boards.get(p, ()) for p, i in answer["panels"].items()):
        raise Problem("unknown_idea", t("Lựa chọn này không còn. Hãy mở lại trang.", "That choice is gone. Open the page again."))
    return answer


def look(ha: HA, only=None) -> list:
    rooms = home(House(ha))
    if only:
        rooms = [r for r in rooms if r["id"] in only or r["name"] in only]
    if not rooms:
        raise Problem("no_rooms", t("Chưa có thiết bị nào được gán phòng. Hãy gán phòng trước, lệnh check có gợi ý.", "No device has a room yet. Give them rooms first; the check suggests some."))
    return rooms


def short(rooms: list) -> dict:
    """For the assistant: what there is, and how each room is used."""
    return {"rooms": [{
        "id": r["id"], "name": r["name"], "kind": r["kind"], "use": t(*about(r["kind"])[1]),
        "devices": [{"entity": d["entity"], "name": d["name"], "kind": d["kind"], "state": d["state"]} for v in r["have"].values() for d in v],
        "sensors": [s["entity"] for s in r["senses"].values()], "ideas": [{"name": i["name"], "groups": {g["title"]: len(g["cards"]) for g in i["groups"]}} for i in ideas(r)], "automations": [o["text"] for o in habits(r["name"], r["kind"], r["have"])],
    } for r in rooms]}


def job(job) -> None:
    ha, ask = running(), load("design-ask.json") or {}
    h = House(ha)
    every = look(ha)
    rooms = [r for r in every if not ask.get("rooms") or r["id"] in ask["rooms"] or r["name"] in ask["rooms"]][:14]
    if not rooms:
        raise Problem("no_rooms", t("Không có phòng nào tên như vậy.", "No room has such a name."))
    own = own_ideas(rooms, ask.get("plan") or {})
    choices = {r["id"]: own.get(r["id"], []) + ideas(r) for r in rooms}
    offers = {r["id"]: habits(r["name"], r["kind"], r["have"]) for r in rooms}
    panels = panels_of(h, rooms)
    last = (load("design.json") or {}).get("path")
    old = last if last and any(d["url_path"] == last for d in ha.ask("lovelace/dashboards/list")) else None
    ha.close()

    def done(data):
        answer = read_answer(data, rooms, choices, offers, panels)
        if not (answer["rooms"] or answer["habits"] or answer["panels"]):
            return message(t("Đã nhận. Quay lại cửa sổ trợ lý để nói tiếp.", "Got it. Go back to the assistant to continue."), good=True), answer
        return message(t("Đã nhận. Đang làm, xong trợ lý sẽ mở cho bạn xem.", "Got it. It is being made; the assistant opens it when it is ready."), good=True), answer

    answer = Page(lambda _: page(rooms, choices, offers, panels, old), done).run(job, t("Đã mở bản phác thảo. Hãy chọn một ý cho mỗi phòng rồi bấm nút dưới cùng.", "The sketches are open. Choose one idea per room, then press the button at the bottom."), sketch=True)
    if not answer:
        return
    made = apply(running(), rooms, choices, offers, panels, answer, job)
    note("design", rooms=made["rooms"], automations=made["automations"])
    say = t("Đã làm xong giao diện.", "The dashboard is ready.") if made.get("link") or made["automations"] or made["panels"] else t("Chưa làm gì.", "Nothing was made.")
    if answer["wish"]:
        say += t(" Khách muốn thêm: ", " The customer also wants: ") + answer["wish"]
    if made.get("link"):
        from .web import show

        made["opened"] = show(made["link"])
    job.set(state="done", result={**made, "wish": answer["wish"]}, say=say)
