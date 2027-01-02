// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// Lumio room card v4: PLAN-033 tiles (1×1, 2×1, 2×2, 4×2) in the panel's own layout (C-001 pages).
import {DOMAINS, ON_DOMAINS, backCalls, groupByArea, isRunning, offCalls, pickCards, roomReading, dimOpacity, layoutFor, ofPanel, panelLayout, panelSelects, parseWidget} from "./lumio-room-core.js?v=14";
import {renderTile, tapAction, kindOf, esc, svg, indoorLine} from "./lumio-room-tiles.js?v=21";
import {RoomSnapshot} from "./lumio-room-camera.js?v=4";
import "./lumio-font.js?v=1";

const words = {
  spaces: ["Không gian", "Spaces"], areas: ["Khu vực", "Areas"],
  empty: ["Khu vực này chưa có thiết bị để hiển thị.", "No devices to show in this area."],
  noArea: ["Chưa có khu vực nào.", "No areas configured."],
  missing: ["Không tìm thấy khu vực đã chọn.", "The selected area could not be found."],
  emptyHint: ["Gán thiết bị vào khu vực này trong Cài đặt › Khu vực.", "Assign devices to this area in Settings › Areas."],
  noAreaHint: ["Tạo khu vực trong Cài đặt › Khu vực rồi gán thiết bị vào.", "Create areas in Settings › Areas, then assign devices to them."],
  askAdmin: ["Nhờ quản trị viên Home Assistant gán thiết bị.", "Ask your Home Assistant administrator to assign devices."],
  openAreas: ["Mở Khu vực", "Open Areas"],
  failed_view: ["Không hiển thị được mục này", "This part cannot be shown"],
  failed_hint: ["Tải lại trang. Nếu vẫn lỗi, gửi mã này kèm phản hồi.", "Reload the page. If it keeps happening, send this code with your feedback."],
  onCount: ["{0} thiết bị đang bật", "{0} on"], noneOn: ["Đang tắt hết", "Everything is off"], allOff: ["Tắt tất cả", "All off"],
  offDone: ["Đã tắt {0} thiết bị", "Turned off {0}"], back: ["Bật lại", "Turn back on"],
  synced: ["Theo bố cục của màn · rev {0}", "Panel layout · rev {0}"],
  toggle: ["Bật/tắt", "Toggle"], more: ["Chi tiết", "More info"],
  done: ["Đã gửi lệnh", "Command sent"], failed: ["Gửi lệnh thất bại", "Command failed"],
  close: ["Đóng", "Close"], unknown: ["Chưa có dữ liệu", "Unknown"],
  tabs: ["Chọn phòng bằng tab", "Select a room using tabs"], panel: ["Màn Lumio (bố cục)", "Lumio panel (layout)"],
  anyPanel: ["Màn đầu tiên", "First panel"], layout: ["Bố cục thẻ", "Tile layout"],
  layout_panel: ["Theo màn", "Follow the panel"], layout_auto: ["Tự động", "Automatic"],
  backdrop: ["Nền (auto, none, hoặc đường dẫn cục bộ)", "Backdrop (auto, none, or local path)"],
  domains: ["Miền hiển thị, theo thứ tự (cách bằng dấu phẩy)", "Domains in display order (comma-separated)"],
  glass: ["Hiệu ứng kính mờ", "Glass effect"], low_power: ["Chế độ máy yếu", "Low power"],
  invalid: ["Cấu hình không hợp lệ", "Invalid configuration"],
};
const lang = hass => (hass?.locale?.language || hass?.language || "en").startsWith("vi") ? 0 : 1;
const fill = (text, ...args) => text.replace(/\{(\d)\}/g, (_, i) => args[i] ?? "");
const domainOf = id => id.split(".")[0];
const sheet = new URL("./lumio-room.css?v=18", import.meta.url).href;
const HOUR = 3600e3;
const HEX = /^#[0-9A-F]{6}$/;

// C-020 §4: the panel's accent select carries the colours the panel computed; the card never recomputes them.
function panelAccent(hass, deviceId) {
  for (const [id, entry] of panelSelects(hass)) {
    if (deviceId && entry.device_id !== deviceId) continue;
    const attrs = hass.states?.[id]?.attributes;
    if (attrs && [attrs.color, attrs.second, attrs.on_accent].every(v => HEX.test(v))) return attrs;
  }
  return null;
}

