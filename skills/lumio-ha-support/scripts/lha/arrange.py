"""Which room every device is in, and a name people understand. Rooms are what voice, the room pages and the
panels go by. The page shows the home as it will be; nothing changes before Agree, and undo takes it back."""

from __future__ import annotations

import re

from .core import HA, Problem, load, note, running, t
from .design import icon
from .fixes import remember, set_room
from .house import House, flat, of_panel
from .pages import esc, message, shell
from .rooms import KINDS, SENSES, about, kind_of, kind_of_room, simple
from .web import Page

WORDS = {
    "light": ("Đèn", "Light"), "ac": ("Điều hòa", "Air conditioner"), "fan": ("Quạt", "Fan"), "humidifier": ("Máy ẩm", "Humidifier"), "cover": ("Rèm", "Cover"), "gate": ("Cổng, cửa cuốn", "Gate"), "lock": ("Khóa", "Lock"), "camera": ("Camera", "Camera"),
    "door": ("Cảm biến cửa", "Door sensor"), "window": ("Cảm biến cửa sổ", "Window sensor"), "motion": ("Cảm biến người", "Motion sensor"), "smoke": ("Báo khói", "Smoke alarm"), "gas": ("Báo ga", "Gas alarm"), "leak": ("Báo rò nước", "Leak sensor"),
    "tv": ("TV", "TV"), "speaker": ("Loa", "Speaker"), "hood": ("Hút mùi", "Hood"), "heater": ("Bình nóng lạnh", "Water heater"), "vacuum": ("Robot hút bụi", "Vacuum"), "valve": ("Van nước", "Valve"), "plug": ("Ổ cắm, công tắc", "Plug or switch"), "alarm": ("Báo động", "Alarm"),
    "sense": ("Cảm biến", "Sensor"), "panel": ("Màn Lumio", "Lumio panel"),
}
# Rooms a name may say although Home Assistant does not have them yet: words without accents -> the name to offer.
_SAYS = [
    (r"phong khach|living room|lounge", ("Phòng khách", "Living room")), (r"phong ngu (?:\d|con|be|bo me|ong ba|lon|nho|master|khach)", None), (r"phong ngu|bed ?room", ("Phòng ngủ", "Bedroom")), (r"\bbep\b|kitchen", ("Bếp", "Kitchen")),
    (r"phong tam|\bwc\b|toilet|nha ve sinh|bath ?room", ("Phòng tắm", "Bathroom")), (r"phong an\b|dining", ("Phòng ăn", "Dining room")), (r"phong tho|altar", ("Phòng thờ", "Altar room")), (r"phong lam viec|\boffice\b", ("Phòng làm việc", "Office")),
    (r"\bgara\b|garage", ("Gara", "Garage")), (r"san thuong|rooftop", ("Sân thượng", "Rooftop")), (r"\bvuon\b|garden|\bsan\b", ("Sân vườn", "Garden")), (r"ban cong|balcony", ("Ban công", "Balcony")), (r"cau thang|stairs", ("Cầu thang", "Stairs")), (r"hanh lang|hallway", ("Hành lang", "Hallway")),
]
_ODD = re.compile(r"_TZ|\bTS\d{3}|0x[0-9a-f]{6}|[0-9A-F]{6,}|^[a-z]+(?:_[a-z0-9]+)+$|^(?:switch|light|socket|plug|sensor|device)[ _]?\d*$", re.I)  # names nobody in the home would say
_LIMIT = 40


def room_of_name(h: House, name: str) -> tuple:
    """(area id, or "new:<name>" for a room that is not there yet, or None)"""
    words = f" {flat(name)} "
    for room, key in sorted(((flat(a["name"]), key) for key, a in h.areas.items()), key=lambda row: -len(row[0])):
        if room and f" {room} " in words:
            return key
    for rule, title in _SAYS:
        found = re.search(rule, simple(name))
        if not found:
            continue
        if title is None:
            return f"new:{found[0][0].upper() + found[0][1:]}" if name.isascii() else None  # without its accents it is no name to offer
        same = [key for key, a in h.areas.items() if kind_of_room(a["name"]) == kind_of_room(title[0])]
        return same[0] if len(same) == 1 else None if same else f"new:{t(*title)}"
    return None


