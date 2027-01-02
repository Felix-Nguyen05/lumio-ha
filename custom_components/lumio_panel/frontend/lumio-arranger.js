// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// C-072, C-073: the dialog in which a card of a panel is arranged: the card as the panel draws it, a tray with what it can show, and dragging
// between the two. It knows no card by itself. What it arranges is a model:
//   title, sub           words of the head
//   face()               {pw, ph: pixels on the panel, drawing: svg or img nodes, one over the other, even: no place is the large one, places: [{key, name, said, x, y, w, h: 0…1 of the card, large}]} or null
//   bars()               rows over the card: [{name, chips: [{key, label, on, off}]}], a press calls pick(row, key)
//   tabs()               [{key, label, how, cells() and/or groups()}]; cells: [{key, name, under, art, on, waits, can, mark: instead of the tick, still: cannot be dragged}],
//                        groups: [{key, name, art, none: a sentence before the choice or instead of it, ways: [{key, label, on, color, picture or art}], pictures: true or "many", text: {value, hint, max}: a field, pick(key, what is in it)}]
//   strips()             sentences over everything: [{text, act, key}], a press calls strip(key)
//   add(key), remove(key), drop(key, at), pick(row, key)   "" or nothing when done, else the sentence that says why not
//   save(), load(saved)  all that Undo brings back
//   tapped(key)          the tab to open for a part of the card, if any
//   done()               "" closes the dialog, else the sentence that says why not, or a promise of either; left() the dialog went away
import {h, icon, morph, setTone} from "./lumio-dom.js?v=7";

const WORDS = {cancel: ["Hủy", "Cancel"], undo: ["Hoàn tác", "Undo"], done: ["Xong", "Done"], card: ["Thẻ trên màn", "The tile on the panel"], remove: ["Bỏ {0}", "Remove {0}"],
  place: ["{0}. Ô {1} trong {2}", "{0}. Place {1} of {2}"], first: ["{0}. Ô lớn", "{0}. The large one"], keys: ["Mũi tên để đổi chỗ, Delete để bỏ", "Arrow keys move it, Delete removes it"],
  gone: ["Đã bỏ {0}", "{0} removed"]};
const MOUSE = 5, FINGER = 10, HOLD = 280, NEAR = 14, NEWS = 5000;  // px, px, ms, px, ms
// The theme of the dashboard is set on the card, and the dialog is not in it.
const THEME = ["--primary-background-color", "--card-background-color", "--ha-card-background", "--secondary-background-color", "--primary-text-color", "--secondary-text-color", "--divider-color",
  "--ha-font-family-body"];

