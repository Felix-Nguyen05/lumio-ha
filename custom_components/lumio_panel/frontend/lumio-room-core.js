// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// Pure helpers shared by the room card and the panel layout editor (no DOM, unit-tested).
export const DOMAINS = ["light", "cover", "climate", "fan", "humidifier", "media_player", "lock", "switch", "sensor",
  "binary_sensor", "weather", "scene", "camera", "vacuum", "alarm_control_panel"];
/** The panel's card "Whole home": only panels that announce it draw it (C-048). */
export const HOUSE = "lumio_house";
/** Its card "Call a room", for the panels that have it (C-059). */
export const CALL = "lumio_call";
// Panel blocks that the HA card can draw without an entity of the same id (C-001).
export const WIDGETS = ["clock", "weather", HOUSE, CALL];

// C-034: `<form>[@<style>[.<variant>]]`, split at the first "@", then at the first ".". The id itself is never rewritten:
// a missing or malformed style reads as the default, and forms and styles newer than this file still parse. Same vectors as
// the panel's EnergyTile (fixtures/layout_v3.json, energy_ids). C-049, its cards of time and date, are written the same way.
const STANDARD = {day_clock: "hands", day_lunar: "leaf", day_count: "number"};
export function parseWidget(id) {
  const [, form, tail = ""] = /^((?:energy|day)_[a-z0-9_]+)(?:@([^]*))?$/.exec(id) || [];
  if (!form) return null;
  const standard = STANDARD[form] || "minimal";
  const [, style, variant = ""] = /^([^.]*)(?:\.([^]*))?$/.exec(tail);
  if (!/^[a-z0-9_]+$/.test(style)) return {form, style: standard, variant: ""};
  return {form, style, variant: /^[a-z0-9-]+$/.test(variant) ? variant : ""};
}
const WIDGET_NAMES = {
  energy_solar: ["Điện mặt trời", "Solar"], energy_home: ["Điện nhà dùng", "Home use"], energy_battery: ["Pin lưu trữ", "Storage battery"],
  minimal: ["Tối giản", "Minimal"], custom: ["Tự sắp", "Your own"], sky: ["Bầu trời", "Sky"], house: ["Ngôi nhà", "House"], ribbons: ["Dải điện", "Ribbons"],
  diagram: ["Sơ đồ", "Diagram"], balance: ["Thanh cân bằng", "Balance bar"], tiers: ["Bậc giá", "Price tiers"],
  autonomy: ["Nhà tự lo", "Self-powered"], level: ["Mức dùng", "Usage level"], tiles: ["Bảng số", "Number tiles"],
  arrays: ["Từng dàn", "By array"], signal: ["Đèn báo", "Signal light"], gauge: ["Kim mua/bán", "Buy/sell dial"],
  mirror: ["Làm ra và dùng", "Made vs used"], days: ["30 ngày", "Last 30 days"], spark: ["Số lớn", "Big number"],
  arcs: ["Bốn đồng hồ", "Four dials"], area: ["Vùng nắng", "Solar area"], stack: ["Nguồn theo giờ", "Hourly sources"],
  bars: ["Cột theo giờ", "Hourly bars"], calendar: ["Lịch điện", "Energy calendar"], compare: ["So với hôm qua", "Today vs yesterday"],
  battery: ["Mức pin", "Battery level"], ring: ["Vòng điện", "Ring"], cascade: ["Thác điện", "Cascade"], seesaw: ["Bập bênh", "Seesaw"],
  "nha-pho-3-tang": ["Nhà phố 3 tầng", "3-storey townhouse"], "biet-thu-mai-bang": ["Biệt thự mái bằng", "Modern villa"],
  "nha-mai-doc": ["Nhà mái dốc", "Sloped-roof house"], "nha-mot-tang": ["Nhà một tầng", "Single-storey house"],
  "can-ho": ["Căn hộ", "Apartment"], "nha-cua-hang": ["Nhà có cửa hàng", "Shophouse"],
  "nha-container": ["Nhà container", "Container house"], "nha-pho-2-tang": ["Nhà phố 2 tầng", "2-storey townhouse"],
  day_clock: ["Mặt đồng hồ", "Clock face"], day_lunar: ["Lịch âm", "Lunar calendar"], day_count: ["Đếm ngược", "Countdown"],
  hands: ["Kim", "Hands"], lines: ["Hai dòng", "Two lines"], "day_clock@ring": ["Vòng phút", "Minute ring"],
  leaf: ["Tờ lịch", "Day leaf"], month: ["Cả tháng", "Whole month"], moon: ["Trăng", "Moon"],
  number: ["Số lớn", "Large number"], round: ["Vòng tròn", "Round"], "day_count.": ["Ngày lễ kế tiếp", "Next holiday"],
  tet: ["Tết Nguyên Đán", "Lunar New Year"], "gio-to": ["Giỗ Tổ Hùng Vương", "Hung Kings Day"], "giai-phong": ["Ngày Thống nhất", "Reunification Day"],
  "quoc-khanh": ["Quốc khánh", "National Day"], "trung-thu": ["Trung thu", "Mid-Autumn Festival"], "giang-sinh": ["Giáng sinh", "Christmas"],
  "nam-moi": ["Năm mới", "New Year"], "phu-nu": ["Quốc tế Phụ nữ", "Women's Day"], "vu-lan": ["Lễ Vu Lan", "Vu Lan Festival"],
  "phu-nu-vn": ["Phụ nữ Việt Nam", "Vietnamese Women's Day"], "nha-giao": ["Nhà giáo Việt Nam", "Teachers' Day"], "ong-tao": ["Tiễn ông Táo", "Kitchen Gods Day"],
};
// A code this file has no name for is spelled out: energy_ev_charge → "Ev charge".
const codeName = (code, lang) => {
  if (Object.hasOwn(WIDGET_NAMES, code)) return WIDGET_NAMES[code][lang];
  const words = code.replace(/^(energy|day)_/, "").replace(/[_-]+/g, " ").trim() || code;
  return words[0].toUpperCase() + words.slice(1);
};
// A day someone chose on the panel, written out in its code as in the panel's DayEvent: s20270305 once, y0305 every year,
// l0310 every lunar year; then "-" and its name, the UTF-8 in hex. Without a name it is called by its date.
function ownDay(code, lang) {
  const [, year, yearly, month, day, hex] = /^(?:s(\d{4})|([yl]))(\d\d)(\d\d)(?:-((?:[0-9a-f]{2})+))?$/.exec(code) || [];
  if (!day) return "";
  if (hex) return new TextDecoder().decode(Uint8Array.from(hex.match(/../g), byte => parseInt(byte, 16)));
  if (yearly === "l") return lang ? `Lunar ${+month}/${+day}` : `${+day}/${+month} âm`;
  return new Date(Date.UTC(year || 2000, month - 1, day)).toLocaleDateString(lang ? "en" : "vi",
    {timeZone: "UTC", day: "numeric", month: "short", ...year && {year: "numeric"}});
}
// lang: 0 = vi, 1 = en, like the tiles.
export function widgetNames(id, lang) {
  const own = parseWidget(id);
  if (!own) return null;
  const {form, style} = own, exact = form + "@" + style;
  // C-069: what was arranged is a list of codes, not a name.
  const variant = style === "custom" ? "" : own.variant || (style === "house" ? "nha-pho-3-tang" : form === "day_count" ? "day_count." : "");
  return {form: codeName(form, lang), style: codeName(Object.hasOwn(WIDGET_NAMES, exact) ? exact : style, lang),
    variant: variant && (form === "day_count" && ownDay(variant, lang) || codeName(variant, lang))};
}
// One line for a list. full: with what was chosen for it, else only what tells two of them on one page apart.
export function widgetTitle(id, lang, full) {
  const own = parseWidget(id), names = widgetNames(id, lang);
  if (!own) return "";
  return [names.form, full && own.style !== parseWidget(own.form).style && names.style, (full || own.form === "day_count" && own.variant) && names.variant]
    .filter(Boolean).join(" · ");
}
// C-034 size step the panel draws an energy tile with. grid: {cols, rows} of a layout v3 page, whose tiles are sized in cells.
export function widgetSize({w, h}, grid) {
  const coarse = (span, total, max) => Math.min(max, Math.max(1, Math.round(span * max / total)));
  if (grid) [w, h] = [coarse(w, grid.cols, 4), coarse(h, grid.rows, 3)];
  if (w >= 4 && h >= 3) return "2x2";  // the whole board is the 2×2 design scaled up
  if (w >= 3 && h >= 2) return "4x2";
  if (w >= 2) return h >= 2 ? "2x2" : "2x1";
  return "1x1";
}
// The size a new one gets on the 4×3 board, null for an entity.
export const widgetStart = id => parseWidget(id) && {w: 2, h: id.startsWith("day_") ? 1 : 2};
// `announced` below: what the panel says it draws by itself, {id: [size steps, empty = all]}, from the attributes of its layout
// entity; missing on panels that cannot draw these tiles.
export const ownTiles = ({energy_tiles, day_tiles}) => energy_tiles || day_tiles ? {...energy_tiles, ...day_tiles} : null;
// One id per form that `ids` (the page) does not have yet: a page takes one tile of each form, and a countdown for each day.
export function widgetForms(announced, ids) {
  const key = id => { const own = parseWidget(id); return own?.form === "day_count" ? own.form + "." + own.variant : own?.form; };
  const present = new Set(ids.map(key));
  const forms = new Map();
  for (const id of Object.keys(announced || {})) {
    const form = parseWidget(id)?.form;
    if (form && !present.has(key(id)) && (!forms.has(form) || id === form)) forms.set(form, id);
  }
  return [...forms.values()];
}
// What tile `id` can turn into. used: that id is already on the page, and the panel refuses a page with two equal ids.
export function widgetChoices(announced, id, ids, size) {
  const {form, variant} = parseWidget(id) || {};
  if (!form) return [];
  const rows = Object.entries(announced || {});
  // A day of one's own is chosen on the panel, which cannot announce it: it stays when only the style changes.
  if (form === "day_count" && variant && !rows.some(([key]) => parseWidget(key)?.variant === variant)) {
    for (const [key, sizes] of [...rows]) if (parseWidget(key)?.form === form && !parseWidget(key).variant) rows.push([`${form}@${parseWidget(key).style}.${variant}`, sizes]);
  }
  return rows.map(([key, sizes]) => ({id: key, ...parseWidget(key), sizes}))
    .filter(choice => choice.form === form && Array.isArray(choice.sizes))
    .map(choice => ({...choice, used: choice.id !== id && ids.includes(choice.id),
      fits: !choice.sizes.length || choice.sizes.includes(size)}));
}
const compareId = (a, b) => a.entity_id < b.entity_id ? -1 : a.entity_id > b.entity_id ? 1 : 0;