def things(h: House) -> list:
    """Every device people see or use, one row each."""
    rows = {}
    for entity, row in h.entities.items():
        state, panel = h.states.get(entity), of_panel(row)
        if state is None or row.get("hidden_by") or row.get("disabled_by") or row.get("platform") == "mobile_app" or (row.get("entity_category") and not panel):
            continue
        a = state["attributes"]
        kind = "panel" if panel else kind_of(entity, a, h.name(entity)) or ("sense" if entity.startswith("sensor.") and a.get("device_class") in SENSES else None)
        device = h.devices.get(row.get("device_id")) or {}
        if kind is None or device.get("entry_type") == "service" or device.get("disabled_by") or (panel and not device):
            continue
        key = f"device:{device['id']}" if device else f"entity:{entity}"
        one = rows.setdefault(key, {"key": key, "name": h.device_name(device["id"]) if device else h.name(entity), "kind": kind, "maker": " ".join(filter(None, (device.get("manufacturer"), device.get("model")))), "area": device.get("area_id") if device else row.get("area_id"), "entities": []})
        one["entities"].append(entity)
        if one["kind"] == "sense":
            one["kind"] = kind
    for one in rows.values():
        if one["area"] is None and len({h.area_of(e) for e in one["entities"]}) == 1:
            one["area"] = h.area_of(one["entities"][0])
        one["hint"] = None if one["area"] else room_of_name(h, one["name"]) or next(filter(None, (room_of_name(h, h.name(e)) for e in one["entities"][:6])), None)
        one["odd"] = bool(_ODD.search(one["name"]))
    return sorted(rows.values(), key=lambda r: (bool(r["area"]), str(r["hint"] or "~"), r["kind"], r["name"]))


def short(h: House) -> dict:
    """For the assistant, to think along: what has no room, and which names say nothing."""
    rows = things(h)
    return {
        "rooms": [{"id": key, "name": a["name"], "devices": [r["name"] for r in rows if r["area"] == key]} for key, a in h.areas.items()],
        "without_room": [{**{k: r[k] for k in ("key", "name", "maker", "entities")}, "kind": t(*WORDS[r["kind"]]), "suggested": _title(h, r["hint"])} for r in rows if not r["area"]],
        "unclear_names": [{"key": r["key"], "name": r["name"], "kind": t(*WORDS[r["kind"]]), "maker": r["maker"], "room": _title(h, r["area"])} for r in rows if r["odd"]],
    }


def _title(h: House, room) -> str | None:
    return room[4:] if str(room or "").startswith("new:") else (h.areas.get(room) or {}).get("name")


def plan(h: House, rows: list, asked: dict) -> None:
    """Put the ideas of the assistant on the page, where the customer still decides."""
    rooms, names = asked.get("rooms") or {}, asked.get("names") or {}
    areas = {flat(a["name"]): key for key, a in h.areas.items()}
    for said, room in {**rooms, **{k: None for k in names if k not in rooms}}.items():
        same = [r for r in rows if said == r["key"] or said in r["entities"] or flat(said) == flat(r["name"])]
        if len(same) != 1:
            raise Problem("unknown_thing", t(f"Không rõ thiết bị nào là “{said}”. Dùng key trong rooms --status.", f"Not clear which device “{said}” is. Use the key from rooms --status."))
        if room:
            same[0]["hint"] = room if room in h.areas else areas.get(flat(room)) or f"new:{_clean(room)}"
        if names.get(said):
            same[0]["new_name"] = _clean(names[said])


def _clean(text) -> str:
    text = " ".join(str(text or "").split())
    if not 1 <= len(text) <= _LIMIT or not re.search(r"\w", text):
        raise Problem("bad_name", t(f"Tên cần từ 1 tới {_LIMIT} ký tự.", f"A name needs 1 to {_LIMIT} characters."))
    return text


# ---- the page ----

