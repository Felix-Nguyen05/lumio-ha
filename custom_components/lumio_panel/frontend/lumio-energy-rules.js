// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// C-069, C-072: the solar tile its owner arranges, as the panel works it out. No DOM. What is here has a twin in the app, in
// vn.lumio.panel.core: EnergyParts (parts, places, Draft), HouseLook, EnergyRoles and EnergyModel (numbers), EnergyDay (curve, bars).
// Both sides run the cases of ha/tests/fixtures/energy_parts.json, so a rule changed on one side only turns the other one red.

// ---- parts ----

/** The order of the tray. A code is saved on boards: never change one. */
export const PARTS = ["soc", "volt", "amp", "bat", "sun", "home", "grid", "flow", "house", "made", "used", "buy", "sell", "chg", "dis", "self"];
/** A drawing that needs the large place. */
export const large = part => part === "flow" || part === "house";
/** Most parts a tile shows, the large one counted. */
export const ROOM = {ONE: 1, TALL: 3, HALF: 5, SQUARE: 7, WIDE: 9, BOARD: 9};
const fits = (part, shape) => !large(part) || shape === "SQUARE" || shape === "WIDE" || shape === "BOARD";

/** Ready-made tiles, each from the most to the least telling; what the home lacks falls out. */
export const AUTO = ["sun", "soc", "bat", "volt", "amp", "home", "grid", "made", "used", "self", "buy", "sell", "chg", "dis"];
export const READY = {
  battery: ["soc", "volt", "amp", "bat", "chg", "dis", "home", "sun", "grid"],
  flow: ["flow", "soc", "volt", "amp", "made", "used", "buy", "sell", "self"],
  sun: ["sun", "made", "home", "grid", "self", "used", "sell", "buy", "soc"],
  house: ["house", "home", "grid", "soc"],
};

/** How a tile of w×h cells is divided; low: one row of a fine grid. */
export function shapeOf(w, h, low) {
  if (w >= 4 && h >= 3) return "BOARD";
  if (low) return "ONE";
  if (w >= 3 && h >= 2) return "WIDE";
  if (w >= 2) return h >= 2 ? "SQUARE" : "HALF";
  return h > w ? "TALL" : "ONE";
}

const unique = list => [...new Set(list)];
const codes = variant => unique(variant.split("-").filter(Boolean));
const partsOf = list => list.filter(code => PARTS.includes(code));

function drawn(chosen, assigned, shape) {
  const out = [];
  for (const part of chosen) {
    if (out.length === ROOM[shape]) break;
    if (assigned.has(part) && fits(part, shape) && (!large(part) || !out.length)) out.push(part);
  }
  return out;
}
/** What the tile draws. Without any of the chosen parts it picks them itself, as when none is chosen. */
export function shownOf(variant, assigned, shape) {
  const out = drawn(partsOf(codes(variant)), assigned, shape);
  return out.length ? out : drawn(AUTO, assigned, shape);
}

const EDGE = 16, GAP = 10, ROW = 86;
/** One box {x, y, w, h} for each of n parts on a tile of w×h, the large one first. */
export function boxesOf(n, shape, w, h) {
  const small = n - 1;
  if (small < 0) return [];
  if (!small || shape === "ONE") return [{x: 0, y: 0, w, h}];
  const grid = (cols, rows, x, y, width, height) => Array.from({length: small}, (_, i) => {
    const row = Math.floor(i / cols), within = Math.min(cols, small - row * cols);  // the last row shares its width among fewer
    const high = (height - GAP * (rows - 1)) / rows, wide = (width - GAP * (within - 1)) / within;
    return {x: x + i % cols * (wide + GAP), y: y + row * (high + GAP), w: wide, h: high};
  });
  if (shape !== "HALF" && shape !== "WIDE") {
    const cols = shape === "TALL" ? 1 : small === 4 ? 2 : Math.min(shape === "BOARD" && small !== 5 && small !== 6 ? 4 : 3, small);
    const rows = Math.ceil(small / cols), high = rows * ROW + (rows - 1) * GAP, top = h - EDGE - high;
    return [{x: 0, y: 0, w, h: top}, ...grid(cols, rows, EDGE, top, w - 2 * EDGE, high)];
  }
  const wide = shape === "WIDE", cols = small <= (wide ? 3 : 2) ? 1 : 2, left = w * (wide ? .47 : cols === 1 ? .54 : .46);
  return [{x: 0, y: 0, w: left, h}, ...grid(cols, Math.ceil(small / cols), left, EDGE, w - EDGE - left, h - 2 * EDGE)];
}

