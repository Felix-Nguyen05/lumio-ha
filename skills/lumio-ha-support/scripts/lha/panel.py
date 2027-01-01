"""How one Lumio panel looks and behaves: brightness, screensaver, colours, sounds, simple mode.

Only settings Home Assistant can change and take back. What only the owner may decide on the panel itself
(camera, sharing data, PIN, kiosk) is not here on purpose."""

from __future__ import annotations

import time

from .core import HA, Problem, hide, load, note, running, t
from .design import icon
from .energy import plain_words
from .fixes import remember
from .house import LUMIO, House, panel_page
from .pages import esc, message, shell
from .rooms import kind_of_room
from .web import Page

SAVER = "screensaver_preset"  # the entity that carries the whole screensaver
# key -> (group, title, unit). The key is the translation key of the entity, except the three that live in the screensaver.
SETTINGS = {
    "backlight": ("screen", ("Độ sáng khi dùng", "Brightness in use"), "%"),
    "volume": ("sound", ("Âm lượng", "Volume"), "%"),
    "sfx": ("sound", ("Tiếng khi chạm", "Touch sounds"), None),
    "screensaver": ("saver", ("Bật màn chờ", "Screensaver on"), None),
    "screensaver_delay": ("saver", ("Hiện sau khi không ai chạm", "Starts after nobody touched it for"), "s"),
    SAVER: ("saver", ("Mẫu màn chờ", "Screensaver style"), None),
    "screensaver_clock": ("saver", ("Kiểu đồng hồ", "Clock"), None),
    "saver_day": ("saver", ("Độ sáng màn chờ ban ngày", "Screensaver brightness by day"), "%"),
    "saver_night": ("saver", ("Độ sáng màn chờ ban đêm", "Screensaver brightness at night"), "%"),
    "night_mode": ("saver", ("Ban đêm hiện", "At night it shows"), None),
    "simple_mode": ("home", ("Chế độ đơn giản, 4 tới 6 ô lớn", "Simple mode, 4 to 6 large tiles"), None),
    "rail_mic": ("home", ("Nút micro ở cột trái", "Microphone button on the rail"), None),
    "rail_motion": ("home", ("Biểu tượng chuyển động ở cột trái", "Motion icon on the rail"), None),
    "theme": ("colour", ("Chủ đề", "Theme"), None),
    "accent": ("colour", ("Màu nhấn", "Accent colour"), None),
    "flip_180": ("screen", ("Xoay màn 180°", "Turn the screen by 180°"), None),
}
GROUPS = {"screen": ("Màn hình", "Screen"), "saver": ("Màn chờ", "Screensaver"), "home": ("Màn chính", "Home screen"), "colour": ("Màu sắc", "Colours"), "sound": ("Âm thanh", "Sound")}
IN_SAVER = {"saver_day": (5, 40), "saver_night": (1, 10)}
NIGHT = {"clock": ("Chỉ đồng hồ", "Only the clock"), "dim": ("Như ban ngày nhưng tối hơn", "The same, only darker")}
COLOURS = {"red": "#FF5A5F", "coral": "#FF7A66", "copper": "#D9935F", "orange": "#FF9A4D", "amber": "#FFB547", "lime": "#D4D64A", "sprout": "#A6DB5C", "green": "#6FCE78", "teal": "#3DD6A8", "sky": "#4CC9E8", "blue": "#6EBDFF", "indigo": "#8C9CFF", "violet": "#8777F9", "orchid": "#D77BEA", "rose": "#FF6FA3", "silver": "#D6DAE0"}
RECIPES = {  # starting points; the customer still sees and changes every line
    "elder": ("account", ("Ông bà dùng", "For grandparents"), ("Ít ô, ô to, tiếng lớn, đồng hồ số to.", "Few large tiles, louder, a big clock."), (), {"simple_mode": True, "volume": 70, "sfx": True, "backlight": 80, "screensaver_clock": "bold", "saver_night": 5}),
    "bedroom": ("bed", ("Phòng ngủ", "Bedroom"), ("Dịu mắt, ban đêm chỉ còn đồng hồ mờ, không tiếng chạm.", "Easy on the eyes, only a faint clock at night, no touch sounds."), ("bedroom", "kids"), {"backlight": 35, "volume": 25, "sfx": False, "screensaver": True, "screensaver_delay": 60, SAVER: "minimal", "saver_day": 10, "saver_night": 1, "night_mode": "clock"}),
    "living": ("sofa", ("Phòng khách", "Living room"), ("Màn chờ cảnh động, đủ sáng để nhìn từ ghế.", "A moving screensaver, bright enough from the sofa."), ("living", "dining"), {"backlight": 65, "volume": 50, "sfx": True, "screensaver": True, "screensaver_delay": 300, SAVER: "scene", "saver_day": 20}),
    "kitchen": ("stove", ("Bếp, lối vào", "Kitchen, entrance"), ("Màn chờ kiểu bảng tin: giờ, thời tiết, cảm biến. Sáng và to tiếng.", "The screensaver is a board with time, weather and sensors. Bright and loud."), ("kitchen", "passage", "laundry"), {"backlight": 80, "volume": 65, "sfx": True, "screensaver": True, "screensaver_delay": 300, SAVER: "dashboard", "saver_day": 30}),
}


