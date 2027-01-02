// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// C-072: the solar tile in the dialog of lumio-arranger.js. What it arranges is the id of the tile (C-069) and, on the 4×3 board, its size.
import {toSvg, drawTile, measure, partNow, said, sceneOf, ICONS, ICON_OF, COLOR, COLOR_OF, LINE_COLORS, PAINTS} from "./lumio-energy-face.js?v=2";
import {Runner, overTile} from "./lumio-energy-lines.js?v=1";
import {Arranger} from "./lumio-arranger.js?v=3";
import {word} from "./lumio-energy-text.js?v=2";
import {parseWidget, widgetNames} from "./lumio-room-core.js?v=14";
import {Draft, EXAMPLE, HOUSES, HouseLook, PARTS, READY, assignedOf, large, modelOf, readValue, sensorsOf, tileOn} from "./lumio-energy-rules.js?v=1";

const FORM = "energy_solar", OWN = FORM + "@custom", PICTURES = new URL("./houses/", import.meta.url).href, KEPT = "lumio-arranged:";
const SENSORS = "/config/integrations/integration/lumio_panel";
const AGAIN = {panel: 30000, home: 300000};  // ms. An inverter tells its panel every 30 s; of the sensors only the day so far is asked for again
// What can be chosen about the house and its power lines: its picture in the list, and what its ways are called, in the order of their numbers; then their colors, if they are some.
const paints = (part, picture) => [picture, COLOR.home, ["built", ...PAINTS[part].map((_, i) => `${part}_${i + 1}`)], [null, ...PAINTS[part]]];
const inks = at => [at, COLOR[at], ["usual", ...LINE_COLORS.map((_, i) => `line_${i + 1}`)], [COLOR[at], ...LINE_COLORS]];
const ITEMS = {look: {
  panels: ["solar", COLOR.solar, ["own", "one", "two", "hidden"]], battery: ["battery", COLOR.battery, ["own", "shown", "hidden"]], grid: ["grid", COLOR.grid, ["own", "shown", "hidden"]],
  car: ["car", COLOR.home, ["hidden", "shown"]], time: ["sun", COLOR.solar, ["with_sun", "always_day", "always_night"]], tone: ["tone", COLOR.home, ["natural", "warm", "cool", "grey"]],
}, lines: {
  lines: ["flow", COLOR.home, ["shown", "hidden"]], flow: ["run", COLOR.home, ["trails", "dots", "arrows", "dashes", "still"]], speed: ["speed", COLOR.home, ["by_power", "slow", "medium", "fast"]], stroke: ["stroke", COLOR.home, ["glow", "flat", "dashed"]],
  thick: ["thick", COLOR.home, ["by_power", "thin", "medium", "thick"]], icons: ["badge", COLOR.home, ["shown", "hidden"]],
}, paint: {wall: paints("wall", "wall"), roof: paints("roof", "home"), sun_color: inks("solar"), grid_color: inks("grid"), battery_color: inks("battery")}};
/** The power flow has these too, without a house. */
const OF_LINES = [...Object.keys(ITEMS.lines), "sun_color", "grid_color", "battery_color"];
const MORE = {  // ic_ui_* of the panel; [way, thickness] where it is not 1.75
  run: ["M3 12H9", "M12 8L16 12L12 16", "M17 8L21 12L17 16"],
  speed: ["M4.9 18.5A9 9 0 1 1 19.1 18.5", "M12 13L16 8.5", "M12 13L12.01 13"],
  stroke: ["M3.5 7H20.5", "M3.5 12H7", "M10.3 12H13.7", "M17 12H20.5", "M3.5 17H3.51", "M7.7 17H7.71", "M12 17H12.01", "M16.2 17H16.21", "M20.4 17H20.41"],
  thick: [["M4 6H20", 1.2], ["M4 11H20", 2.4], ["M4 17.5H20", 4.2]],
  badge: ["M4 12H11", "M20 12A4.5 4.5 0 1 1 11 12A4.5 4.5 0 1 1 20 12", "M15.5 12H15.51"],
  sun: ["M12 7.5A4.5 4.5 0 0 1 12 16.5A4.5 4.5 0 0 1 12 7.5", "M12 2.5V4M12 20V21.5M2.5 12H4M20 12H21.5M5.3 5.3L6.3 6.3M17.7 17.7L18.7 18.7M5.3 18.7L6.3 17.7M17.7 6.3L18.7 5.3"],
  wall: ["M4 5.5H20V18.5H4Z", "M4 10H20M4 14.5H20M9 5.5V10M15 10V14.5M9 14.5V18.5"],
  tone: ["M12 3.5C7 8.5 5.5 11.5 5.5 14.3A6.5 6.5 0 0 0 18.5 14.3C18.5 11.5 17 8.5 12 3.5", "M9 14.5A3 3 0 0 0 12 17.5"],
};
const drawn = (name, color) => toSvg(["svg", {width: 20, height: 20, viewBox: "0 0 24 24", fill: "none", stroke: color, "stroke-width": 1.75, "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true"},
  ...(ICONS[name] ?? MORE[name]).map(way => ["path", typeof way === "string" ? {d: way} : {d: way[0], "stroke-width": way[1]}])]);