_CSS = """
main{max-width:1180px}footer .row{max-width:1144px}.homes{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px}.room{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 14px;min-height:96px}.room h3{display:flex;gap:8px;align-items:center;font-size:16px}.room svg,.what svg{width:20px;height:20px;fill:currentColor;flex:none}
.room p{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 0}.room p span{font-size:13px;padding:2px 9px;border-radius:99px;background:var(--bg);border:1px solid var(--line);overflow-wrap:anywhere}.room p .new{color:var(--act);border-color:var(--act)}.room.none{border-style:dashed}
.thing{display:grid;grid-template-columns:minmax(150px,1fr) minmax(180px,1.3fr) minmax(170px,1fr);gap:12px;align-items:center;padding:12px 0;border-top:1px solid var(--line)}.what{display:flex;gap:10px;align-items:center}.what small{display:block;color:var(--soft);overflow-wrap:anywhere}.thing input,.thing select,.add input{width:100%;min-height:44px}
select{font:inherit;color:inherit;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:8px 10px}select:focus-visible{outline:3px solid var(--act);outline-offset:2px}.add{display:flex;gap:10px;max-width:520px;margin:12px 0}
@media(max-width:720px){.thing{grid-template-columns:1fr;gap:8px}}
"""
_JS = """
const q=s=>[...document.querySelectorAll(s)],rows=q('.thing'),map=document.querySelector('#map'),go=document.querySelector('#go'),count=document.querySelector('#count'),fresh=document.querySelector('#fresh');
const room=r=>r.querySelector('select').value,called=r=>r.querySelector('input').value.trim(),moved=r=>room(r)!==r.dataset.room,named=r=>called(r)&&called(r)!==r.dataset.name;
const card=id=>{let c=map.querySelector('[data-id="'+CSS.escape(id)+'"]');if(!c){c=document.querySelector('#blank').cloneNode(true);c.removeAttribute('id');c.dataset.id=id;c.querySelector('b').textContent=id.slice(4);map.insertBefore(c,map.querySelector('.none'))}return c};
const draw=()=>{for(const p of q('#map p'))p.replaceChildren();let n=0;for(const r of rows){const s=document.createElement('span');s.textContent=called(r)||r.dataset.name;if(moved(r)||named(r)){n++;s.className='new'}card(room(r)).querySelector('p').append(s)}
for(const c of q('#map .room'))c.hidden=!c.querySelector('span')&&(c.dataset.id===''||c.dataset.id.startsWith('new:'));count.textContent=COUNT(n);go.disabled=!n};
const add=()=>{const name=fresh.value.trim().replace(/\\s+/g,' ').slice(0,40);if(!name)return;for(const s of q('.thing select'))if(![...s.options].some(o=>o.text===name))s.add(new Option(name,'new:'+name),s.options[s.options.length-1]);fresh.value='';document.querySelector('#added').textContent=ADDED(name)};
document.querySelector('#add').onclick=add;fresh.onkeydown=e=>{if(e.key==='Enter')add()};document.addEventListener('input',draw);draw();
go.onclick=()=>{const out={};for(const r of rows){const o={};if(moved(r))o.room=room(r);if(named(r))o.name=called(r);if(o.room!==undefined||o.name)out[r.dataset.key]=o}send({agree:true,rows:out})};
document.querySelector('#no').onclick=()=>send({agree:false});
"""