# ---- what a panel has ----


def _read(key: str, state: dict) -> dict | None:
    """{"value", "kind", and its limits} of one setting, or None when it cannot be used now."""
    now, a, domain = state["state"], state["attributes"], state["entity_id"].split(".")[0]
    if now in ("unavailable", "unknown") and domain != "switch" or now == "unavailable":
        return None
    if domain == "switch":
        return {"kind": "switch", "value": now == "on"}
    if domain == "light":
        return {"kind": "range", "value": round(a["brightness"] / 2.55), "min": 5, "max": 100, "step": 1} if a.get("brightness") else None
    if domain == "number":
        return {"kind": "range", "value": round(float(now)), "min": int(a.get("min", 0)), "max": int(a.get("max", 100)), "step": int(a.get("step", 1))}
    options = [o for o in a.get("options", []) if o != "custom"]
    return {"kind": "pick", "value": now, "options": options} if len(options) > 1 else None


def panels(h: House) -> list:
    """Every panel that is there now, with the settings it offers."""
    rows = {}
    for entity, row in h.entities.items():
        if row.get("platform") == LUMIO and row.get("translation_key") in SETTINGS and entity in h.states and row.get("device_id") in h.devices:
            one = rows.setdefault(row["device_id"], {"id": row["device_id"], "name": h.device_name(row["device_id"]), "area": (h.areas.get(h.area_of(entity)) or {}).get("name"), "entities": {}, "now": {}, "saver": None})
            value = _read(row["translation_key"], h.states[entity])
            if value:
                one["entities"][row["translation_key"]], one["now"][row["translation_key"]] = entity, value
            a = h.states[entity]["attributes"]
            if row["translation_key"] == SAVER and value and a.get("night"):
                one["saver"] = {k: a[k] for k in ("layout", "background", "blocks", "sensors", "brightness", "night", "clock") if k in a}
                one["now"]["saver_day"] = {"kind": "range", "value": a["brightness"], "min": 5, "max": 40, "step": 1}
                one["now"]["saver_night"] = {"kind": "range", "value": a["night"]["brightness"], "min": 1, "max": 10, "step": 1}
                one["now"]["night_mode"] = {"kind": "pick", "value": a["night"]["mode"], "options": list(NIGHT)}
                if not (a["background"].get("images")):
                    value["options"] = [o for o in value["options"] if o != "photo"]  # needs a picture first
    for one in rows.values():
        one["now"] = {key: one["now"][key] for key in SETTINGS if key in one["now"]}
    return sorted((r for r in rows.values() if r["now"]), key=lambda r: r["name"])


def labels(h: House) -> dict:
    """(setting, option) -> its name on the screens of Lumio, in the customer's language."""
    told = {}
    for code in dict.fromkeys(("en", t("vi", "en"))):
        told.update((h.ha.try_ask("frontend/get_translations", {}, language=code, category="entity", integration=[LUMIO]) or {}).get("resources", {}))

    def name(key, option):
        if key == "night_mode":
            return t(*NIGHT[option])
        return told.get(f"component.{LUMIO}.entity.select.{key}.state.{option}") or str(option).replace("_", " ").capitalize()

    return name


