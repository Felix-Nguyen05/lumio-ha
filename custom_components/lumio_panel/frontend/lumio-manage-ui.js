// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// PLAN-098 Q4a: what every part of the Devices page shares: one App with the state of the page, and small DOM helpers.
// Names come from the house, so they only ever become text nodes and attributes. The one innerHTML here takes Lumio's own icons.
import {boards, defaultGroup, deviceTree, filterTree, onScreen, placement, rowNow, rowStatus} from "./lumio-manage-data.js?v=2";
import {draftFor} from "./lumio-manage-draft.js?v=2";
import {CARDS, PAGES, textsFor} from "./lumio-manage-text.js?v=2";
import {VoiceDoors} from "./lumio-manage-voice-data.js?v=1";
import {panelSelects, widgetNames} from "./lumio-room-core.js?v=8";
import {iconFor, isOn as stateIsOn, kindOf, statusText, svg} from "./lumio-room-tiles.js?v=13";

// ---- DOM ----

/** h("button.btn.add", {onclick, "aria-label": name}, icon("ui_add"), "text"). null and false leave an attribute or child out. */
export function h(tag, props = {}, ...children) {
  const [name, ...classes] = tag.split("."), el = document.createElement(name);
  if (classes.length) el.className = classes.join(" ");
  if (name === "button") el.type = "button";
  for (const [key, value] of Object.entries(props)) if (key.startsWith("on")) el[key] = value; else setAttr(el, key, value);
  el.append(...children.flat().filter(child => child != null && child !== false));
  return el;
}

/** Writes only what differs, so a state that did not change touches no node. */
export function setAttr(el, name, value) {
  if (value == null || value === false) { if (el.hasAttribute(name)) el.removeAttribute(name); }
  else if (el.getAttribute(name) !== String(value)) el.setAttribute(name, value);
}
export function setText(el, text) { if (el.textContent !== text) el.textContent = text; }

/** Makes `children` the children of `parent` and leaves those that stay where they are alone: moving a node takes its focus. */
export function sync(parent, children) {
  const keep = new Set(children);
  for (const child of [...parent.children]) if (!keep.has(child)) child.remove();
  children.forEach((child, i) => { if (parent.children[i] !== child) parent.insertBefore(child, parent.children[i] ?? null); });
}

/** "ui_home" or "ic_ui_home". An icon the set does not have yet still takes its place. */
export function icon(name, size = 22) {
  const holder = document.createElement("template");
  holder.innerHTML = svg(String(name).replace(/^ic_/, ""), size) || `<svg class="i" width="${size}" height="${size}" aria-hidden="true"></svg>`;
  return holder.content.firstChild;
}

/** A strip with a sentence and buttons. actions: [[text, onclick]]. */
export const notice = (name, text, actions = [], cls = "") =>
  h("div.notice" + cls, {}, icon(name), h("p", {}, text), actions.map(([label, onclick]) => h("button.btn", {onclick}, label)));

/** Leaves for another page of Home Assistant. Drafts stay in memory. */
export function openHa(path) {
  history.pushState(null, "", path);
  window.dispatchEvent(new CustomEvent("location-changed", {detail: {replace: false}}));
}

/** D-028 §3: the colours follow how bright the theme's cards are, not its name. root: the .manage element. */
export function setTone(root) {
  const probe = root.appendChild(h("i", {style: "display:none;color:var(--card-background-color,#fff)"}));
  const {color} = getComputedStyle(probe), scale = color.startsWith("color(") ? 255 : 1;  // color(srgb 0…1) or rgb(0…255)
  const [r, g, b] = color.match(/[\d.]+/g).map(Number);
  probe.remove();
  setAttr(root, "data-tone", (r * .299 + g * .587 + b * .114) * scale > 128 ? "light" : "dark");
}

// ---- names ----

export const fold = text => text.normalize("NFD").replace(/\p{M}/gu, "").replace(/đ/gi, "d").toLowerCase();
// TileRules.areaIcon of the panel: whole words of the room's name.
const ROOM_WORDS = {room_living: ["khach", "living", "lounge"], room_bedroom: ["ngu", "bed", "bedroom"], room_kitchen: ["bep", "kitchen"],
  room_office: ["lam viec", "office", "study"], room_bathroom: ["tam", "ve sinh", "bath", "bathroom", "wc", "toilet"],
  room_balcony: ["ban cong", "balcony"], room_garage: ["nha xe", "garage"], room_yard: ["san", "vuon", "yard", "garden"]};
export function areaIcon(name) {
  const words = ` ${fold(name || "").replace(/[^a-z0-9]+/g, " ").trim()} `;
  return Object.keys(ROOM_WORDS).find(key => ROOM_WORDS[key].some(word => words.includes(` ${word} `))) || "ui_grid";
}

