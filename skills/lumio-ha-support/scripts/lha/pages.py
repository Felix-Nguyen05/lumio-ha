"""The look of every page this tool shows. No files and no requests to other places."""

from __future__ import annotations

import html
import json

from .core import lang, t

_CSS = """
:root{color-scheme:light dark;--bg:#f4f5f7;--card:#fff;--ink:#16181d;--soft:#5b6270;--line:#dfe2e8;--act:#b45309;--on:#fff;--good:#15803d;--bad:#b91c1c;--warn:#a16207;--tint:#fff7ed}
@media(prefers-color-scheme:dark){:root{--bg:#101216;--card:#1a1d23;--ink:#eef0f4;--soft:#a3abba;--line:#2d323b;--act:#f59e0b;--on:#1a1206;--good:#4ade80;--bad:#f87171;--warn:#facc15;--tint:#2a2115}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,"Segoe UI",Roboto,sans-serif}
main{max-width:960px;margin:0 auto;padding:28px 18px 130px}h1{font-size:26px;line-height:1.25;margin:0 0 6px}h2{font-size:19px;margin:30px 0 10px}h3{font-size:17px;margin:0;line-height:1.35}
p{margin:6px 0}.soft{color:var(--soft)}a{color:var(--act)}.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px;margin:12px 0}
button,.btn{font:inherit;font-weight:600;min-height:44px;padding:8px 18px;border-radius:10px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer;text-decoration:none;display:inline-flex;align-items:center;gap:8px}
button:focus-visible,a:focus-visible,input:focus-visible,textarea:focus-visible{outline:3px solid var(--act);outline-offset:2px}
button.main{background:var(--act);border-color:var(--act);color:var(--on)}button[disabled]{opacity:.5;cursor:default}
.row{display:flex;flex-wrap:wrap;gap:10px;align-items:center}.pick[aria-pressed=true]{outline:3px solid currentColor;outline-offset:-3px}.yes[aria-pressed=true]{color:var(--good)}.no[aria-pressed=true]{color:var(--bad)}
.tag{font-size:13px;font-weight:600;padding:2px 9px;border-radius:99px;border:1px solid currentColor;white-space:nowrap}.critical{color:var(--bad)}.warning{color:var(--warn)}.info{color:var(--soft)}
footer{position:fixed;inset:auto 0 0 0;background:var(--card);border-top:1px solid var(--line);padding:12px 18px}footer .row{max-width:924px;margin:0 auto;justify-content:space-between}footer .row .row{margin:0;max-width:none}
ul{margin:6px 0;padding-left:20px}li{margin:3px 0}input,textarea{font:inherit;color:inherit;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:8px 10px}textarea{width:100%}input[type=checkbox],input[type=radio]{width:20px;height:20px;accent-color:var(--act)}
label{display:inline-flex;align-items:center;gap:8px;min-height:32px}details{margin-top:8px}summary{cursor:pointer;color:var(--soft)}code{overflow-wrap:anywhere;font-size:14px}.end{max-width:560px;margin:16vh auto;text-align:center}.end h1{font-size:22px}
"""

_SEND = """
const say=document.querySelector('#say'),send=async data=>{say.textContent='';try{const r=await fetch(location.href,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const a=await r.json();
if(a.error){say.textContent=a.error;return}document.open();document.write(a.html);document.close()}catch(e){say.textContent=LOST}};
"""


_PASTE = """
const say=document.querySelector('#say'),send=data=>{const raw=new TextEncoder().encode(JSON.stringify([SEAL,data]));let bytes='';for(const b of raw)bytes+=String.fromCharCode(b);
const code='LUMIO.'+JOB+'.'+btoa(bytes).replace(/\\+/g,'-').replace(/\\//g,'_').replace(/=+$/,''),box=document.querySelector('#paste'),text=box.querySelector('textarea'),copy=box.querySelector('.main');
text.value=code;copy.textContent=COPY;copy.onclick=async()=>{text.select();let done=false;try{await navigator.clipboard.writeText(code);done=true}catch(e){try{done=document.execCommand('copy')}catch(e){}}copy.textContent=done?COPIED:BYHAND};
box.querySelector('.back').onclick=()=>box.close();box.showModal();text.select()};
"""


def esc(text) -> str:
    return html.escape(str(text if text is not None else ""))