def allowed(now: dict, value):
    """The value as the panel takes it. Raises when it does not."""
    if now["kind"] == "switch" and isinstance(value, bool):
        return value
    if now["kind"] == "pick" and value in now["options"]:
        return value
    if now["kind"] == "range" and isinstance(value, (int, float)) and not isinstance(value, bool) and now["min"] <= value <= now["max"]:
        return round(value / now["step"]) * now["step"]
    raise Problem("bad_value", t("Giá trị này màn không nhận.", "The panel does not take this value."))


def _fitting(now: dict, wanted: dict) -> dict:
    """The part of `wanted` this panel can do and does not do yet."""
    out = {}
    for key, value in wanted.items():
        try:
            if key in now and allowed(now[key], value) != now[key]["value"]:
                out[key] = allowed(now[key], value)
        except Problem:
            pass
    return out


def parse(rows: list) -> dict:
    """backlight=40, sfx=off -> what the customer asked for in the chat."""
    out = {}
    for row in rows:
        key, _, value = row.partition("=")
        if key not in SETTINGS or not value:
            raise Problem("unknown_setting", t(f"Không có mục “{key}”. Xem panel --status.", f"There is no setting “{key}”. See panel --status."), settings=list(SETTINGS))
        out[key] = {"on": True, "true": True, "off": False, "false": False}.get(value.lower(), int(value) if value.isdigit() else value)
    return out


def find(boards: list, name: str | None) -> dict:
    if not boards:
        raise Problem("no_panel", t("Không thấy màn Lumio nào đang nối với Home Assistant.", "No Lumio panel is connected to Home Assistant right now."))
    same = [b for b in boards if not name or plain_words(name) in plain_words(f"{b['name']} {b['area'] or ''}")]
    if len(same) != 1:
        raise Problem("which_panel", t("Có nhiều màn, hãy hỏi khách muốn chỉnh màn nào.", "There are several panels; ask the customer which one."), panels=[b["name"] for b in boards])
    return same[0]


def status(ha: HA, name: str | None = None) -> dict:
    h = House(ha)
    boards, word = panels(h), labels(h)
    if name:
        boards = [find(boards, name)]
    return {"panels": [{"name": b["name"], "room": b["area"], **({"page": panel_page(h, b["id"])} if panel_page(h, b["id"]) else {}), "settings": {key: {"title": t(*SETTINGS[key][1]), "now": row["value"], **({"choices": {o: word(key, o) for o in row["options"]}} if row["kind"] == "pick" else {"from": row["min"], "to": row["max"], "step": row["step"]} if row["kind"] == "range" else {})} for key, row in b["now"].items()}} for b in boards], "recipes": {key: f"{t(*r[1])}: {t(*r[2])}" for key, r in RECIPES.items()}}


# ---- the page ----