// ---- the house ----

/** Only grows at its end: the place in it is saved on boards. */
export const HOUSES = ["nha-pho-3-tang", "biet-thu-mai-bang", "nha-mai-doc", "nha-mot-tang", "can-ho", "nha-cua-hang", "nha-container", "nha-pho-2-tang"];
/** What can be chosen about it: its letter in the code, and in how many ways. 0 is the usual and is never written. */
export const LOOKS = {house: ["h", HOUSES.length], panels: ["p", 4], battery: ["b", 3], grid: ["g", 3], car: ["c", 2], time: ["t", 3], tone: ["m", 4], lines: ["l", 2], wall: ["w", 8], roof: ["r", 8],
  flow: ["a", 5], speed: ["v", 4], stroke: ["k", 3], thick: ["d", 4], icons: ["i", 2], sun_color: ["y", 8], grid_color: ["e", 8], battery_color: ["q", 8]};
const LOOK = /^x(?:[a-z][0-9]{1,3})+$/;
const NO_SECOND = ["can-ho", "nha-container", "nha-pho-2-tang"];

/** The one code of an id that is no part: "x", then a letter and a number for everything that is not as usual. */
export class HouseLook {
  /** Letters and numbers of a later app are kept and not drawn. */
  constructor(code = "") {
    this.chosen = new Map(LOOK.test(code) ? [...code.matchAll(/([a-z])([0-9]{1,3})/g)].map(([, letter, n]) => [letter, +n]) : []);
  }
  static of(house) { return new HouseLook().with("house", Math.max(0, HOUSES.indexOf(house))); }
  get code() {
    const all = [...this.chosen].filter(([, n]) => n).sort(([a], [b]) => a < b ? -1 : 1);
    return all.length ? "x" + all.map(([letter, n]) => letter + n).join("") : "";
  }
  get(item) {
    const [letter, count] = LOOKS[item], n = this.chosen.get(letter) ?? 0;
    return n < count ? n : 0;
  }
  with(item, value) {
    const next = new HouseLook();
    next.chosen = new Map(this.chosen).set(LOOKS[item][0], value);
    return next;
  }
  get house() { return HOUSES[this.get("house")]; }
  /** The values this house can have: one roof has no second array, and a flat no place for a car. */
  ways(item) {
    const all = [...Array(LOOKS[item][1]).keys()];
    return item === "panels" && NO_SECOND.includes(this.house) ? [0, 3] : item === "car" && this.house === "can-ho" ? [0] : all;
  }
  /** The one of them that is drawn now. */
  way(item) { const n = this.get(item); return this.ways(item).includes(n) ? n : 0; }
  night(m) { const time = this.get("time"); return time ? time === 2 : !!m?.night; }
  /** layer: a picture of the house without its time of day. */
  draws(layer, m) {
    const shows = (item, own) => this.get(item) ? this.get(item) === 1 : !!own;
    const panels = this.get("panels");
    switch (layer) {
      case "nha": return true;
      case "luoi": return shows("grid", m?.grid.present);
      case "pin": return shows("battery", m?.battery.present);
      case "tam1": return panels ? panels < 3 : !!m?.solar.present;
      case "tam2": return panels ? panels === 2 : m?.arrays > 1;
      case "xe": return this.get("car") === 1;
      default: return false;
    }
  }
}
/** What stands at a house, by the name of its picture. */
export const DEVICES = ["luoi", "tam1", "tam2", "pin", "xe"];
const EYE = [.299, .587, .114];  // red, green and blue of a pixel, as the eye weighs them
/**
 * Another color on the walls or the roof, as HousePaint.matrix of the panel: 4×5, half of it scales each channel, half takes the brightness alone.
 * built: [red, green, blue] of the part in the sun, color: the same of what is wanted there.
 */