/** Part of a panel itself. A device of a Tuya account (C-067) is a thing in the house, though the same integration runs it. */
export const ofPanel = entry => entry?.platform === "lumio_panel" && entry.translation_key !== "tuya";

// What a room is made of, by the rule of the panel (HaRegistry.entities): neither the settings nor the readings of a device
// itself. A Lumio panel on the wall is no lamp of the room: only what it sees and plays belongs there, not its backlight.
const PANEL_THINGS = ["binary_sensor", "camera", "media_player"];
export const isThing = (id, entry) => !entry.hidden && !entry.hidden_by && !entry.disabled && !entry.disabled_by && !entry.entity_category &&
  (!ofPanel(entry) || PANEL_THINGS.includes(id.split(".")[0]));

export function groupByArea(hass) {
  const groups = Object.fromEntries(Object.keys(hass.areas || {}).map(id => [id, []]));
  for (const [id, entry] of Object.entries(hass.entities || {})) {
    if (!isThing(id, entry)) continue;
    const area = entry.area_id ?? hass.devices?.[entry.device_id]?.area_id;
    const state = hass.states?.[id];
    if (state && area != null && Object.hasOwn(groups, area)) groups[area].push(state);
  }
  for (const states of Object.values(groups)) states.sort(compareId);
  return groups;
}

