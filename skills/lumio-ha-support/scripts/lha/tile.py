"""One tile of a Lumio panel: its controls, what it shows, its picture, name and colour (app 1.2.2).

What a tile can be asked for comes from the panel (`card_look` of its layout select), the words for it from the
integration, and every picture is drawn by the panel itself. So a later app needs no new list here."""

from __future__ import annotations

import json
import re
import threading
import time

from .core import HA, Problem, connection, hide, load, note, running, t
from .energy import plain_words
from .fixes import remember
from .house import LUMIO, House, panel_page
from .pages import data, esc, message, shell
from .panel import COLOURS
from .solar import page_name
from .web import Page

STATIC = "/lumio_panel_static"
FIELDS = {  # in the order of the page
    "rows": ("Hàng nút", "Controls"),
    "hide": ("Hiện trên thẻ", "On the tile"),
    "number": ("Số lớn", "Large number"),
    "decimals": ("Số lẻ", "Decimals"),
    "picture": ("Hình", "Picture"),
    "name": ("Tên trên thẻ", "Name on the tile"),
    "color": ("Màu khi đang bật", "Colour while on"),
}
NAMED = {"rows": "row_", "hide": "part_", "picture": "picture_"}  # field -> how its codes are called in the words
NUMBER = {"room": ("Nhiệt độ phòng", "Room temperature"), "set": ("Nhiệt độ đã đặt", "Set temperature")}
MAX_NAME, MAX_IDEAS = 40, 4
ITS_OWN = ("energy_solar",)  # arranged by solar.py
NEEDS_APP = ("Chỉnh từng thẻ cần ứng dụng Lumio Panel 1.2.2 trên màn và bản tiện ích Lumio đi cùng. Hãy cập nhật cả hai trước.", "Changing single tiles needs the Lumio Panel app 1.2.2 on the panel and the Lumio integration that came with it. Update both first.")
OFFLINE = ("not_loaded", "disconnected", "timeout")


# ---- what the panels say ----


def words(ha: HA) -> dict:
    """code -> (vi, en), as the editor of the integration calls it. {}: the codes are shown as they are."""
    try:
        text = ha.get(f"{STATIC}/lumio-card-text.js")
    except (Problem, OSError):
        return {}
    return {key: (vi, en) for key, vi, en in re.findall(r'(\w+): \["([^"\\]*)", "([^"\\]*)"\]', str(text))}


def called(told: dict, field: str, code: str) -> str:
    return t(*told.get(NAMED[field] + code, (code.replace("_", " "),) * 2))


def card_of(tile: str) -> str:
    """Another style of a tile of the panel's own is the same tile."""
    return tile.split("@")[0]


def kind_of(look: dict, card: str) -> dict | None:
    """What the panel says such a tile can be asked for."""
    place, key = ("domains", card.split(".")[0]) if "." in card else ("widgets", card)
    return next((k for k in look["kinds"] if key in k.get(place, [])), None) if card not in ITS_OWN else None


def panels(h: House) -> list:
    """Every connected panel: its tiles on saved pages, and what it can be asked for (None: an older app)."""
    found = []
    for entity, state in h.states.items():
        a, row = state["attributes"], h.entities.get(entity) or {}
        if row.get("platform") != LUMIO or not entity.startswith("select.") or not {"blocks", "revision", "layout_version"} <= set(a):
            continue
        tiles, grids = {}, a.get("grids") or {}
        for page, rows in (a.get("pages") or {}).items():
            for tile in rows or []:
                one = tiles.setdefault(card_of(tile["id"]), {"where": [], "w": 0, "h": 0})
                one["where"].append(page_name(h, page))
                if tile["w"] * tile["h"] > one["w"] * one["h"]:  # drawn as it is where it is largest
                    one.update(id=tile["id"], w=tile["w"], h=tile["h"], grid=grids.get(page))
        found.append({"id": row["device_id"], "name": h.device_name(row["device_id"]), "entity": entity, "look": a.get("card_look"), "tiles": tiles})
    return sorted(found, key=lambda p: (p["look"] is None, p["name"]))


def _some(h: House, only: str | None) -> list:
    boards = panels(h)
    if not boards:
        raise Problem("no_panel", t("Chưa thấy màn Lumio nào đang nối. Hãy kiểm màn đang bật và đã ghép.", "No connected Lumio panel was found. Check that it is on and paired."))
    if only:
        boards = [p for p in boards if plain_words(only).strip() in plain_words(p["name"]) or only == p["id"]]
        if not boards:
            raise Problem("no_panel", t("Không có màn nào tên như vậy.", "No panel has such a name."))
    return boards


