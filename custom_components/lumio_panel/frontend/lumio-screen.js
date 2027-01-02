// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// The page of one panel: what it shows now, the few things people come for, and every setting in the six groups of Settings on the panel.
// lumio-screen-data.js says what is where; here each kind of row gets its control. The editors for the screensaver and the tiles are the
// ones of lumio-panel-card, one part of that card each. Loaded by lumio-screen-card (dashboard) and lumio-screen-page.js (the link on
// the device page of Home Assistant).
import {tapApart} from "./lumio-card-tap.js?v=2";
import {h, icon, openHa, setAttr} from "./lumio-dom.js?v=7";
import {shot} from "./lumio-help.js?v=4";
import {Page} from "./lumio-page.js?v=12";
import {panels} from "./lumio-panels-data.js?v=6";
import {PHOTO, battery, bubble, picture, poster} from "./lumio-screen-art.js?v=3";
import {COLORS, DELAYS, UNLOCKS, callFor, cannotRestart, contextOf, health, heatsOf, known, outline, search, tapOf, valueOf} from "./lumio-screen-data.js?v=6";
import {wordsFor} from "./lumio-screen-text.js?v=7";
import {Voices} from "./lumio-voices.js?v=5";
import {endWork, startWork} from "./lumio-work.js?v=4";

const CSS = new URL("./lumio-screen.css?v=5", import.meta.url).href;
const INTEGRATION = "/config/integrations/integration/lumio_panel";
const HOLD_MS = 2500;  // a control keeps the user's value until the panel has reported it
const PLACE = "lumio-screen";  // sessionStorage: the group and page that were open last
const MAX_UPLOAD = 15 * 1024 * 1024;
const TYPES = "image/jpeg,image/png,image/webp";

class Screen extends Page {
  held = new Map();    // key → {value, until}: what the user has just set
  thumbs = new Map();  // image id → blob address, "" on its way, null: did not come
  packs = [];          // the themes of the store, for their pictures
  query = "";
  inside = false;      // on a narrow page: a group is open, not the list of groups

  constructor(root, options) {
    super(root, options, "screen-page");
    Object.assign(this, {id: options.panelId, alone: !!options.alone, addon: options.addon || (() => null), look: options.look, flow: options.flow || (items => items)});
    root.insertBefore(h("link", {rel: "stylesheet", href: CSS}), this.el);
    let place = {};
    try { place = JSON.parse(sessionStorage.getItem(PLACE)) || {}; } catch { /* first visit, or no storage */ }
    if (options.go) { place = {group: "look", page: "tiles"}; this.tilePage = options.go.page; this.tileOpen = options.go.card; this.inside = true; }
    this.place = place;
    this.el.oninput = event => this.#input(event.target, false);
    this.el.onchange = event => this.#input(event.target, true);
    this.el.onsubmit = event => { event.preventDefault(); this.#speak(event.target); };
    this.el.onkeydown = event => this.#keys(event);
    this.look?.get().then(on => { this.dashLook = on; this.redraw(); }, () => {});
    import("./lumio-manage-data.js?v=14").then(data => { this.data = data; this.redraw(); }, () => {});
    if (this.admin) this.voices = new Voices(this);
    if (this.admin) this.hass.callWS?.({type: "lumio_panel/packs/list"}).then(list => { this.packs = list.packs || []; this.redraw(); }, () => {});
    this.draw();
  }
  destroy() {
    super.destroy();
    this.voices?.stop();
    for (const url of this.thumbs.values()) if (url) URL.revokeObjectURL(url);
  }

  // ---- what there is ----

  #read() {
    this.s = wordsFor(this.lang);
    this.list = panels(this.hass);
    this.panel = this.list.find(({id}) => id === this.id);
    if (!this.panel) return;
    this.c = contextOf(this.panel, {admin: this.admin, alone: this.alone, addon: this.addon(this.hass), heats: heatsOf(this.hass, this.id), voices: !!this.voices?.list});
    this.groups = outline(this.c);
    this.group = this.groups.find(({id}) => id === this.place.group) || this.groups[0];
    this.page = this.group?.pages.find(({id}) => id === this.place.page) || this.group?.pages[0];
  }
  value(key) {
    const held = this.held.get(key);
    if (held && held.until < Date.now()) this.held.delete(key);
    if (key === "dash_look") return this.dashLook === undefined ? null : this.dashLook ? "on" : "off";
    return this.held.get(key)?.value ?? valueOf(key, this.panel);
  }
  get accent() { return this.panel.states.accent?.attributes?.color || COLORS.amber; }
  get linkId() { return this.hass.devices?.[this.id]?.identifiers?.find(([domain]) => domain === "lumio_panel")?.[1]; }
  /** The name of an option as Home Assistant has it in the user's language. */
  option(key, value) {
    const pack = key === "theme" && this.packs.find(({package: name}) => name === "lumio-pack-" + value);
    return this.s(`${key}_${value}`) || pack?.name?.[this.lang ? "en" : "vi"] || this.hass.formatEntityState?.(this.panel.states[key], value) || value;
  }

  // ---- presses ----

