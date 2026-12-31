// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// The Lumio panels page of the dashboard: every panel of the house at a glance, what there is to do about them, and one setting
// for all of them. Loaded by lumio-panels-card in lumio-panel.js. Who is no administrator sees no updates and no setup.
import {h, icon, openHa} from "./lumio-dom.js?v=2";
import {anyRoom, lastRule, leftovers, ownHomes, readRule, review, writeRule} from "./lumio-home-rule.js?v=2";
import {Page, fold, line} from "./lumio-page.js?v=4";
import {levelOf, panels, reach, setting, shared, todo, updatesOf} from "./lumio-panels-data.js?v=2";

const ADD_PANEL = "/config/integrations/dashboard/add?domain=lumio_panel";
const BACK_MS = 180000;   // a panel that got a new app is given this long to come back
const LOOK_MS = 1000;
const HOLD_MS = 2500;     // a slider keeps the user's value until the panel has reported it
const SLIDERS = ["backlight", "volume"];

const away = panel => panel.status === "off" || panel.status === "wait";

class Panels extends Page {
  repairs = 0;
  shown = new Set();  // lines of the to-do list the user opened
  held = new Map();  // slider → {value, until}: what the user has just set
  draft = {};        // what is typed in the message fields
  all = lastRule();  // may devices without a room come to the main screens?

  constructor(root, options) {
    super(root, options, "panels-page");
    this.addon = options.addon || (() => null);
    this.el.oninput = event => this.#slide(event.target, false);
    this.el.onchange = event => this.#slide(event.target, true);
    this.el.onsubmit = event => { event.preventDefault(); this.#message(event.target.dataset.id); };
    if (this.admin) this.hass.callWS?.({type: "repairs/list_issues"}).then(({issues}) => {
      this.repairs = issues.filter(issue => issue.domain === "lumio_panel" && !issue.ignored).length;
      this.redraw();
    }, () => {});
    if (this.admin) {
      readRule(this.hass).then(all => { this.all = all; this.redraw(); });
      import("./lumio-manage-data.js?v=7").then(({unset}) => { this.unset = unset; this.redraw(); }, () => {});
    }
    this.draw();
  }

  get list() { return panels(this.hass); }
  panel(id) { return this.list.find(panel => panel.id === id); }

  acts = {
    info: el => this.info(el.dataset.id),
    panel: el => this.open(el.dataset.id),
    tiles: el => { globalThis.lumioGo = {to: "devices", panelId: el.dataset.id, page: "home"}; this.open("devices"); },
    add: () => openHa(ADD_PANEL),
    repairs: () => openHa("/config/repairs"),
    name: el => openHa("/config/devices/device/" + encodeURIComponent(el.dataset.id)),
    more: el => { const line = el.dataset.id; if (!this.shown.delete(line)) this.shown.add(line); this.draw(); },
    updates: () => this.#update(),
    screen: el => {
      const panel = this.panel(el.dataset.id);
      if (panel?.states.backlight) this.tell([["light", panel.dark ? "turn_on" : "turn_off", {entity_id: [panel.states.backlight.entity_id]}]], this.t("sent"));
    },
    screens: el => this.#everyone("backlight", el.dataset.id === "on" ? "on" : 0),
    rule: el => this.#rule(el.getAttribute("aria-checked") !== "true"),
    unset: () => review(this),
    tidy: el => { globalThis.lumioGo = {to: "devices", panelId: el.dataset.id, page: "home", tidy: true}; this.open("devices"); },
    toggle: el => this.#everyone(el.dataset.id, el.getAttribute("aria-checked") !== "true"),
  };

  // ---- one setting, one or all panels ----

  /** Sends to every panel that is there and says who was left out. */
  async #everyone(key, value) {
    const {t} = this, {to, skipped} = reach(this.list, key);
    if (!to.length) return this.say(t("went_none"));
    const ids = to.map(panel => panel.states[key].entity_id);
    // "on" brings the screen back at the brightness it had.
    const call = value === "on" ? ["light", "turn_on", {entity_id: ids}] : setting(key, value, ids);
    const failed = await this.send([call]);
    this.say(failed ? t("failed") : [t("went", to.length), skipped.length && t("skipped", skipped.map(panel => panel.name).join(", "))].filter(Boolean).join(". "));
  }

