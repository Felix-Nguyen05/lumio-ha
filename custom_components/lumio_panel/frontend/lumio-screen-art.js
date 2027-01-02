// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// The small pictures one chooses by on the page of one panel: the 1280 × 720 screen at a quarter, drawn with Lumio's own icons, so they
// carry the words of the house's language and the accent of this panel. Each is an <img> of its own; a photo behind it is a second one.
import {ICONS} from "./lumio-room-icons.js?v=4";

const file = path => new URL(path, import.meta.url).href;
export const SCENES = ["glass", "shapes", "liquid", "cosmos", "bubble", "crystal", "dune", "helix", "kinetic", "lantern", "lotus", "silk", "terrazzo", "tourbillon"];
export const poster = scene => SCENES.includes(scene) ? file(`./saver/${scene}.jpg`) : null;
export const PHOTO = file("./screen-photo.jpg");
/** The speech bubble of the panel's own message card (ic_ui_message); the icon set of the dashboard does not carry it. */
export function bubble(size) {
  const holder = document.createElement("template");
  holder.innerHTML = `<svg class="i" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 4.5L17 4.5A3.5 3.5 0 0 1 20.5 8L20.5 13A3.5 3.5 0 0 1 17 16.5L12 16.5L7.5 20.3L7.5 16.5L7 16.5A3.5 3.5 0 0 1 3.5 13L3.5 8A3.5 3.5 0 0 1 7 4.5ZM8 8.9H16M8 12.3H13"/></svg>`;
  return holder.content.firstChild;
}
/** The battery of the panel as its own screen draws it (BatteryIcon): filled up to `percent`, or a bolt while it charges. */
export function battery(size, percent, charging) {
  const holder = document.createElement("template");
  holder.innerHTML = batteryMark(size, percent, charging);
  return holder.content.firstChild;
}
export const batteryMark = (size, percent, charging) => `<svg class="i" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">`
  + `<path d="M5 6.5L16.5 6.5A3 3 0 0 1 19.5 9.5L19.5 14.5A3 3 0 0 1 16.5 17.5L5 17.5A3 3 0 0 1 2 14.5L2 9.5A3 3 0 0 1 5 6.5Z"/><path d="M22.3 10.3L22.3 13.7"/>`
  + (charging ? `<path d="M11.9 8.2L7.6 12.6L10.5 12.6L9.6 15.8L13.9 11.4L11 11.4Z" fill="currentColor" stroke="none"/>`
    : `<rect x="4.4" y="8.9" width="${Math.round(Math.max(1.4, 12.7 * Math.min(100, Math.max(0, percent)) / 100) * 10) / 10}" height="6.2" rx="1.1" fill="currentColor" stroke="none"/>`) + "</svg>";
const BG = "#0E1014", CARD = "#1A1E25", TEXT = "#F2F4F7", DIM = "#9AA3B0", EDGE = "#3B4350", INK = "#1A1206";

const at = (name, x, y, size, color) => `<g transform="translate(${x} ${y}) scale(${size / 24})" fill="none" stroke="${color}" color="${color}" stroke-width="${ICONS[name][0]}" stroke-linecap="round" stroke-linejoin="round">${ICONS[name][1]}</g>`;
const box = (x, y, w, h, r, fill, more = "") => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}" ${more}/>`;
const word = (x, y, size, text, fill = TEXT, more = "") => `<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" ${more}>${text}</text>`;
const MID = 'text-anchor="middle"', THIN = 'font-weight="300"';

// ---- the main screen ----

const THINGS = [["dev_light_ceiling_on", "p_light", 1], ["dev_ac_on", "p_ac", 1], ["dev_curtain_open", "p_curtain", 0], ["dev_tv_off", "p_tv", 0], ["dev_fan", "p_fan", 1],
  ["dev_socket_on", "p_plug", 1], ["dev_speaker_off", "p_speaker", 0], ["dev_bulb_off", "p_bulb", 0]];