export function paintMatrix(built, color, night) {
  const gain = color.map((want, i) => { const n = want / Math.max(1, built[i]); return night && n > 1 ? n * Math.sqrt(n) : n; });
  const bright = EYE.reduce((sum, eye, i) => sum + eye * gain[i], 0), wanted = EYE.reduce((sum, eye, i) => sum + eye * color[i], 0);
  return [0, 1, 2].flatMap(to => [...[0, 1, 2].map(from => .5 * EYE[from] * bright * color[to] / Math.max(1, wanted) + (from === to ? .5 * gain[to] : 0)), 0, 0]).concat(0, 0, 0, 1, 0);
}
/** Pictures that say where to paint: first the part, then what stands before it. paint: {layers} of sceneOf(). */
export function masksOf({layers}, part, look, m) {
  const at = layers[part], over = key => { const box = layers["che-" + key]; return box && look.draws(key, m) && box[0] < at[2] && at[0] < box[2] && box[1] < at[3] && at[1] < box[3]; };
  return [part, ...DEVICES.filter(over).map(key => "che-" + key)];
}
export const lookOf = variant => new HouseLook(variant.split("-").find(code => LOOK.test(code)));

// ---- arranging ----

/**
 * The parts of one tile while its owner moves them. What moves is what the owner sees, what changes is the whole list: parts that
 * wait for a larger tile, have no sensor now, or come from a later app keep their place in it.
 */
export class Draft {
  /** variant: of the id. Empty = the tile picks the parts, and what it picked is where the owner starts. */
  constructor(variant, assigned, shape) {
    Object.assign(this, {assigned, shape});
    this.all = unique([...codes(variant), ...shownOf(variant, assigned, shape)]);
  }
  /** For the id. Empty only while the home has nothing to show. */
  get variant() { return this.all.join("-"); }
  /** On the tile, the large one first. */
  get shown() { return drawn(partsOf(this.all), this.assigned, this.shape); }
  /** This home has its sensor and this size can draw it. */
  can(part) { return this.assigned.has(part) && fits(part, this.shape); }
  /** Chosen, with a sensor, but this size has no place for it. */
  waits(part) { return this.all.includes(part) && this.can(part) && !this.shown.includes(part); }
  get full() { return this.shown.length >= ROOM[this.shape]; }

  /** A press in the tray. False: no place left, nothing changed. */
  add(part) {
    if (!this.can(part)) return false;
    if (large(part) || ROOM[this.shape] === 1) { this.drop(part, 0); return true; }
    if (this.full) return false;
    this.#put(part, this.#place(this.shown.length));
    return true;
  }
  /** The next one takes the place of the large one. A tile is never empty: the last part on it stays. */
  remove(part) {
    if (!this.shown.includes(part)) return false;
    const at = this.all.indexOf(part);
    this.all.splice(at, 1);
    if (this.shown.length) return true;
    this.all.splice(at, 0, part);
    return false;
  }
  /**
   * part is put down on place `at` of `shown`, 0 = the large one; past the last one = behind it. Two on the tile change places. One
   * from the tray moves the others on, or takes the place over when there is no room.
   */
  drop(part, at) {
    const on = this.shown;
    if (!this.can(part) || large(part) && at > 0) return;
    const from = on.indexOf(part), full = on.length >= ROOM[this.shape];
    if (from === at) return;
    const back = at < on.length && large(on[at]);  // a drawing cannot be a small one
    if (from >= 0 && at < on.length && !back) {
      const a = this.all.indexOf(part), b = this.all.indexOf(on[at]);
      [this.all[a], this.all[b]] = [this.all[b], this.all[a]];
      return;
    }
    if (from < 0 && full && at >= on.length) return;
    const to = this.#place(at);
    if (back || from < 0 && full) this.all.splice(to, 1);
    this.#put(part, to);
  }
  #place(at) { const on = this.shown; return at < on.length ? this.all.indexOf(on[at]) : on.length ? this.all.indexOf(on.at(-1)) + 1 : 0; }
  #put(part, to) {
    const old = this.all.indexOf(part);
    if (old >= 0) this.all.splice(old, 1);
    this.all.splice(old >= 0 && old < to ? to - 1 : to, 0, part);
  }
  /** The home has the part that gives this ready-made tile its name. */
  offers(ready) { return this.can(ready[0]); }
  /** A ready-made tile, as much of it as fits. How the house looks stays, also without a house: it may come back. */
  fill(ready) {
    const next = drawn(ready, this.assigned, this.shape), {look} = this;
    if (!next.length) return;
    this.all = next;
    this.look = look;
  }
  get look() { return lookOf(this.variant); }
  set look(next) { this.all = [...this.all.filter(code => !LOOK.test(code)), ...next.code ? [next.code] : []]; }
}

