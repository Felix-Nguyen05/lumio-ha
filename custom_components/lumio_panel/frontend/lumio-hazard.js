// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// Smoke, gas, carbon monoxide and water until somebody knows (C-061): the alerts on the Home page, and on the Lumio panels page
// what an administrator chooses for them. Home Assistant keeps the alerts; a press here ends the sound on every panel. A call for
// help from a panel (C-071) is one of them: no sensor says when it is over, only a person does.
import {h, icon} from "./lumio-dom.js?v=7";
import {shot} from "./lumio-help.js?v=4";
import {fold, line} from "./lumio-page.js?v=12";

const COMMAND = "lumio_panel/hazard/", AGAIN = 10000;  // ms: Home Assistant may still be starting
const ICONS = {smoke: "sensor_smoke_alarm", gas: "sensor_gas_alarm", carbon_monoxide: "sensor_gas_alarm", moisture: "sensor_leak_alarm", help: "ui_warning", test: "sys_bell"};
const loud = alert => !alert.cleared && !alert.known_at;
/** What was on before Lumio watched is no alert to answer; the page shows it as it shows an open door. */
const told = alert => alert.known_by || !alert.known_at;

export class Alerts {
  list = [];

  constructor(page) {
    this.page = page;
    this.connection = page.hass.connection;
    this.connection?.addEventListener?.("ready", this.#listen);
    this.#listen();
  }
  destroy() {
    clearTimeout(this.again);
    this.connection?.removeEventListener?.("ready", this.#listen);
    this.stop?.();
  }

  #listen = async () => {
    clearTimeout(this.again);
    this.stop = null;
    try {
      const stop = await this.connection.subscribeMessage(({alerts}) => { this.list = alerts.filter(told); this.changed(); }, {type: COMMAND + "subscribe"}, {resubscribe: false});
      if (this.page.gone) stop(); else this.stop = stop;
    } catch { if (!this.page.gone) this.again = setTimeout(this.#listen, AGAIN); }
  };
  changed() { this.page.redraw(); }

  acts = {h_know: el => this.#know(el.dataset.id ? [el.dataset.id] : this.list.filter(alert => !alert.known_at).map(({id}) => id))};
  async #know(ids) {
    const {hass, t} = this.page;
    try { await hass.callWS({type: COMMAND + "ack", ids}); } catch { this.page.say(t("failed")); }
  }

  /** Whose state the alerts already tell. */
  get entities() { return new Set(this.list.map(alert => alert.entity_id)); }

  title({kind, area, name}) { return kind === "test" ? this.page.t("h_test") : `${this.page.t("h_" + kind)} · ${area || name}`; }
  #text(alert) {
    const {page} = this, {t} = page, at = key => page.moment(alert[key] * 1000);
    if (loud(alert)) return alert.kind === "test" ? t("h_test_on") : [`${t("h_since", alert.name, at("at"))}.`, t("h_do_" + alert.kind)].join(" ");
    return [alert.cleared && alert.kind !== "help" && t("h_over", at("cleared")), alert.known_at ? t("h_by", alert.known_by, at("known_at")) : t("h_nobody"), !alert.cleared && t("h_still")].filter(Boolean).join(". ") + ".";
  }
  /** One line for each, those that sound first. */
  lines() {
    const {t} = this.page, order = alert => loud(alert) ? 0 : alert.known_at ? 2 : 1;
    const rows = [...this.list].sort((a, b) => order(a) - order(b) || b.at - a.at), open = rows.filter(alert => !alert.known_at);
    return [...rows.map(alert => alert.known_at && !alert.entity_id ? this.#known(alert) : line(loud(alert) ? "alarm" : "warn", ICONS[alert.kind], this.title(alert), this.#text(alert),
      alert.known_at ? {"data-a": "info", "data-id": alert.entity_id, "data-k": "h" + alert.id} : {"data-a": "h_know", "data-id": alert.id, "data-k": "h" + alert.id}, !alert.known_at && t("h_know"))),
    open.length > 1 && h("button.more", {"data-a": "h_know", "data-k": "h_all"}, t("h_know_all"))].filter(Boolean);
  }
  /** There is no sensor to look at. */
  #known(alert) { return h("div.item.warn", {"data-k": "h" + alert.id}, h("span.pic", {}, icon(ICONS[alert.kind])), h("span.what", {}, h("b", {}, this.title(alert)), h("small", {}, this.#text(alert)))); }
  section() {
    const lines = this.lines();
    return lines.length > 0 && h("section.look", {"data-k": "hazards", role: "alert"}, h("h2", {}, this.page.t("h_now")), h("div.items", {}, lines));
  }
}

const toggle = (act, id, on, label) => h("button.switch", {"data-a": act, "data-id": id, role: "switch", "aria-checked": String(on), "aria-label": label}, h("i"));
const row = (key, title, text, more) => h("div.item.sub", {"data-k": key}, h("span.what", {}, h("b", {}, title), text && h("small", {}, text)), more);
const first = names => names.slice(0, 3).join(", ") + (names.length > 3 ? "…" : "");

/** The part of the Lumio panels page. Loaded for administrators. */
export class HazardSettings extends Alerts {
  constructor(page) {
    super(page);
    Object.assign(this.acts, {
      h_on: el => this.#set({on: !this.set.on}, el),
      h_sensor: el => this.#set({sensors: {[el.dataset.id]: el.getAttribute("aria-checked") !== "true"}}),
      h_phone: el => this.#set({phones: {[el.dataset.id]: el.getAttribute("aria-checked") !== "true"}}),
      h_open: el => { page.acts.more(el); this.read(); },
      h_test: () => this.#test(),
    });
    this.read();
  }
  changed() { super.changed(); this.read(); }  // with an alert what is over changes too

