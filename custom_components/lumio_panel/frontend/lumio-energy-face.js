// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// C-072: the solar tile its owner arranges, drawn as the panel draws it (vn.lumio.panel.energy: CustomFace, HouseDrawing, MinimalFace.day,
// UsageFace.hours). Everything is a tree of [tag, attributes, ...children] in the units of the panel's drawing; only toSvg() knows the DOM.
import {FROM, IDLE_W, TO, barsOf, boxesOf, curveOf, lookOf, masksOf, paintMatrix, shownOf} from "./lumio-energy-rules.js?v=1";
import {FlowLine, PowerLines} from "./lumio-energy-lines.js?v=1";
import {word} from "./lumio-energy-text.js?v=1";

// ic_energy_*.xml, ic_ui_home and ic_ui_leaf of the panel: 24×24, stroke 1.75.
export const ICONS = {
  volt: ["M12 3A9 9 0 0 1 12 21A9 9 0 0 1 12 3", "M8.5 8.5L12 15.5L15.5 8.5"],
  amp: ["M12 3A9 9 0 0 1 12 21A9 9 0 0 1 12 3", "M8.5 15.5L12 8.5L15.5 15.5M9.9 13L14.1 13"],
  flow: ["M12 3A2 2 0 0 1 12 7A2 2 0 0 1 12 3", "M5 17A2 2 0 0 1 5 21A2 2 0 0 1 5 17", "M19 17A2 2 0 0 1 19 21A2 2 0 0 1 19 17", "M12 7L12 13M5 17L5 15A2 2 0 0 1 7 13L17 13A2 2 0 0 1 19 15L19 17"],
  solar: ["M6 12L18 12A1.4 1.4 0 0 1 19.35 13L20.95 19.1A1.5 1.5 0 0 1 19.5 21L4.5 21A1.5 1.5 0 0 1 3.05 19.1L4.65 13A1.4 1.4 0 0 1 6 12", "M10 12L9.2 21M14 12L14.8 21M3.9 16.5L20.1 16.5", "M8.6 8.4A3.4 3.4 0 0 1 15.4 8.4", "M12 2.6L12 3M6.6 4.6L6.9 4.9M17.4 4.6L17.1 4.9"],
  grid: ["M7 21L10.4 4A1.6 1.6 0 0 1 13.6 4L17 21", "M5 8.5L19 8.5M5 8.5L5 10.5M19 8.5L19 10.5M6.5 13L17.5 13", "M8.6 13L16.2 17M15.4 13L7.8 17M7.8 17L16.2 17"],
  battery: ["M8.5 5L15.5 5A2.5 2.5 0 0 1 18 7.5L18 18.5A2.5 2.5 0 0 1 15.5 21L8.5 21A2.5 2.5 0 0 1 6 18.5L6 7.5A2.5 2.5 0 0 1 8.5 5", "M10 2.75L14 2.75", "M9.5 17.5L14.5 17.5M9.5 14L14.5 14M9.5 10.5L14.5 10.5"],
  car: ["M4.9 17.2L3.9 17.2A1.4 1.4 0 0 1 2.5 15.8L2.5 13.2A2.4 2.4 0 0 1 4.3 10.9L6 10.4L7.9 7.1A2.2 2.2 0 0 1 9.8 6L14 6A2.6 2.6 0 0 1 16 6.9L18.9 10.3L19.9 10.6A2.2 2.2 0 0 1 21.5 12.7L21.5 15.8A1.4 1.4 0 0 1 20.1 17.2L19.3 17.2M9.1 17.2L14.9 17.2", "M7 15.2A2 2 0 0 1 7 19.2A2 2 0 0 1 7 15.2M17.1 15.2A2 2 0 0 1 17.1 19.2A2 2 0 0 1 17.1 15.2", "M12.4 8.6L10.8 11L13.2 11L11.6 13.4"],
  home: ["M3 11L11.23 4.14A1.2 1.2 0 0 1 12.77 4.14L21 11", "M5.5 9.5L5.5 18.5A2.5 2.5 0 0 1 8 21L16 21A2.5 2.5 0 0 1 18.5 18.5L18.5 9.5", "M10 21L10 16.5A2 2 0 0 1 14 16.5L14 21"],
  leaf: ["M5 19C4 11 9 5 20 4.5C20.5 14 15.5 20 8.5 18.5", "M4 21C6 16 9.5 12.5 14 10.5"],
};
export const ICON_OF = {soc: "battery", bat: "battery", chg: "battery", dis: "battery", volt: "volt", amp: "amp", sun: "solar", made: "solar", grid: "grid", buy: "grid", sell: "grid",
  flow: "flow", self: "leaf", home: "home", used: "home", house: "home"};
