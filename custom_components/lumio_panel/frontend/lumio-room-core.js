// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// Pure helpers shared by the room card and the panel layout editor (no DOM, unit-tested).
export const DOMAINS = ["light", "cover", "climate", "fan", "humidifier", "media_player", "lock", "switch", "sensor",
  "binary_sensor", "weather", "scene", "camera", "vacuum", "alarm_control_panel"];
// Panel blocks that the HA card can draw without an entity of the same id (C-001).
export const WIDGETS = ["clock", "weather"];

// C-034: `<form>[@<style>[.<variant>]]`, split at the first "@", then at the first ".". The id itself is never rewritten:
// a missing or malformed style reads as minimal, and forms and styles newer than this file still parse. Same vectors as
// the panel's EnergyTile (fixtures/layout_v3.json, energy_ids).
export function parseWidget(id) {
  const [, form, tail = ""] = /^(energy_[a-z0-9_]+)(?:@([^]*))?$/.exec(id) || [];
  if (!form) return null;
  const [, style, variant = ""] = /^([^.]*)(?:\.([^]*))?$/.exec(tail);
  if (!/^[a-z0-9_]+$/.test(style)) return {form, style: "minimal", variant: ""};
  return {form, style, variant: /^[a-z0-9-]+$/.test(variant) ? variant : ""};
}
const WIDGET_NAMES = {
  energy_solar: ["Điện mặt trời", "Solar"], energy_home: ["Điện nhà dùng", "Home use"], energy_battery: ["Pin lưu trữ", "Storage battery"],
  minimal: ["Tối giản", "Minimal"], sky: ["Bầu trời", "Sky"], house: ["Ngôi nhà", "House"], ribbons: ["Dải điện", "Ribbons"],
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
};
// A code this file has no name for is spelled out: energy_ev_charge → "Ev charge".
const codeName = (code, lang) => {
  if (Object.hasOwn(WIDGET_NAMES, code)) return WIDGET_NAMES[code][lang];
  const words = code.replace(/^energy_/, "").replace(/[_-]+/g, " ").trim() || code;
  return words[0].toUpperCase() + words.slice(1);
};
// lang: 0 = vi, 1 = en, like the tiles.
export function widgetNames(id, lang) {
  const own = parseWidget(id);
  if (!own) return null;
  const variant = own.variant || (own.style === "house" ? "nha-pho-3-tang" : "");
  return {form: codeName(own.form, lang), style: codeName(own.style, lang), variant: variant && codeName(variant, lang)};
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
// `announced`: the panel's energy_tiles, {id: [size steps, empty = all]}; missing on panels that cannot draw these tiles.
// One id per form that `ids` (the page) does not have yet: a page takes one tile of each form.
export function widgetForms(announced, ids) {
  const present = new Set(ids.map(id => parseWidget(id)?.form));
  const forms = new Map();
  for (const id of Object.keys(announced || {})) {
    const form = parseWidget(id)?.form;
    if (form && !present.has(form) && (!forms.has(form) || id === form)) forms.set(form, id);
  }
  return [...forms.values()];
}
// What tile `id` can turn into. used: that id is already on the page, and the panel refuses a page with two equal ids.
export function widgetChoices(announced, id, ids, size) {
  const form = parseWidget(id)?.form;
  if (!form) return [];
  return Object.entries(announced || {}).map(([key, sizes]) => ({id: key, ...parseWidget(key), sizes}))
    .filter(choice => choice.form === form && Array.isArray(choice.sizes))
    .map(choice => ({...choice, used: choice.id !== id && ids.includes(choice.id),
      fits: !choice.sizes.length || choice.sizes.includes(size)}));
}
const compareId = (a, b) => a.entity_id < b.entity_id ? -1 : a.entity_id > b.entity_id ? 1 : 0;

export function groupByArea(hass) {
  const groups = Object.fromEntries(Object.keys(hass.areas || {}).map(id => [id, []]));
  for (const [id, entry] of Object.entries(hass.entities || {})) {
    if (entry.hidden || entry.hidden_by || entry.disabled || entry.disabled_by) continue;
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