function tile(i, x, y, w, h, {s, accent}) {
  const [name, say, on] = THINGS[i % THINGS.length], z = Math.min(26, h * .4);
  return box(x, y, w, h, 7, CARD, 'fill-opacity=".94"') + `<circle cx="${x + 7 + z / 2}" cy="${y + 7 + z / 2}" r="${z / 2}" fill="${on ? accent : "#2A303A"}"/>`
    + at(name, x + 7 + z * .2, y + 7 + z * .2, z * .6, on ? INK : TEXT) + word(x + 8, y + h - 8, z > 22 ? 10 : 8.4, s(say), TEXT, 'font-weight="500"');
}
const rail = ({accent}) => box(0, 0, 38, 180, 0, "#14171D", 'fill-opacity=".92"') + at("brand_lumio", 12, 9, 14, "#FFB547")
  + ["ui_home", "room_living", "room_bedroom"].map((name, i) => (i ? "" : box(5, 32, 28, 24, 6, accent)) + at(name, 12.5, 37.5 + i * 28, 13, i ? DIM : INK)).join("")
  + `<circle cx="19" cy="142" r="8" fill="#2A303A"/>` + at("sys_mic", 14, 137, 10, TEXT) + at("sys_settings", 13, 159, 12, DIM);
function board(o) {
  let out = rail(o) + box(46, 8, 130, 50, 7, CARD, 'fill-opacity=".94"') + word(57, 38, 25, "18:05", TEXT, 'letter-spacing="-.6"') + word(58, 50, 7, o.s("p_date"), DIM);
  for (let place = 2, i = 0; place < 12; place++, i++) out += tile(i, 46 + place % 4 * 67.6, 8 + Math.floor(place / 4) * 57, 62, 50, o);
  return out;
}
// Simple mode has no side bar: the time, Settings and four large tiles, filled while on.
const large = ({s, accent}) => word(10, 21, 14, "18:05", TEXT, THIN) + `<circle cx="301" cy="16" r="10" fill="${CARD}"/>` + at("sys_settings", 295, 10, 12, TEXT)
  + [0, 1, 2, 4].map((thing, i) => {
    const [name, say, on] = THINGS[thing], x = 10 + i % 2 * 153, y = 32 + Math.floor(i / 2) * 73;
    return box(x, y, 147, 66, 7, on ? accent : CARD) + at(name, x + 9, y + 9, 22, on ? INK : TEXT) + word(x + 9, y + 55, 12, s(say), on ? INK : TEXT, 'font-weight="600"');
  }).join("");
const glow = accent => `<radialGradient id="g" cx="0" cy="1" r=".95"><stop offset="0" stop-color="${accent}" stop-opacity=".45"/><stop offset="1" stop-color="${accent}" stop-opacity="0"/></radialGradient>` + box(0, 0, 320, 180, 0, "url(#g)");
const plain = o => box(0, 0, 320, 180, 0, BG) + glow(o.accent);

// ---- the screensaver ----