export const COLOR = {solar: "#ffb548", grid: "#5aa9ff", battery: "#3dd6c1", home: "#efe7da"};
export const COLOR_OF = {soc: COLOR.battery, volt: COLOR.battery, amp: COLOR.battery, bat: COLOR.battery, chg: COLOR.battery, dis: COLOR.battery, self: COLOR.battery, sun: COLOR.solar, made: COLOR.solar,
  grid: COLOR.grid, buy: COLOR.grid, sell: COLOR.grid, home: COLOR.home, used: COLOR.home, flow: COLOR.home, house: COLOR.home};
/** Of the walls and the roof, from 1 (C-069): energy_house_walls and energy_house_roofs of the panel. */
export const PAINTS = {wall: ["#f0ece2", "#e6d3a6", "#e3b95f", "#d98c5f", "#a8bf9c", "#9db7cc", "#9a9ea5"], roof: ["#a4513b", "#c4703f", "#6f4d3c", "#4f6e58", "#3f668f", "#b0b5ba", "#434a54"]};
/** Of the power lines, from 1 (C-069): energy_line_colors of the panel. */
export const LINE_COLORS = ["#ffcb3d", "#ff8f3f", "#ff6464", "#b490ff", "#5aa9ff", "#62d67a", "#f4f6fa"];
const rgb = color => [1, 3, 5].map(at => parseInt(color.slice(at, at + 2), 16));
const TEXT = "#f2f4f7", LABEL = "#b9c0ca", UNIT = "#c9cfd8", IDLE = "#8e98a6", DIM = "#9aa3b0", ALERT = "#fe7d61";
const SUM = {made: "solar", used: "home", buy: "buy", sell: "sell", chg: "charge", dis: "discharge"}, SOC_LOW = 20;
const sp = n => n * 1.5625;
const NAME = sp(15), SMALL_LABEL = sp(13), NOTE = sp(14), SUB = sp(30), PART = sp(24), FIGURE = sp(20);
const LINE = 1.171875, ASCENT = .927734375;  // of Roboto
const line = size => size * LINE;
const LIGHT = 300, REGULAR = 400, MEDIUM = 500, FONT = "Roboto,Noto Sans,sans-serif";
const PAD = 26, IN = 13, GAP = 8, CHIP = 52;

/** What one part says now: {label, value: null = no reading, unit, on: false = at rest, color, icon}. lang: 0 = vi, 1 = en. */
export function partNow(m, part, lang) {
  const t = (key, ...args) => word(key, lang, ...args), at = {sun: m.solar, grid: m.grid, bat: m.battery, home: m.home}[part];
  let label = t("part_" + part), value = null, unit = "", on = true;
  if (at) {
    if (at.power) {
      [value, unit] = at.power;
      on = part === "home" || at.dir !== 0;
      if (part === "grid") label = t(at.dir ? at.dir > 0 ? "grid_buy" : m.feeds ? "grid_feed" : "grid_sell" : "grid_idle");
      if (part === "bat") label = t(at.dir ? at.dir > 0 ? "bat_out" : "bat_in" : "bat_idle");
    }
    if (part === "sun" && m.arraysRead > 0 && m.arraysRead < m.arrays) label = m.missing ? t("array_missing", m.missing) : t("arrays_part", m.arraysRead, m.arrays);
  } else if (SUM[part]) {
    const kwh = m.sum(SUM[part]);
    [value, unit] = [kwh == null ? null : m.kwh(kwh), "kWh"];
  } else if (part === "soc" || part === "self") {
    [value, unit] = [m[part] == null ? null : String(m[part]), "%"];
  } else if (part === "volt" || part === "amp") {
    if (m[part]) [value, unit] = m[part];
    if (part === "amp" && m.ampDir) label = t(m.ampDir > 0 ? "amp_out" : "amp_in");
  }
  return {part, label, value, unit, on: on && value != null, icon: ICON_OF[part], color: part === "soc" && m.soc != null && m.soc < SOC_LOW ? ALERT : COLOR_OF[part]};
}
export const said = ({value, unit}) => value == null ? null : unit === "%" ? value + "%" : unit ? value + " " + unit : value;

const iconTree = (name, x, y, size, color) => ["g", {transform: `translate(${x} ${y}) scale(${size / 24})`, fill: "none", stroke: color, "stroke-width": 1.75, "stroke-linecap": "round", "stroke-linejoin": "round"}, ...ICONS[name].map(d => ["path", {d}])];