def title_of(h: House, card: str, told: dict) -> str:
    own = {"clock": ("Đồng hồ", "Clock"), "weather": ("Thời tiết", "Weather"), "lumio_house": ("Cả nhà", "Whole home")}
    return h.name(card) if "." in card else t(*own.get(card, (card, card)))


def described(look: dict, told: dict) -> list:
    """A look in words, for the assistant and the log."""
    out = []
    for field, title in FIELDS.items():
        if field not in look:
            continue
        value = look[field]
        if field in ("rows", "hide"):
            says = ", ".join(called(told, field, code) for code in value)
        elif field == "picture":
            says = called(told, field, value)
        elif field == "number":
            says = t(*NUMBER.get(value, (value, value)))
        else:
            says = str(value)
        out.append(f"{t('Ẩn', 'Hidden') if field == 'hide' else t(*title)}: {says}")
    return out


def _link(h: House, panel: dict, card: str) -> dict:
    page = panel_page(h, panel["id"])
    return {"edit_in_home_assistant": f"{page}?card={card}"} if page else {}


def status(ha: HA, only: str | None = None, tile: str | None = None) -> dict:
    """For the assistant: which tiles there are and what each kind can be asked for."""
    h, told = House(ha), words(ha)
    boards, kinds, rows = _some(h, only), {}, []
    for p in boards:
        if not p["look"]:
            rows.append({"panel": p["name"], "can_change": False, "why": t(*NEEDS_APP)})
            continue
        cards = [find(h, p, tile, told)] if tile else list(p["tiles"])
        there = []
        for card in cards:
            kind, now = kind_of(p["look"], card), p["look"]["cards"].get(card) or {}
            if not kind:
                continue
            name = card.split(".")[0]
            kinds[name] = {**{f: {c: called(told, f, c) for c in (p["look"]["pictures"] if f == "picture" else kind[f])} for f in ("rows", "hide") if kind.get(f)}, **{f: t(*FIELDS[f]) for f in kind["has"] if f in FIELDS}}
            there.append({"tile": card, "name": title_of(h, card, told), "pages": p["tiles"].get(card, {}).get("where", []), **({"now": described(now, told)} if now else {}), **(_link(h, p, card) if tile else {})})
        rows.append({"panel": p["name"], "can_change": True, "tiles": there, "changed": len(p["look"]["cards"])})
    able = next((p for p in boards if p["look"]), None)
    return {
        "panels": rows, "kinds": kinds,
        **({"pictures": {c: called(told, "picture", c) for c in able["look"]["pictures"]}, "colors": list(COLOURS)} if able else {}),
        "say": t("Trang chưa tự xếp thì không liệt kê ở đây, nhưng vẫn chỉnh được: gọi tile --tile \"tên thiết bị\".", "Pages nobody arranged are not listed here; their tiles can be changed all the same: tile --tile \"name of the device\"."),
    }


def find(h: House, panel: dict, wanted: str, told: dict) -> str:
    """The tile the customer means: by its id, or by words of its name and room. Those on saved pages go first."""
    wanted = wanted.strip()
    if kind_of(panel["look"], wanted) and (wanted in h.states or "." not in wanted):
        return wanted
    if wanted in ITS_OWN:
        raise Problem("solar_tile", t("Thẻ Điện mặt trời chỉnh bằng lệnh solar.", "The Solar tile is arranged with the command solar."))
    asked = set(plain_words(wanted).split())

    def fits(card):
        room = (h.areas.get(h.area_of(card)) or {}).get("name") or ""
        return asked <= set(plain_words(f"{title_of(h, card, told)} {room} {(panel['look']['cards'].get(card) or {}).get('name', '')}").split())

    everything = [e for e in h.states if "." in e and not (h.entities.get(e) or {}).get("hidden_by")]
    for cards in (panel["tiles"], everything):
        same = [c for c in cards if kind_of(panel["look"], c) and fits(c)] if asked else []
        if len(same) == 1:
            return same[0]
        if same:
            raise Problem("which_tile", t("Có nhiều thẻ giống tên này, hãy hỏi khách muốn chỉnh thẻ nào.", "Several tiles match; ask the customer which one."), tiles=[{"tile": c, "name": title_of(h, c, told), "room": (h.areas.get(h.area_of(c)) or {}).get("name")} for c in same[:12]])
    raise Problem("no_tile", t(f"Không thấy thẻ “{wanted}” chỉnh được trên màn {panel['name']}. Xem tile --status.", f"No tile “{wanted}” that can be changed on {panel['name']}. See tile --status."))


# ---- a look ----