const named = (house, lang) => widgetNames(FORM + "@house." + house, lang).variant;
const folder = house => PICTURES + house.replaceAll("-", "_") + "/";

const scenes = new Map();  // house → its scene, null = no picture to be had
/** Calls back once it is there; until then undefined. */
function sceneFor(house, ready) {
  if (!scenes.has(house)) {
    scenes.set(house, undefined);
    fetch(folder(house) + "canh.json?v=1").then(answer => answer.ok ? answer.json() : null).catch(() => null).then(json => { scenes.set(house, sceneOf(json, folder(house))); ready(); });
  }
  return scenes.get(house);
}

/** The arrangement this browser made last for a panel: also after Cancel, so that nothing is lost. */
export const lastOf = panel => { try { return localStorage.getItem(KEPT + panel) || ""; } catch { return ""; } };
const keep = (panel, variant) => { try { localStorage.setItem(KEPT + panel, variant); } catch { /* private window: only for this visit */ } };

/** What is left of an id after its style, also what parseWidget() does not read. */
const rest = id => id.startsWith(OWN + ".") ? id.slice(OWN.length + 1) : "";
/** Its arrangement can be opened without losing a part of it. */
export const canArrange = id => parseWidget(id)?.form === FORM && /^[a-z0-9-]*$/.test(rest(id));

/** Minutes of the day and the date in the time zone of the house, and where its sun is. */
export function nowOf(hass, at = new Date()) {
  const zone = {timeZone: hass.config?.time_zone}, minutes = date => {
    const [hour, minute] = new Intl.DateTimeFormat("en-GB", {...zone, hour: "2-digit", minute: "2-digit", hourCycle: "h23"}).format(date).split(":");
    return +hour * 60 + +minute;
  };
  const {state, attributes} = hass.states?.["sun.sun"] ?? {}, known = ["next_rising", "next_setting"].map(name => new Date(attributes?.[name] ?? NaN));
  return {minute: minutes(at), today: new Intl.DateTimeFormat("en-CA", zone).format(at), up: state === "above_horizon" ? true : state === "below_horizon" ? false : null,
    ...known.every(date => !isNaN(date)) && {sun: known.map(minutes)}};
}

class SolarTile {
  /**
   * hass; lang: 0 = vi, 1 = en; panel: its device id; name: of the panel and page; tile: {id, w, h} on the page, grid: of a fine one; sizes: [[w, h]] to choose from;
   * others(): ids on the page beside it; dirty(): the layout has changes that are not saved; apply(id, w, h): "" or why it cannot be taken; closed(): the dialog went away.
   */
  constructor(options) {
    Object.assign(this, options);
    const {id, w, h} = this.tile, own = parseWidget(id);
    this.size = [w, h];
    this.seen = [w, h];
    this.first = own.style === "custom" ? rest(id) : own.style === "house" ? ["house", "home", "grid", "bat", HouseLook.of(own.variant || HOUSES[0]).code].filter(Boolean).join("-") : "";
    this.start = own.style === "custom" ? id : own.style === "house" ? OWN + "." + this.first : OWN;
    this.list = this.first;
    this.changed = false;
    this.opensHouse = own.style === "house";
    this.last = lastOf(this.panel);
    this.runner = new Runner(() => this.shell?.left.querySelector(".runs"));
    this.title = this.t("title");
    this.sub = this.name;
    this.ask();
  }
  t(key, ...args) { return word(key, this.lang, ...args); }

  // ---- the numbers ----