class Face {
  out = [];
  defs = [];
  /** What runs along its power lines. */
  running = [];
  /** tile: of tileOn(). measure(text, size, weight) → width. scene: of sceneOf(), null = not there yet. */
  constructor({variant, tile, m, lang, measure, scene}) {
    Object.assign(this, {variant, m, lang, measure, scene, w: tile.w, h: tile.h, low: tile.low});
    this.look = lookOf(variant);
    // the color its owner gave a line, on the whole tile: a blue line to a green icon would be two things
    this.colors = {...COLOR, ...Object.fromEntries([["solar", "sun_color"], ["grid", "grid_color"], ["battery", "battery_color"]].map(([at, item]) => [at, LINE_COLORS[this.look.get(item) - 1] ?? COLOR[at]]))};
    this.parts = shownOf(variant, m.parts, tile.shape);
    this.boxes = boxesOf(this.parts.length, tile.shape, tile.w, tile.h);
    this.#build();
  }
  t(key, ...args) { return word(key, this.lang, ...args); }
  now(part) {
    const e = partNow(this.m, part, this.lang), at = Object.keys(COLOR).find(name => COLOR[name] === e.color);
    return at ? {...e, color: this.colors[at]} : e;
  }
  add(...nodes) { this.out.push(...nodes); }
  fill(id, tag, attrs, ...stops) {
    const key = `${id}${this.defs.length}`;
    this.defs.push([tag, {id: key, gradientUnits: "userSpaceOnUse", ...attrs}, ...stops.map(([offset, color, opacity = 1]) => ["stop", {offset, "stop-color": color, "stop-opacity": opacity}])]);
    return `url(#${key})`;
  }

  // ---- words, figures, icons ----

  /** One line, shrunk a little and then cut to stay within max. Returns its width. */
  words(text, x, top, max, size, color, weight = REGULAR, align = 0) {
    const base = top + ASCENT * size, full = this.measure(text, size, weight), least = .85, fit = full <= max ? size : size * Math.max(least, max / full);
    let cut = text;
    if (full * least > max) while (cut && this.measure(cut + "…", fit, weight) > max) cut = cut.slice(0, -1).trimEnd();
    if (cut !== text) cut += "…";
    this.add(["text", {x, y: base, "font-size": fit, "font-weight": weight, fill: color, ...align && {"text-anchor": "end"}}, cut]);
    return Math.min(full, this.measure(cut, fit, weight));
  }
  figureWidth(value, unit, size, part) {
    const figure = this.measure(value, size, LIGHT) - .02 * size * value.length;
    return unit ? figure + .16 * size * part + this.measure(unit, size * part, REGULAR) : figure;
  }
  /** A figure and its unit, unitPart of its size; shrunk as far as it takes, never cut. */
  figure(value, unit, x, y, max, size, color, part, align = 0) {
    const all = this.figureWidth(value, unit, size, part), fit = Math.min(1, max / all), left = x - all * fit * align, base = y + ASCENT * size, small = size * fit * part;
    const used = this.measure(value, size * fit, LIGHT) - .02 * size * fit * value.length;
    this.add(["text", {x: left, y: base, "font-size": size * fit, "font-weight": LIGHT, "letter-spacing": -.02 * size * fit, fill: color}, value]);
    if (unit) this.add(["text", {x: left + used + .16 * small, y: base, "font-size": small, fill: color, "fill-opacity": .88}, unit]);
    return all * fit;
  }
  number(e, x, top, max, size, part, align = 0) {
    const y = top - (line(size) - size) / 2;
    return e.value == null ? this.figure("—", "", x, y, max, size, DIM, part, align)
      : this.figure(e.value, e.unit, x, y, max, size, e.on || !e.unit.endsWith("W") ? TEXT : UNIT, part, align);
  }
  icon(...args) { this.add(iconTree(...args)); }
  rect(x, y, width, height, r, fill, more) { this.add(["rect", {x, y, width, height, rx: r, fill, ...more}]); }
  disc(x, y, size, fill, edge, opacity = 1) {
    const r = size / 2;
    this.add(["circle", {cx: x + r, cy: y + r, r, fill}], ["circle", {cx: x + r, cy: y + r, r: r - .75, fill: "none", stroke: edge, "stroke-opacity": opacity, "stroke-width": 1.5}]);
  }
  chip(name, x, y, size, color) {
    this.disc(x, y, size, "#ffffff14", "#ffffff1f");
    this.icon(name, x + size * .22, y + size * .22, size * .56, color);
  }
  /** Of a line of power that flows. */
  lit(at, x, y, size) {
    const home = at === "home", c = this.colors[at];
    this.disc(x, y, size, this.fill("c", "radialGradient", {cx: x + size * .32, cy: y + size * .26, r: size * .7}, [0, c, home ? .333 : .4], [1, c, home ? .133 : .15]), c, home ? .25 : .33);
    this.icon(at, x + size * .22, y + size * .22, size * .56, c);
  }
  bar(x, y, width, height, percent, color) {
    this.rect(x, y, width, height, height / 2, "#ffffff29");
    if (percent > 0) this.rect(x, y, Math.max(height, width * percent / 100), height, height / 2, color);
  }