def parse(rows: list) -> dict:
    """rows=target,blow name=Ấm bếp color=blue -> a look. An empty value: back to how Lumio has it."""
    out = {}
    for row in rows:
        field, sign, value = row.partition("=")
        if field not in FIELDS or not sign:
            raise Problem("unknown_field", t(f"Không có mục “{field}”.", f"There is no “{field}”."), fields=list(FIELDS))
        value = value.strip()
        out[field] = None if not value else [c for c in re.split(r"[\s,;]+", value.lower()) if c] if field in ("rows", "hide") else int(value) if field == "decimals" and value.isdigit() else COLOURS.get(value.lower(), value) if field == "color" else value
    return out


def can_of(look: dict, card: str, drawing: dict | None) -> dict:
    """field -> what it takes, for this very device when the panel drew it."""
    kind, told = kind_of(look, card), drawing or {}
    has = [f for f in kind["has"] if f == "name" or not drawing or f in told.get("has", kind["has"])]
    can = {"rows": (told.get("rows") or {}).get("all", [] if drawing else kind.get("rows", [])), "hide": (told.get("parts") or {}).get("all", [] if drawing else kind.get("hide", []))}
    can.update({"number": list(NUMBER) if "number" in has else [], "decimals": [0, 1, 2, 3] if "decimals" in has else [], "picture": look["pictures"] if "picture" in has else []})
    return {**{f: v for f, v in can.items() if v}, **{f: True for f in ("name", "color") if f in has}}


