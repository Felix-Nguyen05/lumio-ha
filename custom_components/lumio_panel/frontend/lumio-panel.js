// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
const domain = "lumio_panel";
const integrationPath = "/config/integrations/integration/" + domain;
let nextActionRequest = 0;
const isVi = hass => (hass.locale?.language || hass.language || "").startsWith("vi");
const known = state => state && !["unknown", "unavailable"].includes(state.state);
const binary = state => ["on", "off"].includes(state?.state);
const panelEntities = hass => Object.values(hass.entities || {}).filter(entity =>
  entity.platform === domain && entity.device_id && !entity.hidden && !entity.hidden_by &&
  !entity.disabled_by
);
const panelName = device => device?.name_by_user || device?.name || "Lumio";
// Shared tile renderer and CSS live next to this script (HA serves them at /lumio_panel_static/).
// HA loads this file as a module (no currentScript), so fall back to its <script> tag, then the static path.
const ownScript = globalThis.document?.currentScript?.src ||
  globalThis.document?.querySelector?.('script[src*="/lumio-panel.js"]')?.src;
const assetBase = globalThis.location ? new URL(ownScript ? "." : "/lumio_panel_static/", ownScript || location.href).href : "";
const SIZES = [[1, 1], [2, 1], [2, 2], [4, 2]];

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
    --lumio-text:var(--primary-text-color,#f2f4f7); --lumio-text-dim:var(--secondary-text-color,#8a93a0);
    --lumio-line:var(--divider-color,#2a303a); --lumio-card-pressed:rgba(127,127,127,.16);
    --lumio-radius:22px; --lumio-font:var(--ha-font-family-body,var(--paper-font-body1_-_font-family,Roboto,sans-serif));
    color:var(--lumio-text); font:16px/1.4 var(--lumio-font); }
  * { box-sizing:border-box; } [hidden] { display:none!important; }
  main { max-width:1200px; margin:auto; padding:12px; display:grid; gap:16px; align-items:start; }
  nav.sections { display:flex; gap:6px; overflow:auto; scrollbar-width:none; min-width:0; }
  nav.sections button { flex:none; border:0; background:none; border-radius:16px; min-height:48px; padding:0 14px;
    color:var(--lumio-text-dim); font-weight:500; text-align:start; }
  nav.sections button[aria-current=page] { background:var(--lumio-grad); color:var(--lumio-on-accent); font-weight:600; }
  .column,.pane { display:flex; flex-direction:column; gap:16px; min-width:0; }
  section,details.group { min-width:0; background:var(--lumio-card); border:1px solid var(--lumio-line);
    border-radius:var(--lumio-radius); padding:16px 18px; }
  h2,h3,p,dl,dd { margin:0; } h2 { font-size:22px; overflow-wrap:anywhere; }
  h3,summary { font-weight:600; } h3 { font-size:13px; letter-spacing:.08em;
    text-transform:uppercase; color:var(--lumio-text-dim); margin-bottom:8px; }
  summary { cursor:pointer; min-height:48px; align-content:center; }
  .row,.head,.actions { display:flex; align-items:center; flex-wrap:wrap; gap:6px 12px; min-height:48px; }
  .head,.row { justify-content:space-between; }
  .fields,.metrics { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:6px 16px; }
  .field { display:grid; align-content:start; min-width:0; font-size:14px; }
  .field,.row,.chip,button,a,p,dd { overflow-wrap:anywhere; }
  .metrics { margin-top:6px; } dt,.hint { font-size:14px; color:var(--lumio-text-dim); }
  dd { font-weight:500; } .chip { font-size:13px; font-weight:600; }
  .lock { border-inline-start:4px solid var(--lumio-accent); padding-inline-start:12px; }
  button,a,select,input,summary { font:inherit; } button,a,select,input:not([type=range]) {
    background:var(--lumio-field); color:var(--lumio-text); border:1px solid var(--lumio-line);
    border-radius:14px; padding:6px 14px; }
  select,input { min-width:0; max-width:100%; min-height:48px; }
  textarea { width:100%; min-height:6em; resize:vertical; font:inherit; background:var(--lumio-field);
    color:var(--lumio-text); border:1px solid var(--lumio-line); border-radius:14px; padding:10px 14px; }
  input[type=range] { width:100%; accent-color:var(--lumio-accent); }
  button,a { font-size:15px; font-weight:600; min-width:48px; min-height:48px; cursor:pointer;
    transition:background-color 120ms cubic-bezier(.4,0,.2,1), transform 140ms cubic-bezier(.4,0,.2,1); }
  a { display:inline-flex; align-items:center; text-decoration:none; }
  button[aria-checked=true] { background:var(--lumio-grad); color:var(--lumio-on-accent); border-color:transparent; }
  :is(a,button):active:not(:disabled) { background:var(--lumio-card-pressed); transform:scale(.96); }
  :focus-visible { outline:3px solid var(--lumio-accent); outline-offset:2px; }
  :disabled { opacity:.45; cursor:default; }
  .danger { border-color:var(--error-color,#ff6b6b); } .error { color:var(--error-color,#ff6b6b); }
  .error.stale { display:flex; align-items:center; gap:12px; padding:10px 14px; border-radius:12px; color:#fff;
    background:var(--error-color,#ff6b6b); font-weight:600; } .error.stale button { margin-left:auto; flex:none; }
  .skeleton { height:20px; position:relative; overflow:hidden; background:var(--lumio-card-pressed); border-radius:8px; }
  .skeleton::after { content:""; position:absolute; inset:0; background:linear-gradient(90deg,transparent,var(--lumio-line),transparent);
    animation:sweep 900ms linear infinite; } @keyframes sweep { from { transform:translateX(-100%); } to { transform:translateX(100%); } }
  @keyframes appear { from { opacity:0; transform:translateY(8px); } to { opacity:1; transform:none; } }
  .pane:not([hidden]) > * { animation:appear 200ms cubic-bezier(0,0,.2,1) both; }
  .chip { padding:4px 10px; border:1px solid var(--lumio-line); border-radius:99px; }
  .chip::before { content:""; display:inline-block; width:8px; height:8px; border-radius:50%; margin-inline-end:6px;
    background:var(--success-color,#3dd6c1); } .chip.offline::before { background:var(--error-color,#ff6b6b); }
  .pages { display:flex; gap:8px; overflow:auto; scrollbar-width:none; margin-bottom:12px; }
  .pages button { flex:none; border-radius:99px; }
  .pages button[aria-selected=true] { background:var(--lumio-grad); color:var(--lumio-on-accent); border-color:transparent; }
  lumio-layout-preview { display:block; border-radius:16px; overflow:hidden; border:1px solid var(--lumio-line); }
  .tlist { display:flex; flex-direction:column; gap:6px; margin-top:12px; }
  .trow { display:grid; grid-template-columns:minmax(0,1fr) auto auto; gap:8px 10px; align-items:center; padding:6px 10px;
    border-radius:16px; background:var(--lumio-field); border:1px solid transparent; }
  .trow.sel { border-color:var(--lumio-accent); }
  .trow b { display:block; } .trow small { color:var(--lumio-text-dim); }
  .trow > button { justify-self:start; border:0; background:none; padding:0; min-height:44px; text-align:start; font-weight:500; }
  .seg { display:inline-flex; gap:2px; padding:3px; border-radius:14px; background:var(--lumio-card); border:1px solid var(--lumio-line); }
  .seg button { border:0; background:none; min-width:44px; min-height:40px; padding:0 8px; border-radius:11px; font-weight:500; }
  .seg button[aria-checked=true] { background:var(--lumio-grad); color:var(--lumio-on-accent); font-weight:600; }
  .trow .actions { min-height:0; gap:6px; } .trow .actions button { min-width:44px; min-height:44px; padding:0; }
  .savebar { position:sticky; bottom:0; display:flex; flex-wrap:wrap; gap:8px 10px; align-items:center; margin-top:12px; padding:10px 12px;
    border-radius:18px; background:var(--lumio-field); border:1px solid var(--lumio-line); }
  .savebar span { flex:1; font-size:14px; color:var(--lumio-text-dim); }
  .savebar .primary { background:var(--lumio-grad); color:var(--lumio-on-accent); border-color:transparent; }
  @container (max-width:899px) { main { max-width:640px; } }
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
    this.layout = null;
    if (this.currentHass) this.hass = this.currentHass;
  }

  disconnectedCallback() {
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
    this.admin = hass.user?.is_admin === true;
    this.actions = this.states.screen?.attributes.panel_actions || [];
    this.online = this.states.screen ? known(this.states.screen) :
      Object.values(this.states).some(known);
    const layout = JSON.stringify([deviceId, isVi(hass), this.admin, this.actions, !!this.states.layout_style?.attributes?.pages,
      entries.map(entry => [entry.translation_key, entry.entity_id])]);
    if (layout !== this.layout) {
      this.layout = layout;
      this.build();
    } else if (this.device === previousDevice &&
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
    if (!Object.keys(this.states).length) {
      const left = element(main, "div");
      const right = element(main, "div");
      left.className = right.className = "column";
      const status = element(left, "p", t("Connecting…", "Đang kết nối…"));
      status.setAttribute("role", "status");
      for (let i = 0; i < 5; i++) element(i < 2 ? left : right, "div").className = "skeleton";
      return;
    }
    // Sections mirror Settings on the panel; only the selected one is shown.
    const nav = element(main, "nav");
    nav.className = "sections";
    nav.setAttribute("aria-label", t("Panel settings", "Cài đặt panel"));
    const content = element(main, "div");
    content.className = "column";
    const sections = [
      ["status", t("Status", "Trạng thái"), parent => this.status(parent)],
      ["appearance", t("Appearance", "Giao diện"), parent => this.appearance(parent)],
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
        if (err?.translation_key === "stale_revision") this.staleBanner();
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
  staleBanner() {
    this.error.replaceChildren();
    this.error.classList.add("stale");
    element(this.error, "span", this.text("The panel layout changed meanwhile. Reload to edit the latest version; unsaved changes here are dropped.",
      "Bố cục trên panel vừa đổi. Tải lại để sửa trên bản mới nhất; thay đổi chưa lưu ở đây sẽ bị bỏ."));
    const reload = element(this.error, "button", this.text("Reload", "Tải lại"));
    reload.type = "button";
    reload.onclick = () => { this.tileDraft = null; this.build(); this.refresh(); };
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
    const offline = element(group, "div");
    offline.className = "row error";
    element(offline, "span", t("Panel offline. Controls are paused.", "Không liên lạc được với panel. Điều khiển tạm khóa."));
    const retry = element(offline, "button", t("Retry", "Thử lại"));
    retry.onclick = () => window.location.reload();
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
    if (this.states.kiosk_locked) metric("Kiosk", () => binary(this.states.kiosk_locked) ?
      (this.states.kiosk_locked.state === "on" ? t("Locked", "Khóa") : t("Temporary exit", "Thoát tạm")) : "—");
    this.bindings.push(() => {
      title.textContent = panelName(this.device);
      offline.hidden = !!this.online;
      chip.classList.toggle("offline", !this.online);
      const transport = this.states.screen?.attributes.link_transport;
      const connection = this.online ? t("Connected", "Đã kết nối") : t("Offline", "Mất kết nối");
      chip.textContent = [connection, transport === "tls" ? "TLS" :
        transport === "app_encryption" ? t("App-layer encryption", "Mã hóa ứng dụng") : ""].filter(Boolean).join(" · ");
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
    if (!settings.length) return;
    const grid = element(this.group(parent, t("Appearance", "Giao diện")), "div");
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
    const group = this.group(parent, t("Panel layout", "Bố cục panel"), true);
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
        t("Waiting for confirmation on the panel…", "Đang chờ xác nhận trên panel…") :
        phase === "wifi_reverted" ? t("Reverted to previous WiFi", "Đã quay về WiFi cũ") : ""].filter(Boolean).join(" · ");
    });
    if (this.admin && this.actions.includes("set_wifi")) {
      this.optionsLink(row, t("Change panel WiFi", "Đổi WiFi cho panel"),
        t("The panel will ask for confirmation for 30 seconds. Stay near the panel.",
          "Panel sẽ hiện hộp thoại xác nhận trong 30 giây. Hãy đứng gần panel."));
      element(group, "p", t("Enter the password in integration options. HA does not store it.",
        "Nhập mật khẩu trong tùy chọn tích hợp. HA không lưu mật khẩu.")).className = "hint";
    }
  }

  administration(parent) {
    const t = this.text.bind(this);
    const state = this.states;
    if (!state.settings_visible && !(this.admin && (state.pin_set || state.pin_reset_pending ||
      state.kiosk_locked || this.actions.includes("set_pin")))) return;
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
  }

  settingsLock(group) {
    const t = this.text.bind(this);
    const label = t("Lock panel Settings", "Khóa Cài đặt trên panel");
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
      confirm: () => locked() ? t("Show Settings on the panel?", "Hiện Cài đặt trên panel?") :
        t("Lock Settings on the panel?", "Khóa Cài đặt trên panel?"),
      action: () => this.panelAction("set_settings_visible", hasEscape ?
        {visible: locked(), escape: escape()} : {visible: locked()})});
    if (hasEscape) {
      this.toggle(block, t("Allow emergency access by holding the logo + PIN", "Cho phép mở khẩn cấp bằng giữ logo + PIN"),
        escape, {admin: true, valid, group: block, confirm: () => escape() ?
          t("Disable emergency access on the panel?", "Tắt mở khẩn cấp trên panel?") :
          t("Allow emergency access on the panel?", "Cho phép mở khẩn cấp trên panel?"),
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
    // Channel C: save queued reports to send by hand (email/Zalo) if the relay stays down.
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

  // PLAN-034 H4: tile layout v2 (C-001 `pages`, `rail`). Edits stay local until "Save to panel".
  tileLayout(parent) {
    const t = this.text.bind(this);
    const style = () => this.states.layout_style;
    if (!style()?.attributes?.pages) return;
    const hass = () => this.currentHass;
    const group = this.group(parent, t("Tile layout", "Bố cục thẻ"));
    const pages = element(group, "div");
    pages.className = "pages";
    pages.setAttribute("role", "tablist");
    pages.setAttribute("aria-label", t("Page", "Trang"));
    const preview = element(group, "lumio-layout-preview");
    const scroll = element(group, "div");
    scroll.className = "row";
    element(scroll, "span", t("Live preview of the 1280×720 panel · 3 rows, scrolls right",
      "Xem trước đúng màn panel 1280×720 · 3 hàng, tràn sang phải")).className = "hint";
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
    const addSelect = element(addRow, "select");
    addSelect.setAttribute("aria-label", t("Add a tile", "Thêm thẻ"));
    const bar = element(group, "div");
    bar.className = "savebar";
    const note = element(bar, "span");
    const draft = this.tileDraft ||= {pages: {}, undo: []};
    const nameOf = id => id === "clock" ? t("Clock", "Đồng hồ") : id === "weather" ? t("Weather", "Thời tiết") :
      hass().states[id]?.attributes.friendly_name || id;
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
    const edit = change => {
      if (!editable()) return;
      // Optimistic concurrency: save against the revision the draft was made from.
      if (!Object.keys(draft.pages).length) draft.revision = style().attributes.revision;
      draft.undo.push(JSON.stringify(draft.pages));
      draft.pages[this.tilePage] = change(current().map(item => ({...item})));
      draw(true);
      this.refresh();
    };
    const candidates = () => {
      const present = new Set(current().map(item => item.id));
      const entities = Object.entries(hass().entities || {}).filter(([id, entry]) => {
        if (present.has(id) || entry.hidden || entry.hidden_by || entry.disabled_by || entry.entity_category) return false;
        if (!/^(light|cover|climate|fan|media_player|lock|switch|sensor|binary_sensor|weather|scene|camera|vacuum|alarm_control_panel)\./.test(id)) return false;
        const area = entry.area_id ?? hass().devices?.[entry.device_id]?.area_id;
        return this.tilePage === "home" || !hass().areas?.[this.tilePage] || area === this.tilePage;
      }).map(([id]) => id);
      return ["clock", "weather"].filter(id => !present.has(id)).concat(entities)
        .map(id => [id, nameOf(id)]).sort((a, b) => a[1].localeCompare(b[1]));
    };
    let drawn = "";
    const draw = force => {
      const key = JSON.stringify([style().attributes.revision, style().attributes.pages, style().attributes.rail,
        draft.pages, this.tilePage, this.tileSelected, editable(), isVi(hass())]);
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
      preview.update({hass: hass(), items, selected: this.tileSelected, base: assetBase,
        title: tabs.find(([id]) => id === this.tilePage)?.[1] || "", onSelect: id => { this.tileSelected = id; draw(true); }});
      list.replaceChildren(...items.map((item, index) => {
        const row = document.createElement("div");
        row.className = "trow" + (item.id === this.tileSelected ? " sel" : "");
        const pick = element(row, "button");
        pick.type = "button";
        pick.setAttribute("aria-label", t("Select ", "Chọn ") + nameOf(item.id));
        element(pick, "b", nameOf(item.id));
        element(pick, "small", item.w + "×" + item.h);
        pick.onclick = () => { this.tileSelected = item.id; draw(true); };
        const seg = element(row, "div");
        seg.className = "seg";
        seg.setAttribute("role", "radiogroup");
        seg.setAttribute("aria-label", t("Tile size", "Cỡ thẻ") + " · " + nameOf(item.id));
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
          button.onclick = () => { this.tileSelected = item.id; edit(change); };
        }
        return row;
      }));
      addSelect.replaceChildren(new Option(t("Add a tile…", "Thêm thẻ…"), ""),
        ...candidates().map(([id, label]) => new Option(label, id)));
      addSelect.disabled = !editable();
      addRow.hidden = !this.admin;
      const dirty = Object.keys(draft.pages).length > 0;
      const stale = dirty && draft.revision !== style().attributes.revision;
      note.textContent = stale ? t("The panel layout changed meanwhile. Discard to edit the new one.",
        "Bố cục trên panel vừa đổi. Bỏ thay đổi để sửa bản mới.") : dirty ? t("Unsaved changes", "Có thay đổi chưa lưu") :
        t("In sync with the panel", "Đã đồng bộ với panel") + " · rev " + style().attributes.revision;
      undo.disabled = !editable() || !draft.undo.length;
      discard.hidden = !dirty;
      bar.hidden = !this.admin;
      if (focus) [...group.querySelectorAll("[aria-label]")].find(el => el.getAttribute("aria-label") === focus)?.focus({preventScroll: true});
    };
    addSelect.onchange = () => {
      const id = addSelect.value;
      if (id) edit(list => [...list, {id, w: id.startsWith("light.") || id === "weather" ? 2 : 1, h: 1}]);
    };
    const undo = element(bar, "button", t("Undo", "Hoàn tác"));
    undo.type = "button";
    undo.onclick = () => {
      if (!draft.undo.length) return;
      draft.pages = JSON.parse(draft.undo.pop());
      draw(true);
      this.refresh();
    };
    const discard = element(bar, "button", t("Discard", "Bỏ thay đổi"));
    discard.type = "button";
    discard.onclick = () => { draft.pages = {}; draft.undo = []; draw(true); this.refresh(); };
    this.button(bar, t("Save to panel", "Lưu lên panel"), {admin: true,
      valid: () => known(style()) && Number.isSafeInteger(style().attributes.revision) && Object.keys(draft.pages).length > 0,
      action: async () => {
        const pagesNow = {...(style().attributes.pages || {}), ...draft.pages};
        await this.panelAction("set_layout", {layout: {version: 2, revision: draft.revision ?? style().attributes.revision, pages: pagesNow}});
        draft.pages = {};
        draft.undo = [];
        draw(true);
      }}).className = "primary";
    this.bindings.push(() => draw(false));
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
      css.href = new URL("lumio-room.css?v=3", data.base).href;
      const local = document.createElement("style");
      local.textContent = `:host{display:block;position:relative;aspect-ratio:16/9;overflow:hidden;background:#0e1014}
        .pv{position:absolute;left:0;top:0;width:819.2px;height:460.8px;transform-origin:0 0;overflow:hidden;
          background:radial-gradient(55% 60% at 8% 105%,#ff843854,#0000 70%),radial-gradient(45% 50% at 95% -10%,#ffb54733,#0000 70%),linear-gradient(#11141a,#0e1014)}
        .rail{position:absolute;left:0;top:0;bottom:0;width:88px;background:#ffffff0d;border-right:1px solid #ffffff0f}
        .rail i{display:block;width:64px;height:64px;margin:18px auto 0;border-radius:18px;background:linear-gradient(135deg,#ffb547,#ff8438)}
        .title{position:absolute;left:106px;top:16px;font:300 26px/1.2 system-ui,sans-serif;color:#f2f4f7}
        .vp{position:absolute;left:106px;right:22px;top:84px;bottom:18px;overflow:hidden}
        .pg{position:absolute;left:0;top:0;height:100%;display:grid;grid-template-rows:repeat(3,1fr);grid-auto-columns:163.8px;
          grid-auto-flow:column dense;gap:12px;transition:transform .32s cubic-bezier(0,0,.2,1)}
        .pg .tile{cursor:pointer;animation:none} .pg .tile *{pointer-events:none}
        .pg .tile.sel{box-shadow:inset 0 0 0 2px #ffb547}
        .pg .tile.sel::after{content:"";position:absolute;right:4px;top:50%;width:8px;height:40px;margin-top:-20px;border-radius:4px;background:#ffb547;z-index:3}
        .box{display:flex;align-items:flex-end;font:600 13px system-ui;color:#f2f4f7}`;
      this.stage = document.createElement("div");
      this.stage.className = "pv";
      this.stage.innerHTML = '<div class="rail"><i></i></div><div class="title"></div><div class="vp"><div class="pg"></div></div>';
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
        tileModule = import(new URL("lumio-room-tiles.js?v=2", data.base).href).catch(() => null);
      }
      tileModule.then(module => { this.module = module; if (this.data) this.draw(); });
    }
    this.draw();
  }
  draw() {
    const {hass, items, selected, title} = this.data;
    this.stage.querySelector(".title").textContent = title;
    const grid = this.stage.querySelector(".pg");
    const language = (hass.locale?.language || "").startsWith("vi") ? 0 : 1;
    grid.replaceChildren(...items.map(item => {
      const tile = document.createElement("div");
      tile.dataset.id = item.id;
      tile.style.setProperty("--w", item.w);
      tile.style.setProperty("--h", item.h);
      const state = hass.states?.[item.id] ||
        (item.id === "weather" ? hass.states?.[Object.keys(hass.states || {}).sort().find(id => id.startsWith("weather."))] : undefined);
      const out = this.module?.renderTile({id: item.id, state, lang: language, hass, w: item.w, h: item.h,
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

class LumioDashboard extends HTMLElement {
  static async generate(config, hass) {
    const entries = panelEntities(hass).filter(entry => hass.states[entry.entity_id]);
    const ids = new Set(entries.map(entry => entry.device_id));
    for (const device of Object.values(hass.devices || {})) {
      if (hass.user?.is_admin && device.identifiers?.some(([platform]) => platform === domain)) ids.add(device.id);
    }
    const views = Array.from(ids, id => {
      const diagnostics = entries.filter(entry => entry.device_id === id && entry.entity_category === "diagnostic")
        .map(entry => entry.entity_id);
      const card = {type: "custom:lumio-panel-card", device_id: id};
      if (diagnostics.length) card.diagnostics = {type: "entities", entities: diagnostics, show_header_toggle: false};
      const view = {type: "panel", title: panelName(hass.devices?.[id]), path: id, cards: [card]};
      if (hass.themes?.themes?.Lumio) view.theme = "Lumio";
      return view;
    });
    if (!views.length) {
      const cards = [{type: "markdown", content: isVi(hass) ?
        "Chưa có panel Lumio. Bật ghép nối trên panel rồi thêm tích hợp." :
        "No Lumio panel yet. Enable pairing on the panel, then add the integration."}];
      if (hass.user?.is_admin) cards.push({type: "button", name: isVi(hass) ? "Thêm tích hợp" : "Add integration",
        icon: "mdi:plus", tap_action: {action: "navigate", navigation_path: "/config/integrations/dashboard/add?domain=lumio_panel"}});
      views.push({title: "Lumio", cards});
    }
    const cards = Object.entries(hass.areas || {})
      .sort(([a, left], [b, right]) => (left.name || a).localeCompare(right.name || b) || a.localeCompare(b))
      .map(([area]) => ({type: "custom:lumio-room-card", area}));
    // HA can supply areas after generating the view. The unpinned card follows those updates.
    if (!cards.length) cards.push({type: "custom:lumio-room-card"});
    const spaces = {title: isVi(hass) ? "Không gian" : "Spaces", path: "spaces",
      icon: "mdi:floor-plan", type: "panel", cards: [{type: "vertical-stack", cards}]};
    if (hass.themes?.themes?.Lumio) spaces.theme = "Lumio";
    views.push(spaces);
    return {views};
  }
}

if (!customElements.get("lumio-panel-card")) customElements.define("lumio-panel-card", LumioPanelCard);
if (!customElements.get("lumio-layout-preview")) customElements.define("lumio-layout-preview", LumioLayoutPreview);
if (!customElements.get("ll-strategy-dashboard-lumio")) customElements.define("ll-strategy-dashboard-lumio", LumioDashboard);
window.customStrategies ||= [];
if (Array.isArray(window.customStrategies) && !window.customStrategies.some(strategy => strategy.type === "lumio")) {
  window.customStrategies.push({type: "lumio", name: "Lumio"});
}
window.customCards ||= [];
if (!window.customCards.some(card => card.type === "lumio-panel-card")) {
  window.customCards.push({type: "lumio-panel-card", name: "Lumio Panel"});
}