const CSS = `
:host { all: initial; }
dialog { --card: var(--card-background-color, #1a1e25); --ctl: var(--secondary-background-color, #232832); --text: var(--primary-text-color, #f2f4f7);
  --dim: color-mix(in srgb, var(--secondary-text-color, #aeb6c2) 70%, var(--text)); --line: var(--divider-color, #2f3641); --accent: #ffc46b; --main: linear-gradient(135deg, #ffb547, #ff8438); --on-main: #1c1003;
  width: min(1240px, 100vw - 48px); height: min(780px, 100dvh - 48px); max-width: none; max-height: none; margin: auto; padding: 0; border: 0; border-radius: 24px; overflow: clip;
  color: var(--text); background: var(--card); color-scheme: dark; font: 15px/1.4 "Lumio Be Vietnam Pro", var(--ha-font-family-body, Roboto, "Noto Sans", system-ui, sans-serif); box-shadow: 0 24px 80px #0008; }
dialog[open] { display: grid; grid-template: "head head" auto "strips strips" auto "left right" minmax(0, 1fr) / minmax(0, 1fr) 420px; }
dialog[data-tone=light] { --accent: #8a4b00; color-scheme: light; }
dialog:focus { outline: 0; }
dialog::backdrop { background: #000000a6; }
* { box-sizing: border-box; margin: 0; }
[hidden] { display: none !important; }
button { font: inherit; color: inherit; border: 0; padding: 0; background: none; cursor: pointer; text-align: start; -webkit-tap-highlight-color: transparent; }
:disabled { cursor: default; opacity: .45; }
:focus-visible { outline: 3px solid var(--accent); outline-offset: 2px; }
svg { display: block; flex: none; }
.head { grid-area: head; display: flex; align-items: center; gap: 10px; padding: 14px 20px; border-bottom: 1px solid var(--line); }
.head > div { flex: 1; min-width: 0; text-align: center; }
h2 { font-size: 18px; font-weight: 500; line-height: 1.25; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.head small { display: block; font-size: 13px; color: var(--dim); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.btn { min-height: 44px; padding: 0 20px; border-radius: 22px; background: var(--ctl); font-weight: 500; display: inline-flex; align-items: center; justify-content: center; gap: 8px; white-space: nowrap; }
.btn.go { background: var(--main); color: var(--on-main); padding: 0 26px; }
.strips { grid-area: strips; display: grid; }
.strips p { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; padding: 10px 20px; font-size: 14px; background: color-mix(in srgb, #ffb547 14%, var(--card)); }
.strips span { flex: 1; min-width: min(260px, 100%); text-wrap: pretty; }
.strips .btn { min-height: 40px; }
.left { grid-area: left; min-width: 0; display: flex; flex-direction: column; overflow: auto; padding: 14px 20px 20px; gap: 10px; }
.bar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.bar > span { font-size: 13px; color: var(--dim); min-width: 84px; }
.chip { min-height: 40px; padding: 0 16px; border-radius: 20px; background: var(--ctl); font-size: 14px; font-weight: 500; white-space: nowrap; }
.chip[data-off] { color: var(--dim); background: none; box-shadow: inset 0 0 0 1px var(--line); }
.chip:is([aria-checked=true], [aria-selected=true]) { background: color-mix(in srgb, var(--accent) 20%, var(--card)); box-shadow: inset 0 0 0 2px var(--accent); font-weight: 500; }
.stage { flex: 1; min-height: 190px; display: grid; place-items: center; container-type: size; margin-top: 4px; border-radius: 20px; background: radial-gradient(120% 120% at 50% 0, #161b23, #0b0d11); overflow: clip; }
.card { --room: 26px; position: relative; container-type: inline-size; aspect-ratio: var(--pw) / var(--ph); width: min(100cqw - 2 * var(--room), (100cqh - 2 * var(--room)) * var(--pw) / var(--ph), var(--pw) * 1px); touch-action: none; }
.art { position: absolute; inset: 0; border-radius: calc(3400cqw / var(--pw)); overflow: clip; background: linear-gradient(160deg, #2a313d, #1a1f27); pointer-events: none; }
.art :is(svg, img) { position: absolute; inset: 0; width: 100%; height: 100%; user-select: none; }
.art .runs { will-change: transform; }
.place { position: absolute; left: calc(var(--x) * 100%); top: calc(var(--y) * 100%); width: calc(var(--w) * 100%); height: calc(var(--h) * 100%); }
.place > .hold { position: absolute; inset: 0; width: 100%; border-radius: min(12px, calc(1800cqw / var(--pw))); cursor: grab; touch-action: none; user-select: none; -webkit-user-select: none; -webkit-touch-callout: none; }
.place > .hold:focus-visible, .place[data-on] > .hold { outline: 2px solid #ffc46b; outline-offset: -2px; }
@media (hover: hover) { .place > .hold:hover { box-shadow: inset 0 0 0 2px #ffc46b99; } .place:hover > .off { display: grid; } .cell[aria-pressed=false]:not([data-off], [data-waits]):hover { border-color: var(--dim); } }
.off { position: absolute; top: 4px; right: 4px; width: 28px; height: 28px; border-radius: 50%; display: none; place-items: center; background: #0b0d11e6; color: #fff; }
.off::after { content: ""; position: absolute; inset: -6px; }
.place[data-on] > .off, .place:focus-within > .off { display: grid; }
.mark { position: absolute; border: 3px solid #ffb547; border-radius: 12px; background: #ffb54729; pointer-events: none; }
.right { grid-area: right; min-width: 0; display: flex; flex-direction: column; border-inline-start: 1px solid var(--line); }
.tabs { display: flex; flex-wrap: wrap; gap: 6px; padding: 14px 16px 0; }
.tabs .chip { flex: 1 1 30%; padding: 0 10px; text-align: center; }
.how { font-size: 13px; color: var(--dim); padding: 10px 16px; text-wrap: pretty; }
.pane { flex: 1; min-height: 0; overflow: auto; padding: 2px 16px 20px; }
.cells { display: grid; grid-template-columns: repeat(auto-fill, minmax(112px, 1fr)); gap: 10px; }
.cell { position: relative; min-height: 104px; padding: 10px; border-radius: 16px; border: 2px solid transparent; background: var(--ctl); display: flex; flex-direction: column; cursor: grab;
  user-select: none; -webkit-user-select: none; -webkit-touch-callout: none; touch-action: none; }
.pane[data-scrolls] .cell { touch-action: pan-y; }
.cell b { font-size: 14px; font-weight: 500; line-height: 1.25; margin-top: 8px; }
.cell small { font-size: 13px; color: var(--dim); font-variant-numeric: tabular-nums; margin-top: auto; }
.cell[data-off] { background: none; border-color: var(--line); cursor: default; }
.cell[data-off] b { color: var(--dim); font-weight: 500; }
.cell[data-off] .icon { opacity: .45; }
.cell[data-waits] { border: 2px dashed var(--accent); }
.cell[aria-pressed=true] { border: 2px solid var(--accent); }
.cell[data-waits][aria-pressed=true] { border-style: dashed; }
.cell[data-still] { cursor: pointer; touch-action: auto; }
.group + .cells { margin-top: 4px; }
.icon { width: 34px; height: 34px; border-radius: 50%; display: grid; place-items: center; background: #1f2530; color: #f2f4f7; }
.tick { position: absolute; top: 10px; inset-inline-end: 10px; width: 22px; height: 22px; border-radius: 50%; display: grid; place-items: center; background: var(--main); color: var(--on-main); font-size: 13px; font-weight: 500; }
.group { padding: 12px 0; border-top: 1px solid var(--line); }
.group:first-child { border: 0; padding-top: 2px; }
.group h3 { display: flex; align-items: center; gap: 10px; font-size: 14px; font-weight: 500; margin-bottom: 8px; }
.group h3 .icon { width: 28px; height: 28px; }
.ways { display: flex; flex-wrap: wrap; gap: 8px; }
.ways p { font-size: 14px; color: var(--dim); }
input { width: 100%; height: 48px; padding: 0 16px; border: 2px solid var(--line); border-radius: 14px; background: var(--ctl); color: inherit; font: inherit; font-size: 16px; }
input:focus { outline: 0; border-color: var(--accent); }
input::placeholder { color: var(--dim); opacity: 1; }
.ways .chip i { display: inline-block; width: 18px; height: 18px; border-radius: 50%; margin-inline-end: 8px; vertical-align: -4px; box-shadow: inset 0 0 0 1px #0004, 0 0 0 1px #fff3; }
.pictures { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px; }
.picture { border-radius: 16px; border: 2px solid transparent; background: var(--ctl); padding: 8px; font-size: 14px; font-weight: 500; text-align: center; }
.picture :is(img, .sign) { display: grid; place-items: center; width: 100%; aspect-ratio: 8 / 5; object-fit: cover; border-radius: 10px; background: #1f2530; color: #c9cfd8; margin-bottom: 6px; }
.pictures[data-many] { grid-template-columns: repeat(auto-fill, minmax(104px, 1fr)); gap: 8px; }
.pictures[data-many] .picture { padding: 6px; font-size: 13px; }
.picture[aria-checked=true] { border-color: var(--accent); }
.ghost { position: fixed; z-index: 3; left: 0; top: 0; height: 48px; padding: 0 16px 0 8px; display: flex; align-items: center; gap: 8px; border-radius: 14px; border: 2px solid #ffb547; background: #232a35; color: #f2f4f7;
  font-weight: 500; pointer-events: none; white-space: nowrap; box-shadow: 0 8px 24px #0009; }
.ghost[data-out] { opacity: .5; }
dialog[data-held], dialog[data-held] * { cursor: grabbing !important; }
.news { position: absolute; z-index: 2; left: 50%; bottom: 20px; translate: -50% 0; width: max-content; max-width: min(520px, 100% - 32px); padding: 12px 20px; border-radius: 16px; background: #f2f4f7; color: #14171d; font-weight: 500;
  box-shadow: 0 8px 32px #0008; text-wrap: pretty; }
.news:empty { display: none; }
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
.wait { color: #c9cfd8; padding: 20px; text-align: center; }
@media (max-width: 1000px) { dialog[open] { grid-template-columns: minmax(0, 1fr) 320px; } .cells { grid-template-columns: repeat(auto-fill, minmax(104px, 1fr)); } }
@media (max-width: 760px) {
  dialog { width: 100vw; height: 100dvh; border-radius: 0; padding: env(safe-area-inset-top, 0) 0 0; }
  dialog[open] { grid-template: "head" auto "strips" auto "left" auto "right" minmax(0, 1fr) / minmax(0, 1fr); }
  .head { padding: 10px 12px; gap: 6px; } .head .btn { padding: 0 14px; } .head .btn.go { padding: 0 18px; } .head .undo span { display: none; }
  .left { padding: 8px 12px 10px; gap: 6px; overflow: visible; }
  .bar { flex-wrap: nowrap; overflow-x: auto; margin: 0 -12px; padding: 2px 12px; scrollbar-width: none; } .bar > span { display: none; }
  .stage { --room: 14px; flex: none; height: clamp(170px, 31dvh, 290px); } .card { --room: 12px; }
  .right { border: 0; } .tabs { padding: 2px 12px 0; } .how { padding: 8px 12px; } .pane { padding: 2px 12px calc(16px + env(safe-area-inset-bottom, 0px)); }
}
@media (max-height: 520px) and (min-width: 560px) {
  dialog { width: 100vw; height: 100dvh; border-radius: 0; }
  dialog[open] { grid-template: "head head" auto "strips strips" auto "left right" minmax(0, 1fr) / minmax(0, 1fr) minmax(0, 1fr); }
  .head { padding: 6px 12px; } .left { padding: 8px 12px; overflow: auto; } .stage { min-height: 150px; height: auto; flex: 1 0 auto; } .bar { flex-wrap: nowrap; overflow-x: auto; flex: none; scrollbar-width: none; }
  .right { border-inline-start: 1px solid var(--line); }
}
@media (prefers-reduced-motion: no-preference) { .chip, .btn, .cell, .picture { transition: background-color .15s, border-color .15s; } }
`;

