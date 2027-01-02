// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
const domain = "lumio_panel";
const integrationPath = "/config/integrations/integration/" + domain;
let nextActionRequest = 0;
const isVi = hass => (hass.locale?.language || hass.language || "").startsWith("vi");
const known = state => state && !["unknown", "unavailable"].includes(state.state);
const binary = state => ["on", "off"].includes(state?.state);
const panelEntities = hass => Object.values(hass.entities || {}).filter(entity =>
  entity.platform === domain && entity.translation_key !== "tuya" && entity.device_id && !entity.hidden && !entity.hidden_by &&
  !entity.disabled_by && !entity.translation_key?.startsWith("inverter_")  // C-068: of an inverter, no panel
);
const panelName = device => device?.name_by_user || device?.name || "Lumio";
let panelNames;  // of lumio-room-core.js, once the dashboard has loaded it: also tells apart panels of the same name
// Shared tile renderer and CSS live next to this script (HA serves them at /lumio_panel_static/).
// HA loads this file as a module (no currentScript), so fall back to its <script> tag, then the static path.
const ownScript = globalThis.document?.currentScript?.src ||
  globalThis.document?.querySelector?.('script[src*="/lumio-panel.js"]')?.src;
const assetBase = globalThis.location ? new URL(ownScript ? "." : "/lumio_panel_static/", ownScript || location.href).href : "";
// BUG-1207-141: only our dark palette (lumio-theme.yaml); an older light theme also named "Lumio" left dark text on dark fields.
const lumioTheme = hass => /^#0e1014$/i.test(hass.themes?.themes?.Lumio?.["primary-background-color"] || "");
// BUG-1207-142: per-user choice, kept in HA's own frontend user data. The theme only ever goes on Lumio dashboard views.
const LOOK_KEY = "lumio_panel_look";
const lumioLook = hass => hass.callWS?.({type: "frontend/get_user_data", key: LOOK_KEY})
  .then(reply => reply?.value?.theme !== "ha", () => true) ?? Promise.resolve(true);
// Without the `themes:` line in configuration.yaml HA never reads our theme file: Lumio's own cards then carry the
// same colours themselves. Same values as lumio-theme.yaml (tested).
const PALETTE = {
  "primary-color": "#ffb547", "rgb-primary-color": "255, 181, 71", "accent-color": "#ff8438",
  "rgb-accent-color": "255, 132, 56", "primary-background-color": "#0e1014", "secondary-background-color": "#232832",
  "card-background-color": "#1a1e25", "ha-card-background": "#1a1e25", "primary-text-color": "#f2f4f7",
  "secondary-text-color": "#b7bfcc", "disabled-text-color": "#5a626e", "text-primary-color": "#1c1003",
  "divider-color": "#2a303a", "error-color": "#ff6b6b", "warning-color": "#ffb547", "success-color": "#4ade80",
  "info-color": "#5aa9ff", "ha-card-border-radius": "22px", "ha-card-border-color": "#2a303a",
  "ha-card-box-shadow": "none", "ha-dialog-border-radius": "24px", "app-header-background-color": "#101318",
  "app-header-text-color": "#f2f4f7", "sidebar-background-color": "#101318", "sidebar-selected-icon-color": "#ffb547",
  "sidebar-selected-text-color": "#ffb547", "state-icon-color": "#b7bfcc", "state-light-active-color": "#ffb547",
  "state-switch-active-color": "#4ade80", "state-cover-active-color": "#5aa9ff", "state-fan-active-color": "#3dd6c1",
  "state-humidifier-on-color": "#3dd6c1",
  "state-climate-cool-color": "#5aa9ff", "state-climate-heat-color": "#ff8438", "state-climate-auto-color": "#3dd6c1",
  "state-climate-dry-color": "#3dd6c1", "state-climate-fan_only-color": "#3dd6c1",
  "state-media_player-active-color": "#a78bfa", "state-lock-locked-color": "#4ade80",
  "state-lock-unlocked-color": "#ffb547", "state-lock-jammed-color": "#ff6b6b",
  "state-sensor-battery-low-color": "#ff6b6b",
};
globalThis.lumioPaint = (host, on) => {
  for (const [key, value] of Object.entries(PALETTE)) {
    if (on) host.style.setProperty("--" + key, value);
    else host.style.removeProperty("--" + key);
  }
};
// BUG-1207-146: Lumio's own empty, offline and error screens instead of HA's default ones.
const ADD_PANEL = "/config/integrations/dashboard/add?domain=" + domain;
const STATE_ICONS = {
  panel: '<rect x="3" y="5" width="18" height="12" rx="2"/><path d="M8 21h8M12 17v4"/>',
  offline: '<path d="M2 8.5a15 15 0 0 1 20 0M5 12a10 10 0 0 1 9-2.6M8.5 15.5a5 5 0 0 1 5-1M12 19h.01M3 3l18 18"/>',
  error: '<circle cx="12" cy="12" r="9"/><path d="M12 7v6M12 16.5v.01"/>',
};
// A short, stable code for a failure; the stack stays in the browser console.
const errorCode = error => "LUMIO-" + String(error?.name || "Error").replace(/\W/g, "").slice(0, 16) + "-" +
  [...String(error?.message)].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7).toString(16).slice(-4).padStart(4, "0");
// HA routes inside the frontend without a page load.
function navigate(event, path) {
  if (event.button || event.metaKey || event.ctrlKey || event.shiftKey) return;
  event.preventDefault();
  history.pushState(null, "", path);
  window.dispatchEvent(new CustomEvent("location-changed", {detail: {replace: false}}));
}
// The Devices view and the layout editor open each other at a panel and page: {to: "devices" or a panel's device id, panelId, page, card}.
// Used up by the view that opens.
function arrival(to) {
  const go = globalThis.lumioGo;
  if (go?.to !== to) return null;
  globalThis.lumioGo = null;
  return go;
}
const dashboardPath = () => "/" + location.pathname.split("/")[1];
// PLAN-070 U2: Lumio Panel's own update entity from Marketplace/HACS. Its id and platform differ between installs: find it
// by its release page (lumio-ha) or title, never by id or picture (HA gives every update entity of a domain the same
// brand picture, the panel's App/Core/ROM ones included). Those belong to platform lumio_panel. None: installed from a ZIP.
// D2: the candidates (registry update entities of other platforms) are listed again only when HA replaces the registry.
let updateIds;
function lumioUpdate(hass) {
  if (!updateIds || updateIds.entities !== hass?.entities) {
    updateIds = {entities: hass?.entities, ids: Object.keys(hass?.entities || {})
      .filter(id => id.startsWith("update.") && hass.entities[id]?.platform !== domain)};
  }
  const found = updateIds.ids.map(id => hass.states?.[id]).find(s => s &&
    (s.attributes?.release_url?.includes("/lumio-ha/") || /^lumio panel$/i.test(s.attributes?.title || "")));
  return found && ahead(hass, found);
}
// The store offers what it has not installed itself, also when that version, or a newer one, already runs from its folder.
let runs;
const current = new WeakMap();
const parts = version => (/^v?(\d+)\.(\d+)\.(\d+)$/.exec(version || "") || []).slice(1).map(Number);
function ahead(hass, found) {
  if (hass.callWS && runs?.ask !== hass.callWS) {
    const asked = runs = {ask: hass.callWS};
    Promise.resolve(hass.callWS({type: "manifest/get", integration: domain})).then(manifest => { asked.version = manifest?.version; }, () => {});
  }
  const now = parts(runs?.version), next = parts(found.attributes?.latest_version), at = now.findIndex((n, i) => n !== next[i]);
  if (!now.length || !next.length || found.attributes.in_progress || at >= 0 && next[at] > now[at]) return found;
  if (!current.has(found)) current.set(found, {...found, state: "off", attributes: {...found.attributes, installed_version: runs.version, latest_version: runs.version, skipped_version: null}});
  return current.get(found);
}
// {icon, title, text, steps, actions: [{label, href, primary, onclick}], code}
function stateBlock(parent, info) {
  const box = element(parent, "div");
  box.className = "lstate is-" + (info.icon || "panel");
  box.setAttribute("role", info.icon === "error" ? "alert" : "status");
  box.insertAdjacentHTML("afterbegin", `<svg viewBox="0 0 24 24" aria-hidden="true">${STATE_ICONS[info.icon || "panel"]}</svg>`);
  element(box, "h2", info.title);
  if (info.text) element(box, "p", info.text);
  if (info.steps?.length) {
    const list = element(box, "ol");
    for (const step of info.steps) element(list, "li", step);
  }
  if (info.actions?.length) {
    const row = element(box, "div");
    row.className = "actions";
    for (const action of info.actions) {
      const control = element(row, action.href ? "a" : "button", action.label);
      if (action.primary) control.className = "primary";
      if (action.href) {
        control.href = action.href;
        control.onclick = event => navigate(event, action.href);
      } else {
        control.type = "button";
        control.onclick = action.onclick;
      }
    }
  }
  if (info.code) element(box, "small", info.code).className = "code";
  return box;
}
function noPanelInfo(hass) {
  const vi = isVi(hass), t = (en, v) => vi ? v : en;
  const admin = hass?.user?.is_admin === true;
  return {icon: "panel", title: t("No Lumio panel yet", "Chưa có màn Lumio nào"),
    text: admin ? t("Pair a panel to control it and its rooms from here.", "Ghép một màn để điều khiển màn và các phòng ngay tại đây.") :
      t("Ask your Home Assistant administrator to pair a Lumio panel.", "Nhờ quản trị viên Home Assistant ghép màn Lumio."),
    steps: admin ? [t("Turn the panel on and connect it to the same Wi-Fi as Home Assistant.", "Bật màn và kết nối cùng mạng Wi-Fi với Home Assistant."),
      t("On the panel, open Settings › Home Assistant to show the 6-digit code or QR code.", "Trên màn, mở Cài đặt › Home Assistant để hiện mã 6 số hoặc mã QR."),
      t("Press Add panel here and enter that code.", "Bấm Thêm màn ở đây rồi nhập mã đó.")] : [],
    // The setup guide is linked from the integration's page; this script carries no external URLs.
    actions: admin ? [{label: t("Add panel", "Thêm màn"), href: ADD_PANEL, primary: true},
      {label: t("Setup guide", "Hướng dẫn cài đặt"), href: integrationPath}] : []};
}
const SIZES = [[1, 1], [2, 1], [2, 2], [4, 2]];
// PLAN-052 C-019: screensaver config. The panel owns it; the card edits a local draft and saves a patch with revision.
const SAVER_BLOCKS = ["clock", "date", "lunar", "weather", "aqi", "indoor", "activity", "notices", "sensors"];
const SAVER_ZONES = ["main", "side", "bar"];
// PLAN-063: scenes with a thumbnail in saver/<id>.jpg; any other id the panel lists gets a name tile.
const SAVER_SCENES = {glass: ["Glass & metal", "Kính & kim loại"], shapes: ["Geometric", "Khối hình học"],
  liquid: ["Liquid", "Chất lỏng"], cosmos: ["Cosmos", "Vũ trụ"], bubble: ["Glass bubble", "Bọt thủy tinh"],
  crystal: ["Crystal", "Pha lê"], dune: ["Dune", "Đồi cát"], helix: ["Helix", "Xoắn kép"], kinetic: ["Kinetic", "Lò xo"],
  lantern: ["Lantern", "Đèn lồng"], lotus: ["Lotus", "Hoa sen"], silk: ["Silk", "Dải lụa"], terrazzo: ["Terrazzo", "Đá mài"],
  tourbillon: ["Tourbillon", "Bánh răng"]};