function node(tag, parent, className) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  parent?.append(el);
  return el;
}
function shadow(host) {
  const root = host.attachShadow({mode: "open"});
  const css = node("link", root);
  css.rel = "stylesheet";
  css.href = sheet;
  return root;
}
function localUrl(value, prefix = "/") {
  if (typeof value !== "string" || !value) return null;
  try {
    const url = new URL(value, document.baseURI);
    if (/^https?:$/.test(url.protocol) && url.origin === location.origin &&
        !url.username && !url.password && url.pathname.startsWith(prefix)) return url.href;
  } catch { /* Invalid registry or YAML URL. */ }
  return null;
}
function normalize(config, language) {
  const invalid = field => { throw new Error(words.invalid[language] + " · " + field); };
  const defaults = {backdrop: "auto", glass: false, low_power: false, link: false, layout: "panel", domains: DOMAINS};
  const result = {...defaults, ...config};
  if (result.area !== undefined && typeof result.area !== "string") invalid("area");
  if (result.panel !== undefined && typeof result.panel !== "string") invalid("panel");
  if (!["panel", "auto"].includes(result.layout)) invalid("layout");
  if (!["auto", "none"].includes(result.backdrop) &&
      !(typeof result.backdrop === "string" && result.backdrop.startsWith("/lumio_panel_static/") &&
        localUrl(result.backdrop, "/lumio_panel_static/"))) invalid("backdrop");
  for (const flag of ["glass", "low_power", "link"]) if (typeof result[flag] !== "boolean") invalid(flag);
  if (!Array.isArray(result.domains) ||
      result.domains.some(d => typeof d !== "string" || !DOMAINS.includes(d))) invalid("domains");
  result.domains = [...new Set(result.domains)];
  return result;
}

// HA replaces registry objects independently of its much more frequent state updates.
let registry;
function roomIndex(hass) {
  const {entities, areas, devices} = hass;
  if (registry && registry.entities === entities && registry.areas === areas && registry.devices === devices) {
    return registry;
  }
  const groups = groupByArea({areas, devices, entities, states: entities});
  // Home Assistant's own order of areas, which its owner can change and the panel follows too.
  const ids = Object.keys(groups);
  registry = {entities, devices, areas, groups, ids};
  return registry;
}
// Sensors of the same device give plugs their power/energy and locks their battery.
// Sensor ids per device, rebuilt only when HA replaces the entity registry.
let byDevice;
function sibling(hass, id, deviceClass, domain = "sensor") {
  if (!byDevice || byDevice.entities !== hass.entities) {
    byDevice = {entities: hass.entities, map: new Map()};
    for (const [other, entry] of Object.entries(hass.entities || {})) {
      if (!entry.device_id || !["sensor", "binary_sensor"].includes(domainOf(other))) continue;
      if (!byDevice.map.has(entry.device_id)) byDevice.map.set(entry.device_id, []);
      byDevice.map.get(entry.device_id).push(other);
    }
  }
  for (const other of byDevice.map.get(hass.entities?.[id]?.device_id) || []) {
    const state = hass.states?.[other];
    if (domainOf(other) === domain && state?.attributes?.device_class === deviceClass) return state;
  }
  return null;
}
// Same rule as camera_stills.py; a panel's own camera runs on mains.
const onBattery = (hass, id) => !ofPanel(hass.entities?.[id]) &&
  !!(sibling(hass, id, "battery") || sibling(hass, id, "battery", "binary_sensor"));
const number = state => {
  const n = Number.parseFloat(state?.state);
  return Number.isFinite(n) ? n : null;
};
// shortcut: one module-wide cache of 24 h series for 10 min; enough for a few dashboards per browser tab.
const series = new Map();

class LumioRoomCard extends HTMLElement {
  static getStubConfig() { return {type: "custom:lumio-room-card"}; }
  static getConfigElement() { return document.createElement("lumio-room-editor"); }
  getGridOptions() { return {columns: 12, min_columns: 6, rows: "auto"}; }
  getCardSize() { return 6; }

