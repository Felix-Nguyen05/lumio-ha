// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// C-073: one card of a panel in the dialog of lumio-arranger.js: which controls it has, what it leaves out, its picture, name and color. The panel draws
// it with what is tried (draw_card) and says what this device can be asked for, so nothing here knows how a card looks. Kept is only what differs from
// how Lumio draws it, in `card_look` of the layout select; it is no part of the layout: Done sends it, and the card changes at once.
import {h, icon} from "./lumio-dom.js?v=7";
import {Arranger} from "./lumio-arranger.js?v=3";
import {FIELDS, cardOf, changeOf, kindOf, tidy} from "./lumio-card-look.js?v=1";
import {WORDS, word} from "./lumio-card-text.js?v=1";

const PICTURES = new URL("./shapes/", import.meta.url).href;
const MAX_NAME = 40, MAX_CARDS = 200, DECIMALS = 4;
const TYPED = 350, LIVE = 3000, AGAIN = 4000;  // ms: after a letter; between drawings because the device changed; after one that did not come
export const COLORS = {red: "#FF5A5F", coral: "#FF7A66", copper: "#D9935F", orange: "#FF9A4D", amber: "#FFB547", lime: "#D4D64A", sprout: "#A6DB5C", green: "#6FCE78",
  teal: "#3DD6A8", sky: "#4CC9E8", blue: "#6EBDFF", indigo: "#8C9CFF", violet: "#8777F9", orchid: "#D77BEA", rose: "#FF6FA3", silver: "#D6DAE0"};  // AccentPalette.BASE
/** As in CardArranger of the app; a name of lumio-room-icons.js or of MORE. */
export const ICON_OF = {
  row_brightness: "sys_brightness", row_kelvin: "dev_bulb_on", row_colour: "sys_theme", row_levels: "dev_night_light_on", row_effect: "dev_led_strip_on", row_level: "dev_fan", row_blow: "dev_fan",
  row_light: "dev_light_ceiling_on", row_swing: "ui_swing", row_vane: "ui_swing", row_vane_side: "ui_swing", row_reverse: "ui_refresh", row_humidity: "sensor_humidity", row_target: "sensor_temperature",
  row_preset: "ui_leaf", row_figures: "ui_chart", row_mode: "ui_auto",
  part_picture: "ui_devices", part_note: "ui_message", part_power: "sys_power", part_keys: "ui_grid", part_bar: "ui_move", part_chart: "ui_chart", part_name: "ui_edit", part_hours: "sys_clock", part_date: "sys_clock",
  part_label: "weather_partly_cloudy", part_weather: "weather_partly_cloudy", part_range: "sensor_temperature", part_lunar: "weather_night", part_scenes: "ui_scenes",
  part_light: "dev_bulb_on", part_climate: "dev_ac_on", part_lock: "dev_lock_locked", part_camera: "dev_camera_on", part_gate: "room_garage", part_cover: "dev_curtain_open", part_fan: "dev_fan",
  number: "sensor_temperature", decimals: "ui_more", name: "ui_edit", color: "sys_theme", itself: "ui_auto",
};
/** Icons of the app that lumio-room-icons.js does not have. */
export const MORE = {
  ui_edit: ["M14.37 5.63A1.6 1.6 0 0 1 16.63 5.63L18.37 7.37A1.6 1.6 0 0 1 18.37 9.63L8.63 19.37A0.6 0.6 0 0 1 8.32 19.54L4.38 20.32A0.6 0.6 0 0 1 3.68 19.62L4.46 15.68A0.6 0.6 0 0 1 4.63 15.37Z", "M13 7L17 11"],
  ui_leaf: ["M5 19C4 11 9 5 20 4.5C20.5 14 15.5 20 8.5 18.5", "M4 21C6 16 9.5 12.5 14 10.5"],
  ui_message: ["M7 4.5L17 4.5A3.5 3.5 0 0 1 20.5 8L20.5 13A3.5 3.5 0 0 1 17 16.5L12 16.5L7.5 20.3L7.5 16.5L7 16.5A3.5 3.5 0 0 1 3.5 13L3.5 8A3.5 3.5 0 0 1 7 4.5Z", "M8 8.9L16 8.9", "M8 12.3L13 12.3"],
  ui_more: ["M7.17 12A1.68 1.68 0 0 1 3.83 12A1.68 1.68 0 0 1 7.17 12Z", "M13.68 12A1.68 1.68 0 0 1 10.32 12A1.68 1.68 0 0 1 13.68 12Z", "M20.18 12A1.68 1.68 0 0 1 16.82 12A1.68 1.68 0 0 1 20.18 12Z"],
  ui_move: ["M12 3L12 21", "M3 12L21 12", "M9.5 5.5L12 3L14.5 5.5", "M9.5 18.5L12 21L14.5 18.5", "M5.5 9.5L3 12L5.5 14.5", "M18.5 9.5L21 12L18.5 14.5"],
  sys_volume_low: ["M11 6.37A0.8 0.8 0 0 0 9.65 5.79L6.77 8.53A0.6 0.6 0 0 1 6.36 8.7L4 8.7A1 1 0 0 0 3 9.7L3 14.3A1 1 0 0 0 4 15.3L6.36 15.3A0.6 0.6 0 0 1 6.77 15.47L9.65 18.21A0.8 0.8 0 0 0 11 17.63Z", "M14.54 8.96A4.3 4.3 0 0 1 14.54 15.04"],
};
const NS = "http://www.w3.org/2000/svg";
function sign(name, size = 20) {
  if (!MORE[name]) return icon(name, size);
  const svg = document.createElementNS(NS, "svg");
  for (const [key, value] of Object.entries({width: size, height: size, viewBox: "0 0 24 24", fill: name === "ui_more" ? "currentColor" : "none", stroke: "currentColor", "stroke-width": 1.75, "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true"})) svg.setAttribute(key, value);
  for (const d of MORE[name]) svg.appendChild(document.createElementNS(NS, "path")).setAttribute("d", d);
  return svg;
}