// C-019 1.1 clock faces, drawn as small inline icons (static markup, no user data).
const SAVER_CLOCKS = {
  digital: [["Digital", "Số"], '<rect x="3" y="8" width="26" height="16" rx="3"/><path d="M9 13v6M13 13v6M17 15v.01M17 18v.01M20 13h3v3h-3v3h3"/>'],
  analog: [["Analog", "Kim"], '<circle cx="16" cy="16" r="12"/><path d="M16 9v7l5 3"/>'],
  solar: [["Solar arc", "Cung mặt trời"], '<path d="M4 23h24M7 23a9 9 0 0 1 18 0"/><circle cx="21" cy="15" r="2.5" fill="currentColor"/>'],
  lunar: [["Lunar calendar", "Âm lịch"], '<path d="M21 5a11 11 0 1 0 6 17A9 9 0 0 1 21 5z"/>'],
  bold: [["Bold", "Số lớn"], '<path stroke-width="4" d="M8 9v14M15 9h7v7h-7v7h7"/>'],
};
// BUG-1207-143: the panel's Home board (TileGrid.java): 3 rows, column-major in page order, no back-filling;
// TileRules: widths 2-3 are at most 2 rows tall, widths 1 and 4 at most 3.
function packTiles(items) {
  const used = new Set();
  let col = 0, row = 0;
  return items.map(item => {
    const w = Math.min(4, Math.max(1, item.w | 0)), h = Math.min(w === 2 || w === 3 ? 2 : 3, Math.max(1, item.h | 0));
    for (;;) {
      if (row + h > 3) { col += 1; row = 0; continue; }
      const cells = [];
      for (let c = col; c < col + w; c++) for (let r = row; r < row + h; r++) cells.push(c + "," + r);
      if (cells.some(cell => used.has(cell))) { row += 1; continue; }
      cells.forEach(cell => used.add(cell));
      const at = {col, row, w, h};
      row += h;
      return at;
    }
  });
}
// docs/protocol/layout-v3.md (LM-2612-0301): fine grid boards. Pure helpers, tested by tests/js/layout_v3.test.mjs.
const GRID_COLS = [12, 24];
// Ids of tiles past the grid edge or covering another tile: the panel answers invalid_args for both.
function gridProblems(tiles, grid) {
  const bad = new Set(), taken = new Map();
  for (const tile of tiles) {
    if (tile.x < 0 || tile.y < 0 || tile.x + tile.w > grid.cols || tile.y + tile.h > grid.rows) bad.add(tile.id);
    for (let x = Math.max(0, tile.x); x < Math.min(grid.cols, tile.x + tile.w); x++) {
      for (let y = Math.max(0, tile.y); y < Math.min(grid.rows, tile.y + tile.h); y++) {
        const other = taken.get(x + "," + y);
        if (other === undefined) taken.set(x + "," + y, tile.id);
        else { bad.add(other); bad.add(tile.id); }
      }
    }
  }
  return bad;
}
// First free w×h spot, column by column like the panel fills a board; null when none.
function gridSpot(tiles, grid, w, h) {
  for (let x = 0; x + w <= grid.cols; x++) for (let y = 0; y + h <= grid.rows; y++) {
    if (!gridProblems([...tiles, {id: "\u0000", x, y, w, h}], grid).size) return {x, y};
  }
  return null;
}
// Turning the fine grid on: v2 tiles keep their panel place on a 12×6 grid (w×3, h×2); tiles past it move to a free spot.
function toGrid(items, grid = {cols: 12, rows: 6}) {
  const spots = packTiles(items), tiles = [], dropped = [];
  items.forEach((item, i) => {
    const at = spots[i], w = at.w * grid.cols / 4, h = at.h * grid.rows / 3;
    let tile = {id: item.id, x: at.col * grid.cols / 4, y: at.row * grid.rows / 3, w, h};
    if (gridProblems([...tiles, tile], grid).size) {
      const spot = gridSpot(tiles, grid, w, h);
      if (!spot) { dropped.push(item.id); return; }
      tile = {...tile, ...spot};
    }
    tiles.push(tile);
  });
  return {tiles, dropped};
}
// Turning it off: back to v2 flow tiles in reading order (layout-v3.md §3.1 needs the v2 page with grids: {page: {}}).
function toFlow(tiles, grid) {
  return [...tiles].sort((a, b) => a.x - b.x || a.y - b.y).map(tile => ({id: tile.id,
    w: Math.max(1, Math.min(4, Math.round(tile.w * 4 / grid.cols))), h: Math.max(1, Math.min(3, Math.round(tile.h * 3 / grid.rows)))}));
}
// Clock face colour of the bold style through the day (app res/values/saver.xml, SaverClockMath).
const SAVER_BOLD_STOPS = [[6, "#c9ddf6"], [12, "#f2efe8"], [17, "#ffd2a1"], [20, "#ffae66"]];
function saverBoldColor(hour) {
  const stops = SAVER_BOLD_STOPS;
  if (hour <= stops[0][0] || hour >= stops.at(-1)[0]) return hour <= stops[0][0] && hour >= 6 ? stops[0][1] : stops.at(-1)[1];
  const i = stops.findIndex(([h]) => h > hour);
  const [[h0, a], [h1, b]] = [stops[i - 1], stops[i]];
  const f = (hour - h0) / (h1 - h0);
  return "#" + [1, 3, 5].map(k => Math.round(parseInt(a.slice(k, k + 2), 16) * (1 - f) + parseInt(b.slice(k, k + 2), 16) * f)
    .toString(16).padStart(2, "0")).join("");
}
// Screensaver text lines from the panel's tiles, worded like the app (strings saver_indoor_climate, common_devices_*).
function saverIndoor(tiles, t) {
  const mean = cls => {
    const values = tiles.filter(s => s.entity_id.startsWith("sensor.") && s.attributes?.device_class === cls)
      .map(s => parseFloat(s.state)).filter(Number.isFinite);
    return values.length ? values.reduce((a, b) => a + b) / values.length : NaN;
  };
  const temp = mean("temperature"), hum = mean("humidity");
  if (!Number.isFinite(temp) || !Number.isFinite(hum)) return null;
  return t(`Indoors ${temp.toFixed(1)}° · ${Math.round(hum)}%`, `Trong nhà ${temp.toFixed(1).replace(".", ",")}° · ${Math.round(hum)}%`);
}
const SAVER_ACTIVE = ["light", "cover", "climate", "fan", "humidifier", "switch", "input_boolean", "input_number", "media_player"];
function saverActivity(tiles, t) {
  const live = tiles.filter(s => SAVER_ACTIVE.includes(s.entity_id.split(".")[0]) && s.state !== "unavailable");
  if (!live.length) return t("Unavailable", "Không khả dụng");
  const on = live.filter(s => {
    const domain = s.entity_id.split(".")[0];
    return domain === "cover" ? ["open", "opening", "closing"].includes(s.state) : domain === "climate" ? s.state !== "off" :
      domain === "media_player" ? !["off", "standby"].includes(s.state) : s.state === "on";
  }).length;
  return !on ? t("All devices are off", "Mọi thiết bị đang tắt") :
    t(on === 1 ? "1 device is active" : `${on} devices are active`, `${on} thiết bị đang hoạt động`);
}
const saverPoster = id => Object.hasOwn(SAVER_SCENES, id) && assetBase ? new URL(`saver/${id}.jpg`, assetBase).href : null;
// Zones each layout draws (C-019 §1.2.4).
const SAVER_DRAWN = {stack: ["main", "side"], split: ["main", "side"], overlay: ["bar"], center: ["main"]};
// C-019 §1.3: what loading a preset resets.
const SAVER_PRESETS = {
  scene: {layout: "stack", type: "scene", on: {main: ["clock", "date", "lunar"], side: ["weather", "indoor"]}, night: "clock"},
  classic: {layout: "split", type: "color", on: {main: ["clock", "date", "lunar"], side: ["weather", "aqi", "indoor", "activity"]}, night: "dim"},
  photo: {layout: "overlay", type: "album", on: {bar: ["clock", "date", "weather"]}, night: "dim"},
  minimal: {layout: "center", type: "color", on: {main: ["clock"]}, night: "clock"},
  dashboard: {layout: "split", type: "color", on: {main: ["clock", "date"], side: ["weather", "aqi", "sensors", "notices"]}, night: "dim"},
};
const SAVER_HA_IMAGE = /^h-[0-9a-f]{16}\.jpg$/;  // C-019 id of a photo stored by HA
const SAVER_MAX_UPLOAD = 15 * 1024 * 1024;
let saverPanelSeq = 0;
const SAVER_INTERVALS = [10, 15, 30, 60, 120, 300, 600, 1800, 3600];
const SAVER_DIMS = [0, 10, 20, 35, 50, 65, 80];
const SAVER_UPLOAD_ERRORS = {
  unsupported_type: ["This file is not a supported photo. Use JPEG, PNG or WebP.", "Tệp không phải ảnh được hỗ trợ. Dùng JPEG, PNG hoặc WebP."],
  too_large: ["The photo is too large. Use a photo under 15 MB and 40 megapixels.", "Ảnh quá lớn. Dùng ảnh dưới 15 MB và 40 megapixel."],
  library_full: ["The panel already has 24 photos. Remove one first.", "Màn đã có 24 ảnh. Xóa bớt một ảnh trước."],
  not_found: ["The panel was not found in Home Assistant.", "Không tìm thấy màn Lumio trong Home Assistant."],
};
const clone = value => JSON.parse(JSON.stringify(value));
const sortBlocks = blocks => [...blocks].sort((a, b) => SAVER_ZONES.indexOf(a.zone) - SAVER_ZONES.indexOf(b.zone) ||
  a.order - b.order || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
// Renumber orders 0..n inside each zone, keeping the list order.
const renumber = blocks => {
  const next = {};
  return blocks.map(block => ({...block, order: next[block.zone] = (next[block.zone] ?? -1) + 1}));
};
function saverPreset(config, name) {
  const preset = SAVER_PRESETS[name], out = clone(config), images = out.background.images;
  const on = Object.entries(preset.on).flatMap(([zone, ids]) => ids.map((id, order) => ({id, on: true, zone, order})));
  const count = {main: preset.on.main?.length || 0, side: preset.on.side?.length || 0};
  const off = SAVER_BLOCKS.filter(id => !on.some(b => b.id === id)).map(id => {
    const zone = ["clock", "date", "lunar"].includes(id) ? "main" : "side";
    return {id, on: false, zone, order: count[zone]++};
  });
  const type = name === "photo" ? (images.length >= 2 ? "album" : "image") : preset.type;
  Object.assign(out, {preset: name, layout: preset.layout, blocks: sortBlocks([...on, ...off])});
  Object.assign(out.background, {type, scene: "glass", color: "#000000", image: type === "image" ? images[0] ?? null : null});
  out.night.mode = preset.night;
  return out;
}
// Patch of the keys that differ (C-019 §2): background and night merge by sub-key, arrays replace.
function saverDiff(before, after) {
  const patch = {};
  for (const key of ["layout", "blocks", "sensors", "brightness", "clock"]) {
    if (JSON.stringify(before[key]) !== JSON.stringify(after[key])) patch[key] = clone(after[key]);
  }
  for (const key of ["background", "night"]) {
    const sub = Object.fromEntries(Object.keys(after[key]).filter(k => JSON.stringify(before[key][k]) !== JSON.stringify(after[key][k]))
      .map(k => [k, clone(after[key][k])]));
    if (Object.keys(sub).length) patch[key] = sub;
  }
  return patch;
}

// A panel reports `pages` once a page was edited; one that knows layout v3 can be edited before that (BUG-1222-HA2).
function hasTileLayout(state) {
  return !!state?.attributes?.pages || Number(state?.attributes?.layout_version) >= 3;
}

function element(parent, tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  parent.append(node);
  return node;
}

const styles = `
  :host { display:block; container-type:inline-size; --lumio-accent:var(--primary-color,#ffb547);
    --lumio-grad:linear-gradient(135deg,#ffb547,#ff8438); --lumio-on-accent:#1c1003;
    --lumio-card:var(--ha-card-background,var(--card-background-color,#1a1e25));
    --lumio-field:var(--secondary-background-color,#232832);
    --lumio-text:var(--primary-text-color,#f2f4f7);
    /* BUG-1207-141: HA's light secondary text is 3.8:1 on its field colour; pulling it towards the text colour keeps 4.5:1. */
    --lumio-text-dim:color-mix(in srgb,var(--secondary-text-color,#8a93a0) 70%,var(--lumio-text));
    --lumio-line:var(--divider-color,#2a303a); --lumio-card-pressed:rgba(127,127,127,.16);
    --lumio-radius:22px; --lumio-font:var(--lumio-page-font,var(--ha-font-family-body,var(--paper-font-body1_-_font-family,Roboto,sans-serif)));
    color:var(--lumio-text); font:16px/1.4 var(--lumio-font); }
  * { box-sizing:border-box; } [hidden] { display:none!important; }
  main { max-width:1200px; margin:auto; padding:12px; display:grid; gap:16px; align-items:start; }
  nav.sections { display:flex; gap:6px; overflow:auto; scrollbar-width:none; min-width:0; }
  nav.sections button { flex:none; border:0; background:none; border-radius:16px; min-height:48px; padding:0 14px;
    color:var(--lumio-text-dim); font-weight:500; text-align:start; }
  nav.sections button[aria-current=page] { background:var(--lumio-grad); color:var(--lumio-on-accent); font-weight:500; }
  .column,.pane { display:flex; flex-direction:column; gap:16px; min-width:0; }
  section,details.group { min-width:0; background:var(--lumio-card); border:1px solid var(--lumio-line);
    border-radius:var(--lumio-radius); padding:16px 18px; }
  h2,h3,p,dl,dd { margin:0; } h2,b { font-weight:500; } h2 { font-size:22px; overflow-wrap:anywhere; }
  h3,summary { font-weight:500; } h3 { font-size:13px; letter-spacing:.08em;
    text-transform:uppercase; color:var(--lumio-text-dim); margin-bottom:8px; }
  summary { cursor:pointer; min-height:48px; align-content:center; }
  .row,.head,.actions { display:flex; align-items:center; flex-wrap:wrap; gap:6px 12px; min-height:48px; }
  .head,.row { justify-content:space-between; } label.row { justify-content:flex-start; }
  .fields,.metrics { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:6px 16px; }
  .field { display:grid; align-content:start; min-width:0; font-size:14px; }
  .field,.row,.chip,button,a,p,dd { overflow-wrap:anywhere; }
  .addon { border-top:1px solid var(--lumio-line); margin-top:8px; padding-top:8px; } .addon progress { width:100%; accent-color:var(--lumio-accent); } .addon p { margin:6px 0; }
  .metrics { margin-top:6px; } dt,.hint { font-size:14px; color:var(--lumio-text-dim); }
  dd { font-weight:500; } .chip { font-size:13px; font-weight:500; }
  .lock { border-inline-start:4px solid var(--lumio-accent); padding-inline-start:12px; }
  button,a,select,input,summary { font:inherit; } button,a,select,input:not([type=range]) {
    background:var(--lumio-field); color:var(--lumio-text); border:1px solid var(--lumio-line);
    border-radius:14px; padding:6px 14px; }
  select,input { min-width:0; max-width:100%; min-height:48px; }
  textarea { width:100%; min-height:6em; resize:vertical; font:inherit; background:var(--lumio-field);
    color:var(--lumio-text); border:1px solid var(--lumio-line); border-radius:14px; padding:10px 14px; }
  input[type=range] { width:100%; accent-color:var(--lumio-accent); }
  button,a { font-size:15px; font-weight:500; min-width:48px; min-height:48px; cursor:pointer;
    transition:background-color 120ms cubic-bezier(.4,0,.2,1), transform 140ms cubic-bezier(.4,0,.2,1); }
  a { display:inline-flex; align-items:center; text-decoration:none; }
  button[aria-checked=true] { background:var(--lumio-grad); color:var(--lumio-on-accent); border-color:transparent; }
  :is(a,button):active:not(:disabled) { background:var(--lumio-card-pressed); transform:scale(.96); }
  :focus-visible { outline:3px solid var(--lumio-accent); outline-offset:2px; }
  :disabled { opacity:.45; cursor:default; }
  .danger { border-color:var(--error-color,#ff6b6b); } .error { color:var(--error-color,#ff6b6b); }
  .error.stale { display:flex; align-items:center; gap:12px; padding:10px 14px; border-radius:12px; color:#fff;
    background:var(--error-color,#ff6b6b); font-weight:500; } .error.stale button { margin-left:auto; flex:none; }
  .skeleton { height:20px; background:var(--lumio-card-pressed); border-radius:8px; }
  .lstate { display:grid; justify-items:start; gap:10px; max-width:640px; }
  .lstate svg { width:44px; height:44px; padding:10px; border-radius:16px; background:var(--lumio-field); fill:none; stroke:var(--lumio-accent);
    stroke-width:1.8; stroke-linecap:round; stroke-linejoin:round; box-sizing:content-box; }
  .lstate.is-offline svg, .lstate.is-error svg { stroke:var(--error-color,#ff6b6b); }
  .lstate p { color:var(--lumio-text-dim); } .lstate ol { margin:0; padding-inline-start:1.3em; display:grid; gap:6px; }
  .lstate .actions { gap:8px; } .lstate .primary { background:var(--lumio-grad); color:var(--lumio-on-accent); border-color:transparent; }
  .lstate .code { font:13px/1.4 ui-monospace,Consolas,monospace; color:var(--lumio-text-dim); }
  main.solo { grid-template-columns:minmax(0,1fr)!important; max-width:720px; }
  main.only { grid-template-columns:minmax(0,1fr)!important; max-width:none; padding:0!important; gap:8px; } main.only .error:empty { display:none; }
  .spv.now { border:0; border-radius:0; }
  @keyframes appear { from { opacity:0; transform:translateY(8px); } to { opacity:1; transform:none; } }
  .pane:not([hidden]) > * { animation:appear 200ms cubic-bezier(0,0,.2,1) both; }
  .chip { padding:4px 10px; border:1px solid var(--lumio-line); border-radius:99px; }
  .chip::before { content:""; display:inline-block; width:8px; height:8px; border-radius:50%; margin-inline-end:6px;
    background:var(--success-color,#3dd6c1); } .chip.offline::before { background:var(--error-color,#ff6b6b); }
  .pages { display:flex; gap:8px; overflow:auto; scrollbar-width:none; margin-bottom:12px; }
  .pages button { flex:none; border-radius:99px; }
  .pages button[aria-selected=true] { background:var(--lumio-grad); color:var(--lumio-on-accent); border-color:transparent; }
  lumio-layout-preview { display:block; border-radius:16px; overflow:hidden; border:1px solid var(--lumio-line); }
  .fgrid { display:flex; flex-wrap:wrap; gap:8px 12px; align-items:center; margin-bottom:12px; }
  .fgrid label { display:inline-flex; gap:6px; align-items:center; } .fgrid input[type=number] { width:64px; }
  .fboard { position:relative; aspect-ratio:1142/720; overflow:hidden; border-radius:14px; background-color:#0e1014;
    background-image:linear-gradient(90deg,#ffffff14 1px,#0000 1px),linear-gradient(#ffffff14 1px,#0000 1px);
    background-size:var(--cw) var(--ch); touch-action:none; }
  .fboard .ft { position:absolute; box-sizing:border-box; border:1px solid #ffffff33; border-radius:10px; background:#1e222a;
    color:#f2f4f7; font:500 12px/1.2 system-ui,sans-serif; padding:6px; overflow:hidden; text-align:start; min-height:0; cursor:grab; }
  .fboard .ft small { display:block; font-weight:400; opacity:.7; }
  .fboard .ft.sel { box-shadow:inset 0 0 0 2px var(--lumio-accent); }
  .fboard .ft.bad { border:2px solid var(--error-color,#e5484d); }
  .fboard .grip { position:absolute; right:0; bottom:0; width:18px; height:18px; cursor:nwse-resize;
    background:linear-gradient(135deg,#0000 50%,#ffb547 50%); }
  .fprops { display:grid; grid-template-columns:repeat(auto-fill,minmax(170px,1fr)); gap:8px 12px; margin-top:12px; }
  .fprops label { display:flex; flex-direction:column; gap:4px; font-size:13px; color:var(--lumio-text-dim); }
  .estyle { display:grid; gap:8px; margin-bottom:12px; } .estyle > div { display:flex; flex-wrap:wrap; gap:8px; }
  .estyle button { display:grid; justify-items:start; align-content:center; text-align:start; }
  .estyle small { font-weight:400; }
  .earrange { justify-self:start; display:flex; align-items:center; gap:10px; border:2px solid var(--lumio-accent); font-weight:500; }
  .savebar .warn { flex-basis:100%; color:var(--warning-color,#b7791f); }
  .tlist { display:flex; flex-direction:column; gap:6px; margin-top:12px; }
  .trow { display:grid; grid-template-columns:minmax(0,1fr) auto auto; gap:8px 10px; align-items:center; padding:6px 10px;
    border-radius:16px; background:var(--lumio-field); border:1px solid transparent; }
  .trow.sel { border-color:var(--lumio-accent); }
  .trow b { display:block; } .trow small { color:var(--lumio-text-dim); }
  .trow > button { justify-self:start; border:0; background:none; padding:0; min-height:44px; text-align:start; font-weight:500; }
  .seg { display:inline-flex; gap:2px; padding:3px; border-radius:14px; background:var(--lumio-card); border:1px solid var(--lumio-line); }
  .seg button { border:0; background:none; min-width:44px; min-height:40px; padding:0 8px; border-radius:11px; font-weight:500; }
  .seg button[aria-checked=true] { background:var(--lumio-grad); color:var(--lumio-on-accent); font-weight:500; }
  .trow .actions { min-height:0; gap:6px; } .trow .actions button { min-width:44px; min-height:44px; padding:0; }
  .trow .ttap { grid-column:1/-1; display:flex; align-items:center; justify-content:space-between; gap:12px; min-height:44px; }
  .trow .earrange { grid-column:1/-1; min-height:44px; padding:0 18px; border-radius:22px; }
  .trow .ttap small { display:block; }
  .trow .ttap input { appearance:none; flex:none; box-sizing:border-box; width:44px; height:26px; min-height:0; padding:0; margin:0 8px; border-radius:13px; border:1px solid var(--lumio-text-dim); cursor:pointer; background:radial-gradient(circle at 12px 50%,var(--lumio-text-dim) 8px,transparent 8.5px) var(--lumio-card); }
  .trow .ttap input:checked { border-color:transparent; background:radial-gradient(circle at 30px 50%,var(--lumio-on-accent) 8px,transparent 8.5px) border-box,var(--lumio-grad) border-box; } .trow .ttap input:disabled { opacity:.5; cursor:default; }
  .savebar { position:sticky; bottom:0; display:flex; flex-wrap:wrap; gap:8px 10px; align-items:center; margin-top:12px; padding:10px 12px;
    border-radius:18px; background:var(--lumio-field); border:1px solid var(--lumio-line); }
  .savebar span { flex:1; font-size:14px; color:var(--lumio-text-dim); }
  .savebar .primary { background:var(--lumio-grad); color:var(--lumio-on-accent); border-color:transparent; }
  .saver .sgrid { display:grid; gap:16px; } .saver .sgrid > div { min-width:0; }
  @container (min-width:900px) { .saver .sgrid { grid-template-columns:minmax(0,1fr) minmax(0,1fr); } }
  .spv { position:relative; display:block; aspect-ratio:16/9; overflow:hidden; border-radius:16px; border:1px solid var(--lumio-line);
    container-type:inline-size; background:#05070a; color:#e9edf2; font-family:var(--lumio-font); }
  .spv-bg { position:absolute; inset:0; background:radial-gradient(40% 45% at 72% 30%,#ffb5473a,#0000 70%),
    radial-gradient(120% 60% at 50% 110%,#ffffff14,#0000 60%),linear-gradient(#0b0e13,#030405); background-position:center; background-repeat:no-repeat; }
  .spv[data-type=color] .spv-bg,.spv[data-type=image] .spv-bg,.spv[data-type=album] .spv-bg { background-color:#000; }
  .spv-dim { position:absolute; inset:0; background:#000; }
  .spv { --u:calc(100cqw / 819.2); }
  .spv-shade { position:absolute; left:0; right:0; bottom:0; height:calc(200 * var(--u)); background:linear-gradient(#0000,#0000008c); }
  .spv-row { position:absolute; inset:0; display:flex; align-items:center; justify-content:center; }
  .spv-row.bar { align-items:flex-end; padding:0 calc(44 * var(--u)) calc(36 * var(--u)); text-shadow:0 1px 4px #0009; }
  .spv-row.bar > .spv-col { flex:1; } .spv-row.bar > .side { align-items:flex-end; text-align:end; }
  .spv-col { display:flex; flex-direction:column; align-items:flex-start; min-width:0; }
  .spv-col.main, .spv-row.bar > .main { margin-left:calc(6 * var(--u)); }
  .spv[data-layout=center] .spv-col.main { margin-left:0; align-items:center; text-align:center; }
  .spv-col.nested { margin:calc(10 * var(--u)) 0 0 calc(6 * var(--u)); }
  .spv-scene { width:45cqw; aspect-ratio:1; margin-right:6.875cqw; background:center / contain no-repeat; flex:none; }
  .spv-divider { width:max(1px, var(--u)); height:calc(170 * var(--u)); margin:0 calc(36 * var(--u)) 0 calc(40 * var(--u)); background:#ffffff22; }
  .spv-b { color:#d8dee6; line-height:1.2; }
  .spv-col > .spv-b + .spv-lunar { margin-top:calc(6 * var(--u)); } .spv-col > .spv-b + .spv-aqi,.spv-col > .spv-b + .spv-activity { margin-top:calc(8 * var(--u)); }
  .spv-col > .spv-b + .spv-indoor { margin-top:calc(18 * var(--u)); }
  .spv-col > .spv-b + .spv-notices,.spv-col > .spv-b + .spv-sensors { margin-top:calc(14 * var(--u)); }
  .spv-clock.digital, .spv-clock.bold { white-space:pre; font-size:calc(140 * var(--u)); font-weight:100; letter-spacing:-.03em; line-height:1;
    font-family:"Segoe UI Light","Roboto Light",var(--lumio-font); }
  .spv[data-layout=stack] .spv-clock.digital { font-size:calc(150 * var(--u)); line-height:.86; }
  .spv[data-layout=overlay] .spv-clock.digital { font-size:calc(108 * var(--u)); }
  .spv-clock.bold { font-size:25.3cqw; font-weight:400; letter-spacing:0; font-family:var(--lumio-font); }
  /* BUG-1207-145 (app): bold fits its column at 1280×720: photo bar half 571 px → 174 px digits, split half screen → 196 px. */
  .spv[data-layout=overlay] .spv-clock.bold { font-size:13.6cqw; } .spv[data-layout=split] .spv-clock.bold { font-size:15.3cqw; } .spv[data-layout=stack] .spv-clock.bold { line-height:.9; }
  .spv-clock, .spv-clock strong, .spv-clock span { font-family:"Segoe UI Light","Roboto Light",var(--lumio-font); }
  .spv-clock svg { display:block; fill:none; stroke:#d8dee6; stroke-linecap:round; }
  .spv-clock.analog svg { width:31.5cqw; height:31.5cqw; } .spv-clock.analog circle { stroke:#ffffff40; } .spv-clock.analog .sec { stroke:var(--spv-acc); }
  .spv-clock.solar { position:relative; width:45cqw; height:31.5cqw; } .spv-clock.solar svg { width:100%; height:100%; stroke-width:2; }
  .spv-clock.solar .sun { fill:var(--spv-acc); stroke:none; } .spv-clock.solar .track { stroke-opacity:.22; } .spv-clock.solar .past { stroke:var(--spv-acc); stroke-width:3; } .spv-clock.solar .halo { fill:color-mix(in srgb,var(--spv-acc) 30%,#0000); stroke:none; }
  .spv-clock.solar text { fill:#aeb6c2; stroke:none; font-size:30px; }
  .spv-clock.solar strong { position:absolute; left:0; right:0; bottom:36.5%; text-align:center; font-size:12.3cqw; font-weight:100; line-height:.8; }
  .spv-clock.lunar { display:grid; grid-template-columns:auto 1fr; column-gap:2.25cqw; align-items:center; width:41.6cqw; }
  .spv-clock.lunar svg { grid-row:1 / 3; width:11.25cqw; height:11.25cqw; } .spv-clock.lunar circle { fill:#23262b; stroke:none; }
  .spv-clock.lunar path { fill:#ece3d2; stroke:none; }
  .spv-clock.lunar strong { font-size:6.7cqw; font-weight:400; color:color-mix(in srgb,var(--spv-acc) 90%,#0000); line-height:1; align-self:end; }
  .spv-clock.lunar small { font-size:2.5cqw; color:#aeb6c2; align-self:start; }
  .spv-clock.lunar span { grid-column:1 / 3; font-size:13.5cqw; font-weight:100; line-height:1.05; margin-top:1.2cqw; }
  .spv-date { font-size:calc(20 * var(--u)); color:#aeb6c2; } .spv[data-layout=stack] .spv-date { font-size:calc(18 * var(--u)); }
  .spv-lunar { font-size:calc(15 * var(--u)); color:color-mix(in srgb,var(--spv-acc) 70%,#0000); }
  .spv-weather { display:grid; grid-template-columns:auto auto; align-items:center; font-size:calc(48 * var(--u)); font-weight:300; }
  .spv-weather svg { width:calc(52 * var(--u)); height:calc(52 * var(--u)); fill:none; stroke:#ffb547; stroke-width:1.8; stroke-linecap:round; }
  .spv-weather strong { font-weight:300; padding-left:calc(12 * var(--u)); }
  .spv-weather small { grid-column:1 / 3; font-size:calc(16 * var(--u)); color:#aeb6c2; margin-top:calc(8 * var(--u)); }
  .spv[data-layout=stack] .spv-weather { display:flex; font-size:calc(18 * var(--u)); }
  .spv[data-layout=stack] .spv-weather svg { width:calc(28 * var(--u)); height:calc(28 * var(--u)); }
  .spv[data-layout=stack] .spv-weather strong { padding:0 calc(14 * var(--u)) 0 calc(8 * var(--u)); }
  .spv-aqi { font-size:calc(16 * var(--u)); color:#4ade80; } .spv-aqi[data-band="1"] { color:#ffb547; } .spv-aqi[data-band="2"] { color:#ff6b6b; }
  .spv-indoor,.spv-activity { font-size:calc(15 * var(--u)); color:#8a93a0; }
  .spv-notices div { width:calc(260 * var(--u)); padding:calc(8 * var(--u)) calc(12 * var(--u)); border-radius:calc(18 * var(--u)); background:#ffffff0f; text-align:start; }
  .spv-notices strong { display:block; font-size:calc(15 * var(--u)); font-weight:500; } .spv-notices small { font-size:calc(13 * var(--u)); color:#8a93a0; }
  .spv-sensors div { display:flex; justify-content:space-between; gap:1cqw; width:calc(260 * var(--u)); font-size:calc(15 * var(--u)); }
  .spv-sensors span { color:#8a93a0; } .spv-sensors strong { font-weight:400; } .spv-sensors div + div { margin-top:calc(6 * var(--u)); }
  .spv.mini { width:100%; border-radius:10px; pointer-events:none; }
  .stabbar { display:flex; width:100%; margin-bottom:12px; } .stabbar button { flex:1 0 auto; white-space:nowrap; padding:0 8px; }
  .stabbar { overflow-x:auto; scrollbar-width:none; }
  .saver .seg { flex-wrap:wrap; max-width:100%; }
  .stabbar button[aria-selected=true] { background:var(--lumio-grad); color:var(--lumio-on-accent); font-weight:500; }
  .sbody { display:flex; flex-direction:column; gap:10px; min-width:0; }
  .sscenes { display:grid; grid-template-columns:repeat(auto-fill,minmax(84px,1fr)); gap:8px; }
  .sclocks { display:grid; grid-template-columns:repeat(auto-fill,minmax(76px,1fr)); gap:8px; }
  .sclocks svg { width:32px; height:32px; margin:6px auto 0; fill:none; stroke:currentColor; stroke-width:2; stroke-linecap:round; stroke-linejoin:round; }
  .stile { display:flex; flex-direction:column; align-items:stretch; gap:4px; padding:4px; min-height:44px; border-radius:14px; font-weight:500; }
  .stile img { display:block; width:100%; aspect-ratio:1; object-fit:cover; border-radius:10px; background:#05070a; }
  .sscenes .stile:not(:has(img))::before { content:""; display:block; aspect-ratio:1; border-radius:10px;
    background:radial-gradient(60% 60% at 50% 45%,#ffffff1f,#0000 70%),#05070a; }
  .stile span { font-size:13px; line-height:1.25; text-align:center; overflow-wrap:anywhere; }
  .stile[aria-checked=true] { background:var(--lumio-field); color:var(--lumio-text); font-weight:500; border-color:var(--lumio-accent);
    box-shadow:inset 0 0 0 2px var(--lumio-accent); }
  .spresets { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; }
  .spreset { display:grid; gap:4px; text-align:start; padding:8px; border-radius:16px; min-height:0; font-weight:500; }
  .spreset[aria-pressed=true] { border-color:var(--lumio-accent); box-shadow:inset 0 0 0 1px var(--lumio-accent); }
  .spreset small { color:var(--lumio-text-dim); font-size:13px; }
  .sblocks { list-style:none; margin:0; padding:0; display:flex; flex-direction:column; gap:4px; }
  .sblock { display:grid; grid-template-columns:auto minmax(9em,1fr) minmax(0,8.5em) auto; gap:4px 8px; align-items:center; padding:4px 8px;
    border-radius:14px; background:var(--lumio-field); border:1px solid transparent; }
  .sblock.drag { border-color:var(--lumio-accent); } .sblock.hidden-zone small::after { content:" · ⚠"; }
  .sblock small { display:block; color:var(--lumio-text-dim); font-size:13px; } .sblock .row { min-height:44px; flex-wrap:nowrap; }
  .sblock b,.sblock small { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .sblock .row > span { position:absolute; width:1px; height:1px; overflow:hidden; clip:rect(0 0 0 0); }
  .handle { border:0; background:none; cursor:grab; color:var(--lumio-text-dim); letter-spacing:-.2em; }
  .a11y-move { display:flex; gap:4px; grid-column:2 / -1; grid-row:2; } .a11y-move button { min-width:44px; min-height:40px; padding:0; }
  .sblock select { min-height:44px; padding:4px 8px; }
  .sblock:not(:has(:focus-visible)) .a11y-move { position:absolute; width:1px; height:1px; overflow:hidden; clip:rect(0 0 0 0); }
  .slib { display:grid; grid-template-columns:repeat(auto-fill,minmax(84px,1fr)); gap:8px; }
  .simg { position:relative; } .simg > button:first-child { width:100%; aspect-ratio:16/9; padding:0; overflow:hidden; border-radius:12px; display:grid; }
  .simg img { width:100%; height:100%; object-fit:cover; grid-area:1/1; } .simg small { grid-area:1/1; align-self:end; font-size:12px; padding:2px 6px; }
  .simg.sel > button:first-child { outline:2px solid var(--lumio-accent); }
  .simg-ph { grid-area:1/1; align-self:start; justify-self:center; padding-top:6px; color:var(--lumio-text-dim); }
  .saver .savebar { position:static; }
  .simg > button:last-child { position:absolute; top:4px; right:4px; min-width:32px; min-height:32px; padding:0; border-radius:99px; }
  .swarn { color:var(--warning-color,#ffb547); }
  dialog.smedia { width:min(720px,92vw); max-height:80vh; padding:16px; border:1px solid var(--lumio-line); border-radius:var(--lumio-radius);
    background:var(--lumio-card); color:var(--lumio-text); overflow:auto; } dialog.smedia::backdrop { background:#0009; }
  .smedia h2 { flex:1; font-size:18px; } .smedia .head { flex-wrap:nowrap; }
  .smedia-list { list-style:none; margin:8px 0 0; padding:0; display:grid; grid-template-columns:repeat(auto-fill,minmax(120px,1fr)); gap:8px; }
  .smedia-list button { width:100%; display:grid; gap:4px; padding:6px; text-align:start; font-weight:500; font-size:13px; }
  .smedia-pic { display:grid; place-items:center; aspect-ratio:16/9; border-radius:10px; background:var(--lumio-field); font-size:28px; overflow:hidden; }
  .smedia-pic img { width:100%; height:100%; object-fit:cover; }
  output { min-width:64px; text-align:center; font-weight:500; }
  @container (max-width:1180px) { .saver .sgrid { grid-template-columns:1fr; } .saver .sgrid > div:first-child { max-width:640px; } }
  @container (max-width:520px) { .sblock { grid-template-columns:auto minmax(0,1fr) auto; }
    .sblock select { grid-column:2; grid-row:2; } .a11y-move { grid-row:3; } }
  @container (max-width:899px) { main:not(.only) { max-width:640px; } }
  @container (min-width:900px) { main { grid-template-columns:220px minmax(0,1fr); padding:16px 24px; }
    nav.sections { flex-direction:column; position:sticky; top:8px; } }
  @container (max-width:560px) { .trow { grid-template-columns:1fr; } }
  @container (max-width:400px) { .fields { grid-template-columns:1fr; } }
  @media (prefers-reduced-motion:reduce) { *,*::after { animation:none!important; transition:none!important; } }
`;

class LumioPanelCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode: "open"});
    this.timers = new Map();
    this.pending = new Set();
  }

  setConfig(config) {
    if (!config.device_id) throw new Error("Lumio requires device_id");
    this.config = config;
    globalThis.lumioPaint(this, config.look);
    this.layout = null;
    if (this.currentHass) this.hass = this.currentHass;
  }

  // Thumbnails are blob URLs: free them with the draft that holds them.
  dropSaverDraft() {
    for (const url of this.saverDraft?.thumbs.values() || []) URL.revokeObjectURL(url);
    this.saverDraft = null;
    if (this.saverPhoto) URL.revokeObjectURL(this.saverPhoto.url);
    this.saverPhoto = null;
  }

  connectedCallback() {
    const go = arrival(this.config?.device_id);
    if (!go) return;
    this.section = "layout";
    this.tilePage = go.page;
    this.tileOpen = go.card;
    this.tileSelected = null;
    this.layout = null;
    if (this.currentHass) this.hass = this.currentHass;
  }

  disconnectedCallback() {
    this.arranger?.close();
    this.dropSaverDraft();
    this.clearTimers();
    this.cancelConfirmation?.();
    this.nativeConfirmation = false;
  }

  clearTimers() {
    for (const timer of this.timers.values()) clearTimeout(timer);
    this.timers.clear();
  }

  set hass(hass) {
    this.currentHass = hass;
    if (!this.config) return;
    try {
      this.update(hass);
    } catch (error) {
      console.error("Lumio panel card", error);
      this.layout = null;
      this.shadowRoot.replaceChildren();
      element(this.shadowRoot, "style", styles);
      const main = element(this.shadowRoot, "main");
      main.className = "solo";
      stateBlock(element(main, "section"), {icon: "error", title: this.text("This part cannot be shown", "Không hiển thị được mục này"),
        text: this.text("Reload the page. If it keeps happening, send this code with your feedback.",
          "Tải lại trang. Nếu vẫn lỗi, gửi mã này kèm phản hồi."), code: errorCode(error),
        actions: [{label: this.text("Reload", "Tải lại"), onclick: () => window.location.reload()}]});
    }
  }

  update(hass) {
    const deviceId = this.config.device_id;
    if (this.registry !== hass.entities || this.registryDevice !== deviceId) {
      this.registry = hass.entities;
      this.registryDevice = deviceId;
      this.entries = panelEntities(hass).filter(entry => entry.device_id === deviceId);
    }
    const entries = this.entries.filter(entry => hass.states[entry.entity_id]);
    const previousStates = this.states;
    const previousDevice = this.device;
    this.states = Object.fromEntries(entries.map(entry =>
      [entry.translation_key === "zone_temperature" ? entry.entity_id : entry.translation_key,
        hass.states[entry.entity_id]]));
    this.device = hass.devices?.[deviceId];
    const previousAddon = this.addon;
    this.addon = lumioUpdate(hass);
    this.admin = hass.user?.is_admin === true;
    this.actions = this.states.screen?.attributes.panel_actions || [];
    this.online = this.states.screen ? known(this.states.screen) :
      Object.values(this.states).some(known);
    const layout = JSON.stringify([deviceId, isVi(hass), this.admin, this.actions, hasTileLayout(this.states.layout_style), !!this.addon,
      entries.map(entry => [entry.translation_key, entry.entity_id])]);
    if (layout !== this.layout) {
      this.layout = layout;
      this.build();
    } else if (this.device === previousDevice && this.addon === previousAddon &&
      Object.keys(this.states).every(key => previousStates[key] === this.states[key])) {
      return;
    }
    this.refresh();
    if (this.diagnostics) this.diagnostics.hass = hass;
  }

  refresh() {
    for (const update of this.bindings) update();
  }

  text(en, vi) { return isVi(this.currentHass) ? vi : en; }

  group(parent, name, collapsible = false) {
    const group = element(parent, collapsible ? "details" : "section");
    group.className = "group";
    element(group, collapsible ? "summary" : "h3", name);
    return group;
  }

  build() {
    this.clearTimers();
    this.cancelConfirmation?.();
    this.pending = new Set();
    this.bindings = [];
    this.diagnostics = null;
    const root = this.shadowRoot;
    root.replaceChildren();
    element(root, "style", styles);
    const main = element(root, "main");
    const t = this.text.bind(this);
    // Registry loaded but nothing registered for this panel: its entry did not load (BUG-1207-146).
    if (!this.entries.length && Object.keys(this.currentHass.entities || {}).length) {
      main.className = "solo";
      const admin = this.admin;
      stateBlock(element(main, "section"), {icon: "offline", title: t("This panel is not ready", "Màn Lumio này chưa sẵn sàng"),
        text: admin ? t("Home Assistant has not loaded this panel. Open the integration to see why, or reload it.",
          "Home Assistant chưa tải màn này. Mở tích hợp để xem lý do hoặc tải lại.") :
          t("Ask your Home Assistant administrator to check the Lumio integration.", "Nhờ quản trị viên Home Assistant kiểm tra tích hợp Lumio."),
        actions: [...admin ? [{label: t("Open integration", "Mở tích hợp"), href: integrationPath, primary: true}] : [],
          {label: t("Retry", "Thử lại"), onclick: () => window.location.reload()}]});
      return;
    }
    if (!Object.keys(this.states).length) {
      const left = element(main, "div");
      const right = element(main, "div");
      left.className = right.className = "column";
      const status = element(left, "p", t("Connecting…", "Đang kết nối…"));
      status.setAttribute("role", "status");
      for (let i = 0; i < 5; i++) element(i < 2 ? left : right, "div").className = "skeleton";
      return;
    }
    // One part of this card on the page of a panel (lumio-screen.js), without the tabs around it.
    const alone = {saver_preview: parent => this.saverNow(parent), screensaver: parent => this.saver(parent),
      layout: parent => this.tileLayout(parent), feedback: parent => this.feedback(parent)}[this.config.only];
    if (alone) {
      main.className = "only";
      const pane = element(main, "div");
      pane.className = "pane";
      this.error = element(main, "p");
      this.error.className = "error";
      this.error.setAttribute("role", "status");
      alone(pane);
      return;
    }
    // Sections mirror Settings on the panel; only the selected one is shown.
    const nav = element(main, "nav");
    nav.className = "sections";
    nav.setAttribute("aria-label", t("Panel settings", "Cài đặt của màn"));
    const content = element(main, "div");
    content.className = "column";
    const sections = [
      ["status", t("Status", "Trạng thái"), parent => this.status(parent)],
      ["appearance", t("Appearance", "Giao diện"), parent => this.appearance(parent)],
      ["screensaver", t("Screensaver", "Màn chờ"), parent => this.saver(parent)],
      ["layout", t("Layout", "Bố cục"), parent => { this.tileLayout(parent); this.panelLayout(parent); }],
      ["connection", t("Connection", "Kết nối"), parent => this.wifi(parent)],
      ["administration", t("Administration", "Quản trị"), parent => this.administration(parent)],
      ["advanced", t("Advanced", "Nâng cao"), parent => this.advanced(parent)],
      ["feedback", t("Feedback", "Phản hồi"), parent => this.feedback(parent)],
    ];
    const tabs = [];
    const select = key => {
      this.section = key;
      for (const [id, tab, pane] of tabs) {
        pane.hidden = id !== key;
        if (id === key) tab.setAttribute("aria-current", "page");
        else tab.removeAttribute("aria-current");
      }
    };
    for (const [key, name, draw] of sections) {
      const pane = element(content, "div");
      pane.className = "pane";
      draw(pane);
      if (!pane.childElementCount) { pane.remove(); continue; }
      const tab = element(nav, "button", name);
      tab.type = "button";
      tab.dataset.section = key;
      tab.onclick = () => select(key);
      tabs.push([key, tab, pane]);
    }
    select(tabs.some(([id]) => id === this.section) ? this.section : tabs[0]?.[0]);
    this.error = element(content, "p");
    this.error.className = "error";
    this.error.setAttribute("role", "status");
    // PLAN-047: author credit (Apache-2.0 NOTICE). Plain text: the dashboard script
    // carries no external URLs; the device page links to the author's site.
    element(content, "p", "Lumio Panel © 2026 Felix Nguyễn · felixnguyen.tech").className = "hint";
  }

  confirmAction(message, proceed) {
    this.cancelConfirmation?.();
    // Lovelace handles confirmation before emitting ll-custom for fire-dom-event.
    // Cards can also be hosted outside a Lovelace action handler (e.g. a preview).
    const fallback = () => { if (window.confirm(message)) proceed(); };
    if (!window.loadCardHelpers) { fallback(); return; }
    const requestAction = (options, onReply, onUnsupported) => {
      const request = ++nextActionRequest;
      let timeout;
      const reply = event => {
        if (event.detail?.lumio_request !== request) return;
        this.cancelConfirmation();
        onReply();
      };
      this.cancelConfirmation = () => {
        clearTimeout(timeout);
        window.removeEventListener("ll-custom", reply);
        this.cancelConfirmation = null;
      };
      window.addEventListener("ll-custom", reply);
      if (onUnsupported) timeout = setTimeout(() => {
        this.cancelConfirmation();
        onUnsupported();
      }, 250);
      const tap_action = {action: "fire-dom-event", lumio_request: request, ...options};
      this.dispatchEvent(new CustomEvent("hass-action", {
        bubbles: true, composed: true, detail: {action: "tap", config: {tap_action}},
      }));
    };
    const ask = () => requestAction({confirmation: {text: message}}, proceed);
    if (this.nativeConfirmation) ask();
    else requestAction({}, () => { this.nativeConfirmation = true; ask(); }, fallback);
  }

  // All controls use the latest HA state. Coupled settings share one pending action.
  bindControl(control, {action, valid = () => true, admin = false, confirm, group, delay = 0}) {
    const pending = this.pending;
    const key = group || control;
    const allowed = () => this.online && (!admin || this.admin) && valid() && !pending.has(key);
    this.bindings.push(() => { control.disabled = !allowed(); });
    const run = async () => {
      if (!control.isConnected || !allowed()) return;
      pending.add(key);
      this.error.textContent = "";
      this.error.classList.remove("stale");
      this.refresh();
      try {
        await action();
      } catch (err) {
        if (!control.isConnected) return;
        if (["stale_revision", "saver_stale"].includes(err?.translation_key)) this.staleBanner(err.translation_key);
        else this.error.textContent = err?.message || this.text("Action failed", "Thao tác thất bại");
      } finally {
        pending.delete(key);
        if (control.isConnected) this.refresh();
      }
    };
    const invoke = () => {
      if (!confirm) return run();
      if (!allowed()) return;
      const question = () => typeof confirm === "function" ? confirm() : confirm;
      const message = question();
      this.confirmAction(message, () => {
        if (control.isConnected && question() === message) run();
      });
    };
    if (control.tagName === "BUTTON") control.onclick = invoke;
    else control.onchange = () => {
      if (!delay) { invoke(); return; }
      clearTimeout(this.timers.get(control));
      this.timers.set(control, setTimeout(() => { this.timers.delete(control); invoke(); }, delay));
    };
  }

  button(parent, label, options) {
    const button = element(parent, "button", label);
    button.type = "button";
    this.bindControl(button, options);
    return button;
  }

  // The panel changed its layout after this card drew it (C-001 revision): edits must restart from the new one.
  staleBanner(key) {
    this.error.replaceChildren();
    this.error.classList.add("stale");
    element(this.error, "span", key === "saver_stale" ?
      this.text("The screensaver changed on the panel meanwhile. Reload to edit the latest version; unsaved changes here are dropped.",
        "Màn chờ vừa được đổi ngay trên màn. Tải lại để sửa trên bản mới nhất; thay đổi chưa lưu ở đây sẽ bị bỏ.") :
      this.text("The panel layout changed meanwhile. Reload to edit the latest version; unsaved changes here are dropped.",
        "Bố cục trên màn vừa đổi. Tải lại để sửa trên bản mới nhất; thay đổi chưa lưu ở đây sẽ bị bỏ."));
    const reload = element(this.error, "button", this.text("Reload", "Tải lại"));
    reload.type = "button";
    reload.onclick = () => { this.tileDraft = null; this.dropSaverDraft(); this.build(); this.refresh(); };
    reload.focus({preventScroll: true});
  }

  panelAction(service, fields) {
    return this.currentHass.callService(domain, service, {device_id: this.config.device_id, ...fields});
  }

  entityAction(key, service, fields = {}) {
    const id = this.states[key].entity_id;
    return this.currentHass.callService(id.split(".")[0], service, {entity_id: id, ...fields});
  }

  status(parent) {
    const t = this.text.bind(this);
    const group = this.group(parent, t("Status", "Trạng thái"));
    const head = element(group, "div");
    head.className = "head";
    const title = element(head, "h2");
    const chip = element(head, "span");
    chip.className = "chip";
    const offline = stateBlock(group, {icon: "offline", title: t("The panel is offline", "Màn Lumio đang mất kết nối"),
      text: t("Check that the panel has power and is on the same Wi-Fi as Home Assistant. Settings below are read-only until it is back.",
        "Kiểm tra màn còn nguồn và cùng mạng Wi-Fi với Home Assistant. Phần cài đặt bên dưới chỉ xem được cho tới khi màn kết nối lại."),
      actions: [{label: t("Retry", "Thử lại"), onclick: () => window.location.reload()}]});
    const seen = element(offline, "small");
    offline.insertBefore(seen, offline.querySelector(".actions"));
    this.bindings.push(() => {
      // Last seen: when the screen entity went unavailable.
      const since = !this.online && Date.parse(this.states.screen?.last_changed);
      seen.textContent = since ? t("Last seen ", "Lần cuối thấy ") + new Date(since).toLocaleString(this.currentHass.locale?.language || "vi",
        {dateStyle: "medium", timeStyle: "short"}) : "";
    });
    const metrics = element(group, "dl");
    metrics.className = "metrics";
    const metric = (name, value) => {
      const item = element(metrics, "div");
      element(item, "dt", name);
      const dd = element(item, "dd");
      this.bindings.push(() => { dd.textContent = value() ?? "—"; });
    };
    metric(t("App version", "Phiên bản app"), () => this.states.app?.attributes.installed_version || this.device?.sw_version);
    if (this.states.wifi_ssid) metric("WiFi", () => known(this.states.wifi_ssid) && this.states.wifi_ssid.state || "—");
    if (this.states.backlight) metric(t("Brightness", "Độ sáng"), () => this.brightness());
    if (this.states.kiosk_locked) metric(t("App lock", "Khóa ứng dụng"), () => binary(this.states.kiosk_locked) ?
      (this.states.kiosk_locked.state === "on" ? t("Locked", "Khóa") : t("Temporary exit", "Thoát tạm")) : "—");
    this.bindings.push(() => {
      title.textContent = panelNames?.(this.currentHass).get(this.device?.id) || panelName(this.device);
      offline.hidden = !!this.online;
      chip.classList.toggle("offline", !this.online);
      const transport = this.states.screen?.attributes.link_transport;
      const connection = this.online ? t("Connected", "Đã kết nối") : t("Offline", "Mất kết nối");
      chip.textContent = [connection, ["tls", "app_encryption"].includes(transport) ? t("encrypted", "đã mã hóa") : ""].filter(Boolean).join(" · ");
    });
    for (const key of ["app", "core"]) {
      if (!this.states[key]) continue;
      const row = element(group, "div");
      row.className = "row";
      const info = element(row, "span");
      if (this.admin) {
        const label = t("Update", "Cập nhật");
        this.button(row, label, {admin: true, confirm: () => label + " " + key + "?",
          valid: () => this.states[key].state === "on" && !this.states[key].attributes.in_progress,
          action: () => this.entityAction(key, "install")});
      }
      this.bindings.push(() => {
        row.hidden = this.states[key].state !== "on";
        info.textContent = [key === "app" ? "App" : "Core", this.states[key].attributes.latest_version,
          t("available", "có bản mới")].join(" ");
      });
    }
  }

  brightness() {
    const light = this.states.backlight;
    if (!known(light)) return null;
    if (light.state === "off") return "0%";
    return Number.isFinite(light.attributes.brightness) ? Math.round(light.attributes.brightness * 100 / 255) + "%" : null;
  }

  appearance(parent) {
    const t = this.text.bind(this);
    const settings = [
      ["theme", t("Theme", "Chủ đề")], ["layout", t("Layout", "Bố cục")],
      ["backlight", t("Brightness", "Độ sáng")], ["volume", t("Volume", "Âm lượng")],
      ["screensaver", t("Screensaver", "Màn chờ")], ["sfx", t("Sound effects", "Hiệu ứng âm thanh")],
      ["screensaver_theme", t("Screensaver theme", "Chủ đề màn chờ")],
      ["screensaver_delay", t("Idle time", "Thời gian chờ")],
    ].filter(([key]) => this.states[key]);
    const box = this.group(parent, t("Appearance", "Giao diện"));
    // BUG-1207-142: the Lumio look is for Lumio dashboards only; this switch never touches HA's own theme settings.
    if (this.lookOn === undefined) {
      this.lookOn = null;
      lumioLook(this.currentHass).then(on => { this.lookOn = on; this.refresh(); });
    }
    this.toggle(box, t("Lumio look on Lumio dashboards", "Giao diện Lumio cho dashboard Lumio"), () => this.lookOn, {
      valid: () => this.lookOn !== null,
      action: async () => {
        const on = !this.lookOn;
        await this.currentHass.callWS({type: "frontend/set_user_data", key: LOOK_KEY, value: {theme: on ? "lumio" : "ha"}});
        this.lookOn = on;
        // Regenerate the strategy dashboard so the views pick the choice up.
        this.dispatchEvent(new Event("ll-rebuild", {bubbles: true, composed: true}));
      },
    });
    element(box, "p", t("Only applies to the Lumio dashboard for your user; the rest of Home Assistant keeps its own theme. Off: Lumio dashboards follow your Home Assistant theme.",
      "Chỉ áp dụng cho dashboard Lumio của tài khoản bạn; phần khác của Home Assistant giữ theme riêng. Tắt: dashboard Lumio theo theme của Home Assistant.")).className = "hint";
    if (!settings.length) return;
    const grid = element(box, "div");
    grid.className = "fields";
    for (const [key, label] of settings) {
      const field = element(grid, "div");
      field.className = "field";
      const valid = () => known(this.states[key]) &&
        (key !== "screensaver_theme" || this.states.screensaver?.state === "on");
      if (["screensaver", "sfx"].includes(key)) {
        this.toggle(field, label, () => this.states[key].state === "on", {
          valid, action: () => this.entityAction(key, this.states[key].state === "on" ? "turn_off" : "turn_on")
        });
      } else if (["layout", "theme", "screensaver_theme"].includes(key)) {
        this.optionField(field, key, label, valid);
      } else {
        this.slider(field, key, label, valid);
      }
    }
  }

  optionField(parent, key, label, valid) {
    const wrapper = element(parent, "label", label);
    wrapper.className = "field";
    const select = element(wrapper, "select");
    let previous = "";
    this.bindControl(select, {valid, action: () => this.entityAction(key, "select_option", {option: select.value})});
    this.bindings.push(() => {
      const state = this.states[key];
      const options = state.attributes.options || [];
      if (previous !== JSON.stringify(options)) {
        previous = JSON.stringify(options);
        select.replaceChildren(...options.map(value =>
          new Option(this.currentHass.formatEntityState?.(state, value) ?? value, value)));
      }
      if (!this.pending.has(select)) select.value = state.state;
    });
  }

  panelLayout(parent) {
    const t = this.text.bind(this);
    const fields = [["layout_style", t("Style", "Kiểu bố cục")],
      ["layout_density", t("Density", "Mật độ")], ["default_page", t("Default page", "Trang mặc định")]]
      .filter(([key]) => this.states[key]);
    if (!fields.length) return;
    const group = this.group(parent, t("Panel layout", "Bố cục trên màn"), true);
    const grid = element(group, "div");
    grid.className = "fields";
    for (const [key, label] of fields) this.optionField(grid, key, label, () => known(this.states[key]));
    if (!this.admin || !this.states.layout_style) return;

    const list = element(group, "div");
    const labels = {weather: t("Weather", "Thời tiết"), clock: t("Clock", "Đồng hồ"),
      rooms: t("Rooms", "Phòng"), scenes: t("Scenes", "Ngữ cảnh"), favorites: t("Favorites", "Yêu thích"),
      camera: "Camera", energy: t("Energy", "Năng lượng")};
    const attrs = () => this.states.layout_style.attributes;
    const rows = new Map();
    const edit = (id, offset) => {
      const {revision, blocks} = attrs();
      const ordered = [...blocks].sort((a, b) => a.order - b.order);
      const index = ordered.findIndex(block => block.id === id);
      if (offset) {
        const [block] = ordered.splice(index, 1);
        ordered.splice(index + offset, 0, block);
      } else {
        ordered[index] = {...ordered[index], visible: !ordered[index].visible};
      }
      return this.panelAction("set_layout", {layout: {revision,
        blocks: ordered.map((block, order) => ({...block, order}))}});
    };
    for (const [id, name] of Object.entries(labels)) {
      const row = element(list, "div");
      row.className = "row";
      rows.set(id, row);
      element(row, "span", name);
      const actions = element(row, "div");
      actions.className = "actions";
      const current = () => attrs().blocks?.find(block => block.id === id);
      const enabled = () => known(this.states.layout_style) && Number.isSafeInteger(attrs().revision) && !!current();
      for (const offset of [-1, 1]) {
        const button = this.button(actions, offset < 0 ? "↑" : "↓", {admin: true, group: list,
          valid: () => enabled() && current().order + offset >= 0 && current().order + offset < attrs().blocks.length,
          action: () => edit(id, offset)});
        button.setAttribute("aria-label", offset < 0 ? t("Move " + name + " up", "Đưa " + name + " lên") :
          t("Move " + name + " down", "Đưa " + name + " xuống"));
      }
      const toggle = this.button(actions, "", {admin: true, group: list, valid: enabled, action: () => edit(id, 0)});
      toggle.setAttribute("role", "switch");
      toggle.setAttribute("aria-label", t("Show " + name, "Hiện " + name));
      this.bindings.push(() => {
        const block = current();
        row.hidden = !block;
        toggle.setAttribute("aria-checked", String(block?.visible === true));
        toggle.textContent = block?.visible ? t("Shown", "Hiện") : t("Hidden", "Ẩn");
      });
    }
    this.bindings.push(() => {
      for (const block of [...(attrs().blocks || [])].sort((a, b) => a.order - b.order)) {
        const row = rows.get(block.id);
        const at = list.children[block.order];
        if (row && at !== row) list.insertBefore(row, at || null);
      }
    });
  }

  slider(field, key, label, valid) {
    const wrapper = element(field, "label");
    wrapper.className = "field";
    const caption = element(wrapper, "span");
    const input = element(wrapper, "input");
    input.type = "range";
    input.setAttribute("aria-label", label);
    const unit = key === "screensaver_delay" ? " s" : "%";
    const display = () => { caption.textContent = label + " · " + input.value + unit; };
    let editing = false;
    input.oninput = () => { editing = true; display(); };
    this.bindControl(input, {valid, delay: 250, action: () => {
      const value = Number(input.value);
      editing = false;
      if (key !== "backlight") return this.entityAction(key, "set_value", {value});
      return value ? this.entityAction(key, "turn_on", {brightness_pct: value}) : this.entityAction(key, "turn_off");
    }});
    this.bindings.push(() => {
      const state = this.states[key];
      input.min = state.attributes.min ?? 0;
      input.max = state.attributes.max ?? 100;
      input.step = state.attributes.step ?? 1;
      const value = key === "backlight" ? parseInt(this.brightness(), 10) : Number(state.state);
      if (!editing && !this.pending.has(input)) {
        if (Number.isFinite(value)) input.value = value;
        if (known(state) && Number.isFinite(value)) display();
        else caption.textContent = label + " · —";
      }
      if (!valid()) editing = false;
    });
  }

  toggle(parent, label, checked, options) {
    const row = element(parent, "div");
    row.className = "row";
    element(row, "span", label);
    const control = this.button(row, "", options);
    control.setAttribute("role", "switch");
    control.setAttribute("aria-label", label);
    this.bindings.push(() => {
      const value = checked();
      control.setAttribute("aria-checked", String(value === true));
      control.textContent = value == null ? "—" : value ? this.text("On", "Bật") : this.text("Off", "Tắt");
    });
    return row;
  }

  optionsLink(parent, label, confirmation) {
    const link = element(parent, "a", label);
    link.href = integrationPath;
    link.onclick = event => {
      event.preventDefault();
      if (this.online) this.confirmAction(confirmation, () => {
        if (link.isConnected && this.admin && this.online) window.location.assign(link.href);
      });
    };
    this.bindings.push(() => { link.hidden = !this.online; });
  }

  wifi(parent) {
    const t = this.text.bind(this);
    if (!this.states.wifi_ssid && !this.actions.includes("set_wifi")) return;
    const group = this.group(parent, "WiFi");
    const row = element(group, "div");
    row.className = "row";
    const status = element(row, "span");
    this.bindings.push(() => {
      const ssid = this.states.wifi_ssid;
      const phase = this.states.screen?.attributes.wifi_status;
      status.textContent = [known(ssid) ? ssid.state : "—", phase === "pending" ?
        t("Waiting for confirmation on the panel…", "Đang chờ xác nhận trên màn…") :
        phase === "wifi_reverted" ? t("Reverted to previous WiFi", "Đã quay về WiFi cũ") : ""].filter(Boolean).join(" · ");
    });
    if (this.admin && this.actions.includes("set_wifi")) {
      this.optionsLink(row, t("Change panel WiFi", "Đổi WiFi cho màn"),
        t("The panel will ask for confirmation for 30 seconds. Stay near the panel.",
          "Màn sẽ hiện hộp thoại xác nhận trong 30 giây. Hãy đứng gần màn."));
      element(group, "p", t("Enter the password in integration options. HA does not store it.",
        "Nhập mật khẩu trong tùy chọn tích hợp. HA không lưu mật khẩu.")).className = "hint";
    }
  }

  administration(parent) {
    const t = this.text.bind(this);
    const state = this.states;
    if (!state.settings_visible && !this.admin) return;
    const group = this.group(parent, t("Administration", "Quản trị"));
    if (state.settings_visible) this.settingsLock(group);
    if (!this.admin) return;
    if (state.kiosk_locked) {
      const row = element(group, "div");
      row.className = "row";
      const label = element(row, "label", t("Kiosk exit (minutes) ", "Thoát kiosk (phút) "));
      const minutes = element(label, "input");
      Object.assign(minutes, {type: "number", min: "1", max: "60", value: "10"});
      minutes.style.width = "5em";
      const locked = () => this.states.kiosk_locked.state === "on";
      const title = () => locked() ? t("Exit kiosk temporarily", "Thoát kiosk tạm thời") : t("Lock kiosk now", "Khóa kiosk ngay");
      const button = this.button(row, "", {admin: true, valid: () => binary(this.states.kiosk_locked),
        confirm: () => title() + "?", action: () => {
          if (locked() && (!minutes.reportValidity() || !minutes.value)) return;
          return this.panelAction("set_kiosk", locked() ? {enabled: false, minutes: Number(minutes.value)} : {enabled: true});
        }});
      this.bindings.push(() => { button.textContent = title(); label.hidden = !locked(); minutes.disabled = !this.online; });
    }
    const row = element(group, "div");
    row.className = "actions";
    if (state.pin_set) {
      const chip = element(row, "span");
      this.bindings.push(() => {
        chip.textContent = !binary(this.states.pin_set) ? "PIN · —" :
          this.states.pin_set.state === "on" ? t("PIN set", "Đã đặt PIN") : t("PIN not set", "Chưa đặt PIN");
      });
    }
    if (this.actions.includes("set_pin")) this.optionsLink(row, t("Set PIN", "Đặt PIN"), t("Open PIN settings?", "Mở biểu mẫu đặt PIN?"));
    if (state.pin_reset_pending) {
      this.button(row, t("Reset PIN", "Đặt lại PIN"), {admin: true,
        valid: () => this.states.pin_reset_pending.state === "off",
        confirm: t("Require a new PIN next time Settings opens?", "Yêu cầu đặt PIN mới ở lần mở Cài đặt kế tiếp?"),
        action: () => this.panelAction("reset_pin", {})});
    }
    if (!row.childElementCount) row.remove();
    this.addonVersion(group);
  }

  // PLAN-070 U2: integration version, "Update now" (update.install) and the auto-update blueprint. Admins only.
  addonVersion(group) {
    const t = this.text.bind(this);
    const box = element(group, "div");
    box.className = "addon";
    const line = element(box, "p");
    line.setAttribute("role", "status");
    const link = (parent, label, path) => {
      const a = element(parent, "a", label);
      a.href = path;
      a.onclick = event => navigate(event, path);
      return a;
    };
    if (!this.addon) {
      line.textContent = t("Integration version: installed from a ZIP file, so Home Assistant does not report updates.",
        "Bản tiện ích: cài bằng tệp ZIP nên Home Assistant không báo cập nhật.");
      element(box, "p", t("Reinstall Lumio Panel from the Marketplace (HACS) to see new versions in Settings › Updates and to update automatically.",
        "Cài lại Lumio Panel qua Marketplace (HACS) để thấy bản mới ở Cài đặt › Cập nhật và cập nhật tự động.")).className = "hint";
      return;
    }
    const progress = element(box, "progress");
    progress.max = 100;
    const row = element(box, "div");
    row.className = "actions";
    const install = element(row, "button", t("Update now", "Cập nhật ngay"));
    install.type = "button";
    link(row, t("Auto-update (blueprint)", "Tự cập nhật (blueprint)"), "/config/blueprint/dashboard");
    const restart = element(box, "p");
    restart.className = "hint";
    element(restart, "span", t("Installed. Restart Home Assistant to use the new version. ", "Đã cài. Khởi động lại Home Assistant để dùng bản mới. "));
    link(restart, t("Restart…", "Khởi động lại…"), "/config/system");
    let busy = false;
    const draw = () => {
      const a = this.addon?.attributes || {}, state = this.addon?.state;
      const running = a.in_progress === true || typeof a.in_progress === "number";
      const percent = typeof a.update_percentage === "number" ? a.update_percentage : typeof a.in_progress === "number" ? a.in_progress : null;
      const now = a.installed_version || "—";
      // HA turns the entity off for a skipped version; it can still be installed.
      const skipped = state === "off" && a.skipped_version && a.skipped_version === a.latest_version && a.latest_version !== a.installed_version;
      const available = state === "on" || skipped;
      line.textContent = t("Integration version: ", "Bản tiện ích: ") + now + " · " + (
        !["on", "off"].includes(state) ? "—" :
        running ? t("installing ", "đang cài ") + (a.latest_version || "") + (percent === null ? "…" : ` · ${Math.round(percent)}%`) :
        available ? t("version ", "có bản ") + a.latest_version + (skipped ? t(" available (skipped)", " (đã bỏ qua)") : t(" available", "")) :
        t("up to date", "đã mới nhất"));
      progress.hidden = !running;
      if (percent === null) progress.removeAttribute("value"); else progress.value = percent;
      install.hidden = !available && !running;
      install.disabled = busy || running || !available;
      restart.hidden = !this.addonInstalled;
    };
    this.bindings.push(draw);
    install.onclick = () => {
      const target = this.addon?.attributes?.latest_version;
      this.confirmAction(t(`Install Lumio Panel ${target}? Home Assistant then needs a restart.`,
        `Cài Lumio Panel ${target}? Sau đó cần khởi động lại Home Assistant.`), async () => {
        if (!install.isConnected || busy || install.disabled) return;
        busy = true;
        this.error.textContent = "";
        draw();
        try {
          await this.currentHass.callService("update", "install", {}, {entity_id: this.addon.entity_id});
          this.addonInstalled = true;
        } catch (err) {
          this.error.textContent = err?.message || t("Action failed", "Thao tác thất bại");
        } finally {
          busy = false;
          if (install.isConnected) draw();
        }
      });
    };
  }

  settingsLock(group) {
    const t = this.text.bind(this);
    const label = t("Lock panel Settings", "Khóa Cài đặt trên màn");
    const block = element(group, "div");
    block.className = "lock";
    const locked = () => binary(this.states.settings_visible) ? this.states.settings_visible.state === "off" : null;
    const escape = () => binary(this.states.settings_escape) ? this.states.settings_escape.state === "on" : null;
    const hasEscape = !!this.states.settings_escape;
    // A hidden/disabled gesture sensor is not evidence of a legacy panel.
    // Omitting escape on a capable panel would reset it to the service default.
    const supportsEscape = () => hasEscape || this.states.screen?.attributes.settings_escape_supported;
    const valid = () => locked() !== null &&
      (escape() !== null || (known(this.states.screen) && !supportsEscape()));
    if (!this.admin) {
      const status = element(block, "p");
      this.bindings.push(() => {
        status.textContent = label + " · " + (locked() === null ? "—" : locked() ? t("Locked", "Đã khóa") : t("Unlocked", "Đã mở khóa"));
      });
      return;
    }
    this.toggle(block, label, locked, {admin: true, valid, group: block,
      confirm: () => locked() ? t("Show Settings on the panel?", "Hiện Cài đặt trên màn?") :
        t("Lock Settings on the panel?", "Khóa Cài đặt trên màn?"),
      action: () => this.panelAction("set_settings_visible", hasEscape ?
        {visible: locked(), escape: escape()} : {visible: locked()})});
    if (hasEscape) {
      this.toggle(block, t("Allow emergency access by holding the logo + PIN", "Cho phép mở khẩn cấp bằng giữ logo + PIN"),
        escape, {admin: true, valid, group: block, confirm: () => escape() ?
          t("Disable emergency access on the panel?", "Tắt mở khẩn cấp trên màn?") :
          t("Allow emergency access on the panel?", "Cho phép mở khẩn cấp trên màn?"),
        action: () => this.panelAction("set_settings_visible", {visible: !locked(), escape: !escape()})});
    }
    const hint = element(block, "p", t("Hold the logo for 5 seconds, then enter the PIN.",
      "Giữ logo 5 giây rồi nhập PIN để mở Cài đặt."));
    hint.className = "hint";
    this.bindings.push(() => { hint.hidden = !locked() || (supportsEscape() && !escape()); });
  }

  advanced(parent) {
    const t = this.text.bind(this);
    const group = this.group(parent, t("Advanced", "Nâng cao"), true);
    const row = element(group, "div");
    row.className = "actions";
    for (const [key, label] of [["restart_app", t("Restart app", "Khởi động lại ứng dụng")],
      ["reboot", t("Reboot device", "Khởi động lại thiết bị")]]) {
      if (this.admin && this.states[key]) this.button(row, label, {
        admin: true, confirm: label + "?", valid: () => this.states[key].state !== "unavailable",
        action: () => this.entityAction(key, "press")}).className = "danger";
    }
    if (this.states.notify || this.actions.includes("speak")) {
      const form = element(group, "div");
      form.className = "actions";
      const input = element(form, "input");
      input.maxLength = 500;
      input.placeholder = t("Test message", "Nội dung thử");
      input.setAttribute("aria-label", input.placeholder);
      input.oninput = () => this.refresh();
      this.bindings.push(() => { input.disabled = !this.online; });
      if (this.states.notify) this.button(form, t("Send notification", "Gửi thông báo thử"), {
        valid: () => this.states.notify.state !== "unavailable" && !!input.value.trim(),
        action: () => this.entityAction("notify", "send_message", {message: input.value})});
      if (this.actions.includes("speak")) this.button(form, t("Speak", "Đọc thử"), {
        valid: () => !!input.value.trim(), action: () => this.panelAction("speak", {message: input.value})});
    }
    const link = element(group, "a", t("Device diagnostics", "Chẩn đoán thiết bị"));
    link.href = "/config/devices/device/" + encodeURIComponent(this.config.device_id);
    const config = this.config.diagnostics;
    if (config && window.loadCardHelpers) {
      group.ontoggle = async () => {
        if (!group.open || this.diagnostics) return;
        try {
          const helpers = await window.loadCardHelpers();
          if (!group.isConnected || this.diagnostics) return;
          this.diagnostics = helpers.createCardElement(config);
          this.diagnostics.hass = this.currentHass;
          group.append(this.diagnostics);
        } catch {
          // The device diagnostics link remains available if native cards fail to load.
        }
      };
    }
  }

  // PLAN-048: the user's own report to the Lumio author (lumio_panel.send_feedback).
  feedback(parent) {
    if (!this.admin) return;
    const t = this.text.bind(this);
    const group = this.group(parent, t("Feedback", "Phản hồi"));
    const hint = element(group, "p", t(
      "Tell the Lumio author what to fix or improve. Only what you write, the app and HA versions and, if ticked, " +
      "logs with IP addresses, Wi-Fi names, tokens, URLs and entity IDs removed are sent. Please leave out personal details.",
      "Gửi tác giả Lumio điều cần sửa hoặc góp ý. Chỉ gửi nội dung bạn viết, phiên bản app và HA, và nếu tick thì log " +
      "đã xóa địa chỉ IP, tên Wi-Fi, token, URL và entity ID. Đừng ghi thông tin cá nhân."));
    hint.className = "hint";
    const row = element(group, "div");
    row.className = "row";
    const kindLabel = element(row, "label", t("Kind ", "Loại "));
    const kind = element(kindLabel, "select");
    for (const [value, en, vi] of [["bug", "Bug", "Lỗi"], ["idea", "Idea", "Ý tưởng"], ["rating", "Rating", "Đánh giá"]]) {
      element(kind, "option", t(en, vi)).value = value;
    }
    const text = element(group, "textarea");
    text.maxLength = 2000;
    text.placeholder = t("What happened, or what would help?", "Chuyện gì đã xảy ra, hoặc điều gì sẽ giúp ích?");
    text.setAttribute("aria-label", t("Feedback", "Nội dung phản hồi"));
    text.oninput = () => this.refresh();
    const logsLabel = element(group, "label");
    logsLabel.className = "row";
    const logs = element(logsLabel, "input");
    logs.type = "checkbox";
    element(logsLabel, "span", t("Attach filtered logs", "Kèm log đã lọc"));
    const actions = element(group, "div");
    actions.className = "actions";
    const status = element(group, "p");
    status.setAttribute("role", "status");
    this.button(actions, t("Send", "Gửi"), {admin: true, valid: () => !!text.value.trim(), action: async () => {
      status.textContent = "";
      const result = await this.currentHass.callService(domain, "send_feedback", {device_id: this.config.device_id,
        text: text.value, kind: kind.value, include_logs: logs.checked}, undefined, true, true);
      text.value = "";
      status.textContent = result?.response?.sent ? t("Sent. Thank you!", "Đã gửi. Cảm ơn bạn!") :
        t("The author's server could not be reached; the report waits in the outbox and is retried later.",
          "Chưa tới được máy chủ của tác giả; báo cáo nằm trong hộp thư đi và sẽ gửi lại sau.");
    }});
    // Channel C: save queued reports to send by hand (email/Zalo) if the server stays out of reach.
    const download = element(actions, "button", t("Download unsent reports", "Tải báo cáo chưa gửi"));
    download.type = "button";
    download.onclick = async () => {
      const {files} = await this.currentHass.callWS({type: domain + "/feedback_export"});
      if (!files.length) { status.textContent = t("No unsent reports.", "Không có báo cáo chưa gửi."); return; }
      const link = document.createElement("a");
      link.href = URL.createObjectURL(new Blob([JSON.stringify(files, null, 2)], {type: "application/json"}));
      link.download = "lumio-feedback-outbox.json";
      link.click();
      URL.revokeObjectURL(link.href);
    };
  }

  // PLAN-052 S09: "Screensaver" section (C-019). Hidden when the panel lacks the saver_config cap (no preset entity).
  saver(parent) {
    const t = this.text.bind(this);
    const live = () => this.states.screensaver_preset;
    const config = () => {
      const state = live();
      const a = state?.attributes;
      return known(state) && a?.background && Array.isArray(a.blocks) ? {preset: state.state, ...a} : null;
    };
    if (!config()) return;
    const hass = () => this.currentHass;
    const draft = this.saverDraft ||= {base: null, preset: null, edited: false, cfg: null, tab: "preset", thumbs: new Map()};
    const current = () => draft.cfg || config();
    const editable = () => this.admin && this.online;
    const names = {
      clock: t("Clock", "Đồng hồ"), date: t("Date", "Ngày"), lunar: t("Lunar date", "Âm lịch"), weather: t("Weather", "Thời tiết"),
      aqi: t("Air quality (AQI)", "Không khí (AQI)"), indoor: t("Indoor", "Trong nhà"), activity: t("Activity", "Hoạt động"),
      notices: t("Notices", "Thông báo"), sensors: t("Sensors", "Cảm biến"),
    };
    const presetNames = {
      scene: [t("Glass & metal", "Kính & kim loại"), t("3D scene, time on top", "Khối 3D, giờ trên phút")],
      classic: [t("Classic", "Cổ điển"), t("Time left, info right", "Giờ trái, thông tin phải")],
      photo: [t("Photos", "Ảnh"), t("Album, text in the bottom bar", "Album, chữ ở dải dưới")],
      minimal: [t("Minimal", "Tối giản"), t("Only the clock, centred", "Chỉ đồng hồ ở giữa")],
      dashboard: [t("Dashboard", "Bảng tin"), t("Sensors and notices", "Cảm biến và thông báo")],
    };
    const zoneNames = {main: t("Main", "Vùng chính"), side: t("Side", "Cột phải"), bar: t("Bottom bar", "Dải dưới")};
    const nightNames = {clock: t("Amber clock only", "Chỉ đồng hồ hổ phách"), dim: t("Keep layout, darker", "Giữ bố cục, tối hơn")};
    // Every edit goes through here: the draft becomes "custom" like the panel would label it.
    const edit = change => {
      if (!editable()) return;
      if (!draft.cfg) { draft.cfg = clone(config()); draft.base = draft.cfg.revision; }
      change(draft.cfg);
      draft.cfg.blocks = sortBlocks(draft.cfg.blocks);
      draft.edited = true;
      draft.cfg.preset = "custom";
      draw(true);
    };
    const pickPreset = name => {
      if (!editable()) return;
      const base = config();
      draft.cfg = saverPreset(base, name);
      draft.base = base.revision;
      draft.preset = name;
      draft.edited = false;
      draw(true);
    };
    const discard = () => { draft.cfg = null; draft.preset = null; draft.before = null; draft.edited = false; draft.base = null; draw(true); };
    const dirty = () => !!draft.cfg;
    // Pane content is rebuilt on every draw, so its controls do not use this.button (bindings would pile up).
    const act = async fn => {
      this.error.textContent = "";
      this.error.classList.remove("stale");
      try {
        await fn();
      } catch (err) {
        if (["stale_revision", "saver_stale"].includes(err?.translation_key)) this.staleBanner(err.translation_key);
        else this.error.textContent = err?.message || t("Action failed", "Thao tác thất bại");
      }
    };
    const btn = (box, text, aria, enabled, fn) => {
      const button = element(box, "button", text);
      button.type = "button";
      if (aria) button.setAttribute("aria-label", aria);
      button.disabled = !enabled;
      button.onclick = () => act(fn);
      return button;
    };
    const sw = (box, label, value, fn) => {
      const row = element(box, "div");
      row.className = "row";
      element(row, "span", label);
      const button = btn(row, value ? t("On", "Bật") : t("Off", "Tắt"), label, editable(), fn);
      button.setAttribute("role", "switch");
      button.setAttribute("aria-checked", String(!!value));
      return row;
    };

    const group = this.group(parent, t("Screensaver", "Màn chờ"));
    group.classList.add("saver");
    const head = element(group, "div");
    head.className = "head";
    const rev = element(head, "span");
    rev.className = "hint";
    const grid = element(group, "div");
    grid.className = "sgrid";
    const left = element(grid, "div");
    const preview = element(left, "div");
    preview.className = "spv";
    preview.setAttribute("role", "img");
    element(left, "p", t("Preview of the 1280×720 panel by day. The 3D scene is a still picture, sample data stands in for notices and indoor values, and night mode is not shown.",
      "Xem trước màn 1280×720 lúc ban ngày. Cảnh 3D là ảnh tĩnh, thông báo và số đo trong nhà là dữ liệu mẫu, không hiện chế độ đêm.")).className = "hint";
    const warn = element(left, "p");
    warn.className = "hint swarn";
    warn.setAttribute("role", "status");
    const right = element(grid, "div");
    right.className = "stabs";
    const tabs = element(right, "div");
    tabs.className = "seg stabbar";
    tabs.setAttribute("role", "tablist");
    tabs.setAttribute("aria-label", t("Screensaver settings", "Thiết lập màn chờ"));
    const body = element(right, "div");
    body.className = "sbody";
    body.setAttribute("role", "tabpanel");
    body.id = "saver-tabpanel-" + (saverPanelSeq += 1);  // unique per card, even when ids leave the shadow root
    const bar = element(group, "div");
    bar.className = "savebar";
    const note = element(bar, "span");
    const defaults = this.button(bar, t("Defaults", "Về mặc định"), {admin: true, valid: () => editable(),
      action: async () => pickPreset("scene")});
    const cancel = element(bar, "button", t("Cancel", "Hủy"));
    cancel.type = "button";
    cancel.onclick = discard;
    const save = this.button(bar, t("Save", "Lưu"), {admin: true, valid: () => dirty() && editable(), action: async () => {
      const call = async patch => {
        const result = await hass().callService(domain, "set_screensaver", {device_id: this.config.device_id, config: patch},
          undefined, false, true);
        return result?.response?.revision;
      };
      let before = draft.before || config();
      if (draft.preset) {
        const saved = await call({revision: draft.base, preset: draft.preset});
        before = draft.before = saverPreset(before, draft.preset);
        draft.preset = null;
        // Without a revision in the reply, the retry uses the one the panel reports next.
        draft.base = Number.isSafeInteger(saved) ? saved : null;
      }
      const patch = draft.edited ? saverDiff(before, draft.cfg) : {};
      if (Object.keys(patch).length) {
        const revision = draft.base ?? config().revision;
        if (!Number.isSafeInteger(revision)) throw new Error(t("Preset saved; press Save again for the rest.", "Đã lưu mẫu; bấm Lưu lần nữa cho phần còn lại."));
        await call({revision, ...patch});
      }
      discard();
    }});
    save.className = "primary";

    const tabList = [["preset", t("Presets", "Mẫu")], ["background", t("Background", "Nền")],
      ["blocks", t("Blocks", "Khối")], ["light", t("Light & night", "Sáng và đêm")]];
    const stepper = (box, label, values, value, format, change) => {
      const row = element(box, "div");
      row.className = "row";
      element(row, "span", label);
      const ctl = element(row, "div");
      ctl.className = "actions";
      const index = values.indexOf(value) >= 0 ? values.indexOf(value) : values.findIndex(v => v >= value);
      for (const [sign, text, aria] of [[-1, "−", t("Less", "Giảm")], [1, "+", t("More", "Tăng")]]) {
        const target = values[index + sign];
        const button = element(ctl, "button", text);
        button.type = "button";
        button.setAttribute("aria-label", aria + " · " + label);
        button.disabled = !editable() || target === undefined;
        button.onclick = () => edit(cfg => change(cfg, target));
        if (sign < 0) element(ctl, "output", format(value)).setAttribute("aria-live", "polite");
      }
    };
    // WAI-ARIA radio group of tiles: arrows move and select; the redraw keeps focus by label.
    const radios = (box, cls, label, ids, value, nameOf, decorate, pick) => {
      const group = element(box, "div");
      group.className = cls;
      group.setAttribute("role", "radiogroup");
      group.setAttribute("aria-label", label);
      ids.forEach((id, i) => {
        const tile = element(group, "button");
        tile.type = "button";
        tile.className = "stile";
        tile.setAttribute("role", "radio");
        tile.setAttribute("aria-checked", String(id === value));
        tile.setAttribute("aria-label", nameOf(id));
        tile.tabIndex = id === value || (!ids.includes(value) && !i) ? 0 : -1;
        tile.disabled = !editable();
        decorate(tile, id);
        element(tile, "span", nameOf(id));
        tile.onclick = () => pick(id);
        tile.onkeydown = event => {
          const next = {ArrowRight: i + 1, ArrowDown: i + 1, ArrowLeft: i - 1, ArrowUp: i - 1, Home: 0, End: ids.length - 1}[event.key];
          if (next === undefined) return;
          event.preventDefault();
          pick(ids[(next + ids.length) % ids.length]);
          this.shadowRoot.querySelector(`.${cls} [aria-checked=true]`)?.focus();
        };
      });
    };
    const seg = (box, label, options, value, change) => {
      const wrap = element(box, "div");
      wrap.className = "seg";
      wrap.setAttribute("role", "radiogroup");
      wrap.setAttribute("aria-label", label);
      for (const [key, text, enabled = true] of options) {
        const button = element(wrap, "button", text);
        button.type = "button";
        button.setAttribute("role", "radio");
        button.setAttribute("aria-checked", String(key === value));
        button.disabled = !editable() || !enabled;
        button.onclick = () => change(key);
      }
      return wrap;
    };
    const fmtTime = s => s >= 3600 ? s / 3600 + " h" : s >= 60 ? s / 60 + t(" min", " phút") : s + " s";

    // Photo library: uploads and removals apply at once, so they wait for unsaved edits.
    const panelId = async () => {
      if (draft.panelId) return draft.panelId;
      const entry = await hass().callWS({type: "config/entity_registry/get", entity_id: live().entity_id});
      return draft.panelId = String(entry.unique_id).replace(/_screensaver_preset$/, "");
    };
    const thumb = async (img, id) => {
      if (!SAVER_HA_IMAGE.test(id)) return;
      try {
        let url = draft.thumbs.get(id);
        if (!url) {
          const response = await hass().fetchWithAuth(`/api/${domain}/screensaver/${await panelId()}/${id}`);
          if (!response.ok) return;
          draft.thumbs.set(id, url = URL.createObjectURL(await response.blob()));
        }
        img.src = url;
      } catch { /* keep the placeholder */ }
    };
    const libraryPatch = async background => {
      const cfg = config();
      await hass().callService(domain, "set_screensaver", {device_id: this.config.device_id,
        config: {revision: cfg.revision, background}}, undefined, false, true);
    };
    const upload = async file => {
      if (file.size > SAVER_MAX_UPLOAD) throw new Error(t(...SAVER_UPLOAD_ERRORS.too_large));
      const form = new FormData();
      form.append("file", file, file.name);
      const response = await hass().fetchWithAuth(`/api/${domain}/screensaver/${await panelId()}`, {method: "POST", body: form});
      const reply = await response.json().catch(() => ({}));
      if (!response.ok) {
        // aiohttp answers an oversized body with a bare 413.
        const code = reply?.error?.code || (response.status === 413 ? "too_large" : undefined);
        throw new Error(SAVER_UPLOAD_ERRORS[code] ? t(...SAVER_UPLOAD_ERRORS[code]) : t("Upload failed", "Tải ảnh lên thất bại"));
      }
      const images = config().background.images;
      if (!images.includes(reply.id)) await libraryPatch({images: [...images, reply.id]});
    };

    const panes = {
      preset: box => {
        const list = element(box, "div");
        list.className = "spresets";
        for (const [key, [name, sub]] of Object.entries(presetNames)) {
          const card = element(list, "button");
          card.type = "button";
          card.className = "spreset";
          card.setAttribute("aria-pressed", String(current().preset === key));
          const needsPhoto = key === "photo" && !current().background.images.length;
          card.disabled = !editable() || needsPhoto;
          const mini = element(card, "span");
          mini.className = "spv mini";
          this.saverPreview(mini, saverPreset(current(), key), names, true);
          element(card, "b", name);
          element(card, "small", needsPhoto ? t("Add a photo first", "Thêm ảnh trước") : sub);
          card.onclick = () => pickPreset(key);
        }
        if (current().preset === "custom") element(box, "p", t("Custom: your own changes on top of a preset.",
          "Tùy chỉnh: thay đổi riêng dựa trên một mẫu.")).className = "hint";
      },
      background: box => {
        const cfg = current(), bg = cfg.background;
        const images = bg.images;
        seg(box, t("Background type", "Loại nền"), [
          ["scene", t("Scene", "Cảnh động")], ["image", t("One photo", "Một ảnh"), images.length > 0],
          ["album", t("Album", "Album"), images.length > 0], ["color", t("Color", "Màu trơn")],
        ], bg.type, type => edit(c => {
          c.background.type = type;
          if (type === "image" && !c.background.image) c.background.image = images[0];
          // C-019 §1.2.1: scene iff stack.
          if (type === "scene") c.layout = "stack";
          else if (c.layout === "stack") c.layout = "split";
        }));
        if (bg.type === "scene") {
          const themes = (this.states.screensaver_theme?.attributes.options || ["glass"]).filter(id => id !== "flat");
          if (!themes.includes(bg.scene)) themes.push(bg.scene);
          // The scene is part of the draft like every other field here: it goes out with Save, on the draft's revision.
          radios(box, "sscenes", t("Scene", "Cảnh"), themes, bg.scene, id => SAVER_SCENES[id] ? t(...SAVER_SCENES[id]) : id, (tile, id) => {
            const poster = saverPoster(id);
            if (!poster) return;
            const img = element(tile, "img");
            img.src = poster;
            img.alt = "";
            img.loading = "lazy";
            img.onerror = () => img.remove();
          }, id => edit(c => { c.background.scene = id; }));
        }
        if (bg.type === "color") {
          const label = element(box, "label");
          label.className = "row";
          element(label, "span", t("Color (drawn at most 20 % bright)", "Màu (vẽ tối đa 20 % độ sáng)"));
          const input = element(label, "input");
          input.type = "color";
          input.value = bg.color.toLowerCase();
          input.disabled = !editable();
          input.onchange = () => edit(c => { c.background.color = input.value; });
        }
        if (bg.type === "image" || bg.type === "album") {
          stepper(box, t("Change photo after", "Đổi ảnh sau"), SAVER_INTERVALS, bg.interval_s, fmtTime,
            (c, v) => { c.background.interval_s = v; });
          sw(box, t("Shuffle", "Trộn ngẫu nhiên"), bg.shuffle, () => edit(c => { c.background.shuffle = !c.background.shuffle; }));
          seg(box, t("Fit", "Khung ảnh"), [["cover", t("Fill", "Lấp đầy")], ["contain", t("Whole photo", "Trọn ảnh")]], bg.fit,
            fit => edit(c => { c.background.fit = fit; }));
          stepper(box, t("Overlay darkness", "Độ tối lớp phủ"), SAVER_DIMS, bg.dim, v => v + " %", (c, v) => { c.background.dim = v; });
        }
        element(box, "h3", t("Photos", "Ảnh") + ` · ${images.length}/24`);
        const lib = element(box, "div");
        lib.className = "slib";
        for (const id of images) {
          const item = element(lib, "div");
          item.className = "simg" + (bg.type === "image" && bg.image === id ? " sel" : "");
          const pick = element(item, "button");
          pick.type = "button";
          const onPanel = id.startsWith("d-");
          pick.setAttribute("aria-label", t("Show only this photo", "Chỉ hiện ảnh này") + " · " + (onPanel ?
            t("photo stored on the panel, no preview in Home Assistant", "ảnh lưu trên màn, Home Assistant không có bản xem") +
            ` ${images.slice(0, images.indexOf(id) + 1).filter(i => i.startsWith("d-")).length}` : id));
          pick.disabled = !editable();
          const img = element(pick, "img");
          img.alt = "";
          if (onPanel) {
            // Photos imported on the device stay there; HA has no copy to show.
            const icon = element(pick, "span");
            icon.className = "simg-ph";
            icon.innerHTML = '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path fill="currentColor" d="M4 4h16a2 2 0 0 1 2 2v9h-2V6H4v12h9v2H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zm4 9 2.5 3 3.5-4.5 2.6 3.5H5.5L8 13zm8 4h6v2h-2v3h-2v-3h-2v-2z"/></svg>';
            element(pick, "small", t("On panel", "Trên panel"));
          }
          thumb(img, id);
          pick.onclick = () => edit(c => { c.background.type = "image"; c.background.image = id; if (c.layout === "stack") c.layout = "split"; });
          btn(item, "✕", t("Remove photo", "Xóa ảnh") + " · " + id, editable() && !dirty(), async () => {
            await hass().callService(domain, "remove_screensaver_image", {device_id: this.config.device_id, image_id: id},
              undefined, false, true);
            if (SAVER_HA_IMAGE.test(id)) await hass().fetchWithAuth(`/api/${domain}/screensaver/${await panelId()}/${id}`, {method: "DELETE"});
          });
        }
        const adds = element(box, "div");
        adds.className = "actions";
        const file = element(adds, "input");
        file.type = "file";
        file.accept = "image/jpeg,image/png,image/webp";
        file.hidden = true;
        btn(adds, t("Upload photo", "Tải ảnh lên"), t("Upload photo", "Tải ảnh lên"), editable() && !dirty() && images.length < 24, async () => file.click());
        file.onchange = () => {
          const chosen = file.files?.[0];
          file.value = "";
          if (chosen) act(() => upload(chosen));
        };
        btn(adds, t("Add from Media", "Thêm từ Media"), t("Add from Media", "Thêm từ Media"), editable() && !dirty() && images.length < 24,
          async () => this.mediaPicker(id => act(() => hass().callService(domain, "add_screensaver_image",
            {device_id: this.config.device_id, media_content_id: id}, undefined, false, true))));
        if (dirty()) element(box, "p", t("Save or cancel your changes before changing photos.",
          "Lưu hoặc hủy thay đổi trước khi thêm/xóa ảnh.")).className = "hint";
      },
      blocks: box => {
        const cfg = current();
        const drawn = SAVER_DRAWN[cfg.layout] || [];
        // C-019 1.1: only panels with the saver_clock cap have this select; older panels refuse `clock`.
        const clock = this.states.screensaver_clock;
        if (known(clock)) {
          const live = clock.state;
          const styles = (clock.attributes.options || []).filter(id => Object.hasOwn(SAVER_CLOCKS, id));
          // Like the scene: a draft edit saved with the rest (the preset attributes carry `clock` when the panel sends it).
          const shown = cfg.clock?.style || live;
          radios(box, "sclocks", t("Clock style", "Kiểu đồng hồ"), styles, shown, id => t(...SAVER_CLOCKS[id][0]),
            (tile, id) => tile.insertAdjacentHTML("afterbegin", `<svg viewBox="0 0 32 32" aria-hidden="true">${SAVER_CLOCKS[id][1]}</svg>`),
            id => { if (id !== shown) edit(c => { c.clock = {style: id}; }); });
        }
        seg(box, t("Layout", "Bố cục"), [
          ["stack", t("Scene", "Cảnh"), cfg.background.type === "scene"], ["split", t("Two columns", "Hai cột"), cfg.background.type !== "scene"],
          ["overlay", t("Bottom bar", "Dải dưới"), cfg.background.type !== "scene"], ["center", t("Centred", "Giữa"), cfg.background.type !== "scene"],
        ], cfg.layout, layout => edit(c => { c.layout = layout; }));
        element(box, "p", cfg.background.type === "scene" ?
          t("The animated scene always uses the Scene layout. Pick another background to unlock the others.",
            "Nền cảnh động luôn dùng bố cục Cảnh. Đổi nền khác để chọn bố cục khác.") :
          t("The Scene layout needs the animated scene background.", "Bố cục Cảnh cần nền cảnh động.")).className = "hint";
        element(box, "h3", t("Drag ⋮⋮ to reorder · arrow keys on the handle", "Kéo ⋮⋮ để đổi thứ tự · phím mũi tên trên tay nắm"));
        const list = element(box, "ol");
        list.className = "sblocks";
        const move = (id, delta) => edit(c => {
          const blocks = c.blocks;
          const from = blocks.findIndex(b => b.id === id);
          const to = from + delta;
          if (to < 0 || to >= blocks.length) return;
          const [block] = blocks.splice(from, 1);
          // Crossing a zone edge joins the neighbour's zone.
          block.zone = (delta < 0 ? blocks[to] : blocks[to - 1])?.zone ?? block.zone;
          blocks.splice(to, 0, block);
          c.blocks = renumber(blocks);
          draft.focus = id;
        });
        cfg.blocks.forEach((block, index) => {
          const row = element(list, "li");
          row.className = "sblock" + (block.on && !drawn.includes(block.zone) ? " hidden-zone" : "");
          row.dataset.id = block.id;
          const handle = element(row, "button", "⋮⋮");
          handle.type = "button";
          handle.className = "handle";
          handle.draggable = editable();
          handle.disabled = !editable();
          handle.setAttribute("aria-label", t("Move ", "Di chuyển ") + names[block.id] + t(", use arrow keys", ", dùng phím mũi tên"));
          handle.onkeydown = event => {
            const delta = {ArrowUp: -1, ArrowDown: 1}[event.key];
            if (delta) { event.preventDefault(); move(block.id, delta); }
          };
          handle.ondragstart = event => { event.dataTransfer.setData("text/plain", block.id); row.classList.add("drag"); };
          handle.ondragend = () => row.classList.remove("drag");
          row.ondragover = event => event.preventDefault();
          row.ondrop = event => {
            event.preventDefault();
            const id = event.dataTransfer.getData("text/plain");
            const from = cfg.blocks.findIndex(b => b.id === id);
            if (from >= 0 && id !== block.id) move(id, index - from);
          };
          const label = element(row, "div");
          element(label, "b", names[block.id]);
          element(label, "small", block.on ? t("On", "Đang bật") : t("Off", "Đang tắt"));
          // Up/down buttons for screen readers and keyboard focus only; pointer users drag the handle.
          const arrows = element(row, "div");
          arrows.className = "a11y-move";
          for (const [delta, text, aria] of [[-1, "↑", t("Move up", "Lên")], [1, "↓", t("Move down", "Xuống")]]) {
            const button = element(arrows, "button", text);
            button.type = "button";
            button.setAttribute("aria-label", aria + " · " + names[block.id]);
            button.disabled = !editable() || (delta < 0 ? index === 0 : index === cfg.blocks.length - 1);
            button.onclick = () => move(block.id, delta);
          }
          const zone = element(row, "select");
          zone.setAttribute("aria-label", t("Zone", "Vùng") + " · " + names[block.id]);
          zone.disabled = !editable();
          zone.replaceChildren(...SAVER_ZONES.map(z => new Option(zoneNames[z], z, false, z === block.zone)));
          zone.onchange = () => edit(c => {
            const target = c.blocks.find(b => b.id === block.id);
            target.zone = zone.value;
            target.order = 99;
            c.blocks = renumber(sortBlocks(c.blocks));
          });
          sw(row, names[block.id], block.on, () => edit(c => { const b = c.blocks.find(x => x.id === block.id); b.on = !b.on; }));
        });
        if (draft.focus) {
          list.querySelector(`[data-id="${draft.focus}"] .handle`)?.focus({preventScroll: true});
          draft.focus = null;
        }
        element(box, "h3", t("Sensors (up to 4)", "Cảm biến (tối đa 4)"));
        const sensors = element(box, "div");
        sensors.className = "actions";
        for (const id of cfg.sensors) {
          const chip = element(sensors, "button", (hass().states[id]?.attributes.friendly_name || id) + " ✕");
          chip.type = "button";
          chip.setAttribute("aria-label", t("Remove sensor ", "Bỏ cảm biến ") + id);
          chip.disabled = !editable();
          chip.onclick = () => edit(c => { c.sensors = c.sensors.filter(s => s !== id); });
        }
        const pick = element(sensors, "select");
        pick.setAttribute("aria-label", t("Add a sensor", "Thêm cảm biến"));
        pick.disabled = !editable() || cfg.sensors.length >= 4;
        const options = Object.keys(hass().states).filter(id => /^(sensor|binary_sensor)\.[a-z0-9_]+$/.test(id) &&
          !cfg.sensors.includes(id)).sort();
        pick.replaceChildren(new Option(t("Add a sensor…", "Thêm cảm biến…"), ""),
          ...options.map(id => new Option(hass().states[id].attributes.friendly_name || id, id)));
        pick.onchange = () => pick.value && edit(c => { c.sensors = [...c.sensors, pick.value]; });
      },
      light: box => {
        const cfg = current();
        // shortcut: older HA builds do not expose brightness on the preset entity; the row stays hidden until they do.
        if (Number.isInteger(cfg.brightness)) {
          stepper(box, t("Daytime backlight", "Đèn nền ban ngày"), [5, 8, 10, 12, 15, 20, 25, 30, 40], cfg.brightness, v => v + " %",
            (c, v) => { c.brightness = v; });
        }
        const base = SAVER_PRESETS[cfg.preset]?.night;
        element(box, "p", base ? t("Preset default: ", "Mặc định của mẫu: ") + nightNames[base] :
          t("Custom: choose the night look.", "Tùy chỉnh: chọn kiểu ban đêm.")).className = "hint";
        seg(box, t("At night", "Ban đêm"), Object.entries(nightNames), cfg.night.mode, mode => edit(c => { c.night.mode = mode; }));
        stepper(box, t("Night backlight", "Đèn nền ban đêm"), [1, 2, 3, 4, 5, 6, 7, 8, 9, 10], cfg.night.brightness, v => String(v),
          (c, v) => { c.night.brightness = v; });
        element(box, "p", t("Night hours follow the panel's night setting.", "Giờ đêm theo thiết lập đêm của màn.")).className = "hint";
      },
    };

    let drawn = "";
    const draw = force => {
      const cfg = current();
      if (!cfg) return;
      // Scene and clock tiles also follow their own selects.
      const key = JSON.stringify([live()?.attributes, live()?.state, draft.cfg, draft.tab, editable(), isVi(hass()),
        ...["screensaver_theme", "screensaver_clock"].map(k => [this.states[k]?.state, this.states[k]?.attributes.options])]);
      if (!force && key === drawn) return;
      drawn = key;
      const focus = this.shadowRoot.activeElement?.getAttribute("aria-label");
      rev.textContent = cfg.preset ? presetNames[cfg.preset]?.[0] || t("Custom", "Tùy chỉnh") : "";
      this.saverPreview(preview, cfg, names, false);
      preview.setAttribute("aria-label", t("Screensaver preview", "Xem trước màn chờ"));
      const lost = cfg.blocks.filter(b => b.on && !(SAVER_DRAWN[cfg.layout] || []).includes(b.zone)).map(b => names[b.id]);
      warn.textContent = lost.length ? t("Not shown with this layout: ", "Không hiện với bố cục này: ") + lost.join(", ") : "";
      tabs.replaceChildren(...tabList.map(([id, label]) => {
        const tab = document.createElement("button");
        tab.type = "button";
        tab.textContent = label;
        tab.setAttribute("role", "tab");
        tab.setAttribute("aria-selected", String(id === draft.tab));
        tab.setAttribute("aria-controls", body.id);
        tab.tabIndex = id === draft.tab ? 0 : -1;
        tab.onclick = () => { draft.tab = id; draw(true); };
        // WAI-ARIA tabs: arrows, Home and End move between tabs.
        tab.onkeydown = event => {
          const at = tabList.findIndex(([key]) => key === id);
          const next = {ArrowRight: at + 1, ArrowLeft: at - 1, Home: 0, End: tabList.length - 1}[event.key];
          if (next === undefined) return;
          event.preventDefault();
          draft.tab = tabList[(next + tabList.length) % tabList.length][0];
          draw(true);
          tabs.querySelector('[aria-selected="true"]')?.focus();
        };
        return tab;
      }));
      body.replaceChildren();
      panes[draft.tab](body);
      note.textContent = dirty() ? t("Unsaved changes", "Có thay đổi chưa lưu") : t("In sync with the panel", "Đã đồng bộ với màn");
      cancel.hidden = !dirty();
      bar.hidden = !this.admin;
      defaults.hidden = cfg.preset === "scene" && !dirty();
      if (focus && !draft.focus) [...group.querySelectorAll("[aria-label]")].find(el => el.getAttribute("aria-label") === focus)?.focus({preventScroll: true});
      this.refresh();
    };
    this.bindings.push(() => draw(false));
    this.saverDraw = draw;
  }

  // Folder browser over HA's local media (media_source/browse_media). Only local images can be added (C-019 S05).
  mediaPicker(onPick) {
    const t = this.text.bind(this);
    const hass = this.currentHass;
    const local = id => typeof id === "string" && id.startsWith("media-source://media_source");
    const isImage = item => item.media_class === "image" || String(item.media_content_type || "").startsWith("image/");
    const dialog = element(this.shadowRoot, "dialog");
    dialog.className = "smedia";
    dialog.setAttribute("aria-labelledby", "smedia-title");
    const top = element(dialog, "div");
    top.className = "head";
    const back = element(top, "button", "‹");
    back.type = "button";
    back.setAttribute("aria-label", t("Parent folder", "Thư mục cha"));
    const title = element(top, "h2");
    title.id = "smedia-title";
    const close = element(top, "button", "✕");
    close.type = "button";
    close.setAttribute("aria-label", t("Close", "Đóng"));
    const status = element(dialog, "p");
    status.className = "hint";
    status.setAttribute("role", "status");
    const list = element(dialog, "ul");
    list.className = "smedia-list";
    const trail = [];
    const done = () => { dialog.close(); dialog.remove(); };
    dialog.addEventListener("close", () => dialog.remove());
    close.onclick = done;
    let load = 0;
    const open = async id => {
      const run = ++load;
      list.replaceChildren();
      status.textContent = t("Loading…", "Đang tải…");
      back.disabled = trail.length < 2;
      try {
        const node = await hass.callWS(id ? {type: "media_source/browse_media", media_content_id: id} : {type: "media_source/browse_media"});
        if (run !== load) return;
        title.textContent = node.title || t("Media", "Media");
        const items = (node.children || []).filter(item => local(item.media_content_id) && (item.can_expand || isImage(item)));
        let chain = Promise.resolve();
        status.textContent = items.length ? "" : t("No photos or folders here.", "Không có ảnh hoặc thư mục ở đây.");
        for (const item of items) {
          const li = element(list, "li");
          const button = element(li, "button");
          button.type = "button";
          const pic = element(button, "span");
          pic.className = "smedia-pic";
          element(button, "span", item.title);
          if (item.can_expand) {
            pic.innerHTML = '<svg viewBox="0 0 24 24" width="32" height="32" aria-hidden="true"><path fill="currentColor" d="M10 4H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-8l-2-2z"/></svg>';
            button.setAttribute("aria-label", t("Open folder ", "Mở thư mục ") + item.title);
            button.onclick = () => { trail.push(item.media_content_id); open(item.media_content_id); };
          } else {
            button.setAttribute("aria-label", t("Add photo ", "Thêm ảnh ") + item.title);
            button.onclick = () => { done(); onPick(item.media_content_id); };
            // Signed URL from HA; thumbnails load one by one so a big folder does not flood the server.
            const img = element(pic, "img");
            img.alt = "";
            img.loading = "lazy";
            chain = chain.then(() => run === load && hass.callWS({type: "media_source/resolve_media", media_content_id: item.media_content_id})
              .then(r => { if (r?.url) img.src = hass.hassUrl ? hass.hassUrl(r.url) : r.url; }).catch(() => {}));
          }
        }
        list.querySelector("button")?.focus();
      } catch (err) {
        if (run !== load) return;
        title.textContent = t("Media", "Media");
        status.textContent = t("Could not open Media: ", "Không mở được Media: ") + (err?.message || err?.code || "");
      }
    };
    back.onclick = () => { trail.pop(); open(trail[trail.length - 1]); };
    trail.push(undefined);
    dialog.showModal();  // modal: focus stays inside, Esc closes
    open(undefined);
    return dialog;
  }

  // The screensaver as the panel has it, nothing to edit: the picture at the top of its page.
  saverNow(parent) {
    const box = element(parent, "div");
    box.className = "spv now";
    let drawn = null;
    const draw = force => {
      const state = this.states.screensaver_preset, a = state?.attributes;
      box.hidden = !(known(state) && a?.background && Array.isArray(a.blocks));
      const key = box.hidden ? null : JSON.stringify([a, this.states.screensaver_clock?.state, this.states.accent?.attributes?.color, isVi(this.currentHass), new Date().getMinutes()]);
      if (box.hidden || !force && key === drawn) return;
      drawn = key;
      this.saverPreview(box, {preset: state.state, ...a}, {}, false);
      this.saverPicture(box, a.background);
    };
    this.saverDraw = draw;
    this.bindings.push(() => draw(false));
  }
  // The editor loads the photos of its library; here there is the one that shows.
  async saverPicture(box, {type, image, images}) {
    const id = type === "image" ? image : type === "album" ? images?.[0] : null, link = this.device?.identifiers?.find(([name]) => name === domain)?.[1];
    if (!this.admin || !SAVER_HA_IMAGE.test(id || "") || !link) return;
    try {
      if (this.saverPhoto?.id !== id) {
        const response = await this.currentHass.fetchWithAuth(`/api/${domain}/screensaver/${encodeURIComponent(link)}/${id}`);
        if (!response.ok) return;
        if (this.saverPhoto) URL.revokeObjectURL(this.saverPhoto.url);
        this.saverPhoto = {id, url: URL.createObjectURL(await response.blob())};
      }
      const back = box.querySelector(".spv-bg");
      if (back) back.style.backgroundImage = `url("${this.saverPhoto.url}")`;
    } catch { /* without the photo the clock still shows */ }
  }

  // Scaled copy of the 1280×720 screensaver (mockup S03): background, overlay and blocks by zone.
  saverPreview(box, cfg, names, mini) {
    if (!this.saverLunar && assetBase) {
      // Same lunar calendar as the room card; redraw once it loads.
      this.saverLunar = () => null;
      import(new URL("lumio-room-core.js?v=14", assetBase).href).then(core => {
        this.saverLunar = d => {
          const l = core.lunar(d.getDate(), d.getMonth() + 1, d.getFullYear());
          return {day: l.day, month: l.month, year: core.lunarYearName(l.year)};
        };
        this.saverDraw?.(true);
      }).catch(() => {});
    }
    // BUG-1207-143: drawn like Screensaver.java on a 1280×720 panel; 1 dp = 1 sp = var(--u) here (density 1.5625).
    const bg = cfg.background, layout = cfg.layout, t = this.text.bind(this);
    const hass = this.currentHass;
    const language = hass.locale?.language || "vi";
    const now = new Date();
    const pad = n => String(n).padStart(2, "0");
    const [hh, mm] = [pad(now.getHours()), pad(now.getMinutes())];
    const weather = Object.values(hass.states || {}).find(s => s.entity_id.startsWith("weather."));
    const lunar = this.saverLunar?.(now);
    const style = cfg.clock?.style || this.states.screensaver_clock?.state;
    box.replaceChildren();
    box.dataset.layout = layout;
    box.dataset.type = bg.type;
    // The panel tints lunar text with its theme colour (C-020); amber when the panel does not report one.
    const accent = this.states.accent?.attributes?.color;
    box.style.setProperty("--spv-acc", /^#[0-9A-F]{6}$/i.test(accent || "") ? accent : "#ffb547");
    const back = element(box, "div");
    back.className = "spv-bg";
    if (layout === "stack") back.style.background = "#0e1014";
    else if (bg.type === "color") {
      // C-019: the panel caps the colour at 20 % brightness.
      const rgb = [1, 3, 5].map(i => parseInt(bg.color.slice(i, i + 2), 16));
      const max = Math.max(...rgb);
      const capped = max > 51 ? rgb.map(c => Math.floor(c * 51 / max)) : rgb;
      back.style.background = `rgb(${capped.join(",")})`;
    } else if (bg.type === "image" || bg.type === "album") {
      const id = bg.type === "image" ? bg.image : bg.images[0];
      const url = id && this.saverDraft?.thumbs.get(id);
      if (url) back.style.backgroundImage = `url("${url}")`;
      // Nobody added a photo yet: the small picture of the style still shows what one looks like.
      else if (!id && mini && assetBase) back.style.backgroundImage = `url("${new URL("screen-photo.jpg", assetBase).href}")`;
      back.style.backgroundSize = bg.fit === "contain" ? "contain" : "cover";
      element(box, "div").className = "spv-dim";
      box.lastChild.style.opacity = String(bg.dim / 100);
    }
    if (layout === "overlay") element(box, "div").className = "spv-shade";
    const row = element(box, "div");
    row.className = "spv-row";
    const column = name => { const c = document.createElement("div"); c.className = "spv-col " + name; return c; };
    const main = column("main"), side = column("side");
    if (layout === "stack") {
      const scene = element(row, "div");
      scene.className = "spv-scene";
      const poster = saverPoster(bg.scene);
      if (poster) scene.style.backgroundImage = `url("${poster}")`;
      row.append(main);
      side.classList.add("nested");
    } else if (layout === "split") {
      row.append(main);
      element(row, "i").className = "spv-divider";
      row.append(side);
    } else if (layout === "center") row.append(main);
    else {
      row.classList.add("bar");
      row.append(column("main"), column("side"));
    }
    const face = () => {
      const wrap = document.createElement("div");
      wrap.className = "spv-clock " + (style && style !== "digital" ? style : "digital");
      const stacked = layout === "stack";
      if (style === "analog") {
        const a = (now.getHours() % 12 + now.getMinutes() / 60) * 30, b = now.getMinutes() * 6;
        wrap.innerHTML = `<svg viewBox="-100 -100 200 200" aria-hidden="true"><circle r="96"/>${Array.from({length: 12}, (_, i) =>
          `<line y1="-96" y2="${i % 3 ? -86 : -80}" transform="rotate(${i * 30})" stroke-width="${i % 3 ? 1.2 : 2.4}"/>`).join("")}
          <line y2="-48" transform="rotate(${a})" stroke-width="7"/><line y2="-75" transform="rotate(${b})" stroke-width="4.6"/>
          <line class="sec" y1="14" y2="-86" transform="rotate(${now.getSeconds() * 6})" stroke-width="1.4"/></svg>`;
      } else if (style === "solar") {
        // Arc from sunrise to sunset (HA's sun.sun when present, else 06:00-18:00 like the panel), times under its ends.
        const sun = hass.states?.["sun.sun"]?.attributes || {};
        const hours = (iso, fallback) => { const d = new Date(iso); return isNaN(d) ? fallback : d.getHours() + d.getMinutes() / 60; };
        const rise = hours(sun.next_rising, 6), set = hours(sun.next_setting, 18);
        const label = h => `${pad(Math.floor(h))}:${pad(Math.round(h % 1 * 60))}`;
        const f = Math.min(1, Math.max(0, (now.getHours() + now.getMinutes() / 60 - rise) / Math.max(1, set - rise)));
        const x = 288 - 252 * Math.cos(Math.PI * f), y = 281 - 252 * Math.sin(Math.PI * f);
        wrap.innerHTML = `<svg viewBox="0 0 576 403" aria-hidden="true"><path class="track" d="M20 281H556M36 281A252 252 0 0 1 540 281"/>` +
          (f > 0 ? `<path class="past" d="M36 281A252 252 0 0 1 ${x.toFixed(1)} ${y.toFixed(1)}"/>` : "") +
          `<circle class="halo" cx="${x}" cy="${y}" r="16"/><circle class="sun" cx="${x}" cy="${y}" r="9"/>` +
          `<text x="36" y="317" text-anchor="middle">${label(rise)}</text><text x="540" y="317" text-anchor="middle">${label(set)}</text></svg>` +
          `<strong>${hh}:${mm}</strong>`;
      } else if (style === "lunar") {
        const day = lunar?.day ?? 15, phase = day / 29.53, r = 72, waxing = phase < .5;
        const rx = Math.abs(Math.cos(2 * Math.PI * phase)) * r, crescent = phase < .25 || phase > .75;
        const lit = `M0 ${-r}A${r} ${r} 0 0 ${waxing ? 1 : 0} 0 ${r}A${rx} ${r} 0 0 ${waxing === crescent ? 0 : 1} 0 ${-r}Z`;
        wrap.innerHTML = `<svg viewBox="-72 -72 144 144" aria-hidden="true"><circle r="72"/><path d="${lit}"/></svg>`;
        element(wrap, "strong", lunar ? `${lunar.day}/${lunar.month}` : "–");
        element(wrap, "small", lunar ? t("Year of ", "Năm ") + lunar.year : "");
        element(wrap, "span", `${hh}:${mm}`);
      } else {
        const text = stacked ? `${hh}\n${mm}` : `${hh}:${mm}`;
        wrap.textContent = text;
        if (style === "bold") wrap.style.color = saverBoldColor(now.getHours() + now.getMinutes() / 60);
      }
      return wrap;
    };
    const icon = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="9" cy="9" r="3.4"/><path d="M9 2v2M2 9h2M4 4l1.4 1.4M14 4l-1.4 1.4"/>' +
      '<path d="M8 20h10a3.5 3.5 0 0 0 0-7 5 5 0 0 0-9.6 1.4A2.8 2.8 0 0 0 8 20z"/></svg>';
    const temp = weather ? `${weather.attributes.temperature ?? "–"}°` : "29°";
    // Same sources as the panel (HaHome.indoor, Home.activeCount): the entities that are tiles on the panel's pages.
    const tiles = [...new Set(Object.values(this.states.layout_style?.attributes?.pages || {}).flat().map(item => item?.id))]
      .map(id => hass.states?.[id]).filter(Boolean);
    const indoorText = saverIndoor(tiles, t);
    const activityText = saverActivity(tiles, t);
    const blockOn = id => cfg.blocks.some(b => b.id === id && b.on && (SAVER_DRAWN[layout] || []).includes(b.zone));
    const inlineIndoor = layout === "stack" && blockOn("weather");
    const make = id => {
      const el = document.createElement("div");
      el.className = "spv-b spv-" + id;
      if (id === "clock") el.append(face());
      else if (id === "date") el.textContent = now.toLocaleDateString(language, {weekday: "long", day: "numeric", month: "long", year: "numeric"});
      else if (id === "lunar") el.textContent = lunar ? t(`Lunar ${lunar.day}/${lunar.month} · ${lunar.year}`,
        `Âm lịch ${lunar.day}/${lunar.month} · ${lunar.year}`) : t("Lunar calendar", "Âm lịch");
      else if (id === "weather") {
        el.innerHTML = icon;
        element(el, "strong", temp);
        if (inlineIndoor && blockOn("indoor") && indoorText) element(el, "span", indoorText).className = "spv-indoor";
        else if (layout !== "stack") element(el, "small", weather ? hass.formatEntityState?.(weather) || weather.state : t("Partly cloudy", "Có mây"));
      } else if (id === "aqi") {
        // Like the panel, no reading means no line: use HA's AQI sensor when there is one.
        const air = Object.values(hass.states || {}).find(st => st.entity_id.startsWith("sensor.") &&
          (st.attributes?.device_class === "aqi" || /aqi/i.test(st.entity_id)) && Number.isFinite(parseFloat(st.state)));
        if (!air) return null;
        // shortcut: the panel keeps its chosen AQI sensor to itself; HA's AQI sensor stands in until the Link reports it.
        const aqi = Math.round(parseFloat(air.state)), band = [50, 100, 150, 200, 300].filter(top => aqi > top).length;
        el.textContent = `AQI ${aqi} · ` + t(...[["Good", "Tốt"], ["Moderate", "Trung bình"], ["Unhealthy for some", "Kém"],
          ["Unhealthy", "Xấu"], ["Very unhealthy", "Rất xấu"], ["Hazardous", "Nguy hại"]][band]);
        el.dataset.band = Math.min(band, 2);
      }
      else if (id === "indoor") { if (!indoorText) return null; el.textContent = indoorText; }
      else if (id === "activity") el.textContent = activityText;
      else if (id === "notices") {
        const card = element(el, "div");
        element(card, "strong", t("Front door opened", "Cửa trước vừa mở"));
        element(card, "small", "14:02");
      } else if (id === "sensors") {
        for (const sensor of cfg.sensors.slice(0, 4)) {
          const line = element(el, "div");
          element(line, "span", hass.states?.[sensor]?.attributes?.friendly_name || sensor);
          element(line, "strong", hass.states?.[sensor]?.state ?? "–");
        }
        if (!el.childElementCount) return null;
      }
      return el;
    };
    for (const block of sortBlocks(cfg.blocks)) {
      if (!blockOn(block.id) || (block.id === "indoor" && inlineIndoor)) continue;
      const el = make(block.id);
      if (!el) continue;
      const target = layout === "overlay" ? row.children[["clock", "date", "lunar"].includes(block.id) ? 0 : 1] :
        block.zone === "side" ? side : main;
      target.append(el);
    }
    // Stack: the side column sits under the main blocks (Screensaver.java nests it in main).
    if (layout === "stack" && side.childElementCount) main.append(side);
    box.setAttribute("data-clock", style || "digital");
  }

  // PLAN-034 H4: tile layout v2 (C-001 `pages`, `rail`). Edits stay local until "Save to panel".
  tileLayout(parent) {
    const t = this.text.bind(this);
    const style = () => this.states.layout_style;
    if (!hasTileLayout(style())) return;
    const hass = () => this.currentHass;
    const group = this.group(parent, t("Tile layout", "Bố cục thẻ"));
    const pages = element(group, "div");
    pages.className = "pages";
    pages.setAttribute("role", "tablist");
    pages.setAttribute("aria-label", t("Page", "Trang"));
    const fine = element(group, "div");
    fine.className = "fgrid";
    const board = element(group, "div");
    board.className = "fboard";
    const props = element(group, "div");
    props.className = "fprops";
    const styles = element(group, "div");
    styles.className = "estyle";
    const preview = element(group, "lumio-layout-preview");
    const scroll = element(group, "div");
    scroll.className = "row";
    element(scroll, "span", t("Live preview of the 1280×720 panel · 3 rows, scrolls right",
      "Xem trước đúng như trên màn 1280×720 · 3 hàng, tràn sang phải")).className = "hint";
    const arrows = element(scroll, "div");
    arrows.className = "actions";
    for (const [sign, text] of [[-1, t("Scroll left", "Cuộn trái")], [1, t("Scroll right", "Cuộn phải")]]) {
      const arrow = element(arrows, "button", sign < 0 ? "‹" : "›");
      arrow.type = "button";
      arrow.setAttribute("aria-label", text);
      arrow.onclick = () => preview.scrollByColumns(sign * 2);
    }
    const hint = element(group, "p", t("Only Home Assistant administrators can change the layout.",
      "Chỉ quản trị viên Home Assistant mới sửa được bố cục."));
    hint.className = "hint";
    hint.hidden = this.admin;
    const list = element(group, "div");
    list.className = "tlist";
    const addRow = element(group, "div");
    addRow.className = "row";
    // On the Lumio dashboard the Devices view picks what goes on a page; a card on another dashboard keeps its own list.
    const addSelect = this.config.devices ? null : element(addRow, "select");
    addSelect?.setAttribute("aria-label", t("Add a tile", "Thêm thẻ"));
    const bar = element(group, "div");
    bar.className = "savebar";
    const note = element(bar, "span");
    const warn = element(bar, "span");
    warn.className = "warn";
    warn.setAttribute("role", "status");
    const draft = this.tileDraft ||= {pages: {}, grids: {}, undo: []};
    let tapping = null;  // lumio-card-tap.js
    let core = null;  // lumio-room-core.js; until it loads, energy tiles show their id and cannot be added
    const widget = id => core?.widgetNames(id, isVi(hass()) ? 0 : 1);
    const nameOf = id => id === "clock" ? t("Clock", "Đồng hồ") : id === "weather" ? t("Weather", "Thời tiết") : id === "lumio_house" ? t("Whole home", "Cả nhà") :
      id === "lumio_call" ? t("Call a room", "Gọi phòng") :
      core?.widgetTitle(id, isVi(hass()) ? 0 : 1, true) || hass().states[id]?.attributes.friendly_name || id;
    const boards = () => {
      const all = style().attributes.pages || {};
      const rail = Array.isArray(style().attributes.rail?.boards) ? style().attributes.rail.boards : [];
      const ids = rail.filter(b => b && b.show !== false && typeof b.id === "string").map(b => b.id);
      for (const id of ["home", ...Object.keys(all)]) if (!ids.includes(id)) ids.push(id);
      const label = id => rail.find(b => b.id === id)?.name || hass().areas?.[id]?.name ||
        ({home: t("Home", "Trang chủ"), scenes: t("Scenes", "Ngữ cảnh"), security: t("Security", "An ninh"),
          energy: t("Energy", "Năng lượng")})[id] || id;
      return ids.map(id => [id, label(id)]);
    };
    const current = () => draft.pages[this.tilePage] ?? style().attributes.pages?.[this.tilePage] ?? [];
    const editable = () => this.admin && this.online && known(style());
    // Fine grid only for panels that announce layout v3; others keep the v2 editor as it was.
    const v3 = () => Number(style().attributes.layout_version) >= 3;
    const gridOf = page => {
      const grid = page in draft.grids ? draft.grids[page] : style().attributes.grids?.[page];
      return grid?.cols ? grid : null;
    };
    const dirty = () => Object.keys(draft.pages).length > 0 || Object.keys(draft.grids).length > 0;
    const problems = () => Object.entries(draft.pages).filter(([page]) => gridOf(page))
      .flatMap(([page, tiles]) => [...gridProblems(tiles, gridOf(page))]);
    // The panel refuses a grid on a page without tiles (BUG-1222-HA1).
    const emptyGrid = () => Object.entries(draft.pages).some(([page, tiles]) => gridOf(page) && !tiles.length);
    const edit = (change, grid) => {
      if (!editable()) return;
      // Optimistic concurrency: save against the revision the draft was made from.
      if (!dirty()) draft.revision = style().attributes.revision;
      draft.undo.push(JSON.stringify([draft.pages, draft.grids]));
      if (grid !== undefined) {
        // {} drops a saved grid (§3.1); a grid that only lived in this draft just goes away.
        if (grid || style().attributes.grids?.[this.tilePage]) draft.grids[this.tilePage] = grid || {};
        else delete draft.grids[this.tilePage];
      }
      draft.pages[this.tilePage] = change(current().map(item => ({...item})));
      this.tileIgnored = this.tileSays = null;
      draw(true);
      this.refresh();
    };
    let icons = [], looks = null;
    import(new URL("lumio-room-icons.js?v=4", assetBase).href).then(module => {
      icons = Object.keys(module.ICONS).map(name => "ic_" + name);
      draw(true);
    }).catch(() => {});
    import(new URL("lumio-room-core.js?v=14", assetBase).href).then(module => {
      core = module;
      draw(true);
      arrive();
    }).catch(() => {});
    import(new URL("lumio-card-tap.js?v=2", assetBase).href).then(module => {
      tapping = module;
      this.cardTaps ||= new module.CardTaps();
      draw(true);
    }).catch(() => {});
    import(new URL("lumio-card-look.js?v=1", assetBase).href).then(module => {
      looks = module;
      draw(true);
    }).catch(() => {});
    const openButton = (parent, item) => {
      const open = element(parent, "button", t("Customize this tile", "Tùy chỉnh thẻ này"));
      open.type = "button";
      open.className = "earrange";
      open.insertAdjacentHTML("afterbegin", '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 7H10M14 7H20M4 17H8M12 17H20"/><circle cx="12" cy="7" r="2"/><circle cx="10" cy="17" r="2"/></svg>');
      open.disabled = !editable();
      open.onclick = () => arrange(item);
    };
    // C-053: goes to the panel at once, it is no part of the layout that is saved.
    const tapRow = (row, item) => {
      const tap = style().attributes.card_tap, opens = tapping && this.admin ? this.cardTaps.opens(tap, item.id) : null;
      if (opens === null) return;
      const wrap = element(row, "label"), words = element(wrap, "span", t("Tap to open full screen", "Chạm để mở toàn màn hình"));
      wrap.className = "ttap";
      element(words, "small", opens ? t("Off: only the buttons on the card take a tap. Applies at once, on every page.", "Tắt thì chỉ các nút trên thẻ nhận chạm. Áp dụng ngay, ở mọi trang.") :
        t("Only the buttons on the card take a tap. Applies at once, on every page.", "Chỉ các nút trên thẻ nhận chạm. Áp dụng ngay, ở mọi trang."));
      const on = Object.assign(element(wrap, "input"), {type: "checkbox", checked: opens, disabled: !this.online});
      on.setAttribute("role", "switch");
      on.setAttribute("aria-label", t("Tap to open full screen", "Chạm để mở toàn màn hình") + " · " + nameOf(item.id));
      on.onchange = async () => {
        const send = (...call) => this.currentHass.callService(...call, undefined, false);
        if (await this.cardTaps.set(tap, this.config.device_id, item.id, on.checked, send, () => draw(true))) return;
        warn.hidden = false;
        warn.textContent = t("This card could not be changed. Try again.", "Chưa đổi được cho thẻ này. Hãy thử lại.");
      };
    };
    const candidates = () => {
      const present = new Set(current().map(item => item.id));
      // C-043: robots, water heaters and valves only on panels that say they draw them; older ones drop the tile.
      // C-052: helpers, people and calendars show only where they were put; this list is where that is done.
      const more = [].concat(style().attributes.entity_domains || [], style().attributes.placed_domains || []);
      const entities = Object.entries(hass().entities || {}).filter(([id, entry]) => {
        if (present.has(id) || entry.hidden || entry.hidden_by || entry.disabled_by || entry.entity_category) return false;
        if (!/^(light|cover|climate|fan|humidifier|media_player|lock|switch|sensor|binary_sensor|weather|scene|camera|alarm_control_panel)\./.test(id) && !more.includes(id.split(".")[0])) return false;
        const area = entry.area_id ?? hass().devices?.[entry.device_id]?.area_id;
        return this.tilePage === "home" || !hass().areas?.[this.tilePage] || area === this.tilePage;
      }).map(([id]) => id);
      // C-034, C-049: tiles of the panel's own only on panels that say which ones they draw; older ones would drop the tile.
      const own = core?.widgetForms(core.ownTiles(style().attributes), [...present]) || [];
      const blocks = ["clock", "weather", ...[].concat(style().attributes.widgets || []).filter(id => id === "lumio_house" || id === "lumio_call")];  // C-048, C-059
      return blocks.filter(id => !present.has(id)).concat(own, entities)
        .map(id => [id, nameOf(id)]).sort((a, b) => a[1].localeCompare(b[1]));
    };
    let drawn = "";
    const draw = force => {
      const key = JSON.stringify([style().attributes.revision, style().attributes.pages, style().attributes.rail,
        style().attributes.grids, style().attributes.layout_version, draft.pages, draft.grids, this.tilePage, this.tileSelected,
        editable(), isVi(hass()), this.tileIgnored, icons.length, !!core, style().attributes.energy_tiles, style().attributes.day_tiles, style().attributes.entity_domains, style().attributes.placed_domains, style().attributes.widgets, style().attributes.card_tap, !!style().attributes.card_look, this.online]);
      if (!force && key === drawn) return;
      drawn = key;
      const focus = this.shadowRoot.activeElement?.getAttribute("aria-label");
      const tabs = boards();
      if (!tabs.some(([id]) => id === this.tilePage)) this.tilePage = tabs[0]?.[0];
      pages.replaceChildren(...tabs.map(([id, label]) => {
        const tab = document.createElement("button");
        tab.type = "button";
        tab.textContent = label;
        tab.setAttribute("role", "tab");
        tab.setAttribute("aria-label", label);
        tab.setAttribute("aria-selected", String(id === this.tilePage));
        tab.onclick = () => { this.tilePage = id; this.tileSelected = null; draw(true); };
        return tab;
      }));
      const items = current();
      const grid = gridOf(this.tilePage);
      fineGrid(grid, items);
      ownStyle(grid, items);
      preview.hidden = scroll.hidden = !!grid;
      if (!grid) preview.update({hass: hass(), items, selected: this.tileSelected, base: assetBase, boards: tabs, page: this.tilePage, accent: this.states.accent?.attributes,
        title: tabs.find(([id]) => id === this.tilePage)?.[1] || "", onSelect: id => { this.tileSelected = id; draw(true); }});
      list.replaceChildren(...items.map((item, index) => {
        const row = document.createElement("div");
        row.className = "trow" + (item.id === this.tileSelected ? " sel" : "");
        const pick = element(row, "button");
        pick.type = "button";
        pick.setAttribute("aria-label", t("Select ", "Chọn ") + nameOf(item.id));
        element(pick, "b", nameOf(item.id));
        element(pick, "small", (grid ? item.x + "," + item.y + " · " : "") + item.w + "×" + item.h);
        pick.onclick = () => { this.tileSelected = item.id; draw(true); };
        const seg = element(row, "div");
        seg.className = "seg";
        seg.setAttribute("role", "radiogroup");
        seg.setAttribute("aria-label", t("Tile size", "Cỡ thẻ") + " · " + nameOf(item.id));
        seg.hidden = !!grid;
        for (const [w, h] of SIZES) {
          const size = element(seg, "button", w + "×" + h);
          size.type = "button";
          size.setAttribute("role", "radio");
          size.setAttribute("aria-checked", String(item.w === w && Math.min(item.h, 2) === h));
          size.setAttribute("aria-label", w + "×" + h + " · " + nameOf(item.id));
          size.disabled = !editable();
          size.onclick = () => { this.tileSelected = item.id; edit(list => { list[index] = {...list[index], w, h}; return list; }); };
        }
        const actions = element(row, "div");
        actions.className = "actions";
        for (const [text, label, enabled, change] of [
          ["←", t("Move earlier", "Lên trước"), index > 0, list => { list.splice(index - 1, 0, list.splice(index, 1)[0]); return list; }],
          ["→", t("Move later", "Ra sau"), index < items.length - 1, list => { list.splice(index + 1, 0, list.splice(index, 1)[0]); return list; }],
          ["✕", t("Remove from page", "Bỏ khỏi trang"), true, list => { list.splice(index, 1); return list; }],
        ]) {
          const button = element(actions, "button", text);
          button.type = "button";
          button.setAttribute("aria-label", label + " · " + nameOf(item.id));
          button.disabled = !editable() || !enabled;
          button.hidden = !!grid && text !== "✕";
          button.onclick = () => { this.tileSelected = item.id; edit(change); };
        }
        if (item.id === this.tileSelected) {
          tapRow(row, item);
          if (this.admin && looks?.kindOf(style().attributes.card_look, item.id)) openButton(row, item);  // C-073
        }
        return row;
      }));
      if (addSelect) {
        addSelect.replaceChildren(new Option(t("Add a tile…", "Thêm thẻ…"), ""),
          ...candidates().map(([id, label]) => new Option(label, id)));
        addSelect.disabled = !editable();
      }
      addRow.hidden = !this.admin || !!(this.config.only && this.config.devices);  // the page around it has the button
      const changed = dirty();
      const stale = changed && draft.revision !== style().attributes.revision;
      note.textContent = stale ? t("The panel layout changed meanwhile. Discard to edit the new one.",
        "Bố cục trên màn vừa đổi. Bỏ thay đổi để sửa bản mới.") : emptyGrid() ?
        t("Add at least one tile to the fine grid page to save.", "Thêm ít nhất một thẻ vào trang lưới mịn để lưu.") : problems().length ?
        t("Tiles overlap or run past the grid (red). Fix them to save.", "Thẻ chồng nhau hoặc tràn lưới (viền đỏ). Sửa lại để lưu.") :
        changed ? t("Unsaved changes", "Có thay đổi chưa lưu") :
        t("In sync with the panel", "Đã đồng bộ với màn");
      warn.textContent = this.tileIgnored ? t("Panel skipped: ", "Màn bỏ qua: ") + this.tileIgnored.join(", ") : this.tileSays || "";
      warn.hidden = !warn.textContent;
      undo.disabled = !editable() || !draft.undo.length;
      discard.hidden = !changed;
      bar.hidden = !this.admin;
      if (focus) [...group.querySelectorAll("[aria-label]")].find(el => el.getAttribute("aria-label") === focus)?.focus({preventScroll: true});
    };
    // C-072: the dialog lives beside this card, not in it, so a state that draws the card again does not close it.
    const says = text => { this.tileSays = text; draw(true); };
    const arranged = () => current().find(tile => tile.id === this.arranging);
    const arrange = async item => {
      if (this.arranger?.isOpen || !editable()) return;
      const grid = gridOf(this.tilePage), before = item.id, lang = isVi(hass()) ? 0 : 1, look = core.parseWidget(before)?.form !== "energy_solar";
      const places = [hass().devices?.[this.config.device_id], boards().find(([id]) => id === this.tilePage)?.[1]].map(part => part?.name_by_user || part?.name || part).filter(part => typeof part === "string");
      this.arranging = before;
      let solar, card;
      try {
        if (look) card = await import(new URL("lumio-card-arranger.js?v=2", assetBase).href);
        else solar = await import(new URL("lumio-energy-arranger.js?v=3", assetBase).href);
      } catch (error) {
        console.error("Lumio tile editor", error);
      }
      if (card) {  // C-073: no part of the layout, so also with changes that are not saved
        if (!this.isConnected || this.arranger?.isOpen) return;
        this.arranger = card.arrangeCard({from: this, hass: hass(), lang, panel: this.config.device_id, name: [nameOf(before), ...places].join(" · "), tile: {...item}, grid, look: style().attributes.card_look,
          closed: said => { this.arranger = null; if (said) says(said); }});
        return;
      }
      if (!solar || !solar.canArrange(before)) {
        says(solar ? t("This tile was arranged by a newer version. Update the Lumio integration to change it here.", "Thẻ này được sắp bằng bản mới hơn. Cập nhật tiện ích Lumio để sửa ở đây.") :
          t("This could not be opened. Reload the page and try again.", "Chưa mở được phần này. Tải lại trang rồi thử lại."));
        return;
      }
      if (!this.isConnected || this.arranger?.isOpen) return;
      this.arranger = solar.arrangeSolar({from: this, hass: hass(), lang, panel: this.config.device_id, grid, sizes: SIZES, tile: {...item}, dirty,
        name: places.join(" · "),
        others: () => current().map(tile => tile.id).filter(id => id !== before),
        apply: (id, w, h) => {
          const now = arranged();
          if (!editable() || !now) return t("The panel is offline. Keep this open and try again when it is back.", "Màn đang mất kết nối. Cứ để nguyên đây, có lại thì bấm Xong.");
          if (widgetStyle(id) === "custom") this.tileArranged = {...this.tileArranged, energy_solar: id};
          if (id === before && (grid || now.w === w && now.h === h)) return "";
          this.tileSelected = id;
          edit(tiles => tiles.map(tile => tile.id === before ? {...tile, id, ...!grid && {w, h}} : tile));
          return "";
        },
        closed: () => { this.arranger = null; }});
    };
    const widgetStyle = id => core.parseWidget(id)?.style;
    // The link /lumio-screen/<panel>?card=energy_solar, or ?card=light.living_room: to the page that has the tile, and straight into the dialog.
    const arrive = () => {
      if (!this.tileOpen || !core || !editable()) return;
      const form = this.tileOpen, is = tile => tile.id === form || core.parseWidget(tile.id)?.form === form, on = [this.tilePage, ...boards().map(([id]) => id)].find(id => (draft.pages[id] ?? style().attributes.pages?.[id] ?? []).some(is));
      this.tileOpen = null;
      if (!on) {
        says(form === "energy_solar" ? t("No page of this panel has the Solar tile yet. Add it first, then customize it.", "Màn này chưa có thẻ Điện mặt trời. Thêm thẻ vào một trang trước, rồi tùy chỉnh.") :
          t("No page of this panel has this tile yet. Add it first, then customize it.", "Màn này chưa có thẻ đó. Thêm thẻ vào một trang trước, rồi tùy chỉnh."));
        return;
      }
      this.tilePage = on;
      const item = current().find(is);
      this.tileSelected = item.id;
      draw(true);
      arrange(item);
    };
    // C-034, C-049: style (and house, or day) of the selected tile of the panel's own, from its list. Picking one only swaps the tile's id.
    const ownStyle = (grid, items) => {
      styles.replaceChildren();
      const item = items.find(tile => tile.id === this.tileSelected);
      const choices = item && core?.widgetChoices(core.ownTiles(style().attributes), item.id, items.map(tile => tile.id),
        core.widgetSize(item, grid)) || [];
      styles.hidden = !choices.length;
      if (!choices.length) return;
      const own = core.parseWidget(item.id);
      const radios = (title, list, label, checked) => {
        element(styles, "span", title).className = "hint";
        const row = element(styles, "div");
        row.setAttribute("role", "radiogroup");
        row.setAttribute("aria-label", title + " · " + widget(item.id).form);
        for (const choice of list) {
          const on = checked(choice);
          const reason = on ? "" : choice.used ? t("Already on this page", "Đã có trên trang này") : choice.fits ? "" :
            t("Only at ", "Chỉ có ở cỡ ") + choice.sizes.join(", ").replaceAll("x", "×");
          const pick = element(row, "button", label(choice));
          pick.type = "button";
          pick.setAttribute("role", "radio");
          pick.setAttribute("aria-checked", String(on));
          pick.setAttribute("aria-label", [label(choice), reason].filter(Boolean).join(" · "));
          pick.disabled = !editable() || !!reason;
          if (reason) element(pick, "small", reason);
          pick.onclick = () => {
            if (on) return;
            // C-069: what was arranged on the panel is in the id, so it would be gone with the first look at another style.
            if (own.style === "custom" && own.variant) this.tileArranged = {...this.tileArranged, [own.form]: item.id};
            const id = choice.style === "custom" && this.tileArranged?.[own.form] || choice.id;
            this.tileSelected = id;
            edit(tiles => tiles.map(tile => tile.id === item.id ? {...tile, id} : tile));
          };
        }
      };
      const kinds = [...new Set(choices.map(choice => choice.style))].map(kind =>
        choices.find(choice => choice.style === kind && choice.variant === own.variant) || choices.find(choice => choice.style === kind && !choice.variant) || choices.find(choice => choice.style === kind));
      radios(t("Display style", "Kiểu hiển thị"), kinds, choice => widget(choice.id).style, choice => choice.style === own.style);
      const houses = choices.filter(choice => choice.style === own.style);
      if (houses.length > 1) radios(own.form === "day_count" ? t("Count down to", "Đếm tới ngày nào") : t("Choose a house", "Chọn kiểu nhà"), houses, choice => widget(choice.id).variant,
        choice => widget(choice.id).variant === widget(item.id).variant);
      if (kinds.some(choice => choice.style === "custom") && own.form === "energy_solar") {  // C-072
        openButton(styles, item);
        element(styles, "span", t("Drag the numbers where you want them: battery level, voltage, current. Choose the house and how it looks.",
          "Kéo thả các ô số theo ý bạn: % pin, điện áp, dòng xả. Chọn ngôi nhà và chi tiết của nó.")).className = "hint";
      }
      if (!houses.some(choice => choice.fits)) {
        const standard = widget(own.form).style;
        element(styles, "span", t(`The panel shows ${standard} here: it does not have this style at this size.`,
          `Màn đang vẽ ${standard}: màn không có kiểu này ở cỡ này.`)).className = "hint";
      }
    };
    // The fine grid of the open page: switch and size, a board to drag tiles on, and the selected tile's display options.
    const fineGrid = (grid, items) => {
      fine.hidden = !v3();
      board.hidden = props.hidden = !grid;
      if (!v3()) return;
      fine.replaceChildren();
      const label = (text, control) => {
        const wrap = element(fine, "label");
        element(wrap, "span", text);
        control.setAttribute("aria-label", text);
        control.disabled = !editable();
        wrap.append(control);
        return control;
      };
      const on = label(t("Fine grid", "Lưới mịn"), document.createElement("input"));
      on.type = "checkbox";
      on.setAttribute("role", "switch");
      on.checked = !!grid;
      on.onchange = () => {
        if (on.checked) {
          const {tiles, dropped} = toGrid(items);
          edit(() => tiles, {cols: 12, rows: 6});
          if (dropped.length) {
            warn.hidden = false;
            warn.textContent = t("Did not fit the grid: ", "Không vừa lưới: ") + dropped.map(nameOf).join(", ");
          }
        } else edit(list => toFlow(list, grid), null);
      };
      if (!grid) return;
      const cols = label(t("Columns", "Số cột"), document.createElement("select"));
      cols.append(...GRID_COLS.map(n => new Option(String(n), String(n), false, n === grid.cols)));
      // Same picture on the new column count: x and w scale with it.
      cols.onchange = () => {
        const f = Number(cols.value) / grid.cols;
        edit(list => list.map(tile => ({...tile, x: Math.round(tile.x * f), w: Math.max(1, Math.round(tile.w * f))})),
          {...grid, cols: Number(cols.value)});
      };
      for (const [key, text, low, high] of [["rows", t("Rows", "Số hàng"), 1, 24], ["gap", t("Gap", "Khe"), 0, 32],
        ["margin", t("Margin", "Lề"), 0, 64]]) {
        const input = label(text, document.createElement("input"));
        Object.assign(input, {type: "number", min: low, max: high, step: 1, value: grid[key] ?? ""});
        input.onchange = () => {
          const value = Math.round(Number(input.value));
          const next = {...grid};
          if (input.value === "" && key !== "rows") delete next[key];
          else if (Number.isFinite(value)) next[key] = Math.min(high, Math.max(low, value));
          edit(list => list, next);
        };
      }
      const bad = gridProblems(items, grid);
      board.style.setProperty("--cw", 100 / grid.cols + "%");
      board.style.setProperty("--ch", 100 / grid.rows + "%");
      const place = (node, tile) => Object.assign(node.style, {left: tile.x * 100 / grid.cols + "%", top: tile.y * 100 / grid.rows + "%",
        width: tile.w * 100 / grid.cols + "%", height: tile.h * 100 / grid.rows + "%"});
      const clamp = (value, low, high) => Math.max(low, Math.min(Math.max(low, high), value));
      const commit = (id, next) => { this.tileSelected = id; edit(list => list.map(tile => tile.id === id ? next : tile)); };
      board.replaceChildren(...items.map(item => {
        const tile = document.createElement("button");
        tile.type = "button";
        tile.className = "ft" + (item.id === this.tileSelected ? " sel" : "") + (bad.has(item.id) ? " bad" : "");
        tile.setAttribute("aria-label", t("Tile ", "Thẻ ") + nameOf(item.id));
        tile.setAttribute("aria-description", t("Arrows move, Shift+arrows resize", "Mũi tên để dời, Shift+mũi tên để đổi cỡ") +
          ` · ${item.x},${item.y} ${item.w}×${item.h}`);
        tile.disabled = !editable();
        element(tile, "span", item.name || nameOf(item.id));
        element(tile, "small", `${item.x},${item.y} · ${item.w}×${item.h}`);
        element(tile, "i").className = "grip";
        place(tile, item);
        tile.onpointerdown = event => {
          if (!editable() || event.button) return;
          const resize = event.target.classList.contains("grip");
          const rect = board.getBoundingClientRect();
          const [x0, y0] = [event.clientX, event.clientY];
          let next = item;
          tile.setPointerCapture?.(event.pointerId);
          tile.onpointermove = move => {
            const dx = Math.round((move.clientX - x0) * grid.cols / rect.width);
            const dy = Math.round((move.clientY - y0) * grid.rows / rect.height);
            next = resize ? {...item, w: clamp(item.w + dx, 1, grid.cols - item.x), h: clamp(item.h + dy, 1, grid.rows - item.y)} :
              {...item, x: clamp(item.x + dx, 0, grid.cols - item.w), y: clamp(item.y + dy, 0, grid.rows - item.h)};
            place(tile, next);
          };
          tile.onpointerup = tile.onpointercancel = () => {
            tile.onpointermove = tile.onpointerup = tile.onpointercancel = null;
            if (next !== item) commit(item.id, next);
            else { this.tileSelected = item.id; draw(true); }
          };
        };
        tile.onkeydown = event => {
          const step = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[event.key];
          if (!step || !editable()) return;
          event.preventDefault();
          const [dx, dy] = step;
          commit(item.id, event.shiftKey ? {...item, w: clamp(item.w + dx, 1, grid.cols - item.x), h: clamp(item.h + dy, 1, grid.rows - item.y)} :
            {...item, x: clamp(item.x + dx, 0, grid.cols - item.w), y: clamp(item.y + dy, 0, grid.rows - item.h)});
        };
        return tile;
      }));
      // Display options of the selected tile (§3.2); an empty field sends no key, the panel keeps its default.
      props.replaceChildren();
      const chosen = items.find(item => item.id === this.tileSelected);
      if (!chosen) {
        element(props, "p", t("Select a tile to set its name, icon, text sizes, decimals, chart, accent and alignment.",
          "Chọn một thẻ để đặt tên, icon, cỡ chữ, số thập phân, biểu đồ, màu nhấn và căn chỉnh.")).className = "hint";
        return;
      }
      const set = (key, value) => edit(list => list.map(tile => {
        if (tile.id !== chosen.id) return tile;
        const next = {...tile};
        if (value === "" || value === undefined) delete next[key];
        else next[key] = value;
        return next;
      }));
      const field = (key, text, control, read = control => control.value) => {
        const wrap = element(props, "label");
        element(wrap, "span", text);
        control.setAttribute("aria-label", text + " · " + nameOf(chosen.id));
        control.disabled = !editable();
        if (control.tagName === "SELECT") control.value = String(chosen[key] ?? "");
        else control.value = chosen[key] ?? "";
        control.onchange = () => {
          const value = read(control);
          if (value === null) control.setAttribute("aria-invalid", "true");
          else set(key, value);
        };
        wrap.append(control);
      };
      const input = (attrs = {}) => Object.assign(document.createElement("input"), attrs);
      const select = (options) => {
        const node = document.createElement("select");
        node.append(new Option(t("Panel default", "Mặc định của màn"), ""), ...options.map(([value, text]) => new Option(text, String(value))));
        return node;
      };
      const number = (low, high) => control => control.value === "" ? "" : Math.min(high, Math.max(low, Math.round(Number(control.value)) || low));
      field("name", t("Name", "Tên"), input({maxLength: 64, placeholder: nameOf(chosen.id)}), control => control.value.trim());
      const iconInput = input({placeholder: "ic_ui_home"});
      const list = element(props, "datalist");
      list.id = "lumio-icons";
      list.append(...icons.map(name => new Option(name)));
      iconInput.setAttribute("list", list.id);
      field("icon", t("Icon", "Icon"), iconInput, control => control.value === "" || /^ic_[a-z0-9_]{1,61}$/.test(control.value) ? control.value : null);
      field("name_size", t("Name size (sp)", "Cỡ chữ tên (sp)"), input({type: "number", min: 8, max: 64}), number(8, 64));
      field("value_size", t("Value size (sp)", "Cỡ chữ giá trị (sp)"), input({type: "number", min: 8, max: 160}), number(8, 160));
      field("decimals", t("Decimals", "Số thập phân"), select([0, 1, 2, 3, 4].map(n => [n, String(n)])), number(0, 4));
      field("chart", t("Chart", "Biểu đồ"), select([["auto", t("Automatic", "Tự động")], ["none", t("Hidden", "Ẩn")],
        ...[10, 20, 30, 40, 50, 60, 70, 80, 90].map(n => [n, n + t("% of the height", "% chiều cao")])]),
        control => /^\d+$/.test(control.value) ? Number(control.value) : control.value);
      field("accent", t("Accent (#RRGGBB)", "Màu nhấn (#RRGGBB)"), input({placeholder: "#00C7BE", maxLength: 7}),
        control => control.value === "" || /^#[0-9a-f]{6}$/i.test(control.value) ? control.value.toUpperCase() : null);
      field("align", t("Alignment", "Căn chỉnh"), select([["start", t("Start", "Đầu")], ["center", t("Center", "Giữa")],
        ["end", t("End", "Cuối")]]));
    };
    if (addSelect) addSelect.onchange = () => {
      const id = addSelect.value;
      const grid = gridOf(this.tilePage);
      if (!id) return;
      const start = core?.widgetStart(id);
      if (start) this.tileSelected = id;  // opens its style picker
      if (!grid) {
        edit(list => [...list, {id, ...start || {w: id.startsWith("light.") || id === "weather" || id === "lumio_house" || id === "lumio_call" ? 2 : 1, h: 1}}]);
        return;
      }
      // The panel's own: its size on the 4×3 board in this grid's cells (C-034), smaller only when that does not fit.
      const sizes = start ? [[2, 2], [2, 1], [1, 1]].filter(([, h]) => h <= start.h).map(([w, h]) => [w * grid.cols / 4, Math.max(1, Math.round(h * grid.rows / 3))]) :
        [[3, 1], [1, 1]];
      for (const [w, h] of sizes) {
        const spot = gridSpot(current(), grid, w, h);
        if (spot) return void edit(list => [...list, {id, ...spot, w, h}]);
      }
      addSelect.value = "";
      warn.hidden = false;
      warn.textContent = t("The grid is full. Free some space first.", "Lưới đã đầy. Hãy dọn chỗ trước.");
    };
    const undo = element(bar, "button", t("Undo", "Hoàn tác"));
    undo.type = "button";
    undo.onclick = () => {
      if (!draft.undo.length) return;
      [draft.pages, draft.grids] = JSON.parse(draft.undo.pop());
      draw(true);
      this.refresh();
    };
    const discard = element(bar, "button", t("Discard", "Bỏ thay đổi"));
    discard.type = "button";
    discard.onclick = () => { draft.pages = {}; draft.grids = {}; draft.undo = []; this.tileIgnored = null; draw(true); this.refresh(); };
    const save = this.button(bar, t("Save to panel", "Lưu lên màn"), {admin: true,
      valid: () => known(style()) && Number.isSafeInteger(style().attributes.revision) && dirty() && !emptyGrid() && !problems().length,
      action: async () => {
        const pagesNow = {...(style().attributes.pages || {}), ...draft.pages};
        // Any grid, saved or drafted, makes it a v3 patch: v2 cannot carry placed tiles.
        const fineLayout = v3() && (Object.keys(draft.grids).length > 0 || Object.keys(style().attributes.grids || {}).length > 0);
        const layout = {version: fineLayout ? 3 : 2, revision: draft.revision ?? style().attributes.revision, pages: pagesNow};
        if (Object.keys(draft.grids).length) layout.grids = {...draft.grids};
        const result = await this.currentHass.callService(domain, "set_layout", {device_id: this.config.device_id, layout},
          undefined, true, fineLayout);
        const ignored = result?.response?.ignored;
        this.tileIgnored = Array.isArray(ignored) && ignored.length ? ignored : null;
        draft.pages = {};
        draft.grids = {};
        draft.undo = [];
        draw(true);
      }});
    save.className = "primary";
    if (!addSelect) {
      const choose = element(addRow, "button", t("Choose devices", "Chọn thiết bị"));
      choose.type = "button";
      /** @returns {boolean} may one leave for the Devices view now? If not, this says why. */
      this.mayLeave = () => {
        if (dirty()) {
          // Both views save the whole layout: what is not saved here would come back as a conflict there.
          warn.hidden = false;
          warn.textContent = t("Save to the panel or discard your changes first, then choose devices.",
            "Lưu lên màn hoặc bỏ thay đổi trước, rồi chọn thiết bị.");
          (save.disabled ? discard : save).focus();
          return false;
        }
        return true;
      };
      choose.onclick = event => {
        if (!this.mayLeave()) return;
        globalThis.lumioGo = {to: "devices", panelId: this.config.device_id, page: this.tilePage};
        navigate(event, `${dashboardPath()}/${this.config.devices}`);
      };
    }
    this.bindings.push(() => {
      draw(false);
      arrive();
      if (this.arranger) this.arranger.update(hass(), arranged());
    });
  }

  getCardSize() { return 10; }
}

// Scaled copy of the 1280×720 panel page: rail + 3 fixed rows that overflow to the right (PLAN-033 §3d).
// Tiles come from the room card renderer; without it (e.g. file:// previews) plain named boxes are shown.
let tileModule;
class LumioLayoutPreview extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode: "open"});
    this.offset = 0;
  }
  connectedCallback() {
    if (!this.observer && window.ResizeObserver) {
      this.observer = new ResizeObserver(() => this.fit());
      this.observer.observe(this);
    }
    this.fit();
  }
  disconnectedCallback() {
    this.observer?.disconnect();
    this.observer = null;
  }
  update(data) {
    this.data = data;
    if (!this.stage) {
      const root = this.shadowRoot;
      const css = document.createElement("link");
      css.rel = "stylesheet";
      css.href = new URL("lumio-room.css?v=18", data.base).href;
      const local = document.createElement("style");
      local.textContent = `:host{display:block;position:relative;aspect-ratio:16/9;overflow:hidden;background:#0e1014}
        .pv{position:absolute;left:0;top:0;width:819.2px;height:460.8px;transform-origin:0 0;overflow:hidden;
          background:radial-gradient(55% 60% at 8% 105%,#ff843854,#0000 70%),radial-gradient(45% 50% at 95% -10%,#ffb54733,#0000 70%),linear-gradient(#11141a,#0e1014)}
        .rail{position:absolute;left:0;top:0;bottom:0;width:88px;display:flex;flex-direction:column;align-items:center;gap:6px;padding:12px 0;
          background:#ffffff0d;border-right:1px solid #ffffff0f;color:#aeb6c2;font:500 10.5px/1.2 system-ui,sans-serif}
        .rail .logo{color:#ffb547;margin-bottom:12px} .rail .bs{flex:1;min-height:0;overflow:hidden;display:flex;flex-direction:column;gap:6px} .rail .b{flex:none;width:64px;height:60px;display:grid;place-items:center;align-content:center;gap:4px;
          border-radius:16px;text-align:center;overflow:hidden} .rail .b span{max-width:62px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
        .rail .b.on{background:var(--rail-on,#d6dae0);color:var(--rail-ink,#14171d);font-weight:500} .rail .end{display:grid;justify-items:center;gap:14px}
        .rail .mic{width:48px;height:48px;border-radius:50%;display:grid;place-items:center;background:#1e222a;color:#d8dee6}
        .rail .set{width:48px;height:48px;border-radius:50%;display:grid;place-items:center;background:#ffffff14;color:#d8dee6}
        .pg .more{display:none}
        .wp{position:absolute;inset:-24px} .wp[hidden]{display:none}
        .title{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
        .vp{position:absolute;left:106px;right:22px;top:12px;bottom:18px;overflow:hidden}
        .pg{position:absolute;left:0;top:0;height:100%;display:grid;grid-template-rows:repeat(3,1fr);grid-auto-columns:163.8px;
          grid-auto-flow:column;gap:12px;transition:transform .32s cubic-bezier(0,0,.2,1)}
        .pg .tile{cursor:pointer;animation:none} .pg .tile *{pointer-events:none}
        .pg .tile.sel{box-shadow:inset 0 0 0 2px #ffb547}
        .pg .tile.sel::after{content:"";position:absolute;right:4px;top:50%;width:8px;height:40px;margin-top:-20px;border-radius:4px;background:#ffb547;z-index:3}
        .box{display:flex;align-items:flex-end;font:500 13px system-ui;color:#f2f4f7}`;
      this.stage = document.createElement("div");
      this.stage.className = "pv";
      this.stage.innerHTML = '<div class="wp" hidden></div><div class="rail" aria-hidden="true"></div><div class="title"></div><div class="vp"><div class="pg"></div></div>';
      // Tiles are pictures here; selection happens with the list buttons (keyboard) or a click.
      this.stage.querySelector(".pg").inert = true;
      this.stage.querySelector(".vp").addEventListener("click", event => {
        const hit = [...this.stage.querySelectorAll(".pg .tile")].find(tile => {
          const r = tile.getBoundingClientRect();
          return event.clientX >= r.left && event.clientX <= r.right && event.clientY >= r.top && event.clientY <= r.bottom;
        });
        if (hit) this.data.onSelect?.(hit.dataset.id);
      });
      root.append(css, local, this.stage);
      if (!tileModule) {
        tileModule = import(new URL("lumio-room-tiles.js?v=21", data.base).href).catch(() => null);
      }
      tileModule.then(module => { this.module = module; if (this.data) this.draw(); });
    }
    this.draw();
  }
  draw() {
    const {hass, items, selected, title, boards = [], page, accent, rail = {mic: true, motion: true, settings: true}, wall = null} = this.data;
    const hex = value => /^#[0-9A-F]{6}$/i.test(value || "") ? value : null;
    const color = hex(accent?.color);
    this.stage.style.setProperty("--rail-on", color ? `linear-gradient(135deg,${color},${hex(accent.second) || color})` : "#d6dae0");
    this.stage.style.setProperty("--rail-ink", color && hex(accent.on_accent) || "#14171d");
    this.stage.querySelector(".title").textContent = title;
    // The panel's rail (NavRail.java): logo, one item per board, then voice, motion and settings at the bottom.
    const icon = (name, size) => this.module?.svg(name, size) || "";
    const esc = text => String(text).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"})[c]);
    this.stage.querySelector(".rail").innerHTML = `<div class="logo">${icon("brand_lumio", 36)}</div><div class="bs">` +
      boards.map(([id, name]) => `<div class="b${id === page ? " on" : ""}">${icon(id === "home" ? "ui_home" : "ui_grid", 24)}<span>${esc(name)}</span></div>`).join("") + "</div>" +
      `<div class="end">` + (rail.mic ? `<div class="mic"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">` +
      `<rect x="9" y="3" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg></div>` : "") + (rail.motion ? icon("sensor_motion_detected", 22) : "") +
      (rail.settings ? `<div class="set">${icon("sys_settings", 22)}</div>` : "") + "</div>";
    // The background of the panel (C-020 wallpaper): {color} or {image}, with its blur and dimming; null is Lumio's own.
    const paper = this.stage.querySelector(".wp");
    paper.hidden = !wall;
    paper.style.background = wall?.image ? `center / cover url("${wall.image}")` : wall?.color || "";
    paper.style.filter = wall ? `blur(${wall.blur || 0}px) brightness(${1 - (wall.dim || 0) / 100})` : "";
    const grid = this.stage.querySelector(".pg");
    const language = (hass.locale?.language || "").startsWith("vi") ? 0 : 1;
    const spots = packTiles(items);
    grid.replaceChildren(...items.map((item, index) => {
      const tile = document.createElement("div");
      tile.dataset.id = item.id;
      const at = spots[index];
      tile.style.setProperty("--w", at.w);
      tile.style.setProperty("--h", at.h);
      tile.style.gridColumn = `${at.col + 1} / span ${at.w}`;
      tile.style.gridRow = `${at.row + 1} / span ${at.h}`;
      const state = hass.states?.[item.id] ||
        (item.id === "weather" ? hass.states?.[Object.keys(hass.states || {}).sort().find(id => id.startsWith("weather."))] : undefined);
      const out = this.module?.renderTile({id: item.id, state, lang: language, hass, w: item.w, h: item.h,
        indoor: this.module.indoorLine(items.map(i => hass.states?.[i.id]).filter(Boolean), language),
        editing: true, timeZone: hass.config?.time_zone});
      tile.className = "tile " + (out ? `${out.kind} ${out.size}${out.on ? " on" : ""}` : "box") + (item.id === selected ? " sel" : "");
      if (out) {
        tile.style.setProperty("--acc", `var(--lumio-${out.accent})`);
        tile.innerHTML = out.html;
      } else tile.textContent = state?.attributes?.friendly_name || item.id;
      return tile;
    }));
    this.fit();
  }
  scrollByColumns(columns) {
    const grid = this.stage?.querySelector(".pg");
    if (!grid) return;
    const max = Math.max(0, grid.scrollWidth - grid.parentElement.clientWidth);
    this.offset = Math.min(max, Math.max(0, this.offset + columns * 175.8));
    grid.style.transform = `translateX(${-this.offset}px)`;
  }
  fit() {
    if (this.stage && this.clientWidth) this.stage.style.transform = `scale(${this.clientWidth / 819.2})`;
    this.scrollByColumns(0);
  }
}