def allowed(can: dict, asked: dict) -> dict:
    """The look as the panel takes it, without what is as Lumio has it anyway. Raises when it does not."""
    out = {}
    for field, value in asked.items():
        if field not in FIELDS:
            raise Problem("unknown_field", t(f"Không có mục “{field}”.", f"There is no “{field}”."), fields=list(FIELDS))
        if value in (None, "", []) or (field == "number" and value == "room"):
            continue
        good = field in can
        if good and field in ("rows", "hide"):
            good = isinstance(value, list) and len(set(map(str, value))) == len(value) and set(value) <= set(can[field])
        elif good and field == "name":
            good = isinstance(value, str) and len(value) <= MAX_NAME and value.isprintable()
        elif good and field == "color":
            good = isinstance(value, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", value) is not None
        elif good:
            good = type(value) in (int, str) and value in can[field]
        if not good:
            raise Problem("not_on_tile", t(f"Thẻ này không nhận mục {t(*FIELDS[field])}: {value}.", f"This tile does not take {t(*FIELDS[field])}: {value}."), can={f: v for f, v in can.items()})
        out[field] = value.strip() if field == "name" else value
    return {f: out[f] for f in FIELDS if f in out and out[f] != ""}


def change_of(before: dict, after: dict) -> dict:
    """What to send to get from one look to the other; None gives a field back to Lumio."""
    return {f: after.get(f) for f in FIELDS if before.get(f) != after.get(f)}


# ---- the pictures, drawn by the panel ----


class Drawer:
    """Asks the panel for one drawing at a time. Nothing is saved on the panel."""

    def __init__(self, ha: HA, panel: dict, tile: dict):
        self._ha, self._panel, self._lock = ha, panel["id"], threading.Lock()
        grid = tile.get("grid") or {}
        self._tile = {"id": card_of(tile["id"]), "w": tile["w"], "h": tile["h"], **({"cols": grid["cols"], "rows": grid["rows"]} if grid.get("cols") and grid.get("rows") else {})}

    def __call__(self, look: dict, tries: int = 3) -> dict:
        """The drawing, or {"error": "offline" | "failed"}."""
        card = {**self._tile, **({"look": look} if look else {})}
        with self._lock:
            for left in range(tries - 1, -1, -1):
                try:
                    told = self._ha.ask(f"{LUMIO}/draw_card", 30, device_id=self._panel, card=card)
                    return told if re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", told["jpeg"]) else {"error": "failed"}
                except Problem as err:
                    key = err.more.get("key")
                    if key in OFFLINE:
                        return {"error": "offline"}
                    if key != "busy" or not left:
                        return {"error": "failed"}
                    time.sleep(2)
                except (OSError, KeyError, TypeError):  # the line was cut; the next try opens a new one
                    if not left:
                        return {"error": "offline"}
            return {"error": "failed"}


def _shapes(ha: HA, codes: list) -> dict:
    """The small pictures of the integration, inside the page. {}: names only."""
    import base64

    out = {}
    for code in codes:
        try:
            raw = ha.get(f"{STATIC}/shapes/{code}.webp")
        except (Problem, OSError):
            raw = None
        if not isinstance(raw, bytes):
            return {}
        out[code] = "data:image/webp;base64," + base64.b64encode(raw).decode()
    return out


# ---- the page ----

_CSS = """
main{max-width:1120px}footer .row{max-width:1084px}.two{display:grid;grid-template-columns:minmax(280px,440px) 1fr;gap:22px;align-items:start}.big{position:sticky;top:14px;margin:0}.screen{background:#0b0d11;border-radius:20px;padding:22px;display:grid;place-items:center;min-height:190px;color:#c9cfda;text-align:center}
.screen img{display:block;max-width:100%;max-height:340px;height:auto;transition:opacity .15s}.screen.late img{opacity:.45}figcaption{font-size:14px;color:var(--soft);margin-top:8px;min-height:44px}
.ideas{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:12px}.ideas button{flex-direction:column;align-items:flex-start;text-align:left;gap:6px;padding:10px;border-radius:14px;font-weight:400}.ideas button[aria-pressed=true]{outline:3px solid var(--act)}.ideas span.pic{align-self:stretch;background:#0b0d11;border-radius:10px;padding:10px;display:grid;place-items:center;height:128px}.ideas img{max-width:100%;max-height:108px}
fieldset{border:1px solid var(--line);background:var(--card);border-radius:14px;padding:12px 16px 14px;margin:0 0 14px;min-width:0}legend{font-weight:600;font-size:17px;padding:0 6px}ol{list-style:none;margin:0;padding:0}ol li{display:flex;align-items:center;gap:8px;border-top:1px solid var(--line);padding:6px 0;margin:0}ol li:first-child{border-top:0}ol li span{flex:1}ol li button{min-width:44px;padding:8px;justify-content:center}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}.chips label{border:1px solid var(--line);border-radius:10px;padding:4px 12px;min-height:44px;cursor:pointer}.chips label:has(input:checked){border-color:var(--act);box-shadow:inset 0 0 0 1px var(--act)}.chips label:has(input:focus-visible){outline:3px solid var(--act);outline-offset:2px}
.pics label{flex-direction:column;justify-content:center;gap:2px;width:92px;padding:8px 4px;font-size:13px;text-align:center}.pics img{width:44px;height:44px;object-fit:contain}.pics input,.dots input{position:absolute;opacity:0;pointer-events:none}.dots span.dot{width:26px;height:26px;border-radius:50%;background:var(--c);box-shadow:0 0 0 1px var(--line)}.dots label{padding:4px 9px}
input[type=text]{width:100%;min-height:44px}input[type=color]{width:52px;height:40px;padding:3px}[hidden]{display:none!important}@media(max-width:760px){.two{grid-template-columns:1fr}.big{top:0;z-index:2;background:var(--bg);padding:8px 0}.screen{min-height:120px;padding:12px}.screen img{max-height:200px}}
"""
_JS = """
const $=q=>document.querySelector(q),LIVE=typeof SEAL==='undefined',img=$('#now'),screen=$('.screen'),cap=$('#cap'),go=$('#go');
const ORDER=FIELDS.map(f=>f[0]),empty=v=>v==null||v===''||v==='room'||Array.isArray(v)&&!v.length;
const tidy=l=>{const o={};for(const f of ORDER)if(!empty(l[f]))o[f]=l[f];return o},key=l=>JSON.stringify(tidy(l));
const drawn=new Map(IDEAS.filter(i=>i.told.jpeg).map(i=>[key(i.look),i.told]));let look={...IDEAS[START].look},told=IDEAS[START].told,asking=false,timer;
const el=(tag,props={},...kids)=>{const e=document.createElement(tag);for(const[k,v]of Object.entries(props))k in e?e[k]=v:e.setAttribute(k,v);e.append(...kids);return e};
const rows=()=>look.rows?.length?look.rows:told.rows?.meant??[],rowName=c=>(c==='vane'&&told.has?.includes('side_vane')&&NAMES.rows.vane_up)||NAMES.rows[c]||c;
const say2=text=>{cap.textContent=text};
const set=(field,value,wait=0)=>{look={...look};if(empty(value))delete look[field];else look[field]=value;show();paint(wait)};
function paint(wait){clearTimeout(timer);const have=drawn.get(key(look));if(have){told=have;show();return}
screen.classList.add('late');if(!LIVE){say2(W.chat);return}say2(W.drawing);timer=setTimeout(ask,wait)}
async function ask(){if(asking)return;const mine=key(look);asking=true;let got;try{const r=await fetch(location.pathname+'?draw='+encodeURIComponent(mine));got=await r.json()}catch(e){got={error:'gone'}}asking=false;
if(got.jpeg)drawn.set(mine,got);if(mine!==key(look)){paint(0);return}if(got.jpeg){told=got;show()}else say2(W[got.error]||W.failed)}
function button(text,label,run,off){return el('button',{type:'button',textContent:text,title:label,ariaLabel:label,disabled:!!off,onclick:run})}
function drawRows(){const box=$('#f-rows');if(!box)return;const list=rows().filter(c=>CAN.rows.includes(c)),shown=told.rows?.shown,fresh=drawn.has(key(look));
box.querySelector('ol').replaceChildren(...list.map((c,i)=>{const swap=j=>()=>{const n=[...list];[n[i],n[j]]=[n[j],n[i]];set('rows',n)},waits=fresh&&shown&&!shown.includes(c);
return el('li',{},el('span',{textContent:(i+1)+'. '+rowName(c)+(waits?' · '+W.waits:'')}),button('↑',W.up+' '+rowName(c),swap(i-1),!i),button('↓',W.down+' '+rowName(c),swap(i+1),i===list.length-1),button('✕',W.drop+' '+rowName(c),()=>set('rows',list.filter(x=>x!==c)),list.length<2))}));
box.querySelector('.chips').replaceChildren(...CAN.rows.filter(c=>!list.includes(c)).map(c=>el('button',{type:'button',textContent:'+ '+rowName(c),onclick:()=>set('rows',[...list,c])})))}
function show(){const have=drawn.get(key(look));if(have){img.src='data:image/jpeg;base64,'+have.jpeg;img.hidden=false;screen.classList.remove('late');$('#none').hidden=true;
say2(have.rows&&!have.rows.shown.length?W.small:look.color&&!have.glows?W.off:W.same)}
drawRows();for(const i of document.querySelectorAll('[data-part]'))i.checked=!(look.hide??[]).includes(i.dataset.part);
for(const i of document.querySelectorAll('[data-field]')){const v=look[i.dataset.field];if(i.type==='radio')i.checked=i.value===String(v??'');else if(i!==document.activeElement)i.value=i.type==='color'?v||'#6EBDFF':v??''}
const own=$('[data-field=color][type=color]');if(own)$('#own').checked=!!look.color&&!COLORS.includes(look.color.toUpperCase());
for(const b of document.querySelectorAll('.ideas button'))b.ariaPressed=String(key(IDEAS[+b.dataset.at].look)===key(look));
const changed=key(look)!==key(BEFORE),also=document.querySelectorAll('[data-also]:checked').length;go.disabled=!changed&&!also;$('#count').textContent=changed?W.changed:W.nothing}
for(const b of document.querySelectorAll('.ideas button'))b.onclick=()=>{look={...IDEAS[+b.dataset.at].look};show();paint(0)};
for(const i of document.querySelectorAll('[data-part]'))i.onchange=()=>set('hide',CAN.hide.filter(c=>!document.querySelector('[data-part="'+c+'"]').checked));
for(const i of document.querySelectorAll('[data-field]')){const f=i.dataset.field;i.addEventListener(i.type==='radio'?'change':'input',()=>set(f,f==='decimals'&&i.value!==''?+i.value:i.type==='color'?i.value.toUpperCase():i.value,i.type==='radio'?0:400))}
if($('#own'))$('#own').onchange=()=>set('color',$('[data-field=color][type=color]').value.toUpperCase());
for(const i of document.querySelectorAll('[data-also]'))i.onchange=show;
img.onerror=()=>{img.hidden=true};show();if(!drawn.has(key(look)))say2(W[told.error]||W.failed);
go.onclick=()=>send({agree:true,look:tidy(look),also:[...document.querySelectorAll('[data-also]:checked')].map(i=>i.dataset.also)});$('#no').onclick=()=>send({agree:false});
"""


def _form(can: dict, told: dict, shapes: dict) -> str:
    """One group for every field this tile takes."""

    def choices(field, rows):
        return "".join(f'<label><input type="radio" name="{field}" data-field="{field}" value="{esc(value)}">{more}{esc(text)}</label>' for value, text, more in rows)

    body = {}
    if "rows" in can:
        body["rows"] = f'<p class="soft">{t("Hàng trên cùng đứng trước. Thẻ thiếu chỗ thì bỏ từ hàng cuối.", "The first row comes first. Without enough room the last ones are left out.")}</p><ol></ol><div class="chips"></div>'
    if "hide" in can:
        body["hide"] = '<div class="chips">' + "".join(f'<label><input type="checkbox" data-part="{esc(c)}"> {esc(called(told, "hide", c))}</label>' for c in can["hide"]) + "</div>"
    if "number" in can:
        body["number"] = f'<div class="chips">{choices("number", [("" if k == "room" else k, t(*v), "") for k, v in NUMBER.items()])}</div>'
    if "decimals" in can:
        body["decimals"] = f'<div class="chips">{choices("decimals", [("", t("Tự động", "Automatic"), ""), *((n, n, "") for n in can["decimals"])])}</div>'
    if "picture" in can:
        body["picture"] = f'<div class="chips pics">{choices("picture", [("", t("Tự nhận", "Automatic"), ""), *((c, called(told, "picture", c), f"""<img src="{shapes[c]}" alt="">""" if c in shapes else "") for c in can["picture"])])}</div>'
    if "name" in can:
        body["name"] = f'<input type="text" data-field="name" maxlength="{MAX_NAME}" aria-label="{t(*FIELDS["name"])}" placeholder="{t("Để trống: dùng tên trong Home Assistant", "Empty: the name in Home Assistant")}"><p class="soft">{t("Chỉ đổi trên màn này, Home Assistant giữ nguyên.", "Only on this panel. Home Assistant stays as it is.")}</p>'
    if "color" in can:
        dots = choices("color", [("", t("Màu gốc", "Own colour"), ""), *((v, t(*told.get(f"color_{k}", (k, k))), f'<span class="dot" style="--c:{v}"></span>') for k, v in COLOURS.items())])
        body["color"] = f'<div class="chips dots">{dots}<label><input type="radio" name="color" id="own"><input type="color" data-field="color" style="position:static;opacity:1;pointer-events:auto" aria-label="{t("Màu khác", "Another colour")}"> {t("Màu khác", "Another")}</label></div>'
    return "".join(f'<fieldset id="f-{f}"><legend>{t(*FIELDS[f])}</legend>{body[f]}</fieldset>' for f in FIELDS if f in body)


def page(head: str, place: str, rows: list, before: dict, can: dict, told: dict, shapes: dict, others: list) -> str:
    start = next((i for i, row in enumerate(rows) if row["id"] not in ("now", "plain")), next((i for i, row in enumerate(rows) if row.get("first")), 0))
    parts = [f"<main><h1>{esc(head)}</h1><p>{esc(place)}. {t('Hình do chính màn vẽ. Màn chỉ đổi khi bạn bấm Đồng ý, và lùi lại được.', 'The panel itself draws the pictures. It changes only after you press Agree, and this can be undone.')}</p>"]
    if len(rows) > 1:
        parts.append(f'<h2>{t("Chọn một kiểu", "Choose one")}</h2><div class="ideas">' + "".join(
            f'<button type="button" data-at="{i}" aria-pressed="false"><span class="pic">' + (f'<img src="data:image/jpeg;base64,{row["told"]["jpeg"]}" alt="">' if row["told"].get("jpeg") else "") + f'</span><b>{esc(row["title"])}</b>' + (f'<span class="soft">{esc(row["why"])}</span>' if row.get("why") else "") + "</button>"
            for i, row in enumerate(rows)) + "</div>")
    parts.append(
        f'<h2>{t("Chỉnh thêm theo ý bạn", "Change it your way")}</h2><div class="two"><figure class="big"><div class="screen"><img id="now" alt="{esc(head)}" hidden><span id="none">{t("Chưa có hình xem thử", "No picture yet")}</span></div><figcaption id="cap" role="status"></figcaption></figure><div>{_form(can, told, shapes)}'
        + (f'<fieldset><legend>{t("Làm giống vậy trên màn khác", "Do the same on other panels")}</legend><div class="chips">{"".join(f"""<label><input type="checkbox" data-also="{esc(o["id"])}"> {esc(o["name"])}</label>""" for o in others)}</div></fieldset>' if others else "")
        + "</div></div></main>"
    )
    parts.append(f'<footer><div class="row"><span id="count" class="soft"></span><span id="say" role="alert" class="critical"></span><span class="row"><button type="button" id="no">{t("Từ chối", "Decline")}</button><button type="button" class="main" id="go">{t("Đồng ý, đổi thẻ này", "Agree, change this tile")}</button></span></div></footer>')
    consts = {
        "IDEAS": [{"look": r["look"], "told": r["told"]} for r in rows], "START": start, "BEFORE": before, "CAN": can, "FIELDS": [[f] for f in FIELDS], "COLORS": list(COLOURS.values()),
        "NAMES": {"rows": {**{c: called(told, "rows", c) for c in can.get("rows", [])}, **({"vane_up": called(told, "rows", "vane_up")} if "row_vane_up" in told else {})}},
        "W": {
            "drawing": t("Màn đang vẽ…", "The panel is drawing…"), "same": t("Hình do màn vẽ, đúng như sẽ hiện.", "Drawn by the panel, as it will look."),
            "small": t("Thẻ cỡ này chưa có chỗ cho hàng nút. Phóng to thẻ trên màn để thấy.", "A tile this size has no room for controls. Make it larger on the panel to see them."),
            "off": t("Thiết bị đang tắt nên chưa thấy màu. Bật lên là màu hiện.", "The device is off, so its colour does not show yet. It will once it is on."),
            "chat": t("Khung này không gọi được màn nên hình chưa theo thay đổi vừa rồi. Bạn vẫn đồng ý được, màn sẽ đổi đúng như đã chọn.", "This frame cannot reach the panel, so the picture does not follow your last change. You can still agree; the panel will do what you chose."),
            "offline": t("Màn đang mất kết nối nên chưa vẽ được.", "The panel is offline, so it cannot draw."), "failed": t("Màn chưa vẽ được hình xem thử. Bạn vẫn chỉnh và đồng ý được.", "The panel could not draw a picture. You can still change things and agree."),
            "gone": t("Trang này đã hết hạn. Hãy quay lại cửa sổ trợ lý và nhờ mở lại.", "This page has expired. Go back to the assistant and ask for a new one."),
            "waits": t("cần thẻ lớn hơn", "needs a larger tile"), "up": t("Đưa lên", "Move up"), "down": t("Đưa xuống", "Move down"), "drop": t("Bỏ", "Remove"), "changed": t("Thẻ sẽ đổi khi bạn đồng ý", "The tile changes when you agree"), "nothing": t("Chưa đổi gì", "Nothing changed yet"),
        },
    }
    return shell(head, "".join(parts), "".join(f"const {k}={data(v)};" for k, v in consts.items()) + _JS, _CSS)


# ---- do it ----


def _look_now(ha: HA, panel: dict) -> dict:
    return (ha.get(f"/api/states/{panel['entity']}")["attributes"].get("card_look") or {}).get("cards") or {}


def _send(ha: HA, panel: dict, card: str, change: dict) -> bool:
    """Write it, then look whether the panel reports it. Returns whether it did."""
    try:
        ha.call(f"{LUMIO}.set_card_look", {"device_id": panel["id"], "cards": {card: change}})
    except Problem as err:
        if err.more.get("key") in OFFLINE:
            raise Problem("panel_offline", t(f"Màn {panel['name']} đang mất kết nối. Có lại thì làm tiếp.", f"{panel['name']} is offline. Go on when it is back.")) from err
        raise Problem("panel_refused", t("Màn không nhận cách chỉnh này: ", "The panel did not take this: ") + hide(err.text)[:200]) from err
    end = time.monotonic() + 6
    while True:
        now = _look_now(ha, panel).get(card) or {}
        if all(now.get(f) == v for f, v in change.items()):
            return True
        if time.monotonic() > end:
            return False
        time.sleep(0.4)


def take_back(ha: HA, data: dict) -> None:
    for panel in data["panels"]:
        _send(ha, panel, data["card"], panel["old"])


def _ideas(ask: dict, can: dict, before: dict, draw: Drawer, plain: dict) -> list:
    """Now, what the customer asked for, the assistant's ideas, and how Lumio has it. No two alike."""
    rows, seen = [], []

    def add(key, title, look, why="", **more):
        if look not in seen:
            seen.append(look)
            rows.append({"id": key, "title": title, "why": why, "look": look, "told": draw(look) if look else plain, **more})

    add("now", t("Đang dùng", "Now"), before)
    if ask.get("set"):
        add("own", t("Theo ý bạn", "As you asked"), allowed(can, {**before, **ask["set"]}))
    for i, idea in enumerate((ask.get("ideas") or [])[:MAX_IDEAS]):
        add(f"idea{i}", str(idea.get("name") or t("Gợi ý", "Idea"))[:60], allowed(can, {**before, **parse_look(idea.get("look"))}), str(idea.get("why") or "")[:160])
    add("plain", t("Mặc định của Lumio", "As Lumio has it"), {}, first=bool(ask.get("plain")))
    return rows


def parse_look(look) -> dict:
    if not isinstance(look, dict):
        raise Problem("bad_plan", t("Mỗi ý tưởng cần look là một khối JSON.", "Every idea needs a look, as a JSON object."))
    color = look.get("color")
    return {**look, **({"color": COLOURS.get(color, color)} if isinstance(color, str) else {})}


_SIZE = {"light": (2, 1), "scene": (2, 1), "script": (2, 1), "alarm_control_panel": (2, 1), "lumio_house": (2, 1), "cover": (2, 2), "climate": (2, 2), "camera": (2, 2), "clock": (2, 2), "weather": (2, 2)}


def _tile(panel: dict, card: str) -> dict:
    """Where it is largest; on a page nobody arranged the panel gives it its usual size."""
    w, h = _SIZE.get(card.split(".")[0], (1, 1))
    return panel["tiles"].get(card) or {"id": card, "w": w, "h": h, "where": []}


def job(job) -> None:
    ha, ask = running(), load("tile-ask.json") or {}
    h, told = House(ha), words(ha)
    able = [p for p in _some(h, ask.get("panel")) if p["look"]]
    if not able:
        raise Problem("app_too_old", t(*NEEDS_APP))
    if len(able) > 1:
        raise Problem("which_panel", t("Có nhiều màn, hãy hỏi khách muốn chỉnh màn nào.", "There are several panels; ask the customer which one."), panels=[p["name"] for p in able])
    panel = able[0]
    card = find(h, panel, ask.get("tile") or "", told)
    others = [{"id": p["id"], "name": p["name"]} for p in panels(h) if p["look"] and p["id"] != panel["id"] and kind_of(p["look"], card)]
    tile, title = _tile(panel, card), title_of(h, card, told)
    job.step(t("Nhờ màn vẽ thẻ ", "The panel is drawing ") + title)
    draw = Drawer(connection(), panel, tile)
    plain = draw({})
    can = can_of(panel["look"], card, None if "error" in plain else plain)
    before = {f: v for f, v in (panel["look"]["cards"].get(card) or {}).items() if f in FIELDS}
    rows = _ideas(ask, can, before, draw, plain)
    shapes = _shapes(ha, can["picture"]) if "picture" in can else {}
    ha.close()

    def get(query):
        if "draw" not in query:
            return page(t("Chỉnh thẻ ", "Customize ") + title, f"{t('Màn', 'Panel')} {panel['name']}, {t('cỡ thẻ', 'size')} {tile['w']} × {tile['h']}" + (f", {t('trang', 'page')} {', '.join(dict.fromkeys(tile['where']))}" if tile["where"] else ""), rows, before, can, told, shapes, others)
        try:
            return json.dumps(draw(allowed(can, json.loads(query["draw"]))))
        except (Problem, ValueError, AttributeError, TypeError):
            return json.dumps({"error": "failed"})

    def answer(said):
        if said.get("agree") is not True:
            return message(t("Đã nhận. Thẻ giữ nguyên.", "Got it. The tile stays as it is.")), {"agree": False}
        look = allowed(can, said["look"])
        return message(t("Đã nhận. Đang đổi thẻ trên màn.", "Got it. The tile on the panel is being changed."), good=True), {"agree": True, "look": look, "also": [o["id"] for o in others if o["id"] in said.get("also", [])]}

    said = Page(get, answer).run(job, t("Đã mở trang chỉnh thẻ. Hãy chọn rồi bấm Đồng ý hoặc Từ chối.", "The page for the tile is open. Choose, then press Agree or Decline."), sketch=True)
    draw._ha.close()
    if not said:
        return
    if not said["agree"]:
        job.set(state="done", result={"changed": False}, say=t("Khách đã từ chối. Thẻ giữ nguyên.", "The customer declined. The tile stays as it is."))
        return
    job.step(t("Đổi thẻ ", "Changing ") + title)
    ha = running()
    try:
        done, failed = apply(ha, [panel, *(p for p in panels(House(ha)) if p["id"] in said["also"])], card, said["look"], title)
    finally:
        ha.close()
    note("tile", tile=card, panels=done, look=described(said["look"], told))
    say = t("Đã đổi thẻ. Nhìn lên màn xem vừa ý chưa; muốn lùi lại thì nói.", "The tile is changed. Look at the panel; say so to take it back.")
    if failed:
        say = t("Chưa đổi được trên: ", "Not changed on: ") + "; ".join(f"{f['panel']} ({f['why']})" for f in failed)
    job.set(state="done", result={"changed": bool(done), "panels": done, "failed": failed, "look": described(said["look"], told)}, say=say)


def apply(ha: HA, boards: list, card: str, look: dict, title: str) -> tuple:
    """(names of the panels that changed, those that did not and why)"""
    done, failed, back = [], [], []
    try:
        for p in boards:
            before = _look_now(ha, p).get(card) or {}
            kind = can_of(p["look"], card, None)
            change = change_of(before, {f: v for f, v in look.items() if f in kind})
            if not change:
                continue
            try:
                took = _send(ha, p, card, change)
                back.append({k: p[k] for k in ("id", "name", "entity")} | {"old": {f: before.get(f) for f in change}})
                if took:
                    done.append(p["name"])
                else:
                    failed.append({"panel": p["name"], "why": t("màn chưa báo lại", "the panel did not report back")})
            except Problem as err:
                failed.append({"panel": p["name"], "why": err.text})
    finally:
        if back:
            remember("tile", t("thẻ ", "the tile ") + title, {"card": card, "panels": back})
    return done, failed