_CSS = """
main{max-width:1180px}footer .row{max-width:1144px}.screens{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;position:sticky;top:0;background:var(--bg);padding:10px 0;z-index:2}figure{margin:0}figcaption{font-size:14px;color:var(--soft);margin-top:6px}.scr{container-type:inline-size;aspect-ratio:16/9;background:#0b0d11;border-radius:3.5%/6%;padding:2%;overflow:hidden;color:#eef1f6}.scr>div{height:100%;border-radius:2.5cqw;overflow:hidden;position:relative}
#home{display:flex;gap:2cqw;background:linear-gradient(150deg,#1b2233,#10141d);padding:3cqw}#home .rail{width:9cqw;border-radius:3cqw;background:#ffffff14;display:flex;flex-direction:column;align-items:center;gap:2cqw;padding:2cqw 0}#home .rail i{width:5cqw;height:5cqw;border-radius:50%;background:#ffffff2a}#home .rail i.on{background:var(--a)}#home .rail svg{width:5cqw;height:5cqw;fill:var(--a)}
#home .tiles{flex:1;display:grid;grid-template-columns:repeat(4,1fr);gap:2.4cqw;grid-auto-rows:1fr}#home .tiles u{background:#ffffff18;border-radius:2.5cqw}#home .tiles u:nth-child(3n+1){background:var(--a)}#home.simple .tiles{grid-template-columns:1fr 1fr}#home.simple .tiles u:nth-child(n+5){display:none}
.sav{display:flex;align-items:center;justify-content:center;gap:6cqw;background:#000}.sav b{font-size:17cqw;font-weight:300;line-height:1}.sav small{display:block;font-size:4.5cqw;opacity:.75;margin-top:1.5cqw}.sav.scene{background:radial-gradient(circle at 25% 30%,#5b7cfa,transparent 55%),radial-gradient(circle at 80% 75%,#c05be8,transparent 50%),#10142a}.sav.photo{background:linear-gradient(#7fb2e5,#f6d7a8 55%,#4d7a4f 56%,#2f5233)}.sav.photo b{font-size:10cqw}.sav.photo .clock{position:absolute;left:5cqw;bottom:4cqw}
.sav .side{display:none;width:34cqw}.sav.classic .side,.sav.dashboard .side{display:grid;gap:2cqw}.sav .side i{height:7cqw;border-radius:2cqw;background:#ffffff22}.sav.dashboard .side i{height:9cqw}.sav.bold b{font-size:27cqw;font-weight:800}.sav svg{width:26cqw;height:26cqw;fill:none;stroke:currentColor;stroke-width:1.6}.sav.night.clock{background:#000!important}.sav.night.clock .side,.sav.night.clock small,.sav.minimal small{display:none}
.recipes{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px}.recipe{flex-direction:column;align-items:flex-start;text-align:left;gap:4px;padding:12px 14px;border-radius:14px;font-weight:400}.recipe b{display:flex;gap:8px;align-items:center}.recipe svg{width:22px;height:22px;fill:var(--act)}.recipe[aria-pressed=true]{border-color:var(--act);box-shadow:inset 0 0 0 1px var(--act)}
.set{display:grid;grid-template-columns:minmax(180px,1fr) minmax(200px,1.2fr);gap:14px;align-items:center;min-height:52px;border-top:1px solid var(--line);padding:8px 0}.set:first-of-type{border-top:0}.set.changed>span:first-child{color:var(--act);font-weight:600}.val{display:flex;gap:12px;align-items:center}.val input[type=range]{flex:1;accent-color:var(--act);padding:0;min-height:36px}.val output{min-width:74px;text-align:right}
select{font:inherit;color:inherit;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:8px 10px;width:100%;min-height:44px}select:focus-visible{outline:3px solid var(--act);outline-offset:2px}.dots{display:flex;flex-wrap:wrap;gap:8px}.dots label{position:relative}.dots input{position:absolute;opacity:0;width:34px;height:34px;margin:0;cursor:pointer}.dots span{width:34px;height:34px;border-radius:50%;background:var(--c);border:3px solid var(--card);box-shadow:0 0 0 1px var(--line)}.dots input:checked+span{box-shadow:0 0 0 3px var(--ink)}.dots input:focus-visible+span{outline:3px solid var(--act);outline-offset:3px}
@media(max-width:720px){.screens{grid-template-columns:1fr 1fr;position:static}.set{grid-template-columns:1fr;gap:4px}}
"""
_JS = """
const q=s=>[...document.querySelectorAll(s)],sets=q('.set'),go=document.querySelector('#go'),count=document.querySelector('#count'),home=document.querySelector('#home'),savers=q('.sav');
const input=s=>s.querySelector('input:checked')||s.querySelector('select,input'),get=s=>{const i=input(s);return s.dataset.kind==='switch'?s.querySelector('input').checked:s.dataset.kind==='range'?+i.value:i.value},first={};
const put=(s,v)=>{if(s.dataset.kind==='switch')s.querySelector('input').checked=v;else{const r=s.querySelector('input[type=radio][value="'+CSS.escape(String(v))+'"]');if(r)r.checked=true;else s.querySelector('select,input').value=v}};
for(const s of sets)first[s.dataset.key]=JSON.parse(s.dataset.now);
const words=s=>{const n=get(s),u=s.dataset.unit;return u!=='s'?n+' '+u:n<60?n+SEC:Math.round(n/6)/10+MIN};
const diff=()=>{const d={};for(const s of sets){const v=get(s),c=v!==first[s.dataset.key]&&v!=='';s.classList.toggle('changed',c);if(c)d[s.dataset.key]=v}return d};
const CLOCK={digital:'<b>10:08</b>',bold:'<b>10:08</b>',lunar:'<b>10:08</b><small>24/11 ÂL</small>',analog:'<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 12L7.5 9.5M12 12L16 6"/></svg>',solar:'<svg viewBox="0 0 24 24"><path d="M2 18A10 10 0 0 1 22 18M2 18H22"/><circle cx="7.5" cy="9.5" r="1.6" fill="currentColor"/></svg>'};
const draw=()=>{const v=k=>{const s=sets.find(s=>s.dataset.key===k);return s?get(s):undefined};for(const s of sets){const o=s.querySelector('output');if(o)o.textContent=words(s)}
home.style.setProperty('--a',ACCENT[v('accent')]||'#FFB547');home.style.opacity=.3+.7*(v('backlight')??70)/100;home.style.transform=v('flip_180')?'rotate(180deg)':'';
home.className=v('simple_mode')?'simple':'';home.querySelector('.mic').hidden=v('rail_mic')===false;home.querySelector('.mov').hidden=v('rail_motion')===false;
const on=v('screensaver')!==false;for(const s of savers){const night=s.dataset.night==='1',c=v('screensaver_clock')||'digital';s.className=['sav',v('screensaver_preset')||'scene',c,night?'night '+(v('night_mode')||''):''].join(' ').replace(' clock',night&&v('night_mode')==='clock'?' clock':'');s.querySelector('.clock').innerHTML=(CLOCK[c]||CLOCK.digital)+(c==='lunar'?'':'<small>'+DAY+'</small>');s.style.opacity=!on?.08:night?.12+.05*(v('saver_night')??2):.35+.65*(v('saver_day')??12)/40}
const d=diff(),n=Object.keys(d).length,also=q('[data-also]:checked').length;count.textContent=COUNT(n,also);go.disabled=!n&&!also;for(const b of q('.recipe'))b.ariaPressed=String(Object.entries(JSON.parse(b.dataset.set)).every(([k,x])=>v(k)===undefined||v(k)===x))};
for(const b of q('.recipe'))b.onclick=()=>{for(const s of sets)if(first[s.dataset.key]!==null)put(s,first[s.dataset.key]);for(const [k,x] of Object.entries(JSON.parse(b.dataset.set))){const s=sets.find(s=>s.dataset.key===k);if(s)put(s,x)}draw()};
document.addEventListener('input',draw);document.addEventListener('change',draw);draw();
go.onclick=()=>{const also=q('[data-also]:checked').map(i=>i.dataset.also),all={};if(also.length)for(const s of sets)if(get(s)!=='')all[s.dataset.key]=get(s);send({agree:true,set:diff(),also,all})};document.querySelector('#no').onclick=()=>send({agree:false});
"""