  // ---- the tile ----

  #build() {
    const {parts, boxes} = this;
    if (!parts.length) return;
    const house = parts[0] === "house" && this.scene !== null;
    if (house) this.#house(boxes[0]);
    const rest = parts.slice(1).map(part => this.now(part));
    // a long name needs the room of the icon; then none has one, as a row with and without looks broken
    const pictured = rest.every(({label}, i) => this.measure(label, SMALL_LABEL, REGULAR) * .9 <= boxes[i + 1].w - 2 * IN - SMALL_LABEL * 1.3 - GAP);
    rest.forEach((e, i) => this.#small(e, boxes[i + 1], pictured));
    if (house) return;
    const first = this.now(parts[0] === "house" ? "sun" : parts[0]), b = boxes[0];
    if (this.low) this.#line(first);
    else if (b.w < 300 && b.h < 230 && parts.length === 1) this.#single(first, b);
    else if (first.part === "flow") this.#flow(b);
    else this.#large(first, b);
  }
  #small(e, b, pictured) {
    this.rect(b.x, b.y, b.w, b.h, 18, "#ffffff12");
    const room = b.w - 2 * IN, size = Math.min(b.h > 120 && b.w > 200 ? SUB : PART, b.h * .46), icon = SMALL_LABEL * 1.3;
    const top = b.y + (b.h - line(SMALL_LABEL) - 3 - size) / 2, x = b.x + IN, lead = pictured ? icon + GAP : 0;
    if (pictured) this.icon(e.icon, x, top + (line(SMALL_LABEL) - icon) / 2, icon, e.on ? e.color : IDLE);
    this.words(e.label, x + lead, top, room - lead, SMALL_LABEL, LABEL);
    const used = this.number(e, x, top + line(SMALL_LABEL) + 3, room, size, .56), wide = Math.min(room - used - 14, 150);
    if (e.part === "soc" && e.value != null && wide >= 30) this.bar(x + used + 14, top + line(SMALL_LABEL) + 3 + size / 2 - 4, wide, 8, this.m.soc, e.color);
  }
  /** Beside the number: what it means now. */
  #under(e) {
    const {m, parts} = this, out = [], t = this.t.bind(this);
    // what the battery does, and its other numbers that have no place of their own on the tile
    const battery = (says, ...more) => {
      if (says && m.battery.power) out.push(t(m.battery.dir ? m.battery.dir > 0 ? "discharging" : "charging" : "waiting"));
      for (const part of more) {
        const other = this.now(part);
        if (!parts.includes(part) && other.value != null && m.parts.has(part) && (part !== "bat" || other.on)) out.push(said(other));
      }
    };
    if (e.part === "sun") {
      const made = m.sum("solar");
      out.push(m.arraysRead > 0 && m.arraysRead < m.arrays ? t("arrays_part", m.arraysRead, m.arrays) : made != null && !parts.includes("made") ? t("today", m.kwh(made) + " kWh")
        : !m.solar.power ? t("none") : t(m.solar.dir || m.phase === "day" ? "sun_on" : m.phase === "dawn" ? "no_sun" : "sun_off"));
    } else if (e.part === "soc") battery(true, "bat", "volt", "amp");
    else if (e.part === "volt") battery(true, "amp");
    else if (e.part === "amp") battery(!m.ampDir, "volt", "bat");
    else if (e.value == null) out.push(t("none"));
    return out.join(" · ");
  }
  /** Name on the left, number under it, note, and the drawing in what is left. */
  #large(e, b) {
    const x = b.x + PAD, room = b.w - 2 * PAD, flat = b.h < 230, beside = flat && b.w > 480, size = sp(flat ? 44 : b.h < 300 ? 56 : 66), under = this.#under(e);
    const sun = e.part === "sun" || e.part === "made", home = e.part === "home" || e.part === "used", percent = e.unit === "%" && e.value != null, drawn = sun || home || percent;
    const head = line(NAME) + 6 + size + (under ? 6 + line(NOTE) : 0), top = drawn && !beside ? 22 : Math.max(22, (b.h - head) / 2);
    const text = beside ? b.w * .5 - PAD - 8 : room, icon = NAME * 1.3, start = top + head + 16, left = beside ? b.w * .5 : x, width = beside ? b.w * .5 - PAD : room;
    const high = beside ? b.h - 84 : b.h - start - 22, from = beside ? 42 : start;
    if (high >= 30 && sun) this.#day(left, from, width, high);
    if (high >= 30 && home) this.#hours(left, from, width, high);
    if (high >= 20 && percent) {
      const body = Math.min(high, beside ? 84 : 76);
      this.#cell(left, beside ? (b.h - body) / 2 : from + (flat ? 0 : (high - body) / 2), width, body, +e.value, e.color);
    }
    let y = top;
    this.icon(e.icon, x, y + (line(NAME) - icon) / 2, icon, e.on ? e.color : IDLE);
    this.words(e.part === "sun" ? this.t("solar") : e.part === "soc" ? this.t("battery") : e.label, x + icon + 9, y, text - icon - 9, NAME, TEXT, MEDIUM);
    this.number(e, x, y += line(NAME) + 6, text, size, .46);
    if (under) this.words(under, x, y + size + 6, text, NOTE, LABEL);
  }
  /** A battery lying down, filled from the left; also for the share the home covers itself. */
  #cell(x, y, width, height, percent, color) {
    const nub = Math.min(9, height * .14), body = width - nub - 3, r = Math.min(16, height * .24), inner = body - 12, full = percent ? Math.max(2 * (r - 4), inner * percent / 100) : 0;
    this.rect(x + 1.5, y + 1.5, body - 3, height - 3, r, "none", {stroke: "#ffffff38", "stroke-width": 3});
    this.rect(x + body + 3, y + height * .32, nub, height * .36, nub / 2, "#ffffff38");
    if (full) this.rect(x + 6, y + 6, full, height - 12, r - 4, this.fill("b", "linearGradient", {x1: x, x2: x + body, y1: 0, y2: 0}, [0, color, .55], [1, color]));
  }
  /** One cell of the board: as the small Minimal tile. */
  #single(e, b) {
    let under = this.#under(e), cut;
    // rather one number less than letters too small to read
    while (this.measure(under, SMALL_LABEL, REGULAR) * .9 > b.w - 36 && (cut = under.lastIndexOf(" · ")) > 0) under = under.slice(0, cut);
    const y = b.h - 19 - (under ? line(SMALL_LABEL) : 0), size = sp(33);
    if (under) this.words(under, 22, y, b.w - 36, SMALL_LABEL, LABEL);
    this.words(e.part === "sun" ? this.t("part_sun") : e.label, 22, y - 3 - line(NAME), b.w - 36, NAME, TEXT, MEDIUM);
    this.chip(e.icon, 22, 20, 58, e.on ? e.color : IDLE);
    this.number(e, b.w - 20, 49 - size / 2, b.w - 106, size, .46, 1);
    if (e.part === "soc" && e.value != null) this.bar(22, 92, b.w - 42, 7, this.m.soc, e.color);
  }
  /** One row of a fine grid. */
  #line(e) {
    const {w, h} = this, mid = h / 2;
    this.chip(e.icon, 18, mid - 27, 54, e.on ? e.color : IDLE);
    if (w >= 400) {
      this.words(e.label, 84, mid - line(NAME) / 2, w * .55 - 84, NAME, TEXT, MEDIUM);
      this.number(e, w - 22, mid - SUB / 2, w * .45 - 30, SUB, .46, 1);
      return;
    }
    const top = mid - (SUB + 2 + line(SMALL_LABEL)) / 2;
    this.number(e, 84, top, w - 98, SUB, .46);
    this.words(e.label, 84, top + SUB + 2, w - 98, SMALL_LABEL, LABEL);
  }

  // ---- the day ----

  #gap(left, right, top, bottom) {
    if (!this.hatched) this.defs.push(["pattern", {id: this.hatched = "hatch", width: 13, height: 13, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)"},
      ["rect", {width: 13, height: 13, fill: "#ffffff0a"}], ["rect", {width: 2, height: 13, fill: "#ffffff57"}]]);
    this.rect(left + 2, top, right - left - 4, bottom - top, 6, "url(#hatch)");
  }
  #day(x, y, width, height) {
    const curve = curveOf(this.m), base = y + height, hour = width / (TO - FROM), kw = height / curve.top, px = h => x + (h - FROM) * hour, py = v => base - v * kw;
    for (const [from, to] of curve.gaps) this.#gap(px(from), px(to), y, base);
    let way = "", area = "", top = base;
    for (const run of curve.runs) {
      let d = "";
      run.forEach(([h, v, slope], i) => {
        top = Math.min(top, py(v));
        if (!i) { d = `${px(h)} ${py(v)}`; return; }
        const [h0, v0, slope0] = run[i - 1], third = (px(h) - px(h0)) / 3;
        d += `C${px(h0) + third} ${py(v0) - slope0 * kw / hour * third} ${px(h) - third} ${py(v) + slope * kw / hour * third} ${px(h)} ${py(v)}`;
      });
      way += "M" + d;
      area += `M${px(run[0][0])} ${base}L${d}L${px(run.at(-1)[0])} ${base}Z`;
    }
    if (way) this.add(["path", {d: area, fill: this.fill("d", "linearGradient", {x1: 0, x2: 0, y1: Math.min(top, base - 1), y2: base}, [0, COLOR.solar, .62], [.55, COLOR.solar, .18], [1, COLOR.solar, 0])}],
      ["path", {d: way, fill: "none", stroke: COLOR.solar, "stroke-width": 5, "stroke-linecap": "round", "stroke-linejoin": "round"}]);
    this.rect(x, base - 1, width, 2, 0, "#ffffff1f");
    if (!curve.dot) return;
    const cx = px(curve.dot[0]), cy = py(curve.dot[1]);
    if (curve.alone) this.add(["path", {d: `M${cx} ${cy}V${base}`, stroke: COLOR.solar, "stroke-opacity": .6, "stroke-width": 3.6, "stroke-linecap": "round", "stroke-dasharray": "0 9"}]);
    this.add(["circle", {cx, cy, r: 46, fill: this.fill("n", "radialGradient", {cx, cy, r: 46}, [0, COLOR.solar, .55], [1, COLOR.solar, 0])}], ["circle", {cx, cy, r: 10, fill: "#fff6e0", stroke: COLOR.solar, "stroke-width": 5}]);
  }
  #hours(x, y, width, height) {
    const bars = barsOf(this.m), step = width / bars.kw.length, base = y + height;
    for (const [from, to] of bars.gaps) this.#gap(x + from * step, x + to * step, y, base);
    bars.kw.forEach((kw, i) => {
      if (kw == null && bars.gaps.some(([from, to]) => i >= from && i < to)) return;
      const high = kw == null ? 4 : Math.max(4, kw / bars.top * height), now = i === bars.now;  // 0 kWh is a reading too
      const fill = kw == null ? "#ffffff1c" : this.fill("h", "linearGradient", {x1: 0, x2: 0, y1: base - high, y2: base}, [0, COLOR.home, now ? 1 : .5], [1, now ? "#a3967f" : COLOR.home, now ? 1 : .22]);
      this.rect(x + step * (i + .14), base - high, step * .72, high, Math.min(6, step * .3, high / 2), fill);
    });
  }

  // ---- the house ----

  /** What solar gives now in the corner, and the house where it can be largest: beside that or under it. */
  #house(b) {
    const {scene: s, parts, look} = this, sun = this.now("sun"), wide = b.w > 700, tall = b.h > 400, x = b.x + PAD, top = 22, column = wide ? 236 : 187;
    const size = sp(wide ? 60 : b.h < 300 ? 44 : 50), number = !parts.includes("sun"), under = number ? this.#under(sun) : "";
    const head = line(NAME) + (number ? 6 + size : 0) + (under ? 6 + line(NOTE) : 0), room = column + 10 - PAD;
    if (s) {
      const below = top + head + 4, foot = b.y + b.h - (tall || wide ? 16 : 6), glow = Math.max(230, b.h), fit = (w, h) => Math.min(w / (s.right - s.left), h / (s.bottom - s.top));
      if (fit(b.w - column - 12, foot - 10) >= fit(b.w - 24, foot - below)) this.#picture(look, b.x + column, b.x + b.w - 12, b.x + b.w / 2 + (wide ? 0 : 55), 10, foot - 10, glow);
      else this.#picture(look, b.x + 12, b.x + b.w - 12, b.x + b.w / 2, below, foot - below, glow);
    }
    this.words(this.t("solar"), x, top, Math.max(room, b.w * .4), NAME, TEXT, MEDIUM);
    let y = top + line(NAME) + 6;
    if (number) { this.number(sun, x, y, room, size, .46); y += size + 6; }
    if (under) this.words(under, x, y, room, NOTE, LABEL);
  }
  #picture(look, left, right, axis, top, height, glow) {
    const {scene: s, m} = this, z = Math.min((right - left) / (s.right - s.left), height / (s.bottom - s.top));
    const x = Math.max(left, axis - (s.right - s.left) * z / 2) - s.left * z, y = top + height - s.bottom * z, [fw, fh] = s.frame, cx = x + fw * z / 2, cy = y + fh * z * .54;
    const night = look.night(m), light = night ? "#33405c" : "#4a505a", tone = look.get("tone");
    this.rect(0, 0, this.w, this.h, 0, this.fill("g", "radialGradient", {cx, cy, r: glow}, [0, light], [1, light, 0]));
    const scale = tone === 1 ? [1.06, .98, .82] : tone === 2 ? [.84, .97, 1.12] : null;
    if (tone) this.defs.push(["filter", {id: "tone", "color-interpolation-filters": "sRGB", x: 0, y: 0, width: 1, height: 1}, scale
      ? ["feColorMatrix", {type: "matrix", values: `${scale[0]} 0 0 0 0 0 ${scale[1]} 0 0 0 0 0 ${scale[2]} 0 0 0 0 0 1 0`}] : ["feColorMatrix", {type: "saturate", values: 0}]]);
    const image = (name, [l, t, r, b], more) => ["image", {href: `${s.base}${name}.webp`, x: x + l * z, y: y + t * z, width: (r - l) * z, height: (b - t) * z, preserveAspectRatio: "none", ...more}];
    let house = s.order.filter(layer => look.draws(layer, m)).map(layer => night && s.layers["dem-" + layer] ? "dem-" + layer : "ngay-" + layer).filter(name => s.layers[name]).map(name => image(name, s.layers[name]));
    for (const [item, part] of [["wall", "tuong"], ["roof", "mai"]]) {
      const color = PAINTS[item][look.get(item) - 1], built = s.paint?.built[part];
      if (!color || !built || !s.paint.layers[part]) continue;
      // the whole picture once more in the other color, seen only where the part is and nothing stands before it
      const matrix = (id, values) => ["filter", {id, "color-interpolation-filters": "sRGB", x: 0, y: 0, width: 1, height: 1}, ["feColorMatrix", {type: "matrix", values: values.map(n => Math.round(n * 1e4) / 1e4).join(" ")}]];
      const flat = (id, n) => matrix(id, [0, 0, 0, 0, n, 0, 0, 0, 0, n, 0, 0, 0, 0, n, 0, 0, 0, 1, 0]), [own, ...over] = masksOf(s.paint, part, look, m);
      this.defs.push(matrix(item, paintMatrix(built, rgb(color), night)), flat(item + "-in", 1), flat(item + "-out", 0), ["mask", {id: item + "-at", maskUnits: "userSpaceOnUse", x: 0, y: 0, width: this.w, height: this.h},
        image(own, s.paint.layers[own], {filter: `url(#${item}-in)`}), ...over.map(name => image(name, s.paint.layers[name], {filter: `url(#${item}-out)`}))]);
      house = [["g", {id: item + "-built"}, ...house], ["g", {mask: `url(#${item}-at)`}, ["use", {href: `#${item}-built`, filter: `url(#${item})`}]]];
    }
    this.add(["g", tone ? {filter: "url(#tone)"} : {}, ...house]);
    if (look.get("lines")) return;
    const lines = this.#lines(["solar", "grid", "battery"]), arrays = look.draws("tam1", m) && look.draws("tam2", m) ? .5 : 1;
    let box = null;
    for (const [name, at] of [["luoi", "grid"], ["pin", "battery"], ["tam2", "solar"], ["tam1", "solar"]]) {
      if (!s.lines[name] || !m[at].present || !look.draws(name, m)) continue;
      const way = s.lines[name].map(([px, py]) => [x + px * fw * z, y + py * fh * z]);
      box = way.at(-1);
      lines.house(name, at, m[at], way, at === "solar" ? arrays : 1);
    }
    if (box) this.#run(lines.drawn(...box, 5.5));
  }
  #lines(names) { return new PowerLines(this.look, this.colors, names.map(at => this.m[at]), (...args) => iconTree(...args)); }
  #run({nodes, running}) {
    this.add(...nodes);
    this.running.push(...running);
  }

  // ---- flow ----

  /** Solar and grid on the left, home and battery on the right, each with a line to the middle as thick as its power. */
  #flow(b) {
    const {m} = this, here = names => names.filter(at => m[at].present), y = 22 + line(NAME) + 6, high = b.h - y - 14, cx = b.x + b.w / 2, cy = y + high / 2;
    this.words(this.t("solar"), b.x + PAD, 22, b.w - 2 * PAD, NAME, TEXT, MEDIUM);
    const lines = this.#lines(["solar", "grid", "battery", "home"]), part = {solar: "sun", grid: "grid", battery: "bat", home: "home"};
    [here(["solar", "grid"]), here(["home", "battery"])].forEach((column, side) => {
      const room = b.w * .5 - PAD - CHIP - 70;
      const wide = Math.max(0, ...column.map(at => Math.min(room, Math.max(this.measure(this.now(part[at]).label, SMALL_LABEL, REGULAR), m[at].power ? this.figureWidth(...m[at].power, FIGURE, .6) : 0))));
      column.forEach((at, i) => this.#node(at, this.now(part[at]), b, !side, wide, y + high * (i + .5) / column.length, cx, cy, lines));
    });
    if (!this.look.get("lines")) this.#run(lines.drawn(cx, cy, 9));
  }
  #node(at, e, b, left, room, mid, cx, cy, lines) {
    const {m} = this, home = at === "home", {watts, power, dir} = m[at], runs = !!power && (home ? watts >= IDLE_W : dir !== 0);
    const edge = left ? b.x + PAD - 6 : b.x + b.w - PAD + 6, sign = left ? 1 : -1, x = left ? edge : edge - CHIP;
    if (runs) this.lit(at, x, mid - CHIP / 2, CHIP); else this.chip(at, x, mid - CHIP / 2, CHIP, "#8a93a0");
    const text = edge + sign * (CHIP + 10), top = mid - (FIGURE + 3 + line(SMALL_LABEL)) / 2, end = left ? 0 : 1;
    this.number(e, text, top, room, FIGURE, .6, end);
    this.words(at === "battery" && m.soc != null && !this.parts.includes("soc") ? this.t("flow_soc", m.soc + "%") : e.label, text, top + FIGURE + 3, room, SMALL_LABEL, LABEL, REGULAR, end);
    // from the text to the middle
    const x1 = text + sign * (room + 14), bend = (cx - x1) * .55;
    lines.curve(at, m[at], FlowLine.curve([x1, mid], [x1 + bend, mid], [cx - bend, cy], [cx, cy]), home || dir < 0, runs);
  }
}