// PLAN-100 M5: no empty store. The page is there once Lumio has published a pack; the list is for administrators, and so is the page.
// The first question after a start waits for GitHub, the dashboard does not: a late answer counts the next time it opens.
const STORE_MS = 1000;
const loadNames = () => panelNames || Promise.race([new Promise(resolve => setTimeout(resolve, STORE_MS)),
  (async () => { ({panelNames} = await import(new URL("lumio-room-core.js?v=14", assetBase).href)); })().catch(() => {})]);
const hasStore = hass => !hass.user?.is_admin ? false : Promise.race([new Promise(resolve => setTimeout(resolve, STORE_MS, false)),
  Promise.resolve(hass.callWS?.({type: "lumio_panel/packs/list"})).then(list => list?.status !== "not_published" && list?.packs?.length > 0, () => false)]);

/** The panels that get a page of their own: device id → title. */
function panelPages(hass) {
  const ids = new Set(panelEntities(hass).filter(entry => hass.states[entry.entity_id]).map(entry => entry.device_id));
  for (const device of Object.values(hass.devices || {})) {
    if (hass.user?.is_admin && device.identifiers?.some(([platform]) => platform === domain)) ids.add(device.id);
  }
  const names = panelNames?.(hass);
  return new Map([...ids].map(id => [id, names?.get(id) || panelName(hass.devices?.[id])]));
}
/** All that decides which pages there are and what they are called. */
const pagesKey = hass => JSON.stringify([isVi(hass), !!hass.user?.is_admin, lumioTheme(hass), !!hass.themes?.themes?.Lumio, ...panelPages(hass)]);
let madeWith = null;  // pagesKey of the last dashboard

