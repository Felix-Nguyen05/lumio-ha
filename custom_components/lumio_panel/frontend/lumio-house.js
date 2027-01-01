// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// The Home page of the dashboard, the first one a customer sees: what needs a look, the scenes, the rooms and what runs.
// Loaded by lumio-house-card in lumio-panel.js.
import {areaIcon, h, icon} from "./lumio-dom.js?v=6";
import {areaOf, attention, greeting, hourAt, indoor, nameOf, rooms, running, scenes, weather} from "./lumio-house-data.js?v=7";
import {lastRule, onMain, readRule, review} from "./lumio-home-rule.js?v=6";
import {Alerts} from "./lumio-hazard.js?v=1";
import {Page, fold, line} from "./lumio-page.js?v=10";
import {news, panels} from "./lumio-panels-data.js?v=6";
import {backCalls, isRunning, offCalls, onCalls} from "./lumio-room-core.js?v=14";
import {iconFor, kindOf, statusText, weatherIcon} from "./lumio-room-tiles.js?v=20";

const FEW = {scenes: 8, running: 6, look: 5, often: 8};  // often: the styles show fewer on a narrow page
const ASK_AGAIN = 600000;  // ms: other hours, other habits
const ICONS = {smoke: "sensor_smoke_alarm", gas: "sensor_gas_alarm", monoxide: "sensor_gas_alarm", leak: "sensor_leak_alarm", alarm_on: "alarm_home", alarm_soon: "alarm_home",
  battery: "ui_warning", battery_at: "ui_warning", unheard: "sys_link_off"};
/** What the list will look like. No names: they would pass for devices of the house. */
const SOON = () => h("div.grid.soon", {"aria-hidden": "true", "data-k": "soon"}, ["dev_light_ceiling_on", "dev_fan", "dev_ac_on", "dev_curtain_open"].map((name, i) =>
  h("div.room.thing" + (i ? "" : ".on"), {}, h("span.pic", {}, icon(name)), h("i.bar"), h("i.bar.short"), i < 3 && h("span.lamp", {"aria-pressed": String(!i)}, icon("sys_power")))));
const isLight = state => state.entity_id.startsWith("light.");

class House extends Page {
  shown = new Set();  // lists the user opened in full
  all = lastRule();   // may devices without a room stand here?

  constructor(root, options) {
    super(root, options, "house");
    readRule(this.hass).then(all => { this.all = all; this.redraw(); });
    Object.assign(this.acts, (this.alerts = new Alerts(this)).acts);
    if (this.admin) import("./lumio-manage-data.js?v=13").then(({unset}) => { this.unset = unset; this.redraw(); }, () => {});
    this.#ask();
    this.read();
    this.draw();
  }
  read() { this.hass.callWS?.({type: "config/label_registry/list"}).then(labels => { this.labels = labels; this.redraw(); }, () => {}); }

  destroy() {
    super.destroy();
    this.alerts.destroy();
  }