const boardOf = (app, page) => boards(app.hass, app.ctx.panel).find(board => board.id === page);
export const pageName = (app, page) => boardOf(app, page)?.name || (Object.hasOwn(PAGES, page) ? PAGES[page][app.lang] : app.hass.areas?.[page]?.name || page);
export const pageIcon = (app, page) => boardOf(app, page)?.icon || {home: "ui_home", scenes: "ui_scenes", security: "sys_lock", lumio_cameras: "dev_camera_on"}[page]
  || areaIcon(pageName(app, page));

/** Name of a tile or an item: Lumio's own cards, else the item's label. */
export const tileName = (app, id) => Object.hasOwn(CARDS, id) ? CARDS[id][app.lang] : widgetNames(id, app.lang)?.form
  ?? app.tree.byEntity.get(id)?.item.label ?? app.t("missing_card");
export const rowName = (app, row) => row.kind === "lumio" ? tileName(app, row.id) : row.name;

// ---- what boxes and lines show of an entity ----

let weather = {};  // asked for several times with every state, and in a home without one that is a look at all of them
function weatherOf(states) {
  if (weather.states !== states) weather = {states, state: states[weather.state?.entity_id] ?? Object.values(states).find(state => state.entity_id.startsWith("weather."))};
  return weather.state;
}
const stateOf = (app, id) => id === "weather" ? weatherOf(app.hass.states) : app.hass.states[id];
export const isOn = (app, id) => stateIsOn(kindOf(id), stateOf(app, id));
/** The room card's icon of an entity as it is now. */
export const iconOf = (app, id) => iconFor(kindOf(id), stateOf(app, id), id);

// Making a formatter costs more than drawing the box, and the clock is drawn with every state.
let clock = {};
function timeNow({locale, config}) {
  const {language} = locale || {}, {time_zone: timeZone} = config || {};
  if (!clock.format || clock.language !== language || clock.timeZone !== timeZone) {
    clock = {language, timeZone, format: new Intl.DateTimeFormat(language, {hour: "2-digit", minute: "2-digit", timeZone})};
  }
  return clock.format.format(new Date());
}

const tidy = text => text.replace(/(\d) (?=[%°WkKM])/g, "$1\u00a0");
/** The value of one item, "" for what has none: scenes, scripts, energy cards. */
export function valueOf(app, id) {
  const kind = kindOf(id), {hass, lang} = app, state = stateOf(app, id);
  if (kind === "clock") return timeNow(hass);
  if (["energy", "scene", "script"].includes(kind) || !state) return "";
  const text = statusText(kind, state, lang, hass);
  return tidy(kind === "weather" && Number.isFinite(state.attributes.temperature) ? `${Math.round(state.attributes.temperature)}°, ${text.toLowerCase()}` : text);
}

/** The main value of a device (D-028 §11, 7). now: rowNow(). */
export function rowValue(app, row, now = rowNow(app.hass, row)) {
  const {t} = app, [first, second] = now.ids;
  if (row.disabled) return t("state_tat");
  switch (now.show) {
    case "unavailable": return t("state_mat");
    case "count": return t("sum_on", now.on, now.total);
    case "fan_light": return `${valueOf(app, first)}, ${t(isOn(app, second) ? "light_on" : "light_off")}`;
    case "two": return `${valueOf(app, first)} · ${valueOf(app, second)}`;
  }
  return first ? valueOf(app, first) : "";
}

// ---- where it is on the panel ----

export const statusOf = (app, row) => rowStatus(row, onScreen(app.hass, app.ctx));

/** The little screen with its words, for a rowStatus(). Draws into `el` when given. */
export function mark(app, {status, pages, wrong}, el = h("span.mark", {}, h("i"), h("span"))) {
  const {t} = app, order = boards(app.hass, app.ctx.panel).map(board => board.id);
  const on = pages.map(({page}) => page).sort((a, b) => order.indexOf(a) - order.indexOf(b));
  const where = on.length ? pageName(app, on[0]) + (on.length > 1 ? ` +${on.length - 1}` : "") : "";
  setAttr(el, "class", "mark m-" + status);
  setText(el.lastChild, status === "placed" ? where : status === "auto" ? `${t("auto_s")} · ${where}` : status === "wrong" ? t("wrong_on", pageName(app, wrong[0].page)) : t(status));
  return el;
}

// ---- the page's state ----

const KEEP = "lumio-manage";  // this browser remembers the panel, the grouping and that the first hint was read
function remembered() {
  try {
    const {panelId = null, group = null, hinted = false} = JSON.parse(localStorage.getItem(KEEP)) || {};
    return {panelId, group, hinted};
  } catch { return {}; }
}