class LumioDashboard extends HTMLElement {
  /** The pages follow rooms, devices and entities by themselves; a new dashboard only for other pages, as it closes open dialogs. */
  static shouldRegenerate(config, before, now) {
    if (["entities", "devices", "areas", "floors"].every(key => before[key] === now[key])) return false;
    const key = pagesKey(now);
    return key !== madeWith || key !== pagesKey(before);  // `before`: this may not be the dashboard that was made last
  }
  static async generate(config, hass) {
    madeWith = null;
    const [look, store] = await Promise.all([lumioLook(hass), hasStore(hass), loadNames()]), panels = panelPages(hass);
    const vi = isVi(hass), admin = !!hass.user?.is_admin, base = globalThis.location ? dashboardPath() : "";
    const page = (title, path, type, more = {}) => ({type: "panel", title, path, ...more, cards: [{type: "custom:" + type}]});
    // Home is for everyone in the house, so it comes first. The settings of one panel open from the Lumio panels page and lead back there.
    const views = [page(vi ? "Nhà" : "Home", "home", "lumio-house-card"),
      {type: "panel", title: vi ? "Phòng" : "Rooms", path: "spaces", cards: [{type: "custom:lumio-room-card", link: true}]}];
    if (!panels.size) {
      views.unshift({title: "Lumio", type: "panel", cards: [{type: "custom:lumio-state-card", state: "no_panel"}]});
    } else {
      views.push(page(vi ? "Màn Lumio" : "Lumio panels", "panels", "lumio-panels-card"));
      // PLAN-098: one Devices view for all panels. Only an administrator can save there; others still reach it by its address.
      views.push(page(vi ? "Thiết bị" : "Devices", "devices", "lumio-manage-card", admin ? {} : {subview: true, back_path: base + "/panels"}));
      if (store) views.push(page(vi ? "Kho giao diện" : "Lumio store", "store", "lumio-store-card", {icon: "mdi:palette-swatch-variant"}));
      for (const [id, title] of panels) {
        views.push({type: "panel", title, path: id, subview: true, back_path: base + "/panels",
          cards: [{type: "custom:lumio-screen-card", device_id: id}]});
      }
    }
    views.push(page(vi ? "Hướng dẫn" : "Guide", "guide", "lumio-guide-card", {icon: "mdi:help-circle-outline"}));
    for (const view of look ? views : []) {
      if (lumioTheme(hass)) view.theme = "Lumio";
      else if (!hass.themes?.themes?.Lumio) { // a "Lumio" theme of the user's own wins
        view.background = PALETTE["primary-background-color"];
        for (const card of view.cards) card.look = true;
      }
    }
    madeWith = pagesKey(hass);
    return {views};
  }
}