def page(board: dict, others: list, wanted: dict, word) -> str:
    import json

    def line(key, row):
        title, unit, value = t(*SETTINGS[key][1]), SETTINGS[key][2] or "", wanted.get(key, row["value"])
        if row["kind"] == "switch":
            field = f'<label><input type="checkbox"{" checked" if value else ""} aria-label="{esc(title)}"> {t("Bật", "On")}</label>'
        elif row["kind"] == "range":
            field = f'<input type="range" min="{row["min"]}" max="{min(row["max"], 1800) if unit == "s" else row["max"]}" step="{row["step"]}" value="{value}" aria-label="{esc(title)}"><output></output>'
        elif key == "accent" and set(row["options"]) <= set(COLOURS):
            field = '<div class="dots" role="radiogroup">' + "".join(f'<label title="{esc(word(key, o))}"><input type="radio" name="accent" value="{o}" aria-label="{esc(word(key, o))}"{" checked" if o == value else ""}><span style="--c:{COLOURS[o]}"></span></label>' for o in row["options"]) + "</div>"
        else:
            own = "" if value in row["options"] else f'<option value="" selected>{t("Giữ kiểu riêng đang có", "Keep what you made yourself")}</option>'
            field = f'<select aria-label="{esc(title)}">{own}{"".join(f"""<option value="{esc(o)}"{" selected" if o == value else ""}>{esc(word(key, o))}</option>""" for o in row["options"])}</select>'
        now = row["value"] if row["kind"] != "pick" or row["value"] in row["options"] else None
        return f'<div class="set" data-key="{key}" data-kind="{row["kind"]}" data-unit="{unit}" data-now="{esc(json.dumps(now))}"><span>{esc(title)}</span><div class="val">{field}</div></div>'

    saver = '<div class="clock"></div><div class="side"><i></i><i></i><i></i></div>'
    parts = [
        f"<main><h1>{t('Chỉnh màn', 'Set up the panel')} {esc(board['name'])}</h1><p>{t('Chọn một mẫu có sẵn hoặc chỉnh từng mục. Hình đổi theo ngay, còn màn thật chỉ đổi khi bạn bấm Đồng ý. Lùi lại được.', 'Start from a ready-made set or change single lines. The pictures follow at once; the real panel changes only after you press Agree. It can be undone.')}</p>",
        f'<div class="screens"><figure><div class="scr"><div id="home"><div class="rail"><i class="on"></i><i></i><i></i><span class="mic">{icon("microphone")}</span><span class="mov">{icon("motion-sensor")}</span></div><div class="tiles">{"<u></u>" * 12}</div></div></div><figcaption>{t("Màn chính", "Home screen")}</figcaption></figure>'
        f'<figure><div class="scr"><div class="sav" data-night="0">{saver}</div></div><figcaption>{t("Màn chờ ban ngày", "Screensaver by day")}</figcaption></figure><figure><div class="scr"><div class="sav" data-night="1">{saver}</div></div><figcaption>{t("Màn chờ ban đêm", "Screensaver at night")}</figcaption></figure></div><p class="soft">{t("Hình minh họa, chữ và ảnh thật xem trên màn.", "Drawings only; look at the panel for the real thing.")}</p>',
    ]
    here = kind_of_room(board["area"] or board["name"])
    ready = {key: _fitting({k: {**r, "value": None} for k, r in board["now"].items()}, r[4]) for key, r in RECIPES.items()}
    buttons = "".join(
        f'<button type="button" class="recipe" aria-pressed="false" data-set="{esc(json.dumps(ready[key]))}"><b>{icon(r[0])}{esc(t(*r[1]))}{f"""<span class="tag info">{t("hợp phòng này", "fits this room")}</span>""" if here in r[3] else ""}</b><span class="soft">{esc(t(*r[2]))}</span></button>'
        for key, r in sorted(RECIPES.items(), key=lambda row: here not in row[1][3]) if len(ready[key]) > 1 and ("simple_mode" in ready[key] or "simple_mode" not in r[4])  # without its main part it would promise too much
    )
    if buttons:
        parts.append(f'<h2>{t("Mẫu có sẵn", "Ready-made")}</h2><div class="recipes">{buttons}</div>')
    for group, title in GROUPS.items():
        rows = "".join(line(key, row) for key, row in board["now"].items() if SETTINGS[key][0] == group)
        if rows:
            parts.append(f'<section class="card"><h3>{esc(t(*title))}</h3>{rows}</section>')
    if others:
        parts.append(f'<section class="card"><h3>{t("Làm giống vậy cho màn khác", "Do the same on other panels")}</h3><p class="soft">{t("Mọi mục đang chọn ở trên được chép sang. Bố cục và các thẻ giữ nguyên.", "Everything chosen above is copied. The layout and the tiles stay.")}</p>{"".join(f"""<p><label><input type="checkbox" data-also="{esc(o["id"])}"> {esc(o["name"])}</label></p>""" for o in others)}</section>')
    parts.append(f'</main><footer><div class="row"><span id="count" class="soft"></span><span id="say" role="alert" class="critical"></span><span class="row"><button type="button" id="no">{t("Từ chối", "Decline")}</button><button type="button" class="main" id="go">{t("Đồng ý", "Agree")}</button></span></div></footer>')
    consts = {"ACCENT": COLOURS, "SEC": t(" giây", " s"), "MIN": t(" phút", " min"), "DAY": t("Thứ Sáu, 1 tháng 1", "Friday, January 1")}
    script = "".join(f"const {k}={json.dumps(v, ensure_ascii=False)};" for k, v in consts.items())
    script += "const COUNT=(n,a)=>`" + t("${n} mục sẽ đổi", "${n} settings will change") + "`+(a?`" + t(", thêm ${a} màn", ", ${a} more panels") + "`:'');"
    return shell(t("Chỉnh màn", "Set up the panel"), "".join(parts), script + _JS, _CSS)