// ---- what the home has: the arguments of C-033 ----

const sums = roles => roles.day?.sum ?? {};
const linesOf = roles => [roles.solar, roles.grid, roles.battery].filter(line => line?.length).length;
const counts = (roles, key) => Object.hasOwn(sums(roles), key);
function countsHome(roles) {
  if (!counts(roles, "home")) return false;
  if (sums(roles).home != null || !linesOf(roles)) return true;
  const {solar = [], grid = [], battery = []} = roles, buys = grid.some(({buy}) => buy), sells = grid.some(({sell}) => sell);
  return (linesOf(roles) > 1 || !!grid.length) && (!solar.length || counts(roles, "solar"))
    && (!grid.length || (counts(roles, "buy") || sells && !buys) && (counts(roles, "sell") || !sells))
    && (!battery.length || counts(roles, "charge") && counts(roles, "discharge"));
}
/** The parts that have a sensor in this home, silent now or not. */
export function assignedOf(roles) {
  const {solar = [], grid = [], battery = []} = roles || {}, every = line => line.length > 0 && line.every(({w}) => w);
  if (!roles || !solar.length && !grid.length && !battery.length && !roles.home?.w && !roles.day?.home && !counts(roles, "home")) return new Set();
  const allPower = [...solar, ...grid, ...battery].every(({w}) => w), home = countsHome(roles);
  const has = {
    soc: battery.some(({soc}) => soc), volt: battery.length > 0 && battery.every(({volt}) => volt),
    amp: battery.length > 0 && battery.every(({amp, w, volt}) => amp || w && volt), bat: every(battery),
    sun: solar.some(({w}) => w), home: !!roles.home?.w || (grid.length > 0 || linesOf(roles) > 1) && allPower, grid: every(grid),
    flow: linesOf(roles) > 1 && allPower, house: solar.length > 0,
    made: counts(roles, "solar"), used: home, buy: counts(roles, "buy"), sell: counts(roles, "sell"),
    chg: counts(roles, "charge"), dis: counts(roles, "discharge"), self: solar.length > 0 && home && counts(roles, "buy"),
  };
  return new Set(PARTS.filter(part => has[part]));
}

/** The sensors of a home and what each is read as. */
export function sensorsOf({solar = [], grid = [], battery = [], home} = {}) {
  const out = new Map();
  for (const source of [...solar, ...grid, ...battery, home ?? {}]) if (source.w) out.set(source.w, "w");
  for (const source of battery) for (const kind of ["soc", "volt", "amp"]) if (source[kind]) out.set(source[kind], kind);
  return out;
}
const UNITS = {w: {W: 1, kW: 1e3, MW: 1e6}, volt: {V: 1, mV: 1e-3}, amp: {A: 1, mA: 1e-3}}, MOST = {w: 1e7, volt: 2000, amp: 5000};
/** A live value in W, %, V or A. null: no reading, or a unit the panel does not take. */
export function readValue(kind, state, unit) {
  const v = typeof state === "string" && !state.trim() || state == null ? NaN : Number(state);
  if (!Number.isFinite(v)) return null;
  if (kind === "soc") return Math.max(0, Math.min(100, v));
  const scaled = v * (UNITS[kind][unit] ?? NaN);
  return Math.abs(scaled) <= MOST[kind] ? scaled : null;
}

// ---- the numbers of now ----

export const IDLE_W = 20;
const LOW_SUN = 45, LEAST_V = 5, SHORT = 14, HOURS = 24;
const ten = w => Math.round(Math.abs(w) / 10) * 10, hundred = w => Math.round(Math.abs(w) / 100);

/**
 * roles: of C-033. values: sensor → number or null. now: {minute, today: "yyyy-mm-dd", up: bool or null, sun: [rise, set] in minutes}.
 * comma: what the language puts before the decimals.
 */