  async ask() {
    clearTimeout(this.timer);
    const turn = this.turn = (this.turn ?? 0) + 1;
    try {
      const {source, roles, values} = await this.hass.callWS({type: "lumio_panel/energy_card", device_id: this.panel});
      if (turn !== this.turn) return;
      Object.assign(this, {source, roles, told: values, failed: false});
      this.timer = setTimeout(() => this.ask(), AGAIN[source]);
    } catch (error) {
      if (turn !== this.turn) return;
      console.error("Lumio energy sensors", error);
      if (this.roles) this.timer = setTimeout(() => this.ask(), AGAIN.panel);  // what was read once is still good
      else this.failed = true;
    }
    this.fresh();
  }
  /** Draws again when a number, a sensor or the minute is another one. */
  update(hass, tile) {
    this.hass = hass;
    const [w, h] = this.seen;
    if (!tile !== !!this.gone) { this.gone = !tile; this.key = null; }
    if (tile && (tile.w !== w || tile.h !== h)) {  // on the panel itself, or in another window
      this.seen = [tile.w, tile.h];
      this.size = [tile.w, tile.h];
      this.resized = true;
      this.key = null;
    }
    if (this.key !== JSON.stringify(this.#inputs())) this.fresh();
  }
  #inputs() { return !this.roles ? null : this.example ? "example" : [this.#values(), nowOf(this.hass)]; }
  #values() {
    if (this.source === "panel") return this.told;
    return Object.fromEntries([...sensorsOf(this.roles)].map(([id, kind]) => { const at = this.hass.states[id]; return [id, readValue(kind, at?.state, at?.attributes.unit_of_measurement)]; }));
  }
  fresh() {
    if (this.roles) {
      this.example = this.source === "home" && !assignedOf(this.roles).size;
      const comma = this.lang ? "." : ",", {roles, values, now} = this.example ? EXAMPLE : {roles: this.roles, values: this.#values(), now: nowOf(this.hass)};
      this.m = modelOf(roles, values, now, comma);
      this.#redo();
    }
    this.key = JSON.stringify(this.#inputs());
    this.shell?.draw();
  }
  /** The places of this size, from what was arranged last: going to a small size and back brings everything back. */
  #redo() {
    this.on = tileOn({w: this.size[0], h: this.size[1]}, this.grid);
    this.draft = new Draft(this.list, this.m.parts, this.on.shape);
  }

  // ---- what the dialog shows ----

  get stuck() { return !this.draft || this.gone; }
  get wait() { return this.failed ? "" : this.t("loading"); }
  strips() {
    const out = [];
    if (this.gone) out.push({key: "gone", text: this.t("gone")});
    if (this.resized && !this.gone) out.push({key: "resized", text: this.t("resized")});
    if (this.failed) out.push({key: "retry", text: this.t("failed"), act: this.t("retry")});
    if (this.example) out.push({key: "assign", text: this.t("example"), act: this.t("assign")});
    else if (this.m && this.source === "home" && PARTS.some(part => !this.m.parts.has(part))) out.push({key: "assign", text: this.t("missing"), act: this.t("assign")});
    return out;
  }
  strip(key) {
    if (key === "retry") { this.failed = false; this.shell.draw(); this.ask(); return ""; }
    if (this.changed || this.dirty()) return this.t("assign_first");
    this.shell.leave(SENSORS);
    return "";
  }
  face() {
    if (!this.draft) return null;
    const {on, m, lang} = this, variant = this.draft.variant, {parts, boxes, tree, running} = drawTile({variant, tile: on, m, lang, measure, scene: sceneFor(this.draft.look.house, () => this.shell?.draw())});
    this.runner.take(running);
    return {pw: on.pw, ph: on.ph, drawing: [toSvg(tree), toSvg(overTile(running, on.w, on.h))], places: parts.map((part, i) => ({key: part, name: this.t("part_" + part), said: large(part) ? "" : said(partNow(m, part, lang)), large: large(part),
      x: boxes[i].x / on.w, y: boxes[i].y / on.h, w: boxes[i].w / on.w, h: boxes[i].h / on.h}))};
  }
  bars() {
    if (!this.draft) return [];
    const ready = Object.entries(READY).map(([key, parts]) => ({key, label: this.t("ready_" + key), off: !this.draft.offers(parts)}));
    if (this.last && this.last !== this.first) ready.push({key: "last", label: this.t("last")});
    const [w, h] = this.size, sizes = !this.grid && this.sizes.map(([cols, rows]) => ({key: `${cols} ${rows}`, label: `${cols} × ${rows}`, on: cols === w && rows === Math.min(h, 2)}));
    return [{key: "ready", name: this.t("ready"), chips: ready}, ...sizes ? [{key: "size", name: this.t("size"), chips: sizes, radio: true}] : []];
  }
  tabs() {
    if (!this.draft) return [];
    const finger = matchMedia("(pointer: coarse)").matches, parts = {key: "parts", label: this.t("tab_parts"), how: this.t(finger ? "how_touch" : "how"), cells: () => this.#cells()};
    if (!this.draft.can("house")) return [parts];
    return [parts, {key: "homes", label: this.t("tab_homes"), how: this.t("homes_how"), groups: () => [this.#houses()]}, {key: "look", label: this.t("tab_look"), how: this.t("ways_how"), groups: () => this.#looks("look")},
      {key: "lines", label: this.t("look_lines"), how: this.t("lines_how"), groups: () => this.#looks("lines")}, {key: "paint", label: this.t("tab_paint"), how: this.t("paint_how"), groups: () => this.#looks("paint")}];
  }
  art(part) { return drawn(ICON_OF[part], COLOR_OF[part]); }
  #cells() {
    const {draft, m, lang} = this, shown = draft.shown, {parts} = m;
    // those this home has come first; the order then stays, or a part would run away from the pointer
    this.order = this.orderOf === parts.size + draft.shape ? this.order : [...PARTS.filter(part => draft.can(part)), ...PARTS.filter(part => !draft.can(part))];
    this.orderOf = parts.size + draft.shape;
    return this.order.map(part => {
      const can = draft.can(part), waits = draft.waits(part);
      const under = !parts.has(part) ? this.t("no_sensor") : !can ? this.t("too_small") : waits ? this.t("waits") : part === "house" ? named(draft.look.house, lang) : part === "flow" ? "" : said(partNow(m, part, lang)) ?? "—";
      return {key: part, name: this.t("part_" + part), under, art: () => this.art(part), on: shown.includes(part), waits, can};
    });
  }
  #houses() {
    const {look, shown} = this.draft, on = shown.includes("house");
    return {key: "house", name: this.t("tab_homes"), pictures: true, ways: HOUSES.map((house, i) => ({key: String(i), label: named(house, this.lang), on: on && look.house === house, picture: folder(house) + "nho.webp?v=1"}))};
  }
  #looks(tab) {
    const {look} = this.draft;
    return Object.entries(ITEMS[tab]).map(([item, [picture, color, names, paints]]) => {
      const ways = look.ways(item), now = look.way(item);
      return {key: item, name: this.t("look_" + item), art: () => drawn(picture, color), none: ways.length < 2 && this.t("no_room"),
        ways: ways.length < 2 ? [] : ways.map(n => ({key: String(n), label: this.t(names[n]), on: n === now, color: paints?.[n]}))};
    });
  }
  tapped(part) { return part === "house" ? "look" : ""; }
  large(part) { return large(part); }

  // ---- changes ----

  save() { return [this.list, this.size, this.changed]; }
  load([list, size, changed]) {
    Object.assign(this, {list, size, changed});
    this.#redo();
  }
  #arranged() {
    this.list = this.draft.variant;
    this.changed = true;
    this.resized = false;
    keep(this.panel, this.list);
    return "";
  }
  #why(part) {
    return this.t(this.m.parts.has(part) ? "too_small" : this.source === "panel" ? "no_number" : "no_sensor");
  }
  add(part) {
    if (!this.draft.can(part)) return this.#why(part);
    return this.draft.add(part) ? this.#arranged() : this.t("full");
  }
  remove(part) { return this.draft.remove(part) ? this.#arranged() : this.t("least"); }
  drop(part, at) {
    const before = this.draft.variant;
    this.draft.drop(part, at);
    return this.draft.variant === before ? "" : this.#arranged();
  }
  pick(row, key) {
    const {draft} = this;
    if (row === "size") {
      this.size = key.split(" ").map(Number);
      this.resized = false;
      this.#redo();
    } else if (row === "ready") {
      if (key === "last") this.draft = new Draft(this.last, this.m.parts, this.on.shape);
      else if (draft.offers(READY[key])) draft.fill(READY[key]);
      else return this.#why(READY[key][0]);
      this.#arranged();
    } else {  // whoever changes the house wants to see it; its lines are also those of the flow
      const before = draft.variant, {shown} = draft;
      draft.look = draft.look.with(row, +key);
      if (!shown.includes("house") && !(OF_LINES.includes(row) && shown.includes("flow"))) draft.drop("house", 0);
      if (draft.variant !== before) this.#arranged();
    }
    return "";
  }
  done() {
    const id = this.changed ? [OWN, this.list].filter(Boolean).join(".") : this.start;
    if (this.others().includes(id)) return this.t("used");
    return this.apply(id, ...this.size);
  }
  left() {
    clearTimeout(this.timer);
    this.turn = -1;
    this.closed();
  }
}

/** Opens the dialog. → {update(hass, tile or undefined), close(), isOpen}. options: see SolarTile; from: the card it is opened from. */
export function arrangeSolar({from, ...options}) {
  const model = new SolarTile(options);
  model.shell = new Arranger(model, {from, lang: options.lang});
  // Widths are measured, so it is drawn again in the real letters.
  Promise.all([300, 400, 500].map(weight => document.fonts?.load(`${weight} 20px Roboto`, "Điện 0"))).then(() => model.fresh(), () => {});
  if (model.opensHouse) model.shell.tab("look");
  model.shell.open();
  return {update: (hass, tile) => model.update(hass, tile), close: () => model.shell.close(), get isOpen() { return model.shell.isOpen; }};
}