  constructor() {
    super();
    this.root = shadow(this);
    this.config = normalize({}, 1);
    this.tiles = new Map();
    this.cameraTimes = new Map();
    this.forecasts = new Map();
    this.room = node("article", this.root, "room");
    this.bg = node("img", this.room, "backdrop");
    this.bg.alt = "";
    this.bg.loading = "lazy";
    this.bg.hidden = true;
    this.bg.onerror = () => { this.bg.hidden = true; };
    this.overlay = node("div", this.room, "dim");
    this.tabs = node("nav", this.room, "tabs");
    const header = node("header", this.room);
    const titles = node("div", header);
    this.name = node("h2", titles);
    this.sub = node("p", titles, "sub");
    this.summary = node("span", this.sub);
    this.sync = node("span", this.sub, "sync");
    this.allOff = node("button", header, "pill");
    this.allOff.type = "button";
    this.allOff.addEventListener("click", () => this.turnAllOff());
    this.grid = node("div", this.room, "grid");
    // BUG-1207-146: a Lumio empty/error state with the next step, instead of a bare line.
    this.empty = node("div", this.room, "empty");
    this.empty.insertAdjacentHTML("afterbegin", '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 10.5 12 4l9 6.5V20H3z"/><path d="M9 20v-6h6v6"/></svg>');
    this.emptyText = node("p", this.empty);
    this.emptyHint = node("p", this.empty, "hint");
    this.emptyLink = node("a", this.empty, "pill");
    this.emptyLink.addEventListener("click", event => {
      if (event.button || event.metaKey || event.ctrlKey || event.shiftKey) return;
      event.preventDefault();
      history.pushState(null, "", this.emptyLink.getAttribute("href"));
      window.dispatchEvent(new CustomEvent("location-changed", {detail: {replace: false}}));
    });
    this.toast = node("div", this.room, "toast");
    this.toast.setAttribute("role", "status");
    this.dialog = node("dialog", this.root);
    this.dialogTitle = node("h3", this.dialog);
    this.player = node("div", this.dialog);
    this.closeButton = node("button", this.dialog);
    this.closeButton.type = "button";
    this.closeButton.addEventListener("click", () => this.dialog.close());
    this.dialog.addEventListener("close", () => { if (!this.dialog.open) this.endCamera(); });
    this.visibility = () => this.setAwake(!document.hidden);
    this.hide = () => this.setAwake(false);
    this.grid.addEventListener("click", event => this.onClick(event));
    this.grid.addEventListener("change", event => this.onChange(event));
    for (const type of ["pointerdown", "keydown"]) this.grid.addEventListener(type, event => this.holdStart(event));
    for (const type of ["pointerup", "pointercancel", "pointerout", "keyup", "focusout"]) {
      this.grid.addEventListener(type, event => this.holdEnd(event));
    }
    this.grid.addEventListener("pointerdown", event => {
      const tile = event.target.closest?.(".tile");
      if (tile && event.target.matches("input[type=range]")) this.busy = tile.dataset.id;
    });
    // A drag can end outside the grid; the change event of the slider must fire before any repaint.
    this.releaseLater = () => setTimeout(() => this.release(), 0);
    this.grid.addEventListener("pointerdown", event => {
      if (event.target.matches?.("input[type=range]")) window.addEventListener("pointerup", this.releaseLater, {once: true});
    });
  }
  t(key, ...args) { return fill(words[key]?.[this.language] ?? key, ...args); }
  setConfig(config) {
    this.config = normalize(config, lang(this.current));
    this.fromUrl();
    globalThis.lumioPaint?.(this, config.look); // set by the Lumio strategy, see lumio-panel.js
    this.drawn = null;
    this.render();
  }
  set hass(hass) {
    this.current = hass;
    this.render();
  }
  // The Rooms page of the dashboard: its address says which room, so Home can open one and a reload stays there.
  fromUrl() {
    const area = this.config.link && globalThis.location ? new URLSearchParams(location.search).get("area") : null;
    if (area) this.selected = area;
  }
  connectedCallback() {
    this.fromUrl();
    document.addEventListener("visibilitychange", this.visibility);
    window.addEventListener("pagehide", this.hide);
    window.addEventListener("pageshow", this.visibility);
    this.visibility();
    this.render();
  }
  disconnectedCallback() {
    document.removeEventListener("visibilitychange", this.visibility);
    window.removeEventListener("pagehide", this.hide);
    window.removeEventListener("pageshow", this.visibility);
    this.setAwake(false);
    this.clearTiles();
    this.drawn = null;
  }
  setAwake(value) {
    this.awake = value;
    if (!value) {
      this.closeCamera();
      this.clearToast();
      this.holdEnd();
    }
    clearInterval(this.clock);
    this.clock = value && this.isConnected ? setInterval(() => this.tick(), 30000) : null;
    if (!value) this.unsubscribe();
    else if (this.current) {
      // Resubscribe forecasts and refresh series that were skipped while hidden.
      this.drawn = null;
      this.render();
    }
    this.syncCameras();
  }
  tick() {
    for (const tile of this.tiles.values()) if (tile.kind === "clock") this.paint(tile, true);
  }
  syncCameras() {
    for (const tile of this.tiles.values()) tile.camera?.sync();
  }
  clearTiles() {
    for (const tile of this.tiles.values()) tile.camera?.dispose();
    this.tiles.clear();
    this.unsubscribe();
  }
  unsubscribe() {
    for (const off of this.forecasts.values()) off.then?.(stop => stop?.()).catch?.(() => {});
    this.forecasts.clear();
  }
  clearToast() {
    clearTimeout(this.toastTimer);
    this.toast.textContent = "";
    this.request = null;
  }
  async send(domain, service, data, name) {
    this.clearToast();
    const request = this.request = {};
    let message = "done";
    try { await this.current.callService(domain, service, data); }
    catch { message = "failed"; }
    if (request !== this.request || !this.isConnected || !this.awake) return;
    this.say(this.t(message) + (name ? " · " + name : ""));
  }
  // Without the panel's accent (older panel, no cap) the stylesheet's amber stays.
  paintAccent(accent) {
    const key = accent ? accent.color + accent.second + accent.on_accent : "";
    if (key === this.accentKey) return;
    this.accentKey = key;
    for (const [name, value] of [["--lumio-amber", accent?.color], ["--on-amber", accent?.on_accent],
      ["--grad", accent && `linear-gradient(135deg, ${accent.color}, ${accent.second})`]]) {
      if (value) this.style.setProperty(name, value);
      else this.style.removeProperty(name);
    }
  }
  moreInfo(entityId) {
    this.dispatchEvent(new CustomEvent("hass-more-info", {detail: {entityId}, bubbles: true, composed: true}));
  }