export function pickCards(entities, order = DOMAINS) {
  const buckets = new Map(order.map(domain => [domain, []]));
  const seen = new Set();
  for (const state of entities) {
    const bucket = buckets.get(state.entity_id.split(".")[0]);
    if (!bucket || seen.has(state.entity_id)) continue;
    seen.add(state.entity_id);
    bucket.push(state);
  }
  return Array.from(buckets.values()).flatMap(bucket => bucket.sort(compareId));
}

// Temperature or humidity of a room: the sensor the owner chose for it in Home Assistant, else the mean of its sensors.
// A fridge or a boiler in the room is not the room.
export function roomReading(hass, area, states, kind) {
  const value = state => state && Number.isFinite(Number.parseFloat(state.state)) ? Number.parseFloat(state.state) : null;
  const own = value(hass.states?.[area?.[kind + "_entity_id"]]);
  if (own !== null) return own;
  const inside = state => {
    if (kind !== "temperature") return true;
    const [low, high] = state.attributes.unit_of_measurement === "°F" ? [46, 113] : [8, 45];
    return value(state) >= low && value(state) <= high;
  };
  const values = states.filter(state => state.entity_id.startsWith("sensor.") && state.attributes?.device_class === kind && value(state) !== null && inside(state)).map(value);
  return values.length ? values.reduce((a, b) => a + b) / values.length : null;
}