  acts = {
    info: el => this.info(el.dataset.id),
    more: el => { const list = el.dataset.id; if (!this.shown.delete(list)) this.shown.add(list); this.draw(); },
    panels: () => this.open("panels"),
    unset: () => review(this),
    areas: () => { history.pushState(null, "", "/config/areas/dashboard"); window.dispatchEvent(new CustomEvent("location-changed", {detail: {replace: false}})); },
    room: el => this.open("spaces?area=" + encodeURIComponent(el.dataset.id)),
    scene: el => {
      const id = el.dataset.id;
      this.tell([[id.split(".")[0], "turn_on", {entity_id: [id]}]], this.t("ran", nameOf(this.hass.states[id])));
    },
    dark: () => this.#off(running(this.hass, onMain(this.hass, this.all)).filter(isLight), "lights_done"),
    lights: el => {
      const room = rooms(this.hass).find(({id}) => id === el.dataset.id);
      if (room?.lit.length) this.#off(room.lit, "lights_done");
      else if (room) this.tell([["light", "turn_on", {entity_id: room.lights.map(state => state.entity_id)}]], this.t("on_done", room.name));
    },
    off: el => {
      const state = this.hass.states[el.dataset.id];
      if (state) this.tell(offCalls([state]), this.t("off_done", nameOf(state)), backCalls([state]));
    },
    power: el => {
      const state = this.hass.states[el.dataset.id];
      if (state && isRunning(state)) this.acts.off(el);
      else if (state) this.tell(onCalls([state]), this.t("on_done", nameOf(state)));
    },
  };
  /** What is used most (C-047). An older integration does not know, then nothing is said about it. */
  #ask() {
    this.asked = Date.now();
    this.hass.callWS?.({type: "lumio_panel/often_used"}).then(often => { this.often = often; this.redraw(); }, () => {});
  }
  draw() {
    if (Date.now() - this.asked > ASK_AGAIN) this.#ask();
    super.draw();
  }

  #off(states, say) {
    if (states.length) this.tell(offCalls(states), this.t(say, states.length), backCalls(states));
  }

  view() {
    const {hass} = this, list = rooms(hass), shown = onMain(hass, this.all), on = running(hass, shown);
    return [this.#top(list), this.alerts.section(), this.#look(shown), this.#often(shown, list), this.#scenes(on), h("div.two", {"data-k": "two"}, this.#rooms(list), this.#running(on)), this.#unset(list)].filter(Boolean);
  }

  /** What does not stand here yet, for whoever can change that. */
  #unset(list) {
    const n = this.all === false && list.length && this.unset ? this.unset(this.hass).length : 0;
    return n > 0 && h("p.foot", {"data-k": "unset"}, icon("ui_home"), h("span", {}, this.t("unset", n)), h("button.btn", {"data-a": "unset"}, this.t("unset_go")));
  }

  #top(list) {
    const {hass, t} = this, sky = weather(hass), inside = indoor(list), language = hass.locale?.language;
    const today = new Date().toLocaleDateString(language, {weekday: "long", day: "numeric", month: "numeric", timeZone: hass.config?.time_zone});
    const degrees = Number.isFinite(sky?.attributes.temperature) ? this.number(sky.attributes.temperature) + "°" : "";
    return h("header.top", {"data-k": "top"},
      h("div.hello", {}, h("h1", {}, t(greeting(hourAt(hass)))), h("p.sub", {}, h("span", {}, today[0].toLocaleUpperCase(language) + today.slice(1)),
        inside && h("span", {}, t("indoors", [this.degrees(inside.temperature), inside.humidity !== null && this.number(inside.humidity) + "%"].filter(Boolean).join(" · "))))),
      sky && h("button.sky", {"data-a": "info", "data-id": sky.entity_id, "aria-label": t("outdoors", `${degrees} ${statusText("weather", sky, this.lang, hass)}`)},
        icon(weatherIcon(sky.state), 34), h("b", {}, degrees), h("small", {}, statusText("weather", sky, this.lang, hass))));
  }

  #look(shown) {
    const {hass, t} = this, {items, seen, lost} = attention(hass, shown), told = this.alerts.entities;
    const lines = items.filter(({id}) => !told.has(id)).map(({level, say, id, args}) => {
      const state = hass.states[id];
      return line(level, ICONS[say] || iconFor(kindOf(id), state, id), nameOf(state), [t(say, ...args), areaOf(hass, id)?.name].filter(Boolean).join(" · "), {"data-a": "info", "data-id": id, "data-k": say + id});
    });
    for (const {say, args, level, icon: name} of news(panels(hass), this.admin)) lines.push(line(level, name, t(say, ...args), "", {"data-a": "panels", "data-k": say}));
    if (lost.length) lines.push(...fold("note", "sys_link_off", t("lost", lost.length), lost.slice(0, 3).map(id => nameOf(hass.states[id])).join(", ") + (lost.length > 3 ? "…" : ""),
      {"data-a": "more", "data-id": "lost", "data-k": "lost"}, this.shown.has("lost"), lost.map(id => [{"data-a": "info", "data-id": id, "data-k": "lost" + id}, nameOf(hass.states[id]), areaOf(hass, id)?.name])));
    if (!lines.length) {
      if (told.size) return null;
      // Only say that all is well about what the house can tell.
      const watched = [["n_openings", seen.openings], ["n_locks", seen.locks], ["n_danger", seen.danger]].filter(([, n]) => n).map(([key, n]) => t(key, n));
      return watched.length ? h("p.calm", {"data-k": "calm"}, icon("ui_success"), h("b", {}, t("calm")), h("span", {}, t("calm_d", watched.join(", ")))) : null;
    }
    const all = this.shown.has("look") || this.shown.has("lost") || lines.length <= FEW.look + 1;
    return h("section.look", {"data-k": "look"}, h("h2", {}, t("look")), h("div.items", {}, all ? lines : lines.slice(0, FEW.look), !all && this.#more("look", lines.length - FEW.look)));
  }

  #more(list, n) { return h("button.more", {"data-a": "more", "data-id": list, "data-k": "more", "aria-expanded": this.shown.has(list)}, this.shown.has(list) ? this.t("less") : this.t("more_n", n)); }

  #often(shown, list) {
    const {hass, t} = this, ids = (this.often?.entities || []).filter(id => hass.states[id] && shown(id)).slice(0, FEW.often);
    if (!ids.length && !(this.often?.learning && list.length)) return null;
    return h("section.often", {"data-k": "often"}, h("h2", {}, t("often")), ids.length ? h("div.grid", {}, ids.map(id => {
      const state = hass.states[id], kind = kindOf(id), name = nameOf(state), room = areaOf(hass, id)?.name, now = statusText(kind, state, this.lang, hass);
      const on = isRunning(state), power = (on ? offCalls : onCalls)([state]).length > 0;
      // Locks, doors and gates open in Home Assistant's own dialog, never by one press here.
      return h("div.room.thing" + (on ? ".on" : ""), {"data-k": id}, h("button.hit", {"data-a": "info", "data-id": id, "aria-label": [name, room, now].filter(Boolean).join(", ")}),
        h("span.pic", {}, icon(iconFor(kind, state, id))), h("b.name", {}, name), h("small.air", {}, room), h("small.what", {}, now),
        power && h("button.lamp", {"data-a": "power", "data-id": id, "aria-pressed": String(on), "aria-label": t(on ? "turn_off" : "turn_on", name)}, icon("sys_power")));
    })) : h("p.calm", {}, icon("sys_info"), h("b", {}, t("learning")), h("span", {}, t("learning_d"))), !ids.length && SOON());
  }

  #scenes(on) {
    const {t} = this, all = scenes(this.hass, this.labels), lit = on.some(isLight), many = all.length > FEW.scenes + 1;
    if (!all.length && !lit) return null;
    const some = many && !this.shown.has("scenes") ? all.slice(0, FEW.scenes) : all;
    return h("section.scenes", {"data-k": "scenes"}, h("h2", {}, t("scenes")), h("div.pills", {},
      some.map(state => h("button.scene", {"data-a": "scene", "data-id": state.entity_id, "data-k": state.entity_id}, icon(iconFor("scene", state, state.entity_id)), h("span", {}, nameOf(state)))),
      lit && h("button.scene.dark", {"data-a": "dark", "data-k": "dark"}, icon("sys_power"), h("span", {}, t("lights_off"))),
      many && this.#more("scenes", all.length - FEW.scenes)));
  }

  #rooms(list) {
    const {t} = this, floors = new Set(list.map(room => room.rank)).size > 1, nodes = [];
    if (!list.length) {
      nodes.push(h("div.none", {"data-k": "none"}, icon("ui_home", 30), h("b", {}, t("no_rooms")), h("p", {}, t(this.admin ? "no_rooms_admin" : "no_rooms_ask")),
        this.admin && h("button.btn.main", {"data-a": "areas"}, t("open_areas"))));
    }
    let last;
    for (const room of list) {
      if (floors && room.floor && room.floor !== last) nodes.push(h("h3", {"data-k": "floor" + room.floor}, room.floor));
      last = room.floor;
      const air = [room.temperature !== null && this.degrees(room.temperature), room.humidity !== null && this.number(room.humidity) + "%"].filter(Boolean).join(" · ");
      const what = room.running.length ? t("n_on", room.running.length) : t(room.lights.length || !air ? "all_off" : "no_switches");
      // An icon the owner chose in Home Assistant wins over the one Lumio guesses from the name.
      const pic = room.icon && globalThis.customElements?.get("ha-icon") ? h("ha-icon", {icon: room.icon}) : icon(areaIcon(room.name));
      nodes.push(h("div.room" + (room.running.length ? ".on" : ""), {"data-k": room.id},
        h("button.hit", {"data-a": "room", "data-id": room.id, "aria-label": [room.name, air, what].filter(Boolean).join(", ")}),
        h("span.pic", {}, pic), h("b.name", {}, room.name), h("small.air", {}, air), h("small.what", {}, what),
        room.lights.length > 0 && h("button.lamp", {"data-a": "lights", "data-id": room.id, "aria-pressed": String(room.lit.length > 0),
          "aria-label": t(room.lit.length ? "room_lights_off" : "room_lights_on", room.name)}, icon(room.lit.length ? "dev_bulb_on" : "dev_bulb_off"))));
    }
    return h("section.rooms", {"data-k": "rooms"}, h("h2", {}, t("rooms")), h("div.grid", {}, nodes));
  }

  #running(on) {
    const {hass, t} = this, many = on.length > FEW.running + 1, some = many && !this.shown.has("running") ? on.slice(0, FEW.running) : on;
    return h("section.running", {"data-k": "running"}, h("h2", {}, t("running"), on.length > 0 && h("span.count", {}, String(on.length))),
      on.length ? h("div.items", {}, some.map(state => {
        const id = state.entity_id, kind = kindOf(id), name = nameOf(state);
        return h("div.item.run", {"data-k": id}, h("button.hit", {"data-a": "info", "data-id": id, "aria-label": name}), h("span.pic", {}, icon(iconFor(kind, state, id))),
          h("span.what", {}, h("b", {}, name), h("small", {}, [areaOf(hass, id)?.name, statusText(kind, state, this.lang, hass)].filter(Boolean).join(" · "))),
          offCalls([state]).length > 0 && h("button.switch", {"data-a": "off", "data-id": id, role: "switch", "aria-checked": "true", "aria-label": t("turn_off", name)}, h("i")));
      }), many && this.#more("running", on.length - FEW.running)) : h("p.calm", {}, icon("ui_check"), h("span", {}, t("none_running"))));
  }
}

/** @param {ShadowRoot} root @param {{hass: object, base: string}} options base: path of the dashboard */
export const mount = (root, options) => new House(root, options);