function face(kind, x, y, size, {s, accent}) {
  if (kind === "analog") {
    const marks = Array.from({length: 12}, (_, i) => `<path d="M${x} ${y - size * .45}V${y - size * (i % 3 ? .41 : .37)}" stroke="${TEXT}" stroke-width="${i % 3 ? .8 : 1.6}" transform="rotate(${i * 30} ${x} ${y})"/>`).join("");
    return `<circle cx="${x}" cy="${y}" r="${size * .5}" fill="none" stroke="${EDGE}" stroke-width="1.4"/>${marks}<g stroke-linecap="round" stroke="${TEXT}"><path d="M${x} ${y}V${y - size * .24}" stroke-width="3" transform="rotate(182 ${x} ${y})"/>`
      + `<path d="M${x} ${y}V${y - size * .36}" stroke-width="2" transform="rotate(30 ${x} ${y})"/></g><circle cx="${x}" cy="${y}" r="2.6" fill="${accent}"/>`;
  }
  if (kind === "solar") return `<path d="M${x - size * .62} ${y + size * .18}A${size * .62} ${size * .62} 0 0 1 ${x + size * .62} ${y + size * .18}" fill="none" stroke="${EDGE}" stroke-width="2"/>`
    + `<path d="M${x - size * .62} ${y + size * .18}A${size * .62} ${size * .62} 0 0 1 ${x + size * .54} ${y - size * .12}" fill="none" stroke="${accent}" stroke-width="2"/><circle cx="${x + size * .54}" cy="${y - size * .12}" r="5" fill="${accent}"/>` + word(x, y + size * .12, size * .36, "18:05", TEXT, MID + " " + THIN);
  if (kind === "lunar") return `<circle cx="${x - size * .34}" cy="${y - size * .26}" r="${size * .15}" fill="#22262E"/><path d="M${x - size * .34} ${y - size * .41}a${size * .15} ${size * .15} 0 0 0 0 ${size * .3}z" fill="#EDE3D0"/>`
    + word(x - size * .14, y - size * .23, size * .19, s("p_lunar"), accent) + word(x - size * .14, y - size * .1, size * .1, s("p_year"), DIM) + word(x, y + size * .3, size * .42, "18:05", TEXT, MID + " " + THIN);
  if (kind === "bold") return word(x, y + size * .06, size * .5, "18:05", TEXT, MID + ' font-weight="600" letter-spacing="-1"') + word(x, y + size * .24, size * .12, s("p_date"), DIM, MID);
  if (kind === "stack") return word(x, y - size * .02, size * .62, "18", TEXT, MID + ' font-weight="600" letter-spacing="-2"') + word(x, y + size * .5, size * .62, "05", accent, MID + ' font-weight="600" letter-spacing="-2"');
  return word(x, y + size * .1, size * .46, "18:05", TEXT, MID + " " + THIN) + word(x, y + size * .3, size * .12, s("p_date"), DIM, MID);
}
function cards(rows, height, {accent}) {
  const top = 90 - (rows.length * (height + 6) - 6) / 2;
  return rows.map(([name, title, text], i) => { const y = top + i * (height + 6); return box(200, y, 108, height, 9, CARD) + at(name, 209, y + height / 2 - 9, 18, accent) + word(235, y + height / 2 - 1, 11, title) + word(235, y + height / 2 + 10, 7.4, text, DIM); }).join("");
}
const saver = {
  scene: o => face("stack", 226, 84, 88, o),
  classic: o => box(0, 0, 320, 180, 0, BG) + face("digital", 100, 86, 108, o) + cards([["weather_partly_cloudy", "29°", o.s("p_out")], ["sensor_temperature", "27°", o.s("p_in")]], 52, o),
  photo: o => box(0, 134, 320, 46, 0, "#000", 'opacity=".55"') + word(14, 166, 25, "18:05") + word(88, 158, 8.4, o.s("p_date")) + word(88, 170, 8.4, "29°", "#C9CED6"),
  minimal: o => box(0, 0, 320, 180, 0, BG) + face("digital", 160, 90, 132, o),
  dashboard: o => box(0, 0, 320, 180, 0, BG) + face("digital", 100, 86, 104, o) + cards([["weather_partly_cloudy", "29°", o.s("p_out")], ["sensor_temperature", "27°", o.s("p_in")], ["dev_bulb_on", "4", o.s("p_on")], ["dev_lock_locked", "1", o.s("p_locked")]], 35, o),
};

// ---- the camera, and which way up ----