// BUG-1207-146: the strategy's "no panel yet" screen.
class LumioStateCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode: "open"});
  }
  setConfig(config) {
    this.config = config;
    globalThis.lumioPaint(this, config.look);
    this.drawn = null;
  }
  set hass(hass) {
    const key = [isVi(hass), hass?.user?.is_admin === true].join();
    if (key === this.drawn) return;
    this.drawn = key;
    this.shadowRoot.replaceChildren();
    element(this.shadowRoot, "style", styles);
    const main = element(this.shadowRoot, "main");
    main.className = "solo";
    stateBlock(element(main, "section"), noPanelInfo(hass));
  }
  getCardSize() { return 4; }
}

// The pages of the dashboard: Home, Lumio panels, Devices (PLAN-098 Q9). The modules of a page load with its first view; when they
// fail, the other views do not notice.
class LumioPageCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode: "open"});
  }
  setConfig(config) { globalThis.lumioPaint(this, config.look); }
  set hass(hass) {
    this.currentHass = hass;
    if (!this.page) return void this.open();
    try { this.page.update(hass); } catch (error) { this.fail(error); }
  }
  connectedCallback() { this.open(); }
  // The drafts of Devices stay in memory (lumio-manage-draft.js); the next open() finds them.
  disconnectedCallback() {
    this.close();
    this.failed = false;
  }
  close() {
    this.page?.destroy();
    this.page = null;
  }
  async open() {
    if (!this.isConnected || !this.currentHass || this.page || this.failed) return;
    try {
      this.mount ||= (await this.load()).mount;
      if (this.isConnected && !this.page) this.page = this.mount(this.shadowRoot, {hass: this.currentHass, base: dashboardPath(), ...this.options()});
    } catch (error) {
      this.fail(error);
    }
  }
  options() { return {}; }
  fail(error) {
    console.error("Lumio page", error);
    this.close();
    this.failed = true;  // not again with every state
    const vi = isVi(this.currentHass);
    this.shadowRoot.replaceChildren();
    element(this.shadowRoot, "style", styles);
    const main = element(this.shadowRoot, "main");
    main.className = "solo";
    stateBlock(element(main, "section"), {icon: "error", title: this.title[vi ? 0 : 1],
      text: vi ? "Các trang khác của Lumio vẫn dùng được." : "The other Lumio pages still work.", code: errorCode(error),
      actions: [{label: vi ? "Thử lại" : "Try again", onclick: () => {
        // A module that failed stays failed until the page loads again; a page that broke opens anew, with its drafts.
        if (!this.mount) return window.location.reload();
        this.failed = false;
        this.open();
      }}]});
  }
  getCardSize() { return 12; }
}
class LumioHouseCard extends LumioPageCard {
  title = ["Không mở được trang Nhà", "The Home page did not load"];
  load() { return import(new URL("lumio-house.js?v=13", assetBase).href); }
  options() { return {fail: error => this.fail(error)}; }
}
class LumioPanelsCard extends LumioPageCard {
  title = ["Không mở được trang Màn Lumio", "The Lumio panels page did not load"];
  load() { return import(new URL("lumio-panels.js?v=13", assetBase).href); }
  options() { return {fail: error => this.fail(error), addon: lumioUpdate}; }
}
// The page of one panel. On other dashboards people keep using lumio-panel-card, which this page takes its editors from.
class LumioScreenCard extends LumioPageCard {
  title = ["Không mở được trang của màn này", "The page of this panel did not load"];
  setConfig(config) {
    if (!config.device_id) throw new Error("Lumio requires device_id");
    this.config = config;
    super.setConfig(config);
  }
  load() { return import(new URL("lumio-screen.js?v=12", assetBase).href); }
  options() { return screenOptions(this, this.config.device_id, {go: arrival(this.config.device_id)}); }
}
// BUG-1207-142: the Lumio look is for Lumio dashboards only; the switch never touches HA's own theme settings.
const screenOptions = (card, panelId, more = {}) => ({fail: error => card.fail(error), panelId, addon: lumioUpdate, flow: toFlow, look: {
  get: () => lumioLook(card.currentHass),
  set: async on => {
    await card.currentHass.callWS({type: "frontend/set_user_data", key: LOOK_KEY, value: {theme: on ? "lumio" : "ha"}});
    // Regenerate the strategy dashboard so the views pick the choice up.
    card.dispatchEvent(new Event("ll-rebuild", {bubbles: true, composed: true}));
  }}, ...more});