export const ON_DOMAINS = ["light", "switch", "fan", "humidifier", "media_player", "climate"];
export const isRunning = ({entity_id: id, state}) => id.startsWith("climate.") ? !["off", "unavailable", "unknown"].includes(state) :
  ["on", "playing", "paused"].includes(state);

// "All off" and its way back, as [domain, service, data] calls. Home Assistant refuses a whole call when one device in it cannot
// do what is asked, so each is only asked for what it says it can; one that can do nothing of the kind is left out.
const can = (state, feature) => !!(state.attributes?.supported_features & feature);
function calls(states, plan) {
  const found = new Map();
  for (const state of states) {
    const call = plan(state, state.entity_id.split(".")[0], state.attributes || {});
    if (!call) continue;
    const key = JSON.stringify(call);
    if (!found.has(key)) found.set(key, [call[0], call[1], {...call[2], entity_id: []}]);
    found.get(key)[2].entity_id.push(state.entity_id);
  }
  return [...found.values()];
}
export const offCalls = states => calls(states.filter(isRunning), (state, domain, a) => {
  if (domain === "climate") return can(state, 128) ? [domain, "turn_off"] : a.hvac_modes?.includes("off") && [domain, "set_hvac_mode", {hvac_mode: "off"}];
  if (domain === "media_player") return can(state, 256) ? [domain, "turn_off"] : state.state === "playing" && can(state, 1) && [domain, "media_pause"];
  return (domain !== "fan" || can(state, 16)) && [domain, "turn_off"];
});
// states: as they were before offCalls().
export const backCalls = states => calls(states.filter(isRunning), (state, domain, a) => {
  if (domain === "climate") return [domain, "set_hvac_mode", {hvac_mode: state.state}];
  if (domain === "media_player") return can(state, 256) ? can(state, 128) && [domain, "turn_on"] : state.state === "playing" && can(state, 1) && [domain, "media_play"];
  if (domain === "light" && Number.isFinite(a.brightness)) return [domain, "turn_on", {brightness: a.brightness}];
  return (domain !== "fan" || can(state, 32)) && [domain, "turn_on"];
});

/** Turns on what is off, where Home Assistant can. */
export const onCalls = states => calls(states.filter(({state}) => state === "off"), (state, domain) => {
  const needs = {climate: 256, fan: 32, media_player: 128}[domain];
  return ON_DOMAINS.includes(domain) && (!needs || can(state, needs)) && [domain, "turn_on"];
});

export function dimOpacity(lights) {
  let sum = 0;
  let count = 0;
  for (const light of lights) {
    if (light.state !== "on") continue;
    const brightness = light.attributes?.brightness;
    sum += Number.isFinite(brightness) ? Math.min(255, Math.max(0, brightness)) : 255;
    count++;
  }
  return count ? (1 - sum / (count * 255)) * 0.28 : 0.32;
}

export function dialAngle(value, min, max) {
  if (![value, min, max].every(Number.isFinite) || max <= min) return null;
  return -135 + 270 * (Math.min(max, Math.max(min, value)) - min) / (max - min);
}

// PLAN-033 §3d: four layouts. Panel sizes are w 1–4 × h 1–3; taller tiles reuse the nearest layout.
export function bucket(w, h) {
  if (w >= 3 && h >= 2) return "xl";
  if (w >= 2 && h >= 2) return "l";
  if (w >= 2) return "m";
  return "s";
}
export const SIZES = [[1, 1], [2, 1], [2, 2], [4, 2]];
const AUTO = {light: [2, 1], cover: [2, 1], climate: [2, 2], media_player: [2, 1], camera: [2, 2],
  weather: [2, 1], vacuum: [2, 1]};
const int = (value, min, max) => Number.isInteger(value) ? Math.min(max, Math.max(min, value)) : min;