  acts = {
    other: el => this.open(el.dataset.id),
    leave: () => history.length > 1 ? history.back() : openHa("/config/devices/device/" + encodeURIComponent(this.id)),
    group: el => { this.#go(el.dataset.id, el.dataset.page); this.inside = true; this.query = ""; this.draw(); this.#top(); },
    page: el => { this.#go(this.group.id, el.dataset.id); this.draw(); },
    list: () => { this.inside = false; this.draw(); this.#top(); },
    show: el => { this.showing = el.dataset.id; this.draw(); },
    toggle: el => this.#set(el.dataset.id, el.getAttribute("aria-checked") === "true" ? "off" : "on"),
    choose: el => this.#choose(el.dataset.id, el.dataset.value),
    power: () => this.#set("power", this.panel.dark ? "on" : "off"),
    say: () => this.#say(),
    work: () => this.panel.work ? endWork(this, [this.panel]) : startWork(this, this.panel, this.list),
    copy: async () => {
      const {copyFrom} = await import("./lumio-copy.js?v=4");
      if (!this.gone) copyFrom(this, this.panel, async () => {});
    },
    info: el => this.info(el.dataset.id),
    store: () => this.open("store"),
    integration: () => openHa(INTEGRATION),
    use: el => this.#wallpaper({type: "image", image: el.dataset.id}),
    out: async el => {
      if (!await this.ask(this.s("photo_out_ask"), this.s("photo_out_yes"))) return;
      const failed = await this.send([["lumio_panel", "remove_wallpaper_image", {device_id: this.id, image_id: el.dataset.id}]]);
      if (failed) this.say(failed);
    },
    kiosk: () => this.#kiosk(),
    // rows of the kind "act"
    arrange: () => {
      const editor = this.el.querySelector("lumio-panel-card[data-only=layout]");
      if (editor?.mayLeave && !editor.mayLeave()) return;
      globalThis.lumioGo = {to: "devices", panelId: this.id, page: editor?.tilePage || this.tilePage || "home"};
      this.open("devices");
    },
    picture: () => this.info(this.panel.states.picture.entity_id),
    voice_open: () => openHa(INTEGRATION),
    reader: el => this.voices.choose(el.dataset.id),
    hear: el => this.voices.hear(el.dataset.id),
    readers: el => { this.voices.open.add(el.dataset.id); this.draw(); },
    who: el => { this.voices.who = el.dataset.id; this.draw(); },
    live: () => this.voices.turn(),
    live_pick: el => this.voices.chooseLive(el.dataset.id),
    live_who: el => { this.voices.talkWho = el.dataset.id; this.draw(); },
    address: () => openHa(INTEGRATION),
    pin_new: () => openHa(INTEGRATION),
    wifi_change: async () => { if (await this.ask(this.s("wifi_change"), this.s("open"), [h("small", {}, this.s("wifi_change_d"))])) openHa(INTEGRATION); },
    pin_reset: async () => {
      if (await this.ask(this.s("pin_reset_ask", this.panel.name), this.s("pin_reset_go"), [h("small", {}, this.s("pin_reset_d"))])) this.#tell(["lumio_panel", "reset_pin", {device_id: this.id}]);
    },
    ha_page: () => openHa("/config/devices/device/" + encodeURIComponent(this.id)),
    screenshot: () => this.#shoot(),
    screenshot_save: () => this.#save(),
    restart_app: () => this.#press("restart_app", "restart"),
    reboot: () => this.#press("reboot", "restart"),
    revoke_access: () => this.#press("revoke_access", "revoke_go"),
  };

  #go(group, page) {
    this.place = {group, page};
    this.showing = null;
    this.voices?.stop();
    if (page === "voice") this.voices?.load();  // it may have been changed on the panel meanwhile
    try { sessionStorage.setItem(PLACE, JSON.stringify(this.place)); } catch { /* it opens at the first page then */ }
  }
  #top() { if (this.narrow) window.scrollTo(0, 0); }
  get narrow() { return this.el.clientWidth <= 940; }

  /** Sends one command; the panel's own reason is told when it refuses. */
  async #tell(call, text = this.t("sent")) { const failed = await this.send([call]); this.say(failed || text); return !failed; }
  async #press(key, yes) {
    const {s, panel} = this;
    if (await this.ask(s(key + "_ask", panel.name), s(yes), [h("small", {}, s(key + "_d"))])) this.#tell(["button", "press", {entity_id: [panel.states[key].entity_id]}]);
  }

  async #set(key, value) {
    if (key === "dash_look") {
      this.dashLook = value === "on";
      this.draw();
      return void this.look.set(this.dashLook).catch(() => { this.dashLook = !this.dashLook; this.say(this.t("failed")); this.draw(); });
    }
    if (!this.panel?.online) return;
    this.held.set(key, {value, until: Date.now() + HOLD_MS});
    this.draw();
    setTimeout(() => this.redraw(), HOLD_MS + 50);
    const failed = await this.send([callFor(key, value, this.panel)]);
    if (failed) { this.held.delete(key); this.say(failed); this.draw(); }
  }
  #choose(key, value) {
    // Without a picture of one's own there is nothing to choose yet: ask for one.
    if (key === "wallpaper" && ["image", "album"].includes(value) && !this.photos.length) return this.el.querySelector("input[type=file]")?.click();
    if (String(this.value(key)) !== value) this.#set(key, this.panel.states[key].entity_id.startsWith("number.") ? Number(value) : value);
  }

  #input(input, done) {
    const {key} = input.dataset;
    if (input.type === "search") { this.query = input.value; return this.draw(); }
    if (!key) return;  // a field of a dialog, which reads it itself
    if (input.type === "file") {
      if (!done) return;  // "input" comes first: emptied then, there is no file left at "change"
      if (input.files[0]) this.#upload(input.files[0]);
      input.value = "";  // so that the same file can be chosen again
      return;
    }
    if (input.type === "color") { if (done) this.#wallpaper({type: "color", color: input.value}); return; }
    if (input.type !== "range") return;
    const value = input.valueAsNumber;
    if (done) return void this.#set(key, value);
    this.held.set(key, {value, until: Infinity});
    this.draw();
  }
  /** Arrows move between the choices of a group, as between radio buttons. */
  #keys(event) {
    const step = {ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1}[event.key], from = event.target;
    if (!step || !["radio", "tab"].includes(from.getAttribute?.("role"))) return;
    const all = [...from.parentNode.children].filter(el => el.getAttribute("role") === from.getAttribute("role") && !el.disabled);
    event.preventDefault();
    all[(all.indexOf(from) + step + all.length) % all.length]?.focus();
  }

  // ---- messages, speech, the lock ----

  async #say() {
    const {s, panel} = this, write = !!panel.states.notify, aloud = this.admin && this.c.has("speak");
    const text = h("textarea", {maxlength: 200, rows: 3, placeholder: s("say_hint"), "aria-label": s("say_text")});
    const ways = [write && "show", aloud && "speak"].filter(Boolean).map((way, i) => h("input", {type: "radio", name: "say_how", value: way, checked: !i}));
    const more = [h("label.field", {}, h("b", {}, s("say_text")), text),
      ways.length > 1 && h("fieldset.field", {}, h("legend", {}, s("say_how")), h("div.chips", {}, ways.map(input => h("label.chip", {}, input, h("span", {}, s("say_" + input.value))))))].filter(Boolean);
    if (!await this.ask(s("say_ask", panel.name), this.t("send"), more)) return;
    const message = text.value.trim();
    if (!message) return;
    if (ways.find(input => input.checked)?.value === "speak") return void this.#tell(["lumio_panel", "speak", {device_id: this.id, message}], s("said"));
    // The large card with Seen and Reply; Home Assistant sends an older panel a plain notification instead (C-050).
    let how;
    try { how = (await this.hass.callWS({type: "lumio_panel/message/send", to: [this.id], text: message})).results[this.id]; }
    catch (error) { return this.say(this.t(error?.code === "rate_limited" ? "went_slow" : "failed")); }
    this.say(how === "sent" ? s("said") : this.t("failed"));
  }
  async #speak(form) {
    const input = form.querySelector("input"), message = input?.value.trim();
    if (message && await this.#tell(["lumio_panel", "speak", {device_id: this.id, message}], this.s("said"))) input.value = "";
  }
  async #kiosk() {
    const {s, panel} = this;
    if (panel.states.kiosk_locked.state !== "on") return void this.#tell(["lumio_panel", "set_kiosk", {device_id: this.id, enabled: true}]);
    const times = UNLOCKS.map((minutes, i) => h("input", {type: "radio", name: "kiosk_time", value: minutes, checked: i === 1}));
    if (!await this.ask(s("kiosk_ask", panel.name), s("kiosk_open"), [h("small", {}, s("kiosk_d")),
      h("div.chips", {}, times.map(input => h("label.chip", {}, input, h("span", {}, s("minutes", input.value)))))])) return;
    const minutes = Number(times.find(input => input.checked).value);
    this.#tell(["lumio_panel", "set_kiosk", {device_id: this.id, enabled: false, minutes}], s("kiosk_done", minutes));
  }

  // ---- a picture of what the panel shows (C-063) ----

  get #shot() {
    const state = this.panel.states.screen_picture, path = state?.attributes?.entity_picture;
    return known(state) && /^\/(?!\/)/.test(path || "") ? {at: state.state, masked: !!state.attributes.masked, url: this.hass.hassUrl ? this.hass.hassUrl(`${path}&state=${state.state}`) : `${path}&state=${state.state}`} : null;
  }
  async #shoot() {
    if (this.shooting) return;
    this.shooting = true;
    this.draw();
    const failed = await this.send([["button", "press", {entity_id: [this.panel.states.screenshot.entity_id]}]]);
    this.shooting = false;
    if (failed) this.say(failed);
    this.draw();
  }
  async #save() {
    const {at, url} = this.#shot;
    try {
      const response = await fetch(url);
      if (!response.ok) throw new Error(response.status);
      const file = URL.createObjectURL(await response.blob()), stamp = new Date(at), two = n => String(n).padStart(2, "0");
      const link = this.el.appendChild(h("a", {href: file, hidden: true, download: `lumio-${stamp.getFullYear()}${two(stamp.getMonth() + 1)}${two(stamp.getDate())}-${two(stamp.getHours())}${two(stamp.getMinutes())}.jpg`}));
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(file), 60000);
    } catch { this.say(this.t("failed")); }
  }
  #screen() {
    const {s, panel, shooting} = this, shot = this.#shot;
    return h("div.s-screen", {"data-k": "screenshot"},
      shot && h("img", {src: shot.url, alt: s("screenshot"), "data-k": "picture"}),
      shot && h("small", {"data-k": "said"}, [s("screenshot_at", this.moment(shot.at)), shot.masked && s("screenshot_masked")].filter(Boolean).join(" ")),
      h("div.line", {"data-k": "line"}, h("button.btn", {"data-a": "screenshot", disabled: !panel.online || !!shooting}, icon("sys_display", 20), s(shooting ? "screenshot_busy" : shot ? "screenshot_again" : "screenshot_go")),
        shot && h("button.btn", {"data-a": "screenshot_save"}, icon("ui_arrow_down", 20), s("screenshot_save"))));
  }

  // ---- pictures of the house as the background ----

  get photos() {
    const {images = [], image} = this.panel.states.wallpaper?.attributes || {};
    return images?.length ? images : image ? [image] : [];
  }
  async #wallpaper(data) {
    const failed = await this.send([["lumio_panel", "set_wallpaper", {device_id: this.id, ...data}]]);
    if (failed) this.say(failed);
  }
  async #upload(file) {
    const {s, hass} = this;
    if (file.size > MAX_UPLOAD) return this.say(s("too_large"));
    this.uploading = true;
    this.draw();
    let failed = "";
    try {
      const body = new FormData();
      body.append("file", file, file.name);
      const response = await hass.fetchWithAuth("/api/lumio_panel/wallpaper/" + encodeURIComponent(this.linkId), {method: "POST", body});
      const reply = await response.json().catch(() => ({}));
      // aiohttp answers an oversized body with a bare 413.
      if (!response.ok) failed = s(response.status === 413 ? "too_large" : reply.error?.code || "") || this.t("failed");
      else failed = await this.send([["lumio_panel", "add_wallpaper_image", {device_id: this.id, image_id: reply.id, use: "image"}]]);
    } catch { failed = this.t("failed"); }
    this.uploading = false;
    this.say(failed || s("photo_added"));
    this.draw();
  }
  /** The picture itself, for administrators only (the view that serves it says so). */
  #thumb(id) {
    if (!this.thumbs.has(id) && this.admin && String(id).startsWith("h-")) {
      this.thumbs.set(id, "");
      this.hass.fetchWithAuth(`/api/lumio_panel/wallpaper/${encodeURIComponent(this.linkId)}/${id}`).then(response => { if (!response.ok) throw new Error(response.status); return response.blob(); })
        .then(blob => this.thumbs.set(id, this.gone ? "" : URL.createObjectURL(blob)), () => this.thumbs.set(id, null)).then(() => this.redraw());
    }
    return this.thumbs.get(id) || null;
  }

  // ---- the page ----

  view() {
    this.#read();
    const {s, panel} = this;
    if (!panel) return [h("div.none", {}, icon("sys_display", 40), h("b", {}, s("not_found")), h("p", {}, s("not_found_d")), h("button.btn", {"data-a": "integration"}, s("open_ha")))];
    const {page} = this, saver = !!panel.states.screensaver_preset || !!panel.states.screensaver_theme;
    if (!this.showing) this.showing = page?.show || this.shown || "home";
    if (this.showing === "saver" && !saver) this.showing = "home";
    this.shown = this.showing;
    setAttr(this.el, "data-in", this.inside && "yes");
    setAttr(this.el, "data-wall", page?.show && !(page.id === "saver" && this.admin && panel.states.screensaver_preset) ? "yes" : "no");
    return [this.#bar(), h("div.s-cols", {"data-k": "cols"}, h("div.s-side", {}, this.#wall(saver), this.#find(), this.#menu()),
      h("div.s-main", {}, this.#head(), panel.online ? this.#quick() : this.#gone(), this.#health(), this.#title(), this.#tabs(), page && this.#cards(), h("p.s-foot", {}, s("author"))))].filter(Boolean);
  }

  #bar() {
    const {s, list} = this;
    if (!this.alone && list.length < 2) return null;
    return h("nav.s-bar", {"data-k": "bar", "aria-label": s("panels")}, this.alone && h("button.btn.s-leave", {"data-a": "leave"}, icon("ui_arrow_left", 20), s("back_ha")),
      list.length > 1 && list.map(({id, name, online}) => h("button.s-panel" + (online ? "" : ".off"), {"data-a": "other", "data-id": id, "data-k": id, "aria-current": id === this.id && "page"}, h("i"), name)));
  }

  #status() {
    const {t, panel} = this;
    if (panel.status === "updating") return panel.percent === null ? t("st_update") : t("st_update_at", panel.percent);
    if (panel.status === "off") return panel.since ? t("st_since", this.moment(panel.since)) : t("st_off");
    return t(panel.status === "wait" ? "st_wait" : panel.work ? "st_work" : panel.dark ? "st_dark" : "st_on");
  }
  #head() {
    const {panel} = this;
    return h("header.s-head", {}, h("h1", {}, panel.name), h("p.state." + (panel.work ? "updating" : panel.status), {}, h("i"),
      h("span", {}, [this.#status(), panel.area !== panel.name && panel.area].filter(Boolean).join(" · "))));
  }
  #gone() {
    const {s, panel} = this, wait = panel.status === "wait";
    return h("div.s-note", {"data-k": "gone", role: "status"}, icon(wait ? "ui_warning" : "sys_link_off"), h("p", {}, s(wait ? "wait_note" : "gone_note")), wait && this.admin && h("button.btn", {"data-a": "integration"}, s("open_ha")));
  }

  // the panel as it hangs on the wall

  #wall(saver) {
    const {s, panel, showing} = this, {states} = panel, over = !panel.online ? ["sys_link_off", "glass_off"] : panel.dark && this.value("power") !== "on" ? ["sys_power", "glass_dark"] : panel.work ? ["sys_settings", "glass_work"] : null;
    const simple = states.simple_mode?.state === "on", scene = states.screensaver_theme?.state;
    const inner = showing === "saver" ? states.screensaver_preset ? this.#part("saver_preview") : h("img.s-full", {src: poster(scene) || poster("glass"), alt: ""})
      : simple ? h("img.s-full", {src: picture("simple_mode", "on", this.#art).front, alt: s("see_simple")}) : h("lumio-layout-preview", {"data-k": "home", "aria-hidden": "true"});
    return h("section.s-wall", {"data-k": "wall", "aria-label": s("now")}, h("div.s-frame", {}, h("div.s-glass", {}, inner, over && h("div.s-over", {"data-k": over[1]}, icon(over[0], 30), h("span", {}, s(over[1]))))),
      saver && h("div.s-seg", {role: "group", "aria-label": s("see")}, ["home", "saver"].map(id => h("button", {"data-a": "show", "data-id": id, "data-k": id, "aria-pressed": String(showing === id)}, s("see_" + id)))),
      simple && showing === "home" && h("small", {"data-k": "simple"}, s("see_simple")));
  }
  /** One part of the settings card; settle() gives it its configuration. */
  #part(only) { return h("lumio-panel-card", {"data-k": "part-" + only, "data-only": only}); }

  #quick() {
    const {s, t, panel} = this, {states} = panel, work = this.admin && states.maintenance;
    const slides = [states.backlight && ["level", "sys_brightness", 1], states.volume && ["volume", "dev_speaker_on", 0]].filter(Boolean);
    return h("div.s-quick", {"data-k": "quick"}, slides.map(([key, name, min]) => h("label.s-slide", {"data-k": key}, icon(name, 22), h("span", {}, s(key)), this.#range(key, s(key), min, 100, 1), h("output", {}, `${this.value(key) ?? "–"}%`))),
      h("div.line", {}, states.backlight && h("button.btn", {"data-a": "power"}, icon("sys_power", 20), t(panel.dark ? "wake" : "sleep")),
        (states.notify || this.admin && this.c.has("speak")) && h("button.btn", {"data-a": "say"}, bubble(20), s("say")),
        work && h("button.btn" + (panel.work ? ".main" : ""), {"data-a": "work"}, icon("sys_settings", 20), t(panel.work ? "work_end" : "work")),
        this.admin && states.layout_style && this.list.length > 1 && h("button.btn", {"data-a": "copy"}, icon("ui_devices", 20), t("copy"))));
  }
  #health() {
    const {s} = this, items = health(this.c);
    return items.length > 0 && h("div.s-health", {"data-k": "health"}, items.map(({id, icon: name, mark, say, args = [], level, to}) =>
      h("button" + (level && "." + level), {"data-a": "group", "data-id": to[0], "data-page": to[1], "data-k": id}, mark ? battery(20, ...mark) : icon(name, 20), h("small", {}, s(id)), h("b", {}, s(say, ...args)))));
  }

  // the six groups

  #find() {
    const {s, query} = this, hits = query.trim() ? search(this.groups, query, s) : null;
    return h("div.s-find", {"data-k": "find"}, h("label", {}, icon("ui_search", 20), h("input", {type: "search", placeholder: s("find"), "aria-label": s("find"), autocomplete: "off"})),
      hits && h("div.s-hits", {"data-k": "hits"}, hits.map(({group, page, key, title, where}) => h("button", {"data-a": "group", "data-id": group, "data-page": page, "data-k": group + page + key}, h("b", {}, title), h("small", {}, where))),
        !hits.length && h("p", {}, s("find_none"))));
  }
  #menu() {
    const {s} = this;
    // Someone who is no administrator has less in some groups: name what there is, not what is missing.
    const inside = (id, pages) => this.admin ? s(id + "_d") : (pages.length > 1 ? pages.map(page => s("t_" + page.id)) : pages[0].cards.map(card => s(card.id))).join(", ");
    return h("nav.s-menu", {"data-k": "menu", "aria-label": s("groups"), hidden: !!this.query.trim()}, this.groups.map(({id, icon: name, pages}) =>
      h("button", {"data-a": "group", "data-id": id, "data-k": id, "aria-current": id === this.group.id && "true"}, h("span.pic", {}, icon(name)), h("span.what", {}, h("b", {}, s(id)), h("small", {}, inside(id, pages))), icon("ui_chevron_right", 18))));
  }
  #title() {
    const {s, group} = this;
    return group && h("div.s-title", {"data-k": "title"}, h("button", {"data-a": "list", "aria-label": s("back")}, icon("ui_arrow_left", 24)), h("h2", {}, s(group.id)));
  }
  #tabs() {
    const {s, group, page} = this;
    return group?.pages.length > 1 && h("div.s-tabs", {"data-k": "tabs", role: "tablist", "aria-label": s(group.id)}, group.pages.map(({id}) =>
      h("button", {role: "tab", "data-a": "page", "data-id": id, "data-k": id, "aria-selected": String(id === page.id)}, s("t_" + id))));
  }
  #cards() {
    const {s, page} = this;
    return h("div.s-cards", {"data-k": "cards-" + page.id}, page.cards.map(card => {
      const rows = card.rows.flatMap(item => this.#row(item)).filter(Boolean);
      if (card.plain) return h("div", {"data-k": card.id}, rows);
      return h("section.s-card" + (card.careful ? ".careful" : ""), {"data-k": card.id}, h("h3", {}, card.careful && icon("ui_warning", 20), s(card.id)), s(card.id + "_d") && card.rows.some(item => item.bare || item.key !== card.id) && h("p", {}, s(card.id === "reader" && this.voices.talk && this.voices.live ? this.voices.talk.own ? "reader_live_d" : "reader_both_d" : card.id + "_d")), h("div.s-rows", {}, rows));
    }));
  }

  // one row

  #row(item) {
    const {s, panel} = this, {kind, key} = item;
    const live = panel.online || item.own || item.always, sets = ["switch", "range", "pics", "chips", "colors", "delay"].includes(kind), value = sets ? this.value(key) : null;
    const off = !live || !item.own && sets && value === null;
    const line = (control, more = "", text = s(key + "_d")) => h("div.s-row" + more, {"data-k": key}, h("div.s-what", {}, h("b", {}, s(key)), text && h("small", {}, text)), control);
    switch (kind) {
      case "switch": {
        const apart = key.startsWith("tap_") && tapApart(tapOf(panel), key.slice(4));
        return line(h("button.switch", {"data-a": "toggle", "data-id": key, role: "switch", "aria-checked": String(value === "on"), "aria-label": s(key), disabled: off || key === "dash_look" && value === null}, h("i")), "", apart ? s("tap_apart", apart) : undefined);
      }
      case "range": return line(this.#scale(item, value, off), ".wide");
      case "pics": return this.#pics(item, value, off);
      case "colors": return this.#colors(item, value, off);
      case "delay": return line(this.#delays(key, value, off), ".wide");
      case "chips": {
        const all = panel.states[key]?.attributes?.options || [];
        return all.length ? line(this.#chips(key, all.map(id => [id, this.option(key, id)]), value, off), ".wide", s(`${key}_${value}_d`)) : null;
      }
      case "fact": { const [text, level] = this.#fact(key); return text ? line(h("span.s-value" + (level ? "." + level : ""), {}, text)) : null; }
      case "act": {
        const old = key === "reboot" && cannotRestart(panel);
        const button = h("button.btn" + (item.red ? ".s-red" : ""), {"data-a": key, disabled: !live || old}, item.icon && icon(item.icon, 20), s(item.button));
        return item.bare ? h("div.s-only", {"data-k": key}, button) : line(button, "", old ? s("reboot_old") : undefined);
      }
      case "embed": return this.#part(key);
      case "reader": return this.voices.view(this.voices.saving);
      case "live": return this.voices.liveView(this.voices.saving);
      case "photos": return this.#photos();
      case "color": return line(h("input", {type: "color", "data-key": key, "aria-label": s(key), disabled: !live, "data-now": (panel.states.wallpaper?.attributes?.color || "#1a1e25").toLowerCase()}));
      case "speak": return h("form.say", {"data-k": key}, h("input", {type: "text", maxlength: 200, placeholder: s("speak_hint"), "aria-label": s("speak"), autocomplete: "off", disabled: !live}), h("button.btn", {type: "submit", disabled: !live}, s("speak_go")));
      case "kiosk": { const locked = panel.states.kiosk_locked.state === "on"; return line(h("button.btn", {"data-a": "kiosk", disabled: !live || !known(panel.states.kiosk_locked)}, s(locked ? "kiosk_open" : "kiosk_close"))); }
      case "work": return this.#work();
      case "version": return this.#version(item);
      case "test": return this.#test();
      case "shot": return this.#screen();
      case "heat": return this.c.heats.map(({id, name, state}) => h("div.s-row", {"data-k": id}, h("div.s-what", {}, h("b", {}, name)), h("span.s-value", {}, this.hass.formatEntityState?.(state) || state.state)));
      default: return null;
    }
  }

  #range(key, label, min, max, step) {
    const now = this.value(key) ?? min, at = max > min ? (now - min) / (max - min) * 100 : 0;
    return h("input", {type: "range", min, max, step, "data-key": key, "data-now": now, style: `--v:${at}%`, "aria-label": label, disabled: !this.panel.online || this.value(key) === null});
  }
  #scale({key, min, max, unit = "", signed}, value) {
    const own = this.panel.states[key]?.attributes || {}, low = min ?? own.min ?? 0, high = max ?? own.max ?? 100;
    const text = value === null ? "–" : (signed && value > 0 ? "+" : "") + value + (unit || (own.unit_of_measurement === "%" ? "%" : ""));
    return h("div.s-scale" + (signed ? ".mid" : ""), {}, this.#range(key, this.s(key), low, high, own.step ?? 1), h("output", {}, text));
  }
  #delays(key, value, off) {
    const {s} = this, {min = 15, max = 3600} = this.panel.states[key]?.attributes || {};
    const say = seconds => seconds < 60 ? s("seconds", seconds) : seconds % 3600 === 0 ? s("hours", seconds / 3600) : seconds % 60 ? `${s("minutes", Math.floor(seconds / 60))} ${s("seconds", seconds % 60)}` : s("minutes", seconds / 60);
    // One set on the panel itself may lie between ours.
    const all = [...new Set([...DELAYS.filter(seconds => seconds >= min && seconds <= max), ...value === null ? [] : [value]])].sort((a, b) => a - b);
    return this.#chips(key, all.map(seconds => [seconds, say(seconds)]), value, off);
  }
  #chips(key, all, value, off) {
    return h("div.s-chips", {role: "radiogroup", "aria-label": this.s(key)}, all.map(([id, text]) => h("button", {role: "radio", "data-a": "choose", "data-id": key, "data-value": id, "data-k": id, "aria-checked": String(id === value), disabled: off}, text)));
  }
  #colors({key}, value, off) {
    const options = this.panel.states[key]?.attributes?.options || Object.keys(COLORS);
    return h("div.s-colors", {"data-k": key, role: "radiogroup", "aria-label": this.s(key)}, options.filter(id => COLORS[id]).map(id =>
      h("button", {role: "radio", "data-a": "choose", "data-id": key, "data-value": id, "data-k": id, "aria-checked": String(id === value), disabled: off, style: `--c:${COLORS[id]}`}, h("i"), h("span", {}, this.option(key, id)))));
  }

  get #art() {
    const {states} = this.panel, {background} = states.screensaver_preset?.attributes || {};
    return {s: this.s, lang: this.lang, accent: this.accent, color: states.wallpaper?.attributes?.color, scene: background?.scene || states.screensaver_theme?.state};
  }
  #pics({key, options, skip = []}, value, off) {
    const {s} = this, all = (options || this.panel.states[key]?.attributes?.options || []).filter(id => !skip.includes(id)), art = this.#art;
    const need = key === "wallpaper" && !this.photos.length && !this.admin ? ["image", "album"] : [];
    const store = key === "theme" && this.admin && !this.alone && this.packs.length > 0;
    return h("div.s-pics" + (all.length > 5 ? "" : all.length === 5 ? ".five" : ".few"), {"data-k": key, role: "radiogroup", "aria-label": s(key)}, all.map(id =>
      h("button.s-pick", {role: "radio", "data-a": "choose", "data-id": key, "data-value": id, "data-k": id, "aria-checked": String(id === value), disabled: off || need.includes(id)}, this.#image(key, id, art), h("span.name", {}, this.option(key, id)))),
      store && h("button.s-pick.more", {"data-a": "store", "data-k": "more"}, h("span.img", {}, icon("ui_add", 30)), h("span.name", {}, s("more"))));
  }
  #image(key, id, art) {
    if (key === "theme" && id !== "default") {
      const pack = this.packs.find(({package: name}) => name === "lumio-pack-" + id), url = this.#packPicture(pack?.thumb?.sha256);
      return h("span.img", {}, url ? h("img", {src: url, alt: "", "data-k": "front"}) : icon("sys_theme", 28));
    }
    const {back, front, side} = picture(key, id, art), own = key === "wallpaper" && ["image", "album"].includes(id) && this.photos.length ? this.#thumb(this.panel.states.wallpaper.attributes.image || this.photos[0]) : null;
    return h("span.img" + (side ? ".side" : ""), {}, back && h("img", {src: own || back, alt: "", loading: "lazy", "data-k": "back"}), front && h("img", {src: front, alt: "", "data-k": "front"}), !back && !front && icon("sys_screensaver", 28));
  }
  #packPicture(sha) {
    if (!sha) return null;
    const id = "pack " + sha;
    if (!this.thumbs.has(id)) {
      this.thumbs.set(id, "");
      this.hass.fetchWithAuth("/api/lumio_panel/packs/image/" + sha).then(response => { if (!response.ok) throw new Error(response.status); return response.blob(); })
        .then(blob => this.thumbs.set(id, this.gone ? "" : URL.createObjectURL(blob)), () => this.thumbs.set(id, null)).then(() => this.redraw());
    }
    return this.thumbs.get(id) || null;
  }

  #photos() {
    const {s, photos, panel} = this, {state, attributes: {image} = {}} = panel.states.wallpaper, live = panel.online && !this.uploading;
    return h("div.s-row.wide", {"data-k": "photos"}, h("div.s-what", {}, h("b", {}, s("photos")), h("small", {}, s(photos.length ? "photos_d" : "photos_none"))),
      h("div.s-photos", {}, photos.map((id, i) => h("div.s-photo", {"data-k": id},
        h("button", {"data-a": "use", "data-id": id, "aria-pressed": String(state === "image" && id === image), "aria-label": s("photo_use", i + 1), disabled: !live}, this.#thumb(id) ? h("img", {src: this.#thumb(id), alt: ""}) : h("span", {}, s("photo_n", i + 1))),
        h("button.x", {"data-a": "out", "data-id": id, "aria-label": s("photo_out", i + 1), disabled: !live}, icon("ui_close", 16)))),
      h("label.btn.s-file" + (live ? "" : ".off"), {"data-k": "add"}, icon("ui_add", 20), h("span", {}, s(this.uploading ? "photo_adding" : "photo_add")), h("input", {type: "file", accept: TYPES, "data-key": "photo", disabled: !live}))));
  }

  #work() {
    const {s, t, panel} = this, {work} = panel, facts = work && [work.reason, work.until ? t(work.late ? "work_late" : "work_until", this.moment(work.until)) : work.since && t("work_since", this.moment(work.since))].filter(Boolean).join(". ");
    return [h("div.s-row", {"data-k": "work"}, h("div.s-what", {}, h("b", {}, s(work ? "work_yes" : "work_no")), facts && h("small", {}, facts)),
      h("button.btn" + (work ? ".main" : ""), {"data-a": "work", disabled: !panel.online}, s(work ? "work_off" : "work_on"))), h("div.s-shot", {"data-k": "shot"}, shot(this, "maintenance", t("work_shot")))];
  }

  /** What the panel found out about itself (C-062), part by part. A part or reason of a later app has no words here: its mark tells. */
  #test() {
    const {s} = this, {state, attributes: {parts, tested_at: at} = {}} = this.panel.states.self_test;
    const row = (id, title, text, mark) => h("div.s-row", {"data-k": id}, h("div.s-what", {}, h("b", {}, title), text && h("small", {}, text)),
      mark && h("span.s-value" + ({pass: ".good", check: ".note", fail: ".bad"}[mark] || ""), {}, s("st_mark_" + mark)));
    if (!parts) return row("never", state === "never" ? s("st_never") : s("unknown"));
    const number = (id, value) => id === "power" ? (value / 1000).toLocaleString(this.hass.locale?.language, {minimumFractionDigits: 2, maximumFractionDigits: 2}) : value;
    return [row("all", s("st_all"), at && `${s("st_last")}: ${this.moment(at)}`, state), ...Object.entries(parts).filter(([id]) => s("st_" + id)).map(([id, {mark, why, value}]) =>
      row(id, s("st_" + id), s(`st_${id}_${why}`, number(id, value)) || s("st_" + why), mark))];
  }

  #version({key, entity}) {
    const {s} = this, state = this.c.states[entity], {installed_version: now, latest_version: next, in_progress: busy} = state.attributes || {};
    if (!now && !next) return null;
    const waiting = state.state === "on" && !busy;
    return h("div.s-row" + (waiting ? ".new" : ""), {"data-k": key}, h("div.s-what", {}, h("b", {}, s(key)), h("small", {}, waiting ? s("v_new", now || "?", next) : now)),
      busy ? h("span.s-value.note", {}, s("v_busy")) : waiting ? h("button.btn.main", {"data-a": "info", "data-id": state.entity_id}, s("v_go")) : h("span.s-value" + (state.state === "off" ? ".good" : ""), {}, s(state.state === "off" ? "newest" : "unknown")));
  }

  /** [text, level] of a line that only tells. */
  #fact(key) {
    const {s, panel, c} = this, state = panel.states[key], say = () => known(state) ? this.hass.formatEntityState?.(state) || state.state : "";
    switch (key) {
      case "ha_link": return panel.online ? [s(["tls", "app_encryption"].includes(c.states.screen?.attributes?.link_transport) ? "ha_on_safe" : "ha_on"), "good"] : [s("ha_off"), "bad"];
      case "wifi_ssid": { const phase = c.states.screen?.attributes?.wifi_status; return phase === "pending" ? [s("wifi_pending"), "note"] : [[say() || "–", phase === "wifi_reverted" && s("wifi_reverted")].filter(Boolean).join(" · ")]; }
      case "wifi_signal": { const weak = health(c).find(({id}) => id === "h_wifi")?.level === "warn"; return known(state) ? [`${s(weak ? "weak_wifi" : "good_wifi")} · ${say()}`, weak ? "note" : "good"] : [""]; }
      case "motion": return [known(state) ? s(state.state === "on" ? "motion_on" : "motion_off") : s("unknown")];
      case "pin_set": return c.is("pin_reset_pending", "on") ? [s("pin_wait"), "note"] : known(state) ? [s(state.state === "on" ? "pin_yes" : "pin_no"), state.state === "on" ? "good" : "note"] : [s("unknown")];
      case "overheated": return known(state) ? [s(state.state === "on" ? "too_hot" : "fine"), state.state === "on" ? "bad" : "good"] : [s("unknown")];
      case "battery_level": return [say(), health(c).find(({id}) => id === "h_battery")?.level === "warn" ? "bad" : ""];
      case "boot_time": case "update_checked_at": return [known(state) ? this.moment(state.state) : ""];
      case "model": return [this.hass.devices?.[this.id]?.model || ""];
      case "area": return [panel.area];
      default: return [say()];
    }
  }

  // ---- what is no attribute ----

  settle() {
    if (!this.panel) return;
    for (const input of this.el.querySelectorAll("input[data-now]")) {
      const now = input.getAttribute("data-now");
      if (input.value !== now) input.value = now;
    }
    const find = this.el.querySelector("input[type=search]");
    if (find && find.value !== this.query) find.value = this.query;
    const home = this.el.querySelector("lumio-layout-preview");
    if (home?.update) this.#home(home);
    for (const card of this.el.querySelectorAll("lumio-panel-card")) {
      if (!card.setConfig) continue;
      const only = card.dataset.only;
      if (card.config?.device_id !== this.id || card.config.only !== only) {
        if (only === "layout" && this.tilePage) card.tilePage = this.tilePage;
        if (only === "layout" && this.tileOpen) [card.tileOpen, this.tileOpen] = [this.tileOpen, null];
        card.setConfig({type: "custom:lumio-panel-card", device_id: this.id, only, ...!this.alone && {devices: "devices"}});
      }
      card.hass = this.hass;
    }
  }

  /** The main screen with this house's tiles, drawn again only when something on it changed. */
  #home(el) {
    const {data, hass, panel, id} = this, {states} = panel;
    if (!data) return;
    const own = data.placement(hass, id), grid = own.grids?.home, saved = own.pages.home ?? data.autoTiles(hass, "home", {panel: own}), items = grid?.cols ? this.flow(saved, grid) : saved;
    const names = {home: this.s("see_home"), scenes: this.lang ? "Scenes" : "Ngữ cảnh", security: this.lang ? "Security" : "An ninh", cameras: "Camera"};
    const boards = data.boards(hass, own).map(({id: board, name}) => [board, name || names[board] || board]);
    const lit = key => !states[key] || this.value(key) !== "off", rail = {mic: lit("rail_mic"), motion: !!states.rail_motion && lit("rail_motion"), settings: lit("show_settings")};
    const paper = states.wallpaper?.attributes || {}, type = this.value("wallpaper");
    const wall = !type || type === "default" ? null : {color: type === "color" ? paper.color : null, blur: this.value("wallpaper_blur") || 0, dim: this.value("wallpaper_dim") || 0,
      image: type === "saver" ? poster(this.#art.scene) : type === "color" ? null : this.#thumb(paper.image || this.photos[0]) || PHOTO};
    const key = JSON.stringify([id, items, boards, rail, wall, this.accent, this.lang, items.map(item => hass.states[item.id]?.last_updated)]);
    if (el.drawnFor === key) return;
    el.drawnFor = key;
    el.update({hass, items, boards, page: "home", title: "", accent: states.accent?.attributes, rail, wall, base: new URL("./", import.meta.url).href});
  }
}

/**
 * @param {ShadowRoot} root
 * @param {{hass: object, base: string, panelId: string, alone?: boolean, addon?: (hass) => object, look?: {get, set}, flow?: Function, go?: {page: string}}} options
 * base: the address the pages lie under; alone: not on the Lumio dashboard; look: the user's choice of Lumio's colours; go: open at the tiles of this page
 */
export const mount = (root, options) => new Screen(root, options);