export class Arranger {
  #undo = [];
  #chosen = null;
  #start = null;  // where a press began that may become a drag
  #held = null;
  #tab = null;
  #busy = false;

  /** from: the card that opens it, for its theme. lang: 0 = vi, 1 = en. */
  constructor(model, {from, lang}) {
    Object.assign(this, {model, lang, back: from?.getRootNode?.().activeElement ?? null});
    this.host = document.createElement("lumio-arranger");
    const theme = from && getComputedStyle(from);
    for (const name of THEME) if (theme?.getPropertyValue(name)) this.host.style.setProperty(name, theme.getPropertyValue(name));
    const root = this.host.attachShadow({mode: "open"});
    root.append(h("style", {}, CSS));
    this.head = h("div.head", {});
    this.strips = h("div.strips", {});
    this.left = h("div.left", {});
    this.right = h("div.right", {});
    this.news = h("div.news", {role: "status"});
    this.said = h("div.sr", {"aria-live": "polite"});
    this.dialog = h("dialog", {"aria-labelledby": "title", tabindex: "-1"}, this.head, this.strips, this.left, this.right, this.news, this.said);
    root.append(this.dialog);
    const on = (name, run, options) => this.dialog.addEventListener(name, run, options);
    on("click", event => this.#press(event));
    on("input", event => this.#type(event));
    on("focusout", () => { this.typing = null; });
    on("keydown", event => this.#key(event));
    on("pointerdown", event => this.#down(event));
    on("pointermove", event => this.#move(event));
    on("pointerup", event => this.#up(event, true));
    on("pointercancel", event => this.#up(event, false));
    on("contextmenu", event => { if (this.#start || this.#held) event.preventDefault(); });
    // A finger that holds a part must not scroll the tray as well.
    on("touchmove", event => { if (this.#held) event.preventDefault(); }, {passive: false});
    on("cancel", event => { event.preventDefault(); if (this.#held) this.#let(); else this.close(); });
    on("close", () => this.close());
    for (const name of ["keydown", "keyup", "keypress"]) this.host.addEventListener(name, event => event.stopPropagation());  // Home Assistant has keys of its own
    this.went = () => { if (history.state?.lumioArranger !== this.entry) this.close(true); };
    this.sized = new ResizeObserver(() => this.#scrolls());
  }

  open() {
    document.body.append(this.host);
    this.dialog.showModal();
    setTone(this.dialog);
    // Back on a phone closes it.
    this.entry = Date.now();
    history.pushState({...history.state?.lumioLayer && {lumioLayer: history.state.lumioLayer}, lumioArranger: this.entry}, "");  // the Devices page counts its layers
    window.addEventListener("popstate", this.went);
    this.draw();
    this.sized.observe(this.right);
    this.dialog.focus();
    return this;
  }
  get isOpen() { return !!this.entry; }
  close(gone) {
    if (!this.entry) return;
    const mine = history.state?.lumioArranger === this.entry;
    this.entry = null;
    window.removeEventListener("popstate", this.went);
    this.#let();
    clearTimeout(this.quiet);
    this.sized.disconnect();
    if (this.dialog.open) this.dialog.close();
    this.host.remove();
    if (mine && !gone) history.back();
    this.model.left();
    if (this.back?.isConnected) this.back.focus({preventScroll: true});
  }

  /** To another page of Home Assistant, which takes the place of the entry for Back. */
  leave(path) {
    this.close(true);
    history.replaceState(null, "", path);
    window.dispatchEvent(new CustomEvent("location-changed", {detail: {replace: true}}));
  }

  w(key, ...args) { return WORDS[key][this.lang].replace(/\{(\d)\}/g, (_, i) => args[i]); }
  tell(text) {
    clearTimeout(this.quiet);
    this.news.textContent = text;
    this.quiet = setTimeout(() => { this.news.textContent = ""; }, NEWS);
  }

  // ---- what is on show ----

  /** Again with what the model says now. While a part is held it waits: the places must not move under the finger. */
  draw() {
    if (this.#held) { this.#busy = true; return; }
    if (!this.entry) return;
    const {model} = this, tabs = model.tabs(), tab = tabs.find(({key}) => key === this.#tab) ?? tabs[0], face = model.face();
    this.places = face?.places ?? [];
    this.even = face?.even;
    if (!this.places.some(({key}) => key === this.#chosen)) this.#chosen = null;
    morph(this.head, [
      h("button.btn", {"data-a": "cancel"}, this.w("cancel")),
      h("div", {}, h("h2", {id: "title"}, model.title), model.sub && h("small", {}, model.sub)),
      h("button.btn.undo", {"data-a": "undo", "aria-label": this.w("undo"), disabled: !this.#undo.length && ""}, undoIcon(), h("span", {}, this.w("undo"))),
      h("button.btn.go", {"data-a": "done", disabled: model.stuck && ""}, this.w("done"))]);
    morph(this.strips, model.strips().map(({text, act, key}) => h("p", {"data-k": key, role: "status"}, h("span", {}, text), act && h("button.btn", {"data-a": "strip", "data-k": key}, act))));
    morph(this.left, [...model.bars().map(({key, name, chips, radio}) => h("div.bar", {"data-k": key, role: radio ? "radiogroup" : "group", "aria-label": name}, h("span", {"aria-hidden": "true"}, name),
      chips.map(chip => h("button.chip", {"data-a": "chip", "data-k": key + " " + chip.key, "data-off": chip.off && "", ...radio && {role: "radio", "aria-checked": String(!!chip.on)}}, chip.label)))),
    h("div.stage", {}, face ? this.#card(face) : h("p.wait", {}, model.wait))]);
    morph(this.right, !tab ? [] : [
      tabs.length > 1 && h("div.tabs", {role: "tablist"}, tabs.map(({key, label}) => h("button.chip", {"data-a": "tab", "data-k": key, role: "tab", "aria-selected": String(key === tab.key)}, label))),
      h("p.how", {}, tab.how),
      h("div.pane", {"data-k": tab.key, tabindex: "-1"}, tab.groups?.().map(group => this.#group(group)), tab.cells && h("div.cells", {}, tab.cells().map(cell => this.#cell(cell))))].filter(Boolean));
    // What is in a field is no attribute of it: only its owner has typed there.
    for (const field of this.right.querySelectorAll("input")) if (field.value !== field.getAttribute("value")) field.value = field.getAttribute("value");
    this.#scrolls();
  }
  #scrolls() {
    const pane = this.right.querySelector(".pane");
    if (pane) pane.toggleAttribute("data-scrolls", pane.scrollHeight > pane.clientHeight + 1);
  }
  #card({pw, ph, drawing, places}) {
    return h("div.card", {role: "group", "aria-label": this.w("card"), style: `--pw:${pw};--ph:${ph}`}, h("div.art", {}, drawing),
      places.map(({key, name, said, x, y, w, h: high}, i) => h("div.place", {"data-k": key, "data-on": key === this.#chosen && "", style: `--x:${x};--y:${y};--w:${w};--h:${high}`},
        h("button.hold", {"data-a": "place", "data-k": key, "aria-description": this.w("keys"), "aria-label": this.#where([name, said].filter(Boolean).join(", "), i, places.length)}),
        places.length > 1 && h("button.off", {"data-a": "off", "data-k": key, tabindex: "-1", "aria-label": this.w("remove", name)}, cross()))));
  }
  #where(name, i, n) { return i || this.even ? this.w("place", name, i + 1, n) : this.w("first", name); }
  #cell({key, name, under, art, on, waits, can, mark, still}) {
    return h("button.cell", {"data-a": "cell", "data-k": key, "aria-pressed": String(!!on), "data-waits": waits && "", "data-off": !can && "", "data-still": still && ""}, h("span.icon", {}, art()), on && h("span.tick", {}, mark || icon("ui_check", 14)), h("b", {}, name), h("small", {}, under));
  }
  #group({key, name, art, ways, none, pictures, text}) {
    const radio = (tag, way, ...inside) => h(tag, {"data-a": "way", "data-k": key + " " + way.key, role: "radio", "aria-checked": String(!!way.on)}, ...inside);
    if (text) return h("div.group", {"data-k": key}, h("h3", {}, h("span.icon", {}, art()), name), h("div.ways", {},
      h("input", {"data-a": "type", "data-k": key, type: "text", "aria-label": name, value: text.value, placeholder: text.hint, maxlength: text.max, autocomplete: "off", enterkeyhint: "done"}), none && h("p", {}, none)));
    return pictures ? h("div.pictures", {role: "radiogroup", "aria-label": name, "data-k": key, "data-many": pictures === "many" && ""},
      ways.map(way => radio("button.picture", way, way.picture ? h("img", {src: way.picture, alt: "", loading: "lazy", draggable: "false"}) : h("span.sign", {}, way.art()), way.label)))
      : h("div.group", {role: "radiogroup", "aria-label": name, "data-k": key}, h("h3", {}, h("span.icon", {}, art()), name), h("div.ways", {}, none && h("p", {}, none), ways.map(way => radio("button.chip", way, way.color && h("i", {style: `background:${way.color}`}), way.label))));
  }

  // ---- changes ----

  /** Runs one change, keeps what Undo needs, and says why when nothing came of it. Undo takes back all that was typed into a field at once. */
  #do(change, say, typing = null) {
    const before = JSON.stringify(this.model.save()), why = change();
    if (why) this.tell(why);
    if (JSON.stringify(this.model.save()) === before) return false;
    if (!why) this.news.textContent = "";
    if (!typing || this.typing !== typing) this.#undo.push(before);
    this.typing = typing;
    this.draw();
    if (say) this.said.textContent = say();
    return true;
  }
  #press(event) {
    const el = event.composedPath().find(node => node.dataset?.a), key = el?.dataset.k;
    if (!el || this.dragged) { this.dragged = false; return; }
    const {model} = this;
    switch (el.dataset.a) {
      case "cancel": this.close(); break;
      case "done": this.#finish(); break;
      case "undo": if (this.#undo.length) { this.typing = null; model.load(JSON.parse(this.#undo.pop())); this.draw(); if (el.disabled) this.dialog.focus(); } break;
      case "strip": { const why = model.strip(key); if (why) this.tell(why); break; }
      case "tab": this.tab(key); break;
      case "chip": case "way": { const [row, ...rest] = key.split(" "); this.#do(() => model.pick(row, rest.join(" "))); break; }
      case "cell": this.#do(() => el.getAttribute("aria-pressed") === "true" ? model.remove(key) : model.add(key)); break;
      case "off": this.#off(key); break;
      case "place": {
        this.#chosen = key;
        const to = model.tapped(key);
        if (to) this.tab(to); else this.draw();
      }
    }
  }
  #type(event) {
    const [field] = event.composedPath();
    if (field.dataset.a === "type") this.#do(() => this.model.pick(field.dataset.k, field.value), null, field.dataset.k);
  }
  #finish() {
    if (this.sending) return;
    const end = why => { this.sending = false; if (why) this.tell(why); else this.close(); }, said = this.model.done();
    this.sending = true;
    if (said?.then) said.then(end); else end(said);
  }
  tab(key) {
    this.#tab = key;
    this.draw();
    this.right.querySelector(".pane")?.scrollTo(0, 0);
  }
  #off(key) {
    const at = this.places.findIndex(place => place.key === key), name = this.places[at]?.name;
    if (!this.#do(() => this.model.remove(key), () => this.w("gone", name))) return;
    this.#focus(this.places[Math.min(at, this.places.length - 1)]?.key);
  }
  #focus(key) { this.left.querySelector(`.hold[data-k="${key}"]`)?.focus({preventScroll: true}); }
  #key(event) {
    if (event.isComposing || event.altKey) return;
    if ((event.ctrlKey || event.metaKey) && !event.shiftKey && event.key.toLowerCase() === "z") {
      event.preventDefault();
      this.head.querySelector(".undo").click();
      return;
    }
    const el = event.composedPath()[0], row = el.getAttribute?.("role");
    if (el.dataset?.a === "type") { if (event.key === "Enter") el.blur(); return; }
    const step = {ArrowLeft: -1, ArrowUp: -1, ArrowRight: 1, ArrowDown: 1}[event.key];
    if (step && (row === "radio" || row === "tab")) {  // as in any list of which one is chosen
      const all = [...el.parentNode.querySelectorAll(`[role=${row}]`)];
      event.preventDefault();
      all[(all.indexOf(el) + step + all.length) % all.length].focus();
      return;
    }
    if (el.dataset?.a !== "place") return;
    const key = el.dataset.k, at = this.places.findIndex(place => place.key === key), to = at + step;
    if (event.key === "Delete" || event.key === "Backspace") { event.preventDefault(); this.#off(key); }
    if (!step) return;
    event.preventDefault();
    if (to < 0 || to >= this.places.length || this.places[at].large || this.places[to].large) return;
    this.#do(() => this.model.drop(key, to), () => this.#where(this.places[to].name, to, this.places.length));
    this.#focus(key);
  }

  // ---- dragging ----

  #down(event) {
    this.dragged = false;
    if (!event.isPrimary || event.button || this.#held) return;
    const el = event.composedPath().find(node => node.dataset?.a), from = el?.dataset.a;
    if (from !== "place" && (from !== "cell" || el.hasAttribute("data-off") || el.hasAttribute("data-still"))) return;
    const touch = event.pointerType !== "mouse", tray = from === "cell", scrolls = touch && tray && !!el.closest("[data-scrolls]");
    this.#start = {key: el.dataset.k, tray, touch, scrolls, el, x: event.clientX, y: event.clientY, id: event.pointerId};
    if (touch && tray) this.#start.timer = setTimeout(() => this.#lift(this.#start), HOLD);
  }
  #move(event) {
    const start = this.#start;
    if (!start || event.pointerId !== start.id) return;
    if (this.#held) { event.preventDefault(); this.#follow(event.clientX, event.clientY); return; }
    const far = Math.hypot(event.clientX - start.x, event.clientY - start.y);
    Object.assign(start, {nowX: event.clientX, nowY: event.clientY});
    if (far <= (start.touch ? FINGER : MOUSE)) return;
    if (start.scrolls) this.#forget();  // a finger that moves at once scrolls the tray
    else this.#lift(start);
  }
  #lift(start) {
    if (!start || this.#held) return;
    clearTimeout(start.timer);
    const shown = start.tray ? start.el.querySelector("b").textContent : this.places.find(({key}) => key === start.key)?.name, art = this.model.art(start.key);
    this.#held = start;
    this.dialog.setPointerCapture(start.id);
    this.dialog.toggleAttribute("data-held", true);
    this.ghost = h("div.ghost", {}, h("span.icon", {}, art), shown);
    this.mark = h("div.mark", {hidden: ""});
    this.left.querySelector(".card")?.append(this.mark);
    this.dialog.append(this.ghost);
    if (start.touch) navigator.vibrate?.(10);
    this.#follow(start.nowX ?? start.x, start.nowY ?? start.y);
  }
  /** The place under the pointer, the nearest one between two; -1 = off the card. */
  #target(x, y) {
    const card = this.left.querySelector(".card")?.getBoundingClientRect();
    if (!card || x < card.left - NEAR || y < card.top - NEAR || x > card.right + NEAR || y > card.bottom + NEAR) return -1;
    if (this.model.large(this.#held.key)) return 0;
    const px = (x - card.left) / card.width, py = (y - card.top) / card.height;
    let best = 0, least = Infinity;
    this.places.forEach((r, i) => {
      const far = Math.hypot(Math.max(0, r.x - px, px - r.x - r.w) * card.width, Math.max(0, r.y - py, py - r.y - r.h) * card.height);
      if (far < least) [least, best] = [far, i];
    });
    return best;
  }
  #follow(x, y) {
    const {ghost, mark} = this, wide = ghost.offsetWidth, high = ghost.offsetHeight, at = this.#target(x, y), r = this.places[at];
    const left = Math.max(4, Math.min(innerWidth - wide - 4, this.#held.touch ? x - wide / 2 : x + 12)), top = Math.max(4, this.#held.touch ? y - high - 26 : y + 12);
    ghost.style.transform = `translate(${left}px,${top}px)`;
    ghost.toggleAttribute("data-out", at < 0 && !this.#held.tray);
    mark.hidden = !r;
    if (r) mark.style.cssText = `left:${r.x * 100}%;top:${r.y * 100}%;width:${r.w * 100}%;height:${r.h * 100}%`;
    Object.assign(this.#held, {nowX: x, nowY: y});
  }
  #up(event, done) {
    const start = this.#start;
    if (!start || event.pointerId !== start.id) return;
    const held = this.#held, at = held && done ? this.#target(event.clientX, event.clientY) : -1;
    this.#let();
    if (!held) return;
    this.dragged = true;  // the click that follows is not meant
    setTimeout(() => { this.dragged = false; });
    if (!done || at < 0 && held.tray) return;  // let go beside the card, one of the tray goes back: nothing was meant
    this.#chosen = null;
    this.#do(() => at < 0 ? this.model.remove(held.key) : this.model.drop(held.key, at));
  }
  #forget() {
    clearTimeout(this.#start?.timer);
    this.#start = null;
  }
  /** Nothing is held any more, and nothing changed. */
  #let() {
    const held = this.#held;
    this.#forget();
    if (!held) return;
    this.#held = null;
    if (this.dialog.hasPointerCapture(held.id)) this.dialog.releasePointerCapture(held.id);
    this.dialog.removeAttribute("data-held");
    this.ghost.remove();
    this.mark.remove();
    if (this.#busy) { this.#busy = false; this.draw(); }
  }
}

const line = (size, ...ways) => {
  const holder = document.createElement("template");
  holder.innerHTML = `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ways.map(d => `<path d="${d}"/>`).join("")}</svg>`;
  return holder.content.firstChild;
};
const undoIcon = () => line(20, "M9 14L4 9L9 4", "M4 9H14A6 6 0 0 1 14 21H11");
const cross = () => line(16, "M6 6L18 18M18 6L6 18");