export function modelOf(roles, values, {minute, today, up = null, sun = [360, 1080]}, comma = ",") {
  const {solar: arrays = [], grid: meters = [], battery: stores = []} = roles || {}, parts = assignedOf(roles);
  const value = id => id ? values[id] ?? null : null, watts = ({w, neg}) => { const v = value(w); return v == null ? null : neg ? 0 - v : v; };
  const total = list => { const all = list.map(watts); return !all.length || all.includes(null) ? null : all.reduce((a, b) => a + b, 0); };
  const night = up != null ? !up : minute < 360 || minute >= 1080;

  // Inverters go off after sunset, so a silent one at night makes 0 W; an array without a sensor does not.
  const read = arrays.map(watts), heard = read.filter(w => w != null), made = heard.reduce((a, w) => a + Math.max(0, w), 0);
  const silent = arrays.filter(({w}, i) => w && read[i] == null).length;
  const dusk = sun[0] < sun[1] && (minute < sun[0] + LOW_SUN || minute >= sun[1] - LOW_SUN);
  const arraysRead = heard.length + (night || dusk || heard.length && made < IDLE_W ? silent : 0);
  const gone = arrays[read.lastIndexOf(null)]?.name ?? "";
  const missing = arraysRead > 0 && arraysRead === arrays.length - 1 && gone && gone.length <= SHORT ? gone : null;
  const line = (name, present, w) => ({name, present, watts: w});
  const solar = line("solar", arrays.length > 0, arraysRead ? made : null);
  const grid = line("grid", meters.length > 0, total(meters)), battery = line("battery", stores.length > 0, total(stores));
  const fed = meters.reduce((sum, meter) => { const w = watts(meter); return w < 0 && !meter.sell ? sum - w : sum; }, 0);

  const allRead = linesOf(roles || {}) > 0 && (linesOf(roles) > 1 || grid.present) && arraysRead === arrays.length
    && (!grid.present || grid.watts != null) && (!battery.present || battery.watts != null);
  const rest = allRead ? Math.max(0, made + (grid.watts ?? 0) + (battery.watts ?? 0)) : null, meter = roles?.home?.w;
  const home = line("home", !!meter || (grid.present || linesOf(roles || {}) > 1) && [...arrays, ...meters, ...stores].some(({w}) => w), meter ? value(meter) == null ? null : Math.max(0, value(meter)) : rest);

  const levels = stores.filter(({soc}) => soc).map(({soc}) => value(soc));
  const soc = levels.length && !levels.includes(null) ? Math.round(levels.reduce((a, b) => a + b, 0) / levels.length) : null;
  const tenths = n => Math.trunc(n / 10) + comma + n % 10, one = v => tenths(Math.round(v * 10));
  const volts = voltsOf(stores, value), hasVolts = stores.length > 0 && stores.every(({volt}) => volt);
  let amps = null, worked = false;
  if (volts != null || !hasVolts) {  // batteries far apart in voltage have no total current that means anything
    amps = ampsOf(stores, value, watts);
    worked = stores.some(({amp}) => !amp);
    if (volts != null && volts >= LEAST_V && battery.watts != null) {
      const through = battery.watts / volts;
      // a limit or a cell was taken for the current: power through voltage is nearer to the truth
      if (amps != null && Math.abs(battery.watts) >= 200 && (Math.abs(amps) < Math.abs(through) / 2 || Math.abs(amps) > Math.abs(through) * 2)) [amps, worked] = [through, true];
    }
  }
  const tenth = amps == null ? 0 : Math.round(Math.abs(amps) * 10);
  const day = roles?.day && roles.day.date === today ? roles.day : null, sum = key => day?.sum?.[key] ?? null;
  const phase = !arrays.some(({w}) => w) || solar.watts != null && solar.watts >= IDLE_W ? "day"
    : solar.watts == null || sum("solar") == null ? "unknown" : sum("solar") < .05 ? "dawn" : "evening";
  const self = phase === "dawn" || sum("home") == null || sum("buy") == null || sum("home") < .5 ? null
    : Math.round(100 * Math.max(0, Math.min(1, (sum("home") - sum("buy")) / sum("home"))));

  // All lines of the tile share one unit: kW as soon as one of them reaches 1 kW. What comes out as 0 kW is idle, except the sun.
  const lines = [solar, grid, battery, home], kilo = lines.some(({watts: w}) => w != null && ten(w) >= 1000);
  for (const each of lines) {
    const w = each.watts;
    each.dir = w == null || Math.abs(w) < IDLE_W || kilo && each !== solar && !hundred(w) ? 0 : Math.sign(w);
    each.power = w == null ? null : !kilo ? [String(ten(w)), "W"] : [!hundred(w) && !each.dir ? "0" : tenths(hundred(w)), "kW"];
  }
  return {roles, parts, night, solar, grid, battery, home, soc, self, phase, day, missing, arrays: arrays.length, arraysRead, minute, sun, comma,
    feeds: fed >= IDLE_W, volt: volts == null ? null : [one(volts), "V"],
    amp: amps == null ? null : [(worked ? "≈" : "") + (tenth >= 100 ? Math.round(Math.abs(amps)) : tenths(tenth)), "A"],
    ampDir: !tenth || battery.watts == null || Math.abs(battery.watts) < IDLE_W ? 0 : Math.sign(battery.watts), kwh: v => v.toFixed(1).replace(".", comma), sum};
}
function voltsOf(stores, value) {
  const all = stores.map(({volt}) => value(volt));
  if (!all.length || all.some(v => v == null || v < 0)) return null;
  const most = Math.max(...all);
  return most - Math.min(...all) > most * .1 ? null : all.reduce((a, b) => a + b, 0) / all.length;
}
function ampsOf(stores, value, watts) {
  if (!stores.length) return null;
  const counted = new Set();
  let sum = 0;
  for (const store of stores) {
    const w = watts(store), v = value(store.volt), a = value(store.amp);
    if (!store.amp) {
      if (w == null || v == null || v < LEAST_V) return null;
      sum += w / v;
    } else if (a == null) return null;
    else if (!counted.has(store.amp)) {  // two behind one inverter share its sensor
      counted.add(store.amp);
      sum += w == null || Math.abs(w) < IDLE_W ? a : Math.sign(w) * Math.abs(a);
    }
  }
  return sum;
}