def data(value) -> str:
    """For a script on a page. Names from the home may hold anything, also the end of a script."""
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def shell(title: str, body: str, script: str = "", css: str = "") -> str:
    lost = json.dumps(t("Trang này đã hết hạn. Hãy quay lại cửa sổ trợ lý và nhờ mở lại.", "This page has expired. Go back to the assistant and ask for a new one."), ensure_ascii=False)
    code = f"<script>{{const LOST={lost};{_SEND}{script}}}</script>" if script else ""
    return (
        f'<!DOCTYPE html><html lang="{lang()}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{esc(title)}</title><style>{_CSS}{css}</style></head><body>{body}{code}</body></html>"
    )


def for_chat(page: str, job: str, mark: str) -> str:
    """The same page for a frame beside the chat: it cannot reach this computer, so its button gives a line to copy."""
    words = {"SEAL": mark, "JOB": job, "COPY": t("Chép", "Copy"), "COPIED": t("Đã chép, dán vào khung trò chuyện", "Copied, now paste it into the chat"), "BYHAND": t("Hãy tự chép dòng đang được chọn", "Copy the selected line yourself")}
    consts = "".join(f"const {k}={json.dumps(v, ensure_ascii=False)};" for k, v in words.items())
    box = (
        '<dialog id="paste" style="max-width:560px;border:0;border-radius:18px;padding:20px;background:var(--card);color:var(--ink)">'
        f"<h3>{t('Còn một bước', 'One more step')}</h3><p>{t('Chép dòng này rồi dán vào khung trò chuyện với trợ lý. Chưa dán thì chưa có gì thay đổi.', 'Copy this line and paste it into the chat with the assistant. Nothing changes until you do.')}</p>"
        f'<textarea rows="4" readonly style="font:13px/1.4 monospace"></textarea><div class="row" style="margin-top:12px"><button type="button" class="main"></button><button type="button" class="back">{t("Chọn lại", "Choose again")}</button></div></dialog>'
    )
    return page.replace(_SEND, consts + _PASTE, 1).replace("<script>", box + "<script>", 1)


def message(text: str, good: bool = False) -> str:
    mark = '<p class="yes" style="font-size:44px;margin:0;color:var(--good)" aria-hidden="true">✓</p>' if good else ""
    return shell("Lumio", f'<main class="end">{mark}<h1>{esc(text)}</h1></main>')


_LEVELS = {"critical": ("Cần sửa ngay", "Fix now"), "warning": ("Nên sửa", "Should be fixed"), "info": ("Gợi ý", "Suggestion")}


def _options(item: dict) -> str:
    """What the customer may set for one fix: a time, a switch."""
    rows = ""
    for option in item["fix"].get("options", []):
        name, value = esc(option["id"]), option["default"]
        if option["type"] == "time":
            rows += f'<label>{esc(option["label"])} <input type="time" data-option="{name}" value="{esc(value)}" required></label>'
        else:
            rows += f'<label><input type="checkbox" data-option="{name}"{" checked" if value else ""}> {esc(option["label"])}</label>'
    return f'<div class="row" style="margin-top:8px">{rows}</div>' if rows else ""


def _item(item: dict) -> str:
    fix = item["fix"]
    level = f'<span class="tag {esc(item["severity"])}">{esc(t(*_LEVELS[item["severity"]]))}</span>'
    more = "".join(f"<li>{esc(row)}</li>" for row in item.get("evidence", []))
    more = f"<details><summary>{t('Xem chi tiết', 'Details')} ({len(item['evidence'])})</summary><ul>{more}</ul></details>" if more else ""
    link = f'<a class="btn" href="{esc(item["link"])}" target="_blank" rel="noreferrer">{t("Mở trang này trong Home Assistant", "Open it in Home Assistant")}</a>' if item.get("link") else ""
    head = f'<div class="row">{level}<h3>{esc(item["title"])}</h3></div><p>{esc(item["why"])}</p>'
    if fix["kind"] == "auto":
        return (
            f'<section class="card" data-id="{esc(item["id"])}" data-risk="{esc(fix["risk"])}">{head}'
            f"<p><b>{t('Sẽ làm', 'What will be done')}:</b> {esc(fix['text'])}</p><p class='soft'>{esc(fix['effect'])}</p>{_options(item)}{more}"
            f'<div class="row" style="margin-top:12px"><button type="button" class="pick yes" aria-pressed="false">{t("Đồng ý", "Agree")}</button>'
            f'<button type="button" class="pick no" aria-pressed="false">{t("Từ chối", "Decline")}</button></div></section>'
        )
    steps = f"<p><b>{t('Bạn cần làm', 'What you need to do')}:</b> {esc(fix['text'])}</p>" if fix["text"] else ""
    return f'<section class="card">{head}{steps}{more}<div class="row" style="margin-top:10px">{link}</div></section>'