NOT_COPIED = {"flip_180"}  # it belongs to one wall


def read_answer(data: dict, board: dict, others: list) -> dict:
    """{panel id: {setting: value}}, nothing the page did not offer."""
    if data.get("agree") is not True:
        return {"agree": False}
    if set(data["set"]) - set(board["now"]):
        raise Problem("unknown_setting", t("Mục này không còn. Hãy mở lại trang.", "That setting is gone. Open the page again."))
    plan = {board["id"]: {key: allowed(board["now"][key], value) for key, value in data["set"].items()}}
    for other in others:
        if other["id"] in data.get("also", []):
            plan[other["id"]] = _fitting(other["now"], {k: v for k, v in data.get("all", {}).items() if k in board["now"] and k not in NOT_COPIED})
    return {"agree": True, "plan": {ident: rows for ident, rows in plan.items() if rows}}


# ---- do it ----


def _saver(ha: HA, board: dict, config: dict) -> None:
    """One change of the screensaver, and the wait until Home Assistant holds its new revision."""
    path = f"/api/states/{board['entities'][SAVER]}"
    before = ha.get(path)["attributes"].get("revision")
    ha.call("lumio_panel.set_screensaver", {"device_id": board["id"], "config": config})
    end = time.monotonic() + 5
    while time.monotonic() < end and ha.get(path)["attributes"].get("revision") == before:
        time.sleep(0.3)