// ---- the day ----

export const FROM = 5, TO = 19;
const dark = (hour, sun) => (hour + 1) * 60 <= sun[0] + LOW_SUN || hour * 60 >= sun[1] - LOW_SUN;
const hole = (v, from, end) => {
  const out = [];
  for (let i = from; i < end; i++) if (v[i] == null) out.at(-1)?.[1] === i ? out.at(-1)[1]++ : out.push([i, i + 1]);
  return out;
};
/** Sun of today: {runs: [[hour, kW, slope]], gaps: [[from, to]], dot: [hour, kW] or null, alone: no run leads to the dot, top: kW}. */
export function curveOf(m) {
  const now = m.minute / 60, until = m.day?.until ?? 0, end = Math.min(until, Math.floor(now), TO), v = Array(HOURS).fill(null);
  let read = false, lost = false;
  for (let i = FROM; m.day?.solar && i < end; i++) {
    v[i] = m.day.solar[i] ?? null;
    if (v[i] != null) read = true; else if (dark(i, m.sun)) v[i] = 0; else lost = true;
  }
  if (!read && lost) v.fill(null);
  const kw = m.solar.watts == null || m.night && !m.solar.dir ? null : m.solar.watts / 1000;
  const dot = kw == null || now < FROM || now > TO ? null : [now, kw], joined = !!dot && end > FROM && v[end - 1] != null && now - until < 2;
  const runs = [];
  let run = [], top = Math.max(.5, dot?.[1] ?? 0);
  for (let i = FROM; i < end; i++) {
    if (v[i] == null) continue;
    top = Math.max(top, v[i]);
    if (!run.length) run.push([i, v[i]]);
    run.push([i + .5, v[i]]);
    const last = i + 1 === end;
    if (!last && v[i + 1] != null) continue;
    run.push(last && joined ? dot : [i + 1, v[i]]);
    runs.push(slopes(run));
    run = [];
  }
  return {runs, gaps: read ? hole(v, FROM, end) : [], dot, alone: !!dot && !joined, top};
}
// Monotone cubic, flat at every peak and dip: it never overshoots one.
function slopes(p) {
  const step = p.slice(1).map(([x, y], i) => (y - p[i][1]) / (x - p[i][0]));
  return p.map(([x, y], i) => {
    const a = step[i - 1], b = step[i];
    return [x, y, a === undefined ? b : b === undefined ? a : a * b <= 0 ? 0 : 2 * a * b / (a + b)];
  });
}
/** Home use by the hour: {kw: 24 numbers or null, now, gaps, top}. */
export function barsOf(m) {
  const now = Math.max(0, Math.min(HOURS - 1, Math.floor(m.minute / 60))), end = Math.min(m.day?.until ?? 0, now);
  const kw = Array.from({length: HOURS}, (_, i) => i < end ? m.day?.home?.[i] ?? null : null), read = kw.some(v => v != null), gaps = read ? hole(kw, 0, end) : [];
  if (m.home.watts != null) kw[now] = m.home.watts / 1000;
  return {kw, now, gaps, top: Math.max(.5, ...kw.filter(v => v != null))};
}