// Tiles for one page: the panel layout (C-001 `pages`) when it has this page, otherwise one tile per member.
export function layoutFor(pages, page, members, states = {}) {
  const list = pages && Array.isArray(pages[page]) ? pages[page] : null;
  if (!list) {
    return members.map(state => {
      const [w, h] = AUTO[state.entity_id.split(".")[0]] || [1, 1];
      return {id: state.entity_id, w, h};
    });
  }
  const seen = new Set();
  const tiles = [];
  for (const item of list) {
    const id = item?.id;
    if (typeof id !== "string" || seen.has(id)) continue;
    if (!Object.hasOwn(states, id) && !WIDGETS.includes(id) && !parseWidget(id)) continue;
    seen.add(id);
    tiles.push({id, w: int(item.w, 1, 4), h: int(item.h, 1, 3)});
  }
  return tiles;
}

// D2: Lumio's select entities, listed again only when HA replaces the entity registry (states change far more often).
let selects;
export function panelSelects(hass) {
  if (!selects || selects.entities !== hass.entities) {
    selects = {entities: hass.entities, list: Object.entries(hass.entities || {})
      .filter(([id, entry]) => id.startsWith("select.") && entry.platform === "lumio_panel")};
  }
  return selects.list;
}

// Device id → name of every panel. Often they all keep the name they came with; what sets those apart is the room, else a number in
// the order they were added. `twins` has their ids. Made again only when Home Assistant replaces the devices or the areas.
let named;
export function panelNames(hass) {
  if (named?.devices === hass.devices && named.areas === hass.areas) return named.names;
  const names = new Map(), same = new Map();
  names.twins = new Set();
  for (const device of Object.values(hass.devices || {})) {
    if (!device.identifiers?.some(([domain]) => domain === "lumio_panel")) continue;
    const name = (device.name_by_user || device.name || "Lumio").trim(), key = name.toLowerCase();
    names.set(device.id, name);
    same.set(key, [...same.get(key) || [], device]);
  }
  for (const twins of same.values()) {
    if (twins.length < 2) continue;
    const rooms = twins.map(device => hass.areas?.[device.area_id]?.name), apart = rooms.every(Boolean) && new Set(rooms).size === rooms.length;
    if (!apart) twins.sort((a, b) => (a.created_at || 0) - (b.created_at || 0) || (a.id < b.id ? -1 : 1));
    twins.forEach((device, i) => {
      names.twins.add(device.id);
      names.set(device.id, `${names.get(device.id)} (${apart ? rooms[i] : i + 1})`);
    });
  }
  named = {devices: hass.devices, areas: hass.areas, names};
  return names;
}

// Panel layout entity: the layout select that carries C-001 `pages`, preferring the chosen panel device.
export function panelLayout(hass, deviceId) {
  let found = null;
  for (const [id, entry] of panelSelects(hass)) {
    const attrs = hass.states?.[id]?.attributes;
    if (!attrs || !Number.isSafeInteger(attrs.revision) || !Array.isArray(attrs.blocks)) continue;
    if (deviceId ? entry.device_id !== deviceId : found) continue;
    found = {entity_id: id, device_id: entry.device_id, revision: attrs.revision,
      pages: attrs.pages && typeof attrs.pages === "object" ? attrs.pages : null,
      rail: attrs.rail && Array.isArray(attrs.rail.boards) ? attrs.rail : null};
  }
  return found;
}