class App {
  hass = null;
  panels = [];        // [{id, name}] every Lumio panel of the house; none: only the shell has something to show
  lang = 0;
  t = textsFor(0);
  labels = null;      // label registry; the panel's rule for scenes needs it before anything is shown
  registry = null;    // entity registry, see loadRegistry()
  ready = false;      // false: show the skeleton
  parts = [];         // {el, update()}: every part of the page on screen
  voice = new VoiceDoors(message => this.hass.callWS(message), () => this.update());  // the doors voice may open, saved at once
  // Who does what is not up to the part that has the button. voice sheet: voice(). sheets: add(rowIds, itemIds?), remove(ids, name), say(text, {undo, action}),
  // clear(page), diff(), save(). shell: showCard(id, page), pick(page), editor(page), covered(close), uncovered(close).
  act = {};
  // Two fixed places for screen readers: the shell puts them in the page once, only their text changes (D-028 §6).
  live = {news: h("div.sr", {"aria-live": "polite"}), count: h("div.sr", {"aria-live": "polite"})};
  // Never change a value in place: replace it through set(), that is how parts see that it changed.
  view = {panelId: null, group: null, hinted: false, query: "", filters: {}, page: "home", open: null, tech: false, selecting: false, selected: new Set(),
    card: null, large: false, skipped: false, screen: false};  // the panel's side: the open card, enlarged, only what the panel skipped; a phone shows it
  #found = {key: [], calm: null};

  constructor(hass, {panelId, grid}) {
    this.grid = grid;
    Object.assign(this.view, remembered(), panelId && {panelId});
    this.#take(hass);
    hass.loadBackendTranslation?.("title");  // names of integrations; they come with a later hass
    Promise.resolve(hass.callWS({type: "config/label_registry/list"})).then(labels => { this.labels = labels; }, () => {})
      .then(() => { this.ready = true; this.update(); });
  }

  /** The shell calls it with every hass, a part after it changed the draft. */
  update(hass = this.hass) {
    this.#take(hass);
    for (const part of this.parts) part.update();
  }

  /** Changes `view` and draws. Another panel ends what was going on with the one before. */
  set(change) {
    if (change.panelId && change.panelId !== this.view.panelId) {
      change = {page: "home", card: null, skipped: false, open: null, selecting: false, selected: new Set(), filters: {...this.view.filters, page: undefined}, ...change};
    }
    Object.assign(this.view, change);
    const {panelId, group, hinted} = this.view;
    try { localStorage.setItem(KEEP, JSON.stringify({panelId, group, hinted})); } catch { /* private window: only for now */ }
    this.update();
  }

  /** What is turned off in Home Assistant. Asked for once, when "More filters" opens or a page has tiles that are gone. */
  loadRegistry() {
    this.asked ||= this.hass.callWS({type: "config/entity_registry/list"}).then(list => { this.registry = list; this.update(); }, () => { this.asked = null; });
  }

  #take(hass) {
    const before = this.hass?.states, {view} = this, back = this.hass?.connected === false && hass.connected;
    this.hass = hass;
    if (back && (this.voice.answer || this.voice.unread)) this.voice.read();  // what was asked before may have changed meanwhile
    this.panels = panelSelects(hass).filter(([, entry]) => entry.translation_key === "layout_style")
      .map(([, {device_id: id}]) => ({id, name: hass.devices[id]?.name_by_user || hass.devices[id]?.name || ""}));
    if (!this.panels.some(({id}) => id === view.panelId)) view.panelId = this.panels[0]?.id ?? null;
    this.lang = (hass.locale?.language || hass.language || "en").startsWith("vi") ? 0 : 1;
    this.t = textsFor(this.lang);
    this.draft = draftFor(hass, {labels: this.labels, registry: this.registry, panel: placement(hass, view.panelId)}, this.grid);
    this.draft.onChange = () => this.update();
    this.ctx = this.draft.ctx;
    this.tree = deviceTree(hass, this.ctx);
    if (view.open && !this.tree.byId.has(view.open)) view.open = null;
    this.group = view.group && (view.group !== "room" || this.tree.floors.length) ? view.group : defaultGroup(this.tree);
    this.canEdit = hass.user?.is_admin === true && this.ctx.panel.known;
    // Of the live states the filters read one thing only: whether something is unavailable.
    const {states} = hass, gone = (of, id) => of[id]?.state === "unavailable";
    if (before && before !== states && Object.keys(states).some(id => states[id] !== before[id] && gone(states, id) !== gone(before, id))) this.#found.calm = {};
    const key = [this.tree, this.ctx.panel.known && this.ctx.panel, view.filters, view.query, this.#found.calm];
    if (key.some((part, i) => part !== this.#found.key[i])) {
      this.#found.key = key;
      this.found = filterTree(hass, this.tree, view.filters, view.query, this.ctx);  // {rows, hits, counts, hidden}
    }
    setText(this.live.count, this.ready ? this.countText : "");
  }

  get filtered() { return !!this.view.query.trim() || Object.values(this.view.filters).some(value => Array.isArray(value) ? value.length : value); }
  get countText() { return this.t(this.filtered ? "result_n" : "n_devices", this.found.rows.length); }
  /** The rows ticked in "Select", also those a filter hides. */
  get selectedRows() { return this.tree.rows.filter(row => this.view.selected.has(row.id)); }
}

/** @param {{panelId?: string, grid: {gridSpot, packTiles}}} options panelId: open with this panel, else the last one used */
export const createApp = (hass, options) => new App(hass, options);