  async read() {
    try { this.set = await this.page.hass.callWS({type: COMMAND + "config"}); } catch { this.set = null; }
    this.page.redraw();
  }
  async #set(change) {
    const {hass, t} = this.page;
    try { this.set = await hass.callWS({type: COMMAND + "configure", ...change}); } catch { this.page.say(t("failed")); }
    this.page.draw();
  }
  async #test() {
    const {page} = this, {t} = page;
    if (!await page.ask(t("h_test_ask"), t("h_test_go"), [h("small", {}, t("h_test_ask_d")), shot(page, "hazard", t("h_shot"))])) return;
    try {
      const {started} = await page.hass.callWS({type: COMMAND + "test"});
      page.say(t(started ? "h_test_sent" : "h_test_runs"));
    } catch { page.say(t("failed")); }
  }

  section() {
    const {set, page} = this, {t} = page;
    if (!set?.sensors) return null;
    const {on, sensors, phones, panels, past} = set;
    return h("section", {"data-k": "hazard"}, h("h2", {}, t("h_title")), h("div.items", {},
      this.lines(),
      h("div.item", {"data-k": "h_on"}, h("span.pic", {}, icon("sensor_smoke_alarm")), h("span.what", {}, h("b", {}, t("h_on")), h("small", {}, t(on ? "h_on_d" : "h_off_d"))), toggle("h_on", "", on, t("h_on"))),
      on && this.#sensors(sensors), this.#phones(phones), on && this.#panels(panels), this.#past(past),
      on && line("note", "sys_volume_high", t("h_test"), t("h_test_d"), {"data-a": "h_test", "data-k": "h_test"}, t("h_test_go"))));
  }

  #list(key, name, title, text, rows, note) {
    const open = this.page.shown.has(key);
    return [...fold("note", name, title, text, {"data-a": "h_open", "data-id": key, "data-k": key}, open, []), ...open ? rows : [], open && note && h("div.item.sub", {"data-k": key + "_d"}, h("small", {}, note))].filter(Boolean);
  }
  #sensors(sensors) {
    const {t} = this.page, used = sensors.filter(({on}) => on);
    if (!sensors.length) return [h("div.item.note", {"data-k": "h_sensors"}, h("span.pic", {}, icon("ui_search")), h("span.what", {}, h("b", {}, t("h_no_sensor")), h("small", {}, t("h_no_sensor_d"))))];
    return this.#list("h_sensors", "ui_search", used.length === sensors.length ? t("h_sensors", used.length) : t("h_sensors_of", used.length, sensors.length), first(used.map(({name}) => name)),
      sensors.map(({entity_id: id, name, area, kind, on}) => row("h" + id, name, [t("h_is_" + kind), area].filter(Boolean).join(" · "), toggle("h_sensor", id, on, name))), t("h_sensors_d"));
  }
  #phones(phones) {
    const {t} = this.page, used = phones.filter(({on}) => on);
    return this.#list("h_phones", "ui_call", used.length ? t("h_phones", used.length) : t("h_no_phone"), first(used.map(({name}) => name)),
      phones.map(({id, name, on}) => row("h" + id, name, "", toggle("h_phone", id, on, name))), t(phones.length ? "h_phones_d" : "h_no_phone_d"));
  }
  #panels(panels) {
    const {t} = this.page, ready = panels.filter(({state}) => state === "ready");
    return this.#list("h_panels", "sys_display", ready.length ? t("h_panels", ready.length) : t("h_no_panel"), first(ready.map(({name}) => name)), panels.map(({name, state}, i) => row("h_panel" + i, name, t("h_panel_" + state))));
  }
  #past(past) {
    const {page} = this, {t} = page;
    if (!past.length) return [];
    return this.#list("h_past", "sys_clock", t("h_past"), `${this.title(past[0])}, ${page.moment(past[0].at * 1000)}`,
      past.map((alert, i) => row("h_past" + alert.at + i, this.title(alert), [page.moment(alert.at * 1000), alert.known_at ? t("h_by", alert.known_by || "–", page.moment(alert.known_at * 1000)) : t("h_nobody")].join(" · "))));
  }
}