  async #rule(all) {
    try {
      this.all = await writeRule(this.hass, all);
      this.say(this.t(all ? "rule_on" : "rule_off"));
    } catch { this.say(this.t("failed")); }
    this.draw();
  }

  #slide(input, done) {
    if (input.type === "text") { this.draft[input.dataset.id] = input.value; return; }
    if (input.type !== "range") return;
    const {id, key} = input.dataset, value = input.valueAsNumber, name = id + key;
    this.held.set(name, {value, until: done ? Date.now() + HOLD_MS : Infinity});
    this.draw();
    if (!done) return;
    setTimeout(() => this.redraw(), HOLD_MS + 50);
    if (id === "all") return void this.#everyone(key, value);
    const entity = this.panel(id)?.states[key]?.entity_id;
    if (entity) this.send([setting(key, value, [entity])]).then(failed => { if (failed) { this.held.delete(name); this.say(this.t("failed")); this.draw(); } });
  }

  async #message(id) {
    const {t} = this, message = (this.draft[id] || "").trim();
    if (!message) return;
    const {to, skipped} = reach(id === "all" ? this.list : [this.panel(id)].filter(Boolean), "notify");
    if (!to.length) return this.say(t("went_none"));
    // One call each: a panel that refuses must not hide that the others got it.
    const sent = await Promise.all(to.map(panel => this.send([["notify", "send_message", {message, entity_id: [panel.states.notify.entity_id]}]])));
    const missed = to.filter((_, i) => sent[i]), n = to.length - missed.length;
    if (n) { this.draft[id] = ""; for (const input of this.el.querySelectorAll("input[type=text]")) if (input.dataset.id === id) input.value = ""; }
    this.say([n && t("went", n), missed.length && t("went_failed", missed.map(panel => panel.name).join(", ")),
      skipped.length && t("skipped", skipped.map(panel => panel.name).join(", "))].filter(Boolean).join(". "));
    this.draw();
  }

  // ---- updates ----

  /** One panel after the other: if a version is bad, the others keep the one that works. Stops at the first failure. */
  async #update() {
    if (this.job) return;
    const {t} = this, plan = updatesOf(this.list), names = [...new Set(plan.map(({panel}) => panel.id))];
    if (!plan.length || !await this.ask(t("update_ask", names.length, plan[0].panel.name), t(names.length > 1 ? "update_all" : "update_one"))) return;
    for (const {panel, entity} of plan) {
      this.job = {name: panel.name, at: names.indexOf(panel.id) + 1, of: names.length};
      this.draw();
      let failed = "";
      // Meanwhile somebody may have started it on the panel or in Home Assistant.
      if (this.hass.states[entity]?.state === "on") failed = await this.send([["update", "install", {entity_id: [entity]}]]);
      if (!failed && !await this.#back(panel.id)) failed = t("not_back");
      if (this.gone) return;
      if (failed) { this.job = null; this.failure = t("update_failed", panel.name, failed); this.draw(); return; }
    }
    this.job = this.failure = null;
    this.draw();
    this.say(t("updated", names.length));
  }
  async #back(id) {
    for (const end = Date.now() + BACK_MS; Date.now() < end && !this.gone;) {
      if (this.panel(id)?.status === "on") return true;
      await new Promise(resolve => setTimeout(resolve, LOOK_MS));
    }
    return false;
  }

  // ---- the page ----

  view() {
    const {t} = this, list = this.list, off = list.filter(away).length;
    const sum = !off ? t("all_ok", list.length) : list.length === 1 ? t("one_off") : t("some_off", list.length, off);
    return [h("header.heading", {"data-k": "top"}, h("div", {}, h("h1", {}, t("panels")), h("p.sub", {}, list.length ? sum : t("no_panel"))),
      this.admin && h("button.btn", {"data-a": "add"}, icon("ui_add"), t("add_panel"))),
      this.admin && this.#todo(list), list.length > 1 && this.#all(list), this.admin && list.length > 0 && this.#main(list),
      h("section", {"data-k": "list"}, list.length > 1 && h("h2", {}, t("each")), h("div.panels", {}, [...list].sort((a, b) => away(a) - away(b)).map(panel => this.#panel(panel))))].filter(Boolean);
  }

  #todo(list) {
    const {t, job} = this, items = todo(list, {addon: this.addon(this.hass), repairs: this.repairs});
    const lines = items.filter(item => !job || item.act.to !== "updates").flatMap(({key, say, args, icon: name, level, act, more, moreArgs}) => {
      const text = more ? t(more, ...moreArgs.filter(Boolean).map(time => this.moment(time))) : "";
      if (act.panels) return fold(level, name, t(say, ...args), text, {"data-a": "more", "data-id": key, "data-k": key}, this.shown.has(key),
        act.panels.map(panel => [{"data-a": act.to === "names" ? "name" : "panel", "data-id": panel.id, "data-k": key + panel.id}, panel.name, [this.#status(panel), panel.area].filter(Boolean).join(" · ")]));
      return act.to === "updates" ? line(level, name, t(say, ...args), "", {"data-a": "updates", "data-k": key}, t(args[0] > 1 ? "update_all" : "update_one"))
        : line(level, name, t(say, ...args), text, {"data-a": {entity: "info", panel: "panel", repairs: "repairs"}[act.to], "data-id": act.id, "data-k": key});
    });
    if (this.failure) lines.unshift(h("div.item.warn", {"data-k": "failure", role: "alert"}, h("span.pic", {}, icon("ui_error")), h("span.what", {}, h("b", {}, this.failure))));
    if (job) lines.unshift(h("div.item.warn", {"data-k": "job", role: "status"}, h("span.pic", {}, icon("sys_update")), h("span.what", {}, h("b", {}, t("updating", job.name, job.at, job.of)), h("progress", {}))));
    if (!list.length) return null;
    return h("section", {"data-k": "todo"}, h("h2", {}, t("todo")), lines.length ? h("div.items", {}, lines)
      : h("p.calm", {}, icon("ui_success"), h("b", {}, t("todo_none")), h("span", {}, t("todo_none_d"))));
  }

  #status(panel) {
    const {t} = this;
    if (panel.status === "updating") return panel.percent === null ? t("st_update") : t("st_update_at", panel.percent);
    if (panel.status === "off") return panel.since ? t("st_since", this.moment(panel.since)) : t("st_off");
    return t(panel.status === "wait" ? "st_wait" : panel.dark ? "st_dark" : "st_on");
  }

  #panel(panel) {
    const {t, admin} = this, {states, id, online} = panel;
    const fact = (name, value, more) => value && h("div", {}, h("dt", {}, name), h("dd", {}, value, more && h("em", {}, " " + more)));
    const version = key => admin && fact(t(key), panel.version(key), panel.online && panel.offer(key) && t("has_new", panel.offer(key)));
    const network = states.wifi_ssid && !["unknown", "unavailable"].includes(states.wifi_ssid.state) ? states.wifi_ssid.state : null;
    const pin = ["on", "off"].includes(states.pin_set?.state) ? t(states.pin_set.state === "on" ? "pin_yes" : "pin_no") : null;
    return h("article.panel" + (online ? "" : ".gone"), {"data-k": id},
      h("div.who", {}, h("span.pic", {}, icon("sys_display")), h("span.what", {}, h("h3", {}, panel.name),
        h("small.state." + panel.status, {}, h("i"), h("span", {}, [this.#status(panel), panel.area !== panel.name && panel.area].filter(Boolean).join(" · "))))),
      h("dl.facts", {}, version("app"), version("core"), version("rom"), admin && fact(t("wifi"), network), admin && fact(t("pin"), pin)),
      online && SLIDERS.some(key => states[key]) && h("div", {}, SLIDERS.filter(key => states[key]).map(key => this.#slider(id, key, levelOf(panel, key), panel.name))),
      h("div.line", {}, online && states.backlight && h("button.btn", {"data-a": "screen", "data-id": id}, t(panel.dark ? "wake" : "sleep")),
        h("button.btn", {"data-a": "panel", "data-id": id}, icon("sys_settings", 20), t("settings")),
        admin && online && states.layout_style && h("button.btn", {"data-a": "tiles", "data-id": id}, icon("ui_grid", 20), t("tiles"))));
  }

  #slider(id, key, value, name) {
    const {t} = this, held = this.held.get(id + key), label = t(key === "volume" ? "volume" : "brightness");
    if (held && held.until < Date.now()) this.held.delete(id + key);
    const now = this.held.get(id + key)?.value ?? value;
    return h("label.slide", {"data-k": key}, h("span", {}, label), h("input", {type: "range", min: 0, max: 100, step: 1, "data-id": id, "data-key": key, "data-now": now ?? 50, style: `--v:${now ?? 50}%`, "aria-label": name ? `${label} · ${name}` : label}),
      h("output", {}, now === null ? t("mixed") : now + "%"));
  }

  #all(list) {
    const {t} = this, sliders = SLIDERS.filter(key => shared(list, key).ids.length), toggles = [["screensaver", "saver"], ["sfx", "sfx"]].filter(([key]) => this.admin && shared(list, key).ids.length);
    const writes = list.some(panel => panel.states.notify);
    if (!sliders.length && !toggles.length && !writes) return null;
    return h("section", {"data-k": "all"}, h("h2", {}, t("everyone")), h("div.everyone", {},
      h("div.cols", {}, sliders.map(key => this.#slider("all", key, shared(list, key).value)), toggles.map(([key, say]) => {
        const {value, mixed} = shared(list, key);
        return h("div.pick", {"data-k": key}, h("span", {}, t(say), mixed && h("small", {}, t("mixed"))),
          h("button.switch", {"data-a": "toggle", "data-id": key, role: "switch", "aria-checked": String(value === true), "aria-label": t(say)}, h("i")));
      })),
      sliders.includes("backlight") && h("div.line", {"data-k": "screens"}, h("button.btn", {"data-a": "screens", "data-id": "on"}, t("wake")), h("button.btn", {"data-a": "screens", "data-id": "off"}, t("sleep"))),
      writes && h("form.say", {"data-k": "say", "data-id": "all"}, h("b", {}, t("message")), h("input", {type: "text", maxlength: 200, "data-id": "all", placeholder: t("message_hint"), "aria-label": t("message"), autocomplete: "off"}),
        h("button.btn.main", {type: "submit"}, t("send"))),
      h("small", {"data-k": "note"}, t("everyone_d"))));
  }

  /** Which devices come to the main screens by themselves (C-044). */
  #main(list) {
    const {hass, t, all} = this;
    if (all === null) return null;
    const free = !all && anyRoom(hass), left = free && this.unset ? this.unset(hass) : [], own = ownHomes(hass), names = list.filter(({id}) => own.includes(id)).map(({name}) => name);
    return h("section", {"data-k": "main"}, h("h2", {}, t("main")), h("div.everyone", {},
      h("div.pick", {"data-k": "rule"}, h("b", {}, t("allow_all")), h("button.switch", {"data-a": "rule", role: "switch", "aria-checked": String(all), "aria-label": t("allow_all")}, h("i"))),
      h("small", {"data-k": "rule_d"}, t(all ? "rule_all_d" : free ? "rule_d" : "rule_none_d")),
      names.length > 0 && h("small", {"data-k": "own"}, t("rule_own", names.join(", "))),
      free && leftovers(hass).map(({id, ids}) => ({panel: list.find(panel => panel.id === id && panel.online), ids})).filter(({panel}) => panel).map(({panel, ids}) =>
        h("p.foot", {"data-k": "tidy" + panel.id}, icon("ui_grid"), h("span", {}, h("b", {}, t("tidy", ids.length, panel.name)), h("small", {}, t("tidy_d"))),
          h("button.btn", {"data-a": "tidy", "data-id": panel.id}, t("tidy_go")))),
      left.length > 0 && h("p.foot", {"data-k": "unset"}, icon("ui_home"), h("span", {}, h("b", {}, t("unset", left.length)), h("small", {}, left.slice(0, 3).map(({name}) => name).join(", ") + (left.length > 3 ? "…" : ""))),
        h("button.btn", {"data-a": "unset"}, t("unset_go")))));
  }

  // An attribute does not move a slider the user has touched.
  settle() {
    for (const input of this.el.querySelectorAll("input[type=range]")) {
      const now = input.getAttribute("data-now");
      if (input.value !== now) input.value = now;
    }
  }
}

/** @param {ShadowRoot} root @param {{hass: object, base: string, addon: (hass) => object}} options addon: finds the update entity of the integration */
export const mount = (root, options) => new Panels(root, options);