/** → {parts, boxes, tree, running}: the parts that are drawn, where they are, the drawing, and what runs over it (for overTile() and Runner). */
export function drawTile(options) {
  const face = new Face(options), {w, h} = options.tile;
  return {parts: face.parts, boxes: face.boxes, running: face.running, tree: ["svg", {viewBox: `0 0 ${w} ${h}`, "font-family": FONT, "aria-hidden": "true"}, ["defs", {}, ...face.defs], ...face.out]};
}

/** canh.json of a house of the panel. null: broken, or newer than this file. */
export function sceneOf(json, base) {
  const {phien_ban: version, khung: frame, thu_tu: order, lop: layers, duong: lines = {}, son: paint} = json || {};
  if (version !== 1 || !layers?.["ngay-nha"]) return null;
  const all = Object.values(layers), edge = (i, pick) => pick(...all.map(box => box[i]));
  return {frame, order, layers, lines, base, paint: paint ? {layers: paint.lop, built: paint.mau} : null, left: edge(0, Math.min), top: edge(1, Math.min), right: edge(2, Math.max), bottom: edge(3, Math.max)};
}

const NS = "http://www.w3.org/2000/svg";
/** Names of the house end up here as text nodes and attributes only. */
export function toSvg([tag, attrs, ...children]) {
  const el = document.createElementNS(NS, tag);
  for (const [name, value] of Object.entries(attrs)) el.setAttribute(name, typeof value === "number" ? Math.round(value * 100) / 100 : value);
  el.append(...children.map(child => Array.isArray(child) ? toSvg(child) : child));
  return el;
}
let pen;
/** In the font the drawing gets in this browser. */
export function measure(text, size, weight) {
  pen ||= document.createElement("canvas").getContext("2d");
  pen.font = `${weight} 100px ${FONT}`;
  return pen.measureText(text).width * size / 100;
}