def _write(ha: HA, board: dict, key: str, value) -> None:
    entity = {"entity_id": board["entities"][key]}
    domain = entity["entity_id"].split(".")[0]
    if domain == "light":
        ha.call("light.turn_on", {"brightness_pct": value}, entity)
    elif domain == "switch":
        ha.call(f"switch.turn_{'on' if value else 'off'}", None, entity)
    elif domain == "number":
        ha.call("number.set_value", {"value": value}, entity)
    else:
        ha.call("select.select_option", {"option": value}, entity)


LIVE_IN_SAVER = (SAVER, "screensaver_clock", "saver_day", "saver_night", "night_mode")


def _inside(rows: dict) -> dict:
    """The settings that live in the screensaver, as its own patch."""
    night = {name: rows[key] for key, name in (("saver_night", "brightness"), ("night_mode", "mode")) if key in rows}
    return {**({"brightness": rows["saver_day"]} if "saver_day" in rows else {}), **({"night": night} if night else {}), **({"clock": {"style": rows["screensaver_clock"]}} if "screensaver_clock" in rows else {})}


def change(ha: HA, board: dict, rows: dict) -> list:
    """Write them, then ask Home Assistant what the panel really took. Returns what it did not."""
    failed = []
    # The style goes last: it keeps brightness and clock, while a change after it makes it "custom".
    for config in (_inside(rows), {"preset": rows[SAVER]} if rows.get(SAVER) else {}):
        if config:
            _saver(ha, board, config)
    if rows.get(SAVER) and "night_mode" in rows and ha.get(f"/api/states/{board['entities'][SAVER]}")["attributes"]["night"]["mode"] != rows["night_mode"]:
        _saver(ha, board, {"night": {"mode": rows["night_mode"]}})  # each style has its own night
    for key, value in rows.items():
        if key not in LIVE_IN_SAVER:
            try:
                _write(ha, board, key, value)
            except Problem as err:
                failed.append((key, hide(err.text)[:160]))
    time.sleep(1.5)
    now = {b["id"]: b["now"] for b in panels(House(ha))}.get(board["id"], {})
    known = {key for key, _ in failed}
    return failed + [(key, t("màn không đổi theo", "the panel did not follow")) for key, value in rows.items() if key not in known and key != SAVER and key in now and not _same(now[key], value)]