  render() {
    try {
      this.renderRoom();
    } catch (error) {
      // Lumio's own error state: a short code, the stack only in the console.
      console.error("Lumio room card", error);
      const code = "LUMIO-" + String(error?.name || "Error").replace(/\W/g, "").slice(0, 16) + "-" +
        [...String(error?.message)].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7).toString(16).slice(-4).padStart(4, "0");
      this.drawn = null;
      this.grid.replaceChildren();
      this.empty.hidden = false;
      this.empty.classList.add("failed");
      this.emptyText.textContent = this.t("failed_view");
      this.emptyHint.textContent = this.t("failed_hint") + " " + code;
      this.emptyLink.hidden = true;
    }
  }
  renderRoom() {
    const hass = this.current;
    if (!hass || !this.isConnected) return;
    const {config} = this;
    const index = roomIndex(hass);
    const layout = config.layout === "panel" ? panelLayout(hass, config.panel) : null;
    this.paintAccent(panelAccent(hass, config.panel || layout?.device_id));
    const order = this.roomOrder(index, layout);
    const area = config.area || (order.includes(this.selected) ? this.selected : order[0]);
    if (!config.area) this.selected = area;
    const language = lang(hass);
    const info = Object.hasOwn(index.areas || {}, area) ? index.areas[area] : null;
    const members = [];
    for (const entry of info ? index.groups[area] : []) {
      const state = hass.states?.[entry.entity_id];
      if (state && config.domains.includes(domainOf(entry.entity_id))) members.push(state);
    }
    this.roomMembers = members;
    const items = info ? layoutFor(layout?.pages, area, pickCards(members, config.domains), hass.states)
      .filter(item => !item.id.includes(".") || parseWidget(item.id) || config.domains.includes(domainOf(item.id))) : [];
    const key = JSON.stringify([area, language, order, items, layout?.revision, config, hass.user?.is_admin]);
    const structural = this.drawn !== key || this.index !== index;
    if (structural) {
      this.drawn = key;
      this.index = index;
      if (this.area !== area || this.language !== language) this.clearToast();
      this.area = area;
      this.language = language;
      this.root.host.lang = language ? "en" : "vi";
      this.drawTabs(index, order, area);
      this.drawRoom(info, area, config, items);
      this.sync.hidden = !layout?.pages || !Array.isArray(layout.pages[area]);
      this.sync.innerHTML = svg("ui_check", 14) + esc(this.t("synced", layout?.revision));
      label(this.allOff, this.t("allOff"));
      this.allOff.innerHTML = svg("sys_power", 18) + esc(this.t("allOff"));
    }
    for (const tile of this.tiles.values()) {
      const state = hass.states?.[tile.stateId];
      const extra = this.extraKey(tile);
      if (structural || tile.state !== state || tile.extra !== extra) {
        tile.state = state;
        tile.extra = extra;
        this.paint(tile);
      }
    }
    this.running = members.filter(s => ON_DOMAINS.includes(domainOf(s.entity_id)) && isRunning(s));
    const temp = roomReading(hass, info, members, "temperature"), hum = roomReading(hass, info, members, "humidity");
    const round = (value, digits) => value.toLocaleString(hass.locale?.language, {maximumFractionDigits: digits});
    const summary = [this.running.length ? this.t("onCount", this.running.length) : this.t("noneOn"), temp !== null && round(temp, 1) + "°",
      hum !== null && round(hum, 0) + "%"].filter(Boolean).join(" · ");
    if (this.summary.textContent !== summary) this.summary.textContent = summary;
    const canStop = offCalls(this.running).length > 0;
    if (this.allOff.hidden !== !canStop) this.allOff.hidden = !canStop;
    const dim = String(dimOpacity(members.filter(s => domainOf(s.entity_id) === "light")));
    if (this.overlay.style.opacity !== dim) this.overlay.style.opacity = dim;
    if (this.dialog.open) {
      if (hass.states[this.expanded]?.state === "unavailable") this.closeCamera();
      else {
        this.labelDialog();
        if (this.live) this.live.hass = hass;
      }
    }
  }
  roomOrder(index, layout) {
    if (this.config.link) {  // rooms with something in them, in the order of the Home page
      const {domains} = this.config, states = this.current.states || {};
      const full = index.ids.filter(id => id === this.selected ||
        index.groups[id].some(({entity_id: entity}) => states[entity] && domains.includes(domainOf(entity))));
      return full.length ? full : index.ids;
    }
    const boards = layout?.rail?.boards?.filter(b => b?.show !== false).map(b => b.id) || [];
    const first = boards.filter(id => index.ids.includes(id));
    return [...first, ...index.ids.filter(id => !first.includes(id))];
  }
  drawTabs(index, order, area) {
    const focused = this.root.activeElement?.dataset.area;
    this.tabs.replaceChildren();
    this.tabs.hidden = !!this.config.area || !order.length;
    label(this.tabs, this.t("areas"));
    if (this.tabs.hidden) return;
    for (const id of order) {
      const tab = node("button", this.tabs, "chip");
      tab.type = "button";
      tab.addEventListener("click", () => {
        if (this.area === id) return;
        this.selected = id;
        if (this.config.link) history.replaceState(history.state, "", location.pathname + "?area=" + encodeURIComponent(id));
        this.render();
      });
      tab.textContent = index.areas[id].name || id;
      tab.dataset.area = id;
      tab.setAttribute("aria-pressed", id === area);
      if (id === focused) tab.focus({preventScroll: true});
    }
  }
  drawRoom(info, area, config, items) {
    this.name.textContent = info?.name || area || this.t("spaces");
    const scenic = !config.low_power && config.backdrop !== "none";
    this.room.classList.toggle("low", config.low_power);
    this.room.classList.toggle("whole", config.link);
    this.room.classList.toggle("scenic", scenic);
    this.room.classList.toggle("glass", config.glass && !config.low_power &&
      !!window.CSS?.supports("backdrop-filter", "blur(1px)"));
    const bg = scenic && localUrl(config.backdrop === "auto" ? info?.picture : config.backdrop);
    if (bg !== this.bgUrl) {
      this.bgUrl = bg;
      this.bg.hidden = !bg;
      if (bg) this.bg.src = bg;
      else this.bg.removeAttribute("src");
    }
    const keep = new Set(items.map(item => item.id));
    for (const [id, tile] of this.tiles) {
      if (!keep.has(id)) {
        tile.camera?.dispose();
        this.tiles.delete(id);
      }
    }
    if (!this.tiles.has(this.expanded)) this.closeCamera();
    const focus = this.root.activeElement;
    this.grid.replaceChildren();
    items.forEach((item, i) => {
      let tile = this.tiles.get(item.id);
      if (!tile) {
        tile = {id: item.id, kind: kindOf(item.id), el: document.createElement("div")};
        tile.el.className = "tile";
        tile.el.dataset.id = item.id;
        this.tiles.set(item.id, tile);
      }
      // Panel block "weather" draws the first weather entity.
      tile.stateId = tile.kind === "weather" && item.id === "weather" ?
        Object.keys(this.current.states).sort().find(id => id.startsWith("weather.")) : item.id;
      tile.w = item.w;
      tile.h = item.h;
      tile.el.style.setProperty("--w", Math.min(item.w, 4));
      tile.el.style.setProperty("--h", item.h);
      tile.el.style.setProperty("--delay", Math.min(i, 6) * 25 + "ms");
      this.grid.append(tile.el);
    });
    this.empty.hidden = !!items.length;
    this.empty.classList.remove("failed");
    if (!items.length) {
      const admin = this.current?.user?.is_admin === true;
      this.emptyText.textContent = this.t(info ? "empty" : config.area ? "missing" : "noArea");
      this.emptyHint.textContent = admin ? this.t(info ? "emptyHint" : "noAreaHint") : this.t("askAdmin");
      this.emptyLink.hidden = !admin;
      this.emptyLink.textContent = this.t("openAreas");
      this.emptyLink.setAttribute("href", info ? "/config/areas/area/" + encodeURIComponent(area) : "/config/areas/dashboard");
    }
    if (focus?.isConnected && this.root.activeElement !== focus) focus.focus({preventScroll: true});
  }
  extraKey(tile) {
    const hass = this.current;
    if (tile.kind === "switch") {
      tile.power = number(sibling(hass, tile.id, "power"));
      tile.energy = number(sibling(hass, tile.id, "energy"));
      return [tile.power, tile.energy, tile.week?.length].join();
    }
    if (tile.kind === "lock") {
      tile.battery = number(sibling(hass, tile.id, "battery"));
      return String(tile.battery);
    }
    if (tile.kind === "sensor" || tile.kind === "weather") return String(tile.dataRev || 0);
    return "";
  }
  paint(tile, force = false) {
    if (this.busy === tile.id && !force) {
      tile.dirty = true;
      return;
    }
    const hass = this.current;
    const state = tile.state;
    if (!state && !["clock", "energy", "house", "call"].includes(tile.kind)) {
      tile.el.hidden = true;
      return;
    }
    tile.el.hidden = false;
    if (tile.kind === "camera" && tile.camera) {
      tile.camera.update(state.state === "unavailable" ? null : localUrl(state.attributes.entity_picture, "/api/camera_proxy/"),
        state.attributes.friendly_name || tile.id, onBattery(hass, tile.id));
      tile.el.classList.toggle("offline", state.state === "unavailable");
      const refresh = tile.el.querySelector("[data-refresh]");
      if (refresh) refresh.hidden = !tile.camera.url || !(this.config.low_power || tile.camera.onDemand || !tile.camera.observer);
      return;
    }
    const zone = hass.config?.time_zone;
    const weatherLine = tile.kind === "clock" ? this.weatherLine() : "";
    const out = renderTile({id: tile.id, state, lang: this.language, hass, w: tile.w, h: tile.h, timeZone: zone,
      power: tile.power, energy: tile.energy, week: tile.week, battery: tile.battery, history: tile.history,
      hourly: tile.hourly, daily: tile.daily, weatherLine,
      // Like the panel: the room's own sensors, else every sensor in Home Assistant.
      indoor: tile.kind === "clock" ? indoorLine(this.roomMembers || [], this.language) || indoorLine(Object.values(hass.states || {}), this.language) : "",
      changed: state?.last_changed ? new Date(state.last_changed).toLocaleTimeString(this.language ? "en-GB" : "vi-VN",
        {hour: "2-digit", minute: "2-digit", timeZone: zone}) : ""});
    const focusKey = this.root.activeElement && tile.el.contains(this.root.activeElement) ?
      this.root.activeElement.getAttribute("aria-label") : null;
    const hit = tapAction(out.kind, state) || (state && tile.id.includes(".") && !["scene", "camera"].includes(out.kind)) ?
      `<button type="button" class="hit" data-hit aria-label="${esc((tapAction(out.kind, state) ? this.t("toggle") : this.t("more")) + " · " + out.name)}"></button>` : "";
    tile.el.className = `tile ${out.kind} ${out.size}${out.on ? " on" : ""}${out.offline ? " offline" : ""}`;
    tile.el.style.setProperty("--acc", `var(--lumio-${out.accent})`);
    tile.el.innerHTML = hit + out.html;
    if (out.offline) for (const el of tile.el.querySelectorAll("button:not(.hit):not(.more), input")) el.disabled = true;
    if (out.kind === "camera") {
      tile.camera = new RoomSnapshot(this, tile.el.querySelector("[data-camera]"), tile.id);
      this.paint(tile);
    }
    if (focusKey) [...tile.el.querySelectorAll("[aria-label]")].find(el => el.getAttribute("aria-label") === focusKey)?.focus({preventScroll: true});
    this.fetchExtras(tile, out.size);
  }
  weatherLine() {
    const id = Object.keys(this.current.states).sort().find(key => key.startsWith("weather."));
    const state = id && this.current.states[id];
    if (!state) return "";
    const t = state.attributes.temperature;
    return `<div class="row wxline">${svg("weather_partly_cloudy", 24)}<b>${Number.isFinite(t) ? Math.round(t) + "°" : ""}</b>` +
      `<span>${esc(this.current.formatEntityState?.(state) || state.state)}</span></div>`;
  }
  fetchExtras(tile, size) {
    if (!this.awake || size === "s") return;
    const hass = this.current;
    if (tile.kind === "sensor" && !(Date.now() - (tile.historyAt || 0) < 10 * 60e3)) this.loadSeries(tile, tile.id, "hour", 24, "mean", "history");
    if (tile.kind === "switch" && !tile.week && size !== "m") {
      const energy = sibling(hass, tile.id, "energy");
      if (energy) this.loadSeries(tile, energy.entity_id, "day", 7, "change", "week");
    }
    if (tile.kind === "weather" && tile.stateId && !this.forecasts.has(tile.stateId) && hass.connection?.subscribeMessage) {
      const features = hass.states[tile.stateId]?.attributes.supported_features || 0;
      const subscribe = type => hass.connection.subscribeMessage(event => {
        tile[type] = event.forecast || [];
        tile.dataRev = (tile.dataRev || 0) + 1;
        this.render();
      }, {type: "weather/subscribe_forecast", forecast_type: type, entity_id: tile.stateId});
      const subs = [features & 2 && subscribe("hourly"), features & 1 && subscribe("daily")].filter(Boolean);
      this.forecasts.set(tile.stateId, Promise.all(subs).then(list => () => list.forEach(stop => stop())));
    }
  }
  async loadSeries(tile, statisticId, period, count, type, field) {
    const cacheKey = [statisticId, period, type].join();
    tile[field + "At"] = Date.now();
    let cached = series.get(cacheKey);
    if (!cached || Date.now() - cached.at >= 10 * 60e3) {
      cached = {at: Date.now(), values: this.fetchSeries(statisticId, period, count, type, field)};
      series.set(cacheKey, cached);
      cached.values.catch(() => { if (series.get(cacheKey) === cached) series.delete(cacheKey); });
    }
    try { tile[field] = await cached.values; } catch { tile[field] = []; }
    tile.dataRev = (tile.dataRev || 0) + 1;
    if (this.isConnected) this.render();
  }
  async fetchSeries(statisticId, period, count, type, field) {
    const span = period === "day" ? 24 * HOUR : HOUR;
    {
      const result = await this.current.callWS({type: "recorder/statistics_during_period",
        start_time: new Date(Date.now() - count * span).toISOString(), statistic_ids: [statisticId],
        period, types: [type]});
      let values = (result?.[statisticId] || []).map(row => row[type]).filter(Number.isFinite);
      if (!values.length && field === "history") {
        const history = await this.current.callWS({type: "history/history_during_period",
          start_time: new Date(Date.now() - 24 * HOUR).toISOString(), entity_ids: [statisticId],
          minimal_response: true, no_attributes: true});
        values = (history?.[statisticId] || []).map(row => Number.parseFloat(row.s)).filter(Number.isFinite).slice(-96);
      }
      return values;
    }
  }

  onClick(event) {
    const tile = this.tiles.get(event.target.closest(".tile")?.dataset.id);
    if (!tile || !tile.state && tile.kind !== "clock") return;
    const target = event.target.closest("button");
    if (!target || target.disabled) return;
    const name = tile.state?.attributes.friendly_name || tile.id;
    if (target.hasAttribute("data-expand")) return this.openCamera(tile.id);
    if (target.hasAttribute("data-more")) return this.moreInfo(tile.stateId);
    if (target.hasAttribute("data-refresh")) {
      tile.camera.complete = false;
      return tile.camera.sync();
    }
    // Screen readers and voice control click without pressing: offer the HA dialog instead.
    if (target.hasAttribute("data-hold")) {
      if (event.detail === 0 && !this.holding && !this.keyHeld) this.moreInfo(tile.stateId);
      return;
    }
    if (target.hasAttribute("data-hit")) {
      const action = tapAction(tile.kind, tile.state);
      if (action) this.send(action[0], action[1], {entity_id: tile.stateId}, name);
      else this.moreInfo(tile.stateId);
      return;
    }
    const act = target.dataset.act;
    if (!act) return;
    const [domain, service] = act.split(".");
    let data = {};
    try { data = target.dataset.data ? JSON.parse(target.dataset.data) : {}; } catch { return; }
    this.send(domain, service, {entity_id: tile.stateId, ...data}, name);
  }
  onChange(event) {
    const input = event.target;
    const tile = this.tiles.get(input.closest?.(".tile")?.dataset.id);
    if (!tile || !input.dataset.act || input.disabled) return;
    const [domain, service] = input.dataset.act.split(".");
    let value = input.valueAsNumber;
    if (input.dataset.field === "volume_level") value = Math.round(value) / 100;
    this.send(domain, service, {entity_id: tile.stateId, [input.dataset.field]: value},
      tile.state?.attributes.friendly_name || tile.id);
    this.release();
  }
  release() {
    const id = this.busy;
    this.busy = null;
    const tile = this.tiles.get(id);
    if (tile?.dirty) {
      tile.dirty = false;
      this.paint(tile);
    }
  }
  // Hold to unlock/lock (PLAN-033: 1 000 ms, release early to cancel). Keyboard: hold Enter or Space.
  holdStart(event) {
    const target = event.target.closest?.("[data-hold]");
    if (!target || target.disabled) return;
    if (event.type === "keydown") {
      if (event.key !== "Enter" && event.key !== " ") return;
      event.preventDefault();
      this.keyHeld = true;
      if (event.repeat || this.holding) return;
    }
    const tile = this.tiles.get(target.closest(".tile").dataset.id);
    this.holdEnd();
    target.classList.add("holding");
    this.holding = {target, timer: setTimeout(() => {
      this.holding = null;
      target.classList.remove("holding");
      const [domain, service] = target.dataset.hold.split(".");
      this.send(domain, service, {entity_id: tile.stateId}, tile.state?.attributes.friendly_name || tile.id);
    }, 1000)};
  }
  holdEnd(event) {
    if (event?.type === "keyup") {
      if (event.key !== "Enter" && event.key !== " ") return;
      setTimeout(() => { this.keyHeld = false; }, 0);
    }
    if (!this.holding) return;
    if (event?.type === "pointerout" && this.holding.target.contains(event.relatedTarget)) return;
    clearTimeout(this.holding.timer);
    this.holding.target.classList.remove("holding");
    this.holding = null;
  }
  async turnAllOff() {
    const before = this.running || [], off = offCalls(before);
    if (!off.length) return;
    const count = off.reduce((n, [, , data]) => n + data.entity_id.length, 0);
    // One wrong touch must not leave the room dark: the way back stands beside the news.
    const back = backCalls(before.filter(state => off.some(([, , data]) => data.entity_id.includes(state.entity_id))));
    await this.sendAll(off, this.t("offDone", count), back.length && {label: this.t("back"), run: () => this.sendAll(back, this.t("done"))});
  }
  async sendAll(calls, text, action) {
    this.clearToast();
    const request = this.request = {};
    const sent = await Promise.allSettled(calls.map(([domain, service, data]) => this.current.callService(domain, service, data)));
    if (request !== this.request || !this.isConnected || !this.awake) return;
    this.say(sent.some(({status}) => status === "rejected") ? this.t("failed") : text, action);
  }
  say(text, action) {
    clearTimeout(this.toastTimer);
    this.toast.textContent = text;
    if (action) {
      const button = node("button", this.toast);
      button.type = "button";
      button.textContent = action.label;
      button.addEventListener("click", action.run);
    }
    this.toastTimer = setTimeout(() => this.clearToast(), action ? 8000 : 2200);
  }

  labelDialog() {
    this.dialogTitle.textContent = this.current.states[this.expanded]?.attributes.friendly_name || this.expanded;
    label(this.dialog, this.dialogTitle.textContent);
    this.closeButton.textContent = this.t("close");
  }
  async openCamera(id) {
    const tile = this.tiles.get(id);
    if (!tile?.camera || tile.state?.state === "unavailable" || this.dialog.open) return;
    this.expanded = id;
    const session = this.cameraSession = {};
    this.labelDialog();
    this.dialog.showModal();
    if (!tile.camera.image.hasAttribute("src")) tile.camera.complete = false;
    this.syncCameras();
    this.showStill(tile.camera.image);
    if (!(tile.state.attributes.supported_features & 2)) return;
    try {
      const helpers = await window.loadCardHelpers();
      if (session !== this.cameraSession || !this.dialog.open) return;
      const live = helpers.createCardElement({type: "picture-entity", entity: id, camera_view: "live",
        show_name: false, show_state: false, tap_action: {action: "none"}, hold_action: {action: "none"}});
      live.hass = this.current;
      this.player.replaceChildren(live);
      this.live = live;
      this.syncCameras();
    } catch { /* The snapshot remains available if HA cannot create a player. */ }
  }
  showStill(image) {
    if (image.hasAttribute("src")) this.player.replaceChildren(image.cloneNode());
    else this.player.textContent = this.t("unknown");
  }
  endCamera() {
    this.cameraSession = this.expanded = this.live = null;
    this.player.replaceChildren();
    this.syncCameras();
  }
  closeCamera() {
    if (!this.dialog.open) return;
    this.dialog.close();
    this.endCamera();
  }
}
function label(el, text) {
  el.setAttribute("aria-label", text);
  el.title = text;
}