class Card {
  /**
   * hass; lang: 0 = vi, 1 = en; panel: its device id; name: of the card, panel and page; tile: {id, w, h} on the page, grid: {cols, rows} of a fine one;
   * look: `card_look` of its layout select; closed(said): the dialog went away, with a sentence when the panel has taken a change.
   */
  constructor(options) {
    Object.assign(this, options);
    this.card = cardOf(this.tile.id);
    this.kind = kindOf(this.look, this.card);
    this.before = Object.fromEntries(Object.entries(this.look.cards?.[this.card] ?? {}).filter(([field]) => FIELDS.includes(field)));
    this.now = this.before;
    this.title = this.t("title");
    this.sub = this.name;
  }
  t(key) { return word(key, this.lang); }
  /** A row, a part: a later app may have more of them. */
  #called(key, code) { return key in WORDS ? this.t(key) : code; }

  // ---- the picture, drawn by the panel ----

  /** One after the other, and only the newest: a panel draws one at a time. after: ms to wait for more changes. */
  paint(after = 0) {
    clearTimeout(this.timer);
    this.timer = setTimeout(() => this.#ask(), after);
  }
  async #ask() {
    if (this.asking || this.over) return;
    const look = tidy(this.now, this.told?.name), key = JSON.stringify(look), {id, w, h: high} = this.tile, {cols, rows} = this.grid ?? {};
    this.asking = true;
    try {
      const card = {id, w, h: high, ...cols && {cols, rows}, ...key !== "{}" && {look}};
      this.told = await this.hass.callWS({type: "lumio_panel/draw_card", device_id: this.panel, card});
      this.drawn = key;
      this.failed = "";
      this.tries = 0;
    } catch (error) {
      if (!this.over) console.warn("Lumio card drawing", error);
      this.failed = ["disconnected", "not_loaded", "timeout"].includes(error?.translation_key) ? "offline" : "no_drawing";
      this.tries = Math.min(8, (this.tries ?? 0) + 1);
    }
    this.asking = false;
    if (this.over) return;
    this.painted = Date.now();
    this.shell.draw();
    if (!this.failed && !this.#late) this.#found();
    if (this.failed || this.#late) this.paint(this.failed && AGAIN * this.tries);
  }
  /** What the panel made of the last touch, where it is not what one would expect. */
  #found() {
    const {just, told: {rows, parts}} = this, hides = this.now.hide?.includes(just);
    this.just = null;
    if (just && rows?.shown.length && this.now.rows?.includes(just) && !rows.shown.includes(just)) this.shell.tell(this.t("full"));
    else if (hides && parts?.shown.includes(just)) this.shell.tell(this.t("alert"));
  }
  /** The device did something: its card looks different now. */
  update(hass) {
    const state = hass.states[this.card], other = state !== this.hass.states[this.card];
    this.hass = hass;
    if (other && this.painted && !this.failed) this.paint(Math.max(0, this.painted + LIVE - Date.now()));
  }

  // ---- what the dialog shows ----

  get wait() { return this.t(this.failed ? "no_picture" : "drawing"); }
  strips() { return this.failed ? [{key: this.failed, text: this.t(this.failed)}] : []; }
  face() {
    const {told} = this;
    if (!told) return null;
    const {w, h: high, rows} = told, places = Object.entries(rows?.places ?? {}).map(([key, [x, y, wide, tall]]) => ({key, name: this.#row(key), x: x / w, y: y / high, w: wide / w, h: tall / high}));
    return {pw: w, ph: high, even: true, drawing: [h("img", {src: "data:image/jpeg;base64," + told.jpeg, alt: "", draggable: "false"})], places: places.sort((a, b) => this.meant.indexOf(a.key) - this.meant.indexOf(b.key))};
  }
  bars() { return [{key: "plain", name: this.t("back_to"), chips: [{key: "plain", label: this.t("plain"), off: !Object.keys(tidy(this.now, this.told?.name)).length}]}]; }
  tabs() {
    if (!this.told && !this.failed) return [];  // what there is to change comes with the picture
    const {told, kind} = this, has = what => told ? told.has.includes(what) : kind.has.includes(what), out = [];
    if (told?.rows) out.push({key: "rows", label: this.t("tab_rows"), how: this.t(!told.rows.shown.length ? "rows_small" : matchMedia("(pointer: coarse)").matches ? "rows_touch" : "rows_how"), cells: () => this.#rows()});
    const ways = ["number", "decimals"].filter(has), parts = told ? told.parts?.all ?? [] : kind.hide ?? [];
    if (ways.length || parts.length) out.push({key: "parts", label: this.t("tab_parts"), how: this.t(parts.length ? "parts_how" : "ways_how"), ...ways.length && {groups: () => ways.map(way => this.#way(way))}, ...parts.length && {cells: () => this.#parts(parts)}});
    if (has("picture")) out.push({key: "picture", label: this.t("tab_picture"), how: this.t("picture_how"), groups: () => [this.#pictures()]});
    const color = has("color"), name = kind.has.includes("name");
    if (name || color) out.push({key: "name", label: this.t(color ? "tab_name" : "tab_name_only"), how: this.t("name_how"), groups: () => [name && this.#name(), color && this.#colors()].filter(Boolean)});
    return out;
  }
  art(row) { return sign(ICON_OF["row_" + row] ?? "ui_grid"); }
  large() { return false; }
  tapped() { return "rows"; }
  #row(row) { return this.#called("row_" + row + (row === "vane" && this.told?.has.includes("side_vane") ? "_up" : ""), row); }
  /** The rows in their order, also those there is no room for. */
  get meant() { return this.now.rows?.length ? this.now.rows.filter(row => this.told.rows.all.includes(row)) : this.told.rows.meant; }
  #rows() {
    const {all, shown} = this.told.rows, {meant} = this;
    return all.map(row => {
      const at = meant.indexOf(row), on = at >= 0, waits = on && !shown.includes(row) && !this.#late;
      return {key: row, name: this.#row(row), under: this.t(waits ? "waits" : on ? "shown" : "add"), art: () => this.art(row), on, waits, can: true, mark: on && String(at + 1)};
    });
  }
  /** The picture is of an older choice: what has room now is not known yet. */
  get #late() { return this.drawn !== JSON.stringify(tidy(this.now, this.told?.name)); }
  #parts(parts) {
    const hidden = this.now.hide ?? [], drawn = this.told?.parts?.shown;
    return parts.map(part => {
      const on = !hidden.includes(part), waits = on && !!drawn && !drawn.includes(part) && !this.#late;
      return {key: part, name: this.#called("part_" + part, part), under: this.t(!on ? "hidden" : waits ? "waits" : "shown"), art: () => this.#part(part), on, waits, can: true, still: true};
    });
  }
  #part(part) { return sign(part !== "bar" ? ICON_OF["part_" + part] ?? "ui_grid" : this.card.startsWith("media_player.") ? "sys_volume_low" : this.card.startsWith("cover.") ? "dev_curtain_open" : "ui_move"); }
  #way(way) {
    const now = this.now[way], ways = way === "number" ? [["room", this.t("room")], ["set", this.t("set")]] : [["auto", this.t("auto")], ...Array.from({length: DECIMALS}, (_, i) => [String(i), String(i)])];
    return {key: way, name: this.t(way), art: () => sign(ICON_OF[way]), ways: ways.map(([key, label]) => ({key, label, on: key === String(now ?? ways[0][0])}))};
  }
  #pictures() {
    const {picture} = this.now, known = this.look.pictures.filter(code => "picture_" + code in WORDS);
    return {key: "picture", name: this.t("tab_picture"), pictures: "many", ways: [{key: "itself", label: this.t("itself"), on: !picture, art: () => sign(ICON_OF.itself, 30)},
      ...known.map(code => ({key: code, label: this.t("picture_" + code), on: picture === code, picture: `${PICTURES}${code}.webp?v=1`}))]};
  }
  #name() {
    return {key: "name", name: this.t("name"), art: () => sign(ICON_OF.name), none: this.t("name_hint"), text: {value: this.now.name ?? "", hint: this.told?.name ?? "", max: MAX_NAME}};
  }
  #colors() {
    const {color} = this.now, same = value => value.toUpperCase() === color?.toUpperCase(), other = color && !Object.values(COLORS).some(same);
    return {key: "color", name: this.t("color"), art: () => sign(ICON_OF.color), ways: [{key: "own", label: this.t("own"), on: !color}, ...Object.entries(COLORS).map(([key, value]) => ({key: value, label: this.t("color_" + key), color: value, on: same(value)})),
      ...other ? [{key: color, label: color, color, on: true}] : []]};
  }

  // ---- changes ----

  save() { return this.now; }
  load(now) { this.#become(now); }
  #become(now, after) {
    this.now = now;
    this.paint(after);
    return "";
  }
  #with(field, value, after) { return this.#become({...this.now, [field]: value}, after); }
  add(key) {
    this.just = key;
    if (this.#isPart(key)) return this.#with("hide", this.now.hide.filter(part => part !== key));
    return this.#with("rows", [...this.meant, key]);
  }
  remove(key) {
    this.just = key;
    if (this.#isPart(key)) return this.#with("hide", [...this.now.hide ?? [], key]);
    const left = this.meant.filter(row => row !== key);
    return left.length ? this.#with("rows", left) : this.t("least");
  }
  /** Rows and parts have names of their own, except light, climate and the like: a card has either the ones or the others. */
  #isPart(key) { return !this.told?.rows?.all.includes(key); }
  drop(row, at) {
    const shown = this.face().places.map(({key}) => key), {meant} = this, to = shown[at];
    if (row === to) return "";
    const left = meant.filter(other => other !== row), down = meant.includes(row) && meant.indexOf(row) < meant.indexOf(to);
    left.splice(to ? left.indexOf(to) + (down ? 1 : 0) : left.length, 0, row);
    return this.#with("rows", left);
  }
  pick(row, key) {
    switch (row) {
      case "plain": return this.#become({});
      case "name": return this.#with("name", key, TYPED);
      case "number": return this.#with("number", key === "set" ? key : undefined);
      case "decimals": return this.#with("decimals", key === "auto" ? undefined : +key);
      case "picture": return this.#with("picture", key === "itself" ? undefined : key);
      default:
        this.#with("color", key === "own" ? undefined : key);
        return key !== "own" && this.told && !this.told.glows ? this.t("color_off") : "";
    }
  }
  async done() {
    this.just = null;
    const change = changeOf(this.before, tidy(this.now, this.told?.name));
    if (!change) return "";
    try {
      await this.hass.callService("lumio_panel", "set_card_look", {device_id: this.panel, cards: {[this.card]: change}}, undefined, false);
      this.said = this.t("sent");
      return "";
    } catch (error) {
      console.error("Lumio card look", error);
      if (["disconnected", "not_loaded", "timeout"].includes(error?.translation_key)) return this.t("offline");
      return this.t(Object.keys(this.look.cards).length >= MAX_CARDS ? "saved_full" : "not_saved");
    }
  }
  left() {
    this.over = true;
    clearTimeout(this.timer);
    this.closed?.(this.said);
  }
}

/** Opens the dialog. → {update(hass), close(), isOpen}. options: see Card; from: the card of the dashboard it is opened from. */
export function arrangeCard({from, ...options}) {
  const model = new Card(options);
  model.shell = new Arranger(model, {from, lang: options.lang});
  model.shell.open();
  model.paint();
  return {update: hass => model.update(hass), close: () => model.shell.close(), get isOpen() { return model.shell.isOpen; }};
}