def _same(now: dict, value) -> bool:
    return abs(now["value"] - value) <= 1 if now["kind"] == "range" else now["value"] == value


def take_back(ha: HA, data: dict) -> None:
    for board in data["panels"]:
        old = dict(board["old"])
        if board["saver"] and set(LIVE_IN_SAVER) & set(old):
            _saver(ha, board, board["saver"])
            if board["style"] not in (None, "custom"):
                _saver(ha, board, {"preset": board["style"]})
        for key, value in old.items():
            if key not in LIVE_IN_SAVER:
                _write(ha, board, key, value)


def job(job) -> None:
    ha, ask = running(), load("panel-ask.json") or {}
    h = House(ha)
    boards, word = panels(h), labels(h)
    board = find(boards, ask.get("panel"))
    others = [b for b in boards if b is not board]
    wanted = {**(RECIPES[ask["recipe"]][4] if ask.get("recipe") else {}), **(ask.get("set") or {})}
    missing = [key for key in ask.get("set") or {} if key not in board["now"]]
    if missing:
        raise Problem("not_on_panel", t(f"Màn {board['name']} không có mục: {', '.join(t(*SETTINGS[k][1]) for k in missing)}. Cần cập nhật màn, hoặc màn đang tắt.", f"{board['name']} has no such setting: {', '.join(t(*SETTINGS[k][1]) for k in missing)}. Update the panel, or switch it on."))
    for key, value in (ask.get("set") or {}).items():
        allowed(board["now"][key], value)
    wanted = _fitting(board["now"], wanted)
    ha.close()

    def answer(data):
        said = read_answer(data, board, others)
        if not said["agree"]:
            return message(t("Đã nhận. Màn giữ nguyên.", "Got it. The panel stays as it is.")), said
        return message(t("Đã nhận. Đang chỉnh màn, nhìn lên màn nhé.", "Got it. The panel is being changed, have a look at it."), good=True), said

    said = Page(lambda _: page(board, others, wanted, word), answer).run(job, t("Đã mở trang chỉnh màn. Hãy chọn rồi bấm Đồng ý hoặc Từ chối.", "The page for the panel is open. Choose, then press Agree or Decline."), sketch=True)
    if not said:
        return
    if not said["agree"] or not said["plan"]:
        job.set(state="done", result={"changed": []}, say=t("Không đổi gì.", "Nothing was changed."))
        return
    ha, back, failed, done = running(), [], [], []
    try:
        for one in (b for b in boards if b["id"] in said["plan"]):
            rows = said["plan"][one["id"]]
            job.step(t("Chỉnh màn ", "Changing ") + one["name"])
            back.append({"id": one["id"], "entities": one["entities"], "saver": one["saver"], "style": (one["now"].get(SAVER) or {}).get("value"), "old": {key: one["now"][key]["value"] for key in rows}})
            bad = change(ha, one, rows)
            failed += [{"panel": one["name"], "setting": t(*SETTINGS[key][1]), "why": why} for key, why in bad]
            done.append({"panel": one["name"], "settings": [t(*SETTINGS[key][1]) for key in rows if key not in {k for k, _ in bad}]})
    finally:
        if back:
            remember("panel", t("cài đặt màn ", "the settings of ") + ", ".join(b["name"] for b in boards if b["id"] in said["plan"]), {"panels": back})
        ha.close()
    note("panel", panels=[d["panel"] for d in done], settings=sum(len(d["settings"]) for d in done))
    say = t("Đã chỉnh xong. Nhìn lên màn xem vừa ý chưa; muốn lùi lại thì nói.", "Done. Look at the panel; say so to take it back.")
    if failed:
        say = t(f"Đã chỉnh, còn {len(failed)} mục màn không nhận.", f"Changed, but the panel did not take {len(failed)} settings.")
    job.set(state="done", result={"changed": done, "failed": failed}, say=say)