class RoomEditor extends HTMLElement {
  constructor() {
    super();
    this.root = shadow(this);
    this.form = node("div", this.root, "editor");
    this.fields = {};
    this.labels = {};
    for (const key of ["area", "panel", "layout", "backdrop", "domains", "glass", "low_power"]) {
      const flag = ["glass", "low_power"].includes(key);
      const row = node("label", this.form, flag ? "flag" : "");
      const caption = this.labels[key] = node("span", row);
      const field = this.fields[key] = node(["area", "panel", "layout"].includes(key) ? "select" : "input", row);
      if (flag) {
        field.type = "checkbox";
        row.insertBefore(field, caption);
      }
      field.addEventListener("change", () => this.change(key));
    }
  }
  setConfig(config) {
    this.config = {...config};
    this.refresh();
  }
  set hass(hass) {
    const update = this.current?.areas !== hass.areas || this.current?.devices !== hass.devices || lang(this.current) !== lang(hass);
    this.current = hass;
    if (update) this.refresh();
  }
  refresh() {
    if (!this.config) return;
    const language = lang(this.current);
    const config = normalize(this.config, language);
    for (const [key, caption] of Object.entries(this.labels)) {
      caption.textContent = words[key === "area" ? "areas" : key][language];
    }
    const select = this.fields.area;
    select.replaceChildren(new Option(words.tabs[language], ""));
    const areas = this.current?.areas || {};
    for (const [id, area] of Object.entries(areas)) select.add(new Option(area.name || id, id));
    if (config.area && !Object.hasOwn(areas, config.area)) select.add(new Option(config.area, config.area));
    select.value = config.area || "";
    const panel = this.fields.panel;
    panel.replaceChildren(new Option(words.anyPanel[language], ""));
    for (const [id, device] of Object.entries(this.current?.devices || {})) {
      if (device.identifiers?.some(([domain]) => domain === "lumio_panel")) panel.add(new Option(device.name_by_user || device.name || id, id));
    }
    if (config.panel && ![...panel.options].some(o => o.value === config.panel)) panel.add(new Option(config.panel, config.panel));
    panel.value = config.panel || "";
    this.fields.layout.replaceChildren(...["panel", "auto"].map(v => new Option(words["layout_" + v][language], v)));
    this.fields.layout.value = config.layout;
    this.fields.backdrop.value = config.backdrop;
    this.fields.domains.value = config.domains.join(", ");
    this.fields.glass.checked = config.glass;
    this.fields.low_power.checked = config.low_power;
  }
  change(key) {
    const field = this.fields[key];
    const config = {...this.config};
    if (field.type === "checkbox") config[key] = field.checked;
    else if (key === "domains") config.domains = field.value.split(",").map(s => s.trim()).filter(Boolean);
    else if ((key === "area" || key === "panel") && !field.value) delete config[key];
    else config[key] = field.value;
    field.setCustomValidity("");
    try {
      const normalized = normalize(config, lang(this.current));
      if (key === "domains") config.domains = normalized.domains;
    } catch (error) {
      field.setCustomValidity(error.message);
      field.reportValidity();
      return;
    }
    this.config = config;
    this.dispatchEvent(new CustomEvent("config-changed", {detail: {config}, bubbles: true, composed: true}));
  }
}

if (!customElements.get("lumio-room-editor")) customElements.define("lumio-room-editor", RoomEditor);
if (!customElements.get("lumio-room-card")) customElements.define("lumio-room-card", LumioRoomCard);
// Home Assistant replaces window.customElements while it starts and never asks the one before. This file is often there first,
// so what it registered is registered again.
(first => first.whenDefined?.("home-assistant").then(() => {
  for (const tag of ["lumio-room-editor", "lumio-room-card"]) {
    if (!customElements.get(tag)) customElements.define(tag, first.get(tag));
  }
}))(customElements);
window.customCards ||= [];
if (!window.customCards.some(card => card.type === "lumio-room-card")) {
  window.customCards.push({type: "lumio-room-card", name: "Lumio Spaces", preview: true});
}