def page(h: House, rows: list) -> str:
    fresh = sorted({r["hint"] for r in rows if str(r["hint"] or "").startswith("new:")})
    rooms = [(key, a["name"]) for key, a in sorted(h.areas.items(), key=lambda row: row[1]["name"])] + [(key, key[4:]) for key in fresh]

    def line(r):
        now, want = r["area"] or "", r["area"] if r["area"] and not r.get("moved") else r["hint"] or ""
        options = "".join(f'<option value="{esc(key)}"{" selected" if key == want else ""}>{esc(name)}{t(" (phòng mới)", " (new room)") if key.startswith("new:") else ""}</option>' for key, name in rooms)
        tag = f' <span class="tag info">{t("gợi ý", "suggested")}</span>' if want != now or r.get("new_name") else ""
        mark = {"panel": "devices", "sense": "thermometer"}.get(r["kind"]) or KINDS[r["kind"]][0]
        return (
            f'<div class="thing" data-key="{esc(r["key"])}" data-room="{esc(now)}" data-name="{esc(r["name"])}"><div class="what">{icon(mark)}<div>{esc(t(*WORDS[r["kind"]]))}{tag}<small>{esc(r["name"])}{" · " + esc(r["maker"]) if r["maker"] else ""}</small></div></div>'
            f'<input maxlength="{_LIMIT}" aria-label="{t("Tên", "Name")}" value="{esc(r.get("new_name") or r["name"])}"><select aria-label="{t("Phòng", "Room")}">{options}<option value=""{"" if want else " selected"}>{t("Chưa chọn phòng", "No room yet")}</option></select></div>'
        )

    cards = "".join(f'<div class="room" data-id="{esc(key)}"><h3>{icon(about(kind_of_room(name))[0])}<b>{esc(name)}</b></h3><p></p></div>' for key, name in rooms)
    cards += f'<div class="room" id="blank" data-id="new:" hidden><h3>{icon("home")}<b></b></h3><p></p></div>'
    todo, placed = [r for r in rows if not r["area"]], [r for r in rows if r["area"]]
    parts = [
        f"<main><h1>{t('Xếp thiết bị vào phòng', 'Put devices in rooms')}</h1><p>{t('Chọn phòng, sửa tên cho dễ gọi. Nhà của bạn hiện ngay bên dưới; chưa bấm Đồng ý thì chưa có gì thay đổi, và lùi lại được.', 'Choose the room and a name you would say. The home below follows at once; nothing changes before you press Agree, and it can be undone.')}</p>",
        f'<h2>{t("Nhà của bạn sẽ như thế này", "Your home will look like this")}</h2><div class="homes" id="map">{cards}<div class="room none" data-id=""><h3>{icon("bell")}<b>{t("Chưa có phòng", "No room")}</b></h3><p></p></div></div>',
        f'<div class="add"><input id="fresh" maxlength="{_LIMIT}" placeholder="{t("Thêm phòng, ví dụ Phòng bé Na", "Add a room, for example Guest room")}"><button type="button" id="add">{t("Thêm", "Add")}</button></div><p id="added" class="soft" role="status"></p>',
    ]
    if todo:
        parts.append(f'<section class="card"><h2 style="margin:0 0 8px">{t("Chưa có phòng", "No room yet")} ({len(todo)})</h2>{"".join(map(line, todo))}</section>')
    if placed:
        parts.append(f'<section class="card"><details{"" if todo and not any(r.get("new_name") or r.get("moved") for r in placed) else " open"}><summary>{t("Đã có phòng, mở ra nếu muốn đổi", "Already in a room, open to change")} ({len(placed)})</summary>{"".join(map(line, placed))}</details></section>')
    parts.append(f'</main><footer><div class="row"><span id="count" class="soft"></span><span id="say" role="alert" class="critical"></span><span class="row"><button type="button" id="no">{t("Từ chối", "Decline")}</button><button type="button" class="main" id="go">{t("Đồng ý", "Agree")}</button></span></div></footer>')
    script = "const COUNT=n=>`" + t("${n} thiết bị sẽ đổi", "${n} devices will change") + "`,ADDED=n=>`" + t("Đã thêm ${n} vào danh sách phòng.", "Added ${n} to the list of rooms.") + "`;"
    return shell(t("Xếp thiết bị vào phòng", "Put devices in rooms"), "".join(parts), script + _JS, _CSS)


def read_answer(data: dict, h: House, rows: list) -> dict:
    """Only devices the page showed, rooms that exist, and names of a sane length."""
    if data.get("agree") is not True:
        return {"agree": False}
    known, clean = {r["key"] for r in rows}, {}
    for key, said in data["rows"].items():
        if key not in known:
            raise Problem("unknown_thing", t("Thiết bị này không còn. Hãy mở lại trang.", "That device is gone. Open the page again."))
        one = clean[key] = {}
        if "room" in said:
            room = str(said["room"])
            if room and room not in h.areas and not room.startswith("new:"):
                raise Problem("unknown_room", t("Phòng này không còn. Hãy mở lại trang.", "That room is gone. Open the page again."))
            one["room"] = f"new:{_clean(room[4:])}" if room.startswith("new:") else room
        if said.get("name"):
            one["name"] = _clean(said["name"])
    return {"agree": True, "rows": clean}


# ---- do it ----


def _rename(ha: HA, key: str, name) -> None:
    kind, _, ident = key.partition(":")
    if kind == "device":
        ha.ask("config/device_registry/update", device_id=ident, name_by_user=name)
    else:
        ha.ask("config/entity_registry/update", entity_id=ident, name=name)