_REVIEW = """
const cards=[...document.querySelectorAll('[data-id]')],go=document.querySelector('#go'),count=document.querySelector('#count');
const set=(card,value)=>{card.dataset.pick=value;card.querySelector('.yes').ariaPressed=String(value==='yes');card.querySelector('.no').ariaPressed=String(value==='no');draw()};
const draw=()=>{const yes=cards.filter(c=>c.dataset.pick==='yes').length,left=cards.filter(c=>!c.dataset.pick).length;count.textContent=WORDS(yes,left);go.textContent=yes?FIX(yes):NONE};
for(const c of cards){c.querySelector('.yes').onclick=()=>set(c,'yes');c.querySelector('.no').onclick=()=>set(c,'no')}
const safe=document.querySelector('#safe');if(safe)safe.onclick=()=>cards.filter(c=>c.dataset.risk==='safe'&&!c.dataset.pick).forEach(c=>set(c,'yes'));
go.onclick=()=>{const picks={};for(const c of cards){const options={};for(const i of c.querySelectorAll('[data-option]'))options[i.dataset.option]=i.type==='checkbox'?i.checked:i.value;picks[c.dataset.id]={agree:c.dataset.pick==='yes',options}}send({report:REPORT,picks})};draw();
"""


def review(report: dict) -> str:
    """The list of problems, each with its own Agree and Decline."""
    auto = [i for i in report["items"] if i["fix"]["kind"] == "auto"]
    manual = [i for i in report["items"] if i["fix"]["kind"] != "auto"]
    parts = [f"<main><h1>{t('Kết quả kiểm tra', 'What the check found')}: {esc(report['home'])}</h1>"]
    parts.append(f'<p class="soft">Home Assistant {esc(report["version"])} · {esc(report["at"])}</p>')
    if auto:
        parts.append(f"<h2>{t('Lumio sửa giúp được', 'Lumio can fix these')} ({len(auto)})</h2>")
        parts.append(f"<p>{t('Chỉ những mục bạn bấm Đồng ý mới được sửa. Home Assistant được sao lưu trước khi sửa việc khó lùi lại.', 'Only what you agree to is changed. Home Assistant is backed up before anything that is hard to undo.')}</p>")
        if sum(i["fix"]["risk"] == "safe" for i in auto) > 1:
            parts.append(f'<button type="button" id="safe">{t("Đồng ý mọi việc an toàn", "Agree to everything safe")}</button>')
        parts += map(_item, auto)
    if manual:
        parts.append(f"<h2>{t('Cần bạn tự làm', 'These need you')} ({len(manual)})</h2>")
        parts += map(_item, manual)
    if not report["items"]:
        parts.append(f"<section class='card'><h3>{t('Không tìm thấy lỗi nào.', 'No problems found.')}</h3></section>")
    parts.append(
        '</main><footer><div class="row"><span id="count" class="soft"></span><span id="say" role="alert" class="critical"></span><button type="button" class="main" id="go"></button></div></footer>'
    )
    words = {
        "REPORT": json.dumps(report["id"]),
        "NONE": json.dumps(t("Xong, không sửa gì", "Done, change nothing"), ensure_ascii=False),
    }
    fix, left = (("Sửa ${n} mục đã đồng ý", "${y} đồng ý, ${l} chưa chọn (chưa chọn thì không sửa)") if lang() == "vi" else ("Fix the ${n} I agreed to", "${y} agreed, ${l} not chosen (left as they are)"))
    script = "".join(f"const {k}={v};" for k, v in words.items()) + f"const FIX=n=>`{fix}`,WORDS=(y,l)=>CARDS?`{left}`:'';const CARDS={len(auto)};"
    return shell(t("Kết quả kiểm tra", "Check results"), "".join(parts), script.replace("</", "<\\/") + _REVIEW)