// ---- a home to look at while there are no sensors ----

const sunny = [0, 0, 0, 0, 0, 0, .2, .9, 1.9, 2.9, 3.6, 4.1, 4.2, 4, 3.4, 2.5], used = [.3, .3, .2, .2, .2, .3, .7, 1, .8, .7, .8, 1.2, 1.3, .9, .8, .8];
const hours = list => Array.from({length: HOURS}, (_, i) => list[i] ?? null);
/** Every part has a number, at half past four of a clear day: the battery helps, so its voltage and its discharge current show. */
export const EXAMPLE = {
  roles: {v: 1, solar: [{w: "x.pv"}], grid: [{w: "x.grid", buy: true, sell: true}], battery: [{w: "x.bat", soc: "x.soc", volt: "x.volt", amp: "x.amp"}],
    day: {date: "2027-01-01", until: 16, solar: hours(sunny), home: hours(used), sum: {solar: 27.7, home: 10.5, buy: .7, sell: 12.6, charge: 8.2, discharge: 2.9}}},
  values: {"x.pv": 1620, "x.grid": 120, "x.bat": 1280, "x.soc": 76, "x.volt": 52.8, "x.amp": 24.2},
  now: {minute: 990, today: "2027-01-01", up: true, sun: [375, 1065]},
};

// ---- the tile on the board of the panel ----

const WIDE = 1077, HIGH = 671, PX = 1.5625;  // the board of a 1280×720 panel beside the rail; drawn pixels for one of its dp
const LEAST = [[250, 205], [520, 205], [520, 435], [795, 435]], LOW = 150;
/**
 * tile: {w, h} in cells; grid: of a layout v3 page, else the 4×3 board. → {pw, ph: pixels on the panel, w, h: units of the drawing,
 * low, shape}. As TileBoard.measure, TileRules and EnergyFace.refresh of the panel do it.
 */
export function tileOn({w, h}, grid) {
  let cols = w, rows = Math.min(h, w >= 2 && w < 4 ? 2 : 3), gap = 19, margin = 0, of = [4, 3];
  if (grid?.cols) {
    const coarse = (span, all, most) => Math.min(most, Math.max(1, Math.round(span * most / all)));
    of = [grid.cols, grid.rows];
    if (grid.gap >= 0) gap = grid.gap * PX;
    if (grid.margin >= 0) margin = grid.margin * PX;
    [cols, rows] = [coarse(w, grid.cols, 4), coarse(h, grid.rows, 3)];
  } else h = rows;
  const span = (n, all, room) => n * (room - 2 * margin - (all - 1) * gap) / all + (n - 1) * gap;
  const pw = span(w, of[0], WIDE), ph = span(h, of[1], HIGH), full = cols >= 4 && rows >= 3;
  const size = full ? 2 : cols >= 2 ? rows >= 2 ? cols >= 3 ? 3 : 2 : 1 : 0, low = size < 2 && ph < LOW;
  const least = LEAST[low ? 0 : size], scale = Math.min(full ? 1.5 : 1, pw / least[0], ph / (low ? 90 : least[1]));
  return {pw, ph, w: pw / scale, h: ph / scale, low, shape: shapeOf(cols, rows, low), cols, rows};
}