def apply(ha: HA, h: House, rows: list, wanted: dict) -> dict:
    """Entity ids stay as they are, so automations and dashboards keep working."""
    known, back = {r["key"]: r for r in rows}, {"rooms": {}, "names": {}, "areas": []}
    made = {flat(a["name"]): key for key, a in h.areas.items()}
    try:
        for key, said in wanted.items():
            one, kind, ident = known[key], *key.split(":", 1)
            if "room" in said:
                room = said["room"] or None
                if room and room.startswith("new:"):
                    name = room[4:]
                    if flat(name) not in made:
                        made[flat(name)] = ha.ask("config/area_registry/create", name=name)["area_id"]
                        back["areas"].append(made[flat(name)])
                    room = made[flat(name)]
                back["rooms"][key] = (h.devices[ident] if kind == "device" else h.entities[ident]).get("area_id")
                set_room(ha, key, room)
            if said.get("name"):
                back["names"][key] = h.devices[ident].get("name_by_user") if kind == "device" else h.entities[ident].get("name")
                _rename(ha, key, said["name"])
                if kind == "device" and len(one["entities"]) == 1:  # many older integrations name the entity by itself
                    only = one["entities"][0]
                    if flat(said["name"]) not in flat(ha.get(f"/api/states/{only}")["attributes"].get("friendly_name")):
                        back["names"][f"entity:{only}"] = h.entities[only].get("name")
                        _rename(ha, f"entity:{only}", said["name"])
    finally:
        if back["rooms"] or back["names"] or back["areas"]:
            remember("rooms", t(f"phòng và tên của {len(wanted)} thiết bị", f"rooms and names of {len(wanted)} devices"), back)
    return {"moved": len(back["rooms"]), "renamed": sum("name" in said for said in wanted.values()), "new_rooms": len(back["areas"])}


def take_back(ha: HA, data: dict) -> None:
    for key, area in data["rooms"].items():
        set_room(ha, key, area)
    for key, name in data["names"].items():
        _rename(ha, key, name)
    used = {row.get("area_id") for kind in ("device", "entity") for row in ha.ask(f"config/{kind}_registry/list")}
    for area in data["areas"]:
        if area not in used:  # the customer may have put more in it since
            ha.ask("config/area_registry/delete", area_id=area)


def job(job) -> None:
    ha, asked = running(), load("rooms-ask.json") or {}
    h = House(ha)
    rows = things(h)
    if not rows:
        raise Problem("no_devices", t("Home Assistant chưa có thiết bị nào để xếp phòng.", "Home Assistant has no device to put in a room yet."))
    for r in rows:
        r["before"] = r["hint"]
    plan(h, rows, asked)
    for r in rows:
        r["moved"] = bool(r["area"]) and r["hint"] not in (None, r["area"], r.pop("before"))
    ha.close()

    def answer(data):
        said = read_answer(data, h, rows)
        if not said["agree"]:
            return message(t("Đã nhận. Mọi thứ giữ nguyên.", "Got it. Everything stays as it is.")), said
        return message(t("Đã nhận. Đang xếp phòng, bạn có thể đóng trang này.", "Got it. Putting things in place, you can close this page."), good=True), said

    said = Page(lambda _: page(h, rows), answer).run(job, t("Đã mở trang xếp phòng. Hãy xem từng thiết bị rồi bấm Đồng ý hoặc Từ chối.", "The page with rooms is open. Look at each device, then press Agree or Decline."), sketch=True)
    if not said:
        return
    if not said["agree"] or not said["rows"]:
        job.set(state="done", result={"moved": 0, "renamed": 0, "new_rooms": 0}, say=t("Không đổi gì.", "Nothing was changed."))
        return
    ha = running()
    try:
        done = apply(ha, h, rows, said["rows"])
    finally:
        ha.close()
    note("rooms", **done)
    left = len([r for r in rows if not r["area"] and not (said["rows"].get(r["key"]) or {}).get("room")])
    job.set(state="done", result={**done, "left": left}, say=t(f"Đã xếp {done['moved']} thiết bị vào phòng, đổi tên {done['renamed']}, tạo {done['new_rooms']} phòng mới.", f"Placed {done['moved']} devices, renamed {done['renamed']}, made {done['new_rooms']} new rooms."))