const person = (x, fill) => `<circle cx="${x}" cy="70" r="13" fill="${fill}"/><path d="M${x - 24} 136V118a24 24 0 0 1 48 0v18z" fill="${fill}"/>`;
// The panel from the front: the camera is beside the screen.
const panel = (x, w, lens, inner = "") => box(x, 48, w, w * .6, 9, CARD, `stroke="${EDGE}" stroke-width="2"`) + box(x + w * .13, 55, w * .74, w * .6 - 14, 4, "#0A0C10") + `<circle cx="${x + w * .065}" cy="66" r="4" fill="${lens}"/>` + inner;
const camera = {
  off: () => box(0, 0, 320, 180, 0, BG) + panel(90, 140, "#2A303A") + `<path d="M82 40l34 52" stroke="#FF6B6B" stroke-width="5" stroke-linecap="round"/>`,
  motion: ({accent}) => box(0, 0, 320, 180, 0, BG) + panel(34, 124, accent) + [22, 36, 50].map(r => `<path d="M${168 + r * .5} ${90 - r * .6}A${r} ${r} 0 0 1 ${168 + r * .5} ${90 + r * .6}" fill="none" stroke="${accent}" stroke-width="3" stroke-linecap="round" opacity="${1.2 - r / 62}"/>`).join("") + person(258, DIM),
  stream: ({accent}) => box(0, 0, 320, 180, 0, BG) + panel(20, 116, accent) + `<path d="M150 86h30m-11-10l11 10-11 10" fill="none" stroke="${accent}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>` + box(194, 44, 108, 80, 9, "#232832", `stroke="${EDGE}" stroke-width="2"`)
    + `<g transform="translate(86 24) scale(.62)">${person(262, accent)}</g>` + at("ui_home", 240, 134, 16, DIM),
};
const hung = (turned, o) => box(0, 0, 320, 180, 0, BG) + `<g${turned ? ' transform="rotate(180 160 86)"' : ""}>${box(66, 30, 188, 112, 12, CARD, `stroke="${EDGE}" stroke-width="2"`)}<circle cx="78" cy="56" r="4.5" fill="${o.accent}"/>${box(90, 39, 154, 94, 5, "#0A0C10")}</g>`
  + word(turned ? 153 : 167, 98, 34, "18:05", TEXT, MID);

const DRAW = {
  simple_mode: {off: o => plain(o) + board(o), on: o => box(0, 0, 320, 180, 0, "#000") + large(o)},
  theme: {default: o => plain({...o, accent: "#FFB547"}) + board({...o, accent: "#FFB547"})},
  wallpaper: {default: o => plain(o) + board(o), color: o => box(0, 0, 320, 180, 0, o.color || "#26303D") + board(o), image: board, album: o => album(o), saver: board},
  screensaver_preset: saver,
  screensaver_clock: Object.fromEntries(["digital", "analog", "solar", "lunar", "bold"].map(kind => [kind, o => box(0, 0, 320, 180, 0, BG) + face(kind, 160, 90, 138, o)])),
  camera_mode: camera,
  flip_180: {off: o => hung(false, o), on: o => hung(true, o)},
};
const album = o => board(o) + `<g>${[2, 1, 0].map(i => box(244 + i * 6, 118 - i * 6, 56, 42, 6, i ? EDGE : CARD, `stroke="${TEXT}" stroke-width="2"`)).join("")}</g>` + at("ui_scenes", 262, 128, 22, TEXT);

const BEHIND = {wallpaper: {image: () => PHOTO, album: () => PHOTO, saver: o => poster(o.scene) || poster("glass")}, screensaver_preset: {scene: o => poster(o.scene) || poster("glass"), photo: () => PHOTO}, screensaver_theme: Object.fromEntries(SCENES.map(id => [id, () => poster(id)]))};

const drawn = new Map();
/** @returns {{back?: string, front?: string, side?: boolean}} addresses for <img>; {} when there is no picture for it. side: the scene stands left of the clock. */
export function picture(key, value, o) {
  const back = BEHIND[key]?.[value]?.(o), draw = DRAW[key]?.[value];
  if (!draw) return back ? {back} : {};
  const id = [key, value, o.lang, o.accent, value === "color" && o.color].join();
  if (!drawn.has(id)) {
    if (drawn.size > 200) drawn.clear();  // dragging a slider gives a new accent each time
    drawn.set(id, "data:image/svg+xml," + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 180" font-family="system-ui, sans-serif">${draw(o)}</svg>`));
  }
  return {back, front: drawn.get(id), side: key === "screensaver_preset" && value === "scene"};
}