// Vietnamese lunar date (UTC+7), port of app/LumioPanel Lunar.java (Hồ Ngọc Đức method).
const TZ = 7;
const floor = Math.floor;
function jd(dd, mm, yy) {
  const a = floor((14 - mm) / 12), y = yy + 4800 - a, m = mm + 12 * a - 3;
  let j = dd + floor((153 * m + 2) / 5) + 365 * y + floor(y / 4) - floor(y / 100) + floor(y / 400) - 32045;
  if (j < 2299161) j = dd + floor((153 * m + 2) / 5) + 365 * y + floor(y / 4) - 32083;
  return j;
}
function newMoon(k) {
  const T = k / 1236.85, T2 = T * T, T3 = T2 * T, dr = Math.PI / 180, sin = Math.sin;
  let jd1 = 2415020.75933 + 29.53058868 * k + 0.0001178 * T2 - 0.000000155 * T3;
  jd1 += 0.00033 * sin((166.56 + 132.87 * T - 0.009173 * T2) * dr);
  const M = 359.2242 + 29.10535608 * k - 0.0000333 * T2 - 0.00000347 * T3;
  const Mpr = 306.0253 + 385.81691806 * k + 0.0107306 * T2 + 0.00001236 * T3;
  const F = 21.2964 + 390.67050646 * k - 0.0016528 * T2 - 0.00000239 * T3;
  let C1 = (0.1734 - 0.000393 * T) * sin(M * dr) + 0.0021 * sin(2 * dr * M);
  C1 = C1 - 0.4068 * sin(Mpr * dr) + 0.0161 * sin(dr * 2 * Mpr) - 0.0004 * sin(dr * 3 * Mpr);
  C1 = C1 + 0.0104 * sin(dr * 2 * F) - 0.0051 * sin(dr * (M + Mpr));
  C1 = C1 - 0.0074 * sin(dr * (M - Mpr)) + 0.0004 * sin(dr * (2 * F + M));
  C1 = C1 - 0.0004 * sin(dr * (2 * F - M)) - 0.0006 * sin(dr * (2 * F + Mpr));
  C1 = C1 + 0.0010 * sin(dr * (2 * F - Mpr)) + 0.0005 * sin(dr * (2 * Mpr + M));
  const deltat = T < -11 ? 0.001 + 0.000839 * T + 0.0002261 * T2 - 0.00000845 * T3 - 0.000000081 * T * T3
    : -0.000278 + 0.000265 * T + 0.000262 * T2;
  return floor(jd1 + C1 - deltat + 0.5 + TZ / 24);
}
function sunLongitude(jdn) {
  const T = (jdn - 2451545.5 - TZ / 24) / 36525, T2 = T * T, dr = Math.PI / 180;
  const M = 357.52910 + 35999.05030 * T - 0.0001559 * T2 - 0.00000048 * T * T2;
  const L0 = 280.46645 + 36000.76983 * T + 0.0003032 * T2;
  let DL = (1.914600 - 0.004817 * T - 0.000014 * T2) * Math.sin(dr * M);
  DL += (0.019993 - 0.000101 * T) * Math.sin(dr * 2 * M) + 0.000290 * Math.sin(dr * 3 * M);
  let L = (L0 + DL) * dr;
  L -= Math.PI * 2 * floor(L / (Math.PI * 2));
  return floor(L / Math.PI * 6);
}
function month11(yy) {
  const k = floor((jd(31, 12, yy) - 2415021) / 29.530588853);
  const nm = newMoon(k);
  return sunLongitude(nm) >= 9 ? newMoon(k - 1) : nm;
}
function leapOffset(a11) {
  const k = floor((a11 - 2415021.076998695) / 29.530588853 + 0.5);
  let last, i = 1, arc = sunLongitude(newMoon(k + i));
  do { last = arc; i++; arc = sunLongitude(newMoon(k + i)); } while (arc !== last && i < 14);
  return i - 1;
}
export function lunar(dd, mm, yy) {
  const day = jd(dd, mm, yy);
  const k = floor((day - 2415021.076998695) / 29.530588853);
  let start = newMoon(k + 1);
  if (start > day) start = newMoon(k);
  let a11 = month11(yy), b11 = a11, year;
  if (a11 >= start) { year = yy; a11 = month11(yy - 1); } else { year = yy + 1; b11 = month11(yy + 1); }
  const diff = floor((start - a11) / 29);
  let leap = 0, month = diff + 11;
  if (b11 - a11 > 365) {
    const leapDiff = leapOffset(a11);
    if (diff >= leapDiff) { month = diff + 10; if (diff === leapDiff) leap = 1; }
  }
  if (month > 12) month -= 12;
  if (month >= 11 && diff < 4) year -= 1;
  return {day: day - start + 1, month, year, leap: !!leap};
}
const STEMS = ["Giáp", "Ất", "Bính", "Đinh", "Mậu", "Kỷ", "Canh", "Tân", "Nhâm", "Quý"];
const BRANCHES = ["Tý", "Sửu", "Dần", "Mão", "Thìn", "Tỵ", "Ngọ", "Mùi", "Thân", "Dậu", "Tuất", "Hợi"];
export const lunarYearName = year => STEMS[(year + 6) % 10] + " " + BRANCHES[(year + 8) % 12];