class LumioGuideCard extends LumioPageCard {
  title = ["Không mở được trang Hướng dẫn", "The Guide page did not load"];
  load() { return import(new URL("lumio-guide.js?v=8", assetBase).href); }
  options() { return {fail: error => this.fail(error)}; }
}
class LumioManageCard extends LumioPageCard {
  // Same words as load_fail and load_fail_d in lumio-manage-text.js, which may be the file that did not come.
  title = ["Không mở được trang Thiết bị", "The Devices page did not load"];
  load() { return import(new URL("lumio-manage.js?v=15", assetBase).href); }
  options() { return {grid: {gridSpot, packTiles}, go: arrival("devices")}; }
}

if (!customElements.get("lumio-panel-card")) customElements.define("lumio-panel-card", LumioPanelCard);
if (!customElements.get("lumio-house-card")) customElements.define("lumio-house-card", LumioHouseCard);
if (!customElements.get("lumio-panels-card")) customElements.define("lumio-panels-card", LumioPanelsCard);
if (!customElements.get("lumio-screen-card")) customElements.define("lumio-screen-card", LumioScreenCard);
if (!customElements.get("lumio-guide-card")) customElements.define("lumio-guide-card", LumioGuideCard);
if (!customElements.get("lumio-manage-card")) customElements.define("lumio-manage-card", LumioManageCard);
if (!customElements.get("lumio-state-card")) customElements.define("lumio-state-card", LumioStateCard);
if (!customElements.get("lumio-layout-preview")) customElements.define("lumio-layout-preview", LumioLayoutPreview);
// PLAN-084: lumio-strategy.js usually registers the element first and calls this generator.
globalThis.lumioDashboard = LumioDashboard;
// For the page outside a dashboard (lumio-screen-page.js).
globalThis.lumioScreen = {options: screenOptions, look: lumioLook, load: () => LumioScreenCard.prototype.load()};
if (!customElements.get("ll-strategy-dashboard-lumio")) customElements.define("ll-strategy-dashboard-lumio", LumioDashboard);
// Home Assistant replaces window.customElements while it starts and never asks the one before. This file is often there first,
// so what it registered is registered again.
(first => first.whenDefined?.("home-assistant").then(() => {
  for (const tag of ["lumio-panel-card", "lumio-house-card", "lumio-panels-card", "lumio-screen-card", "lumio-guide-card", "lumio-manage-card", "lumio-state-card", "lumio-layout-preview", "ll-strategy-dashboard-lumio"]) {
    if (!customElements.get(tag)) customElements.define(tag, first.get(tag));
  }
}))(customElements);
window.customStrategies ||= [];
if (Array.isArray(window.customStrategies) && !window.customStrategies.some(strategy => strategy.type === "lumio")) {
  // strategyType lists Lumio under "Community dashboards" in HA's Add dashboard dialog.
  window.customStrategies.push({type: "lumio", strategyType: "dashboard", name: "Lumio",
    description: "Lumio panels and rooms · Panel và các phòng Lumio"});
}
window.customCards ||= [];
if (!window.customCards.some(card => card.type === "lumio-panel-card")) {
  window.customCards.push({type: "lumio-panel-card", name: "Lumio Panel"});
}
