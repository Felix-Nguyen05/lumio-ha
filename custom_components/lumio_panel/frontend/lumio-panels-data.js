// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// What the Lumio panels page knows about all panels of the house, as pure functions without DOM. A `say` is a key of lumio-pages-text.js.
import {ofPanel, panelNames} from "./lumio-room-core.js?v=14";

const DOMAIN = "lumio_panel";
const known = state => !!state && !["unknown", "unavailable"].includes(state.state);
export const WEAK = -75;  // dBm: below it Wi-Fi drops out

// Entities of each panel, listed again only when Home Assistant replaces the registry.
let listed;
function entries(hass) {
  if (listed?.of !== hass.entities) {
    listed = {of: hass.entities, panels: new Map()};
    for (const [id, entry] of Object.entries(hass.entities || {})) {
      // "inverter_": of the inverter a panel reads, a device of its own and no panel (C-068).
      if (!ofPanel(entry) || !entry.device_id || !entry.translation_key || entry.translation_key.startsWith("inverter_")) continue;
      if (!listed.panels.has(entry.device_id)) listed.panels.set(entry.device_id, {});
      // "layout" alone is a select; two domains never share a key.
      listed.panels.get(entry.device_id)[entry.translation_key] ??= id;
    }
  }
  return listed.panels;
}

// After a restart Home Assistant dates every state anew: "offline since" would be the time of the restart.
const SETTLE = 120000;
function startOf(hass) {
  let first = Infinity;
  for (const {last_changed: at} of Object.values(hass.states || {})) if (at) first = Math.min(first, Date.parse(at) || Infinity);
  return first;
}

const timeOf = value => value ? new Date(value).getTime() || null : null;
/** What a panel under maintenance says about it (C-046), null when it is not. until: when it should be done, null when nobody said. */
function workOf(state) {
  if (state?.state !== "on") return null;
  const {reason, until, since} = state.attributes || {}, end = timeOf(until);
  return {reason: reason || "", until: end, since: timeOf(since), late: end !== null && end <= Date.now()};
}

/**
 * Every panel, by name; twin: others had the same name. states: by translation key ("backlight", "volume", "app"...), only what is there.
 * since: when it was last heard, null when nobody knows. status: "on", "updating", "off", or "wait" for a panel Home Assistant has paired but not loaded.
 */
export function panels(hass) {
  const own = entries(hass), order = new Intl.Collator(hass.locale?.language, {numeric: true});
  const ids = new Set([...own.keys(), ...Object.values(hass.devices || {}).filter(device => device.identifiers?.some(([domain]) => domain === DOMAIN)).map(device => device.id)]);
  const names = panelNames(hass);
  let start;
  return [...ids].map(id => {
    const device = hass.devices?.[id] || {}, states = {};
    for (const [key, entity] of Object.entries(own.get(id) || {})) if (hass.states?.[entity]) states[key] = hass.states[entity];
    const all = Object.values(states), online = states.screen ? known(states.screen) : all.some(known);
    const busy = ["app", "core", "rom"].map(key => states[key]).find(state => state?.attributes?.in_progress);
    const percent = busy?.attributes.update_percentage, left = online || !states.screen ? 0 : Date.parse(states.screen.last_changed) || 0;
    return {id, name: names.get(id) || "Lumio", twin: names.twins.has(id), area: hass.areas?.[device.area_id]?.name || "", states, online,
      status: !all.length ? "wait" : busy ? "updating" : online ? "on" : "off", percent: Number.isFinite(percent) ? Math.round(percent) : null,
      since: left && left - (start ??= startOf(hass)) > SETTLE ? left : null,
      dark: online && states.backlight?.state === "off", work: online ? workOf(states.maintenance) : null,
      version: key => states[key]?.attributes?.installed_version || (key === "app" ? device.sw_version : null) || null,
      // The offer for `key`, null without one. While it installs the state stays "on".
      offer: key => states[key]?.state === "on" && !states[key].attributes.in_progress ? states[key].attributes.latest_version : null};
  }).sort((a, b) => order.compare(a.name, b.name) || (a.id < b.id ? -1 : 1));
}

/** What "Update all" does, in its order: the core of a panel before its app, one panel after the other. The system is never part of it. */
export const updatesOf = list => list.filter(panel => panel.online && panel.status !== "updating")
  .flatMap(panel => ["core", "app"].filter(key => panel.offer(key)).map(key => ({panel, key, entity: panel.states[key].entity_id, version: panel.offer(key)})));

const signal = panel => known(panel.states.wifi_signal) ? Number(panel.states.wifi_signal.state) : null;

/**
 * The to-do list, most pressing first. addon: the update entity of the integration itself, repairs: how many issues Home Assistant has.
 * @returns {{key, say, args, more?, moreArgs?, icon, level, act}[]} act: {to: "entity" | "panel" | "updates" | "work" | "repairs" | "list" | "names", ...};
 * "list" and "names" open to one line for each of act.panels: its page, or where Home Assistant names it. "work" ends maintenance.
 */
export function todo(list, {addon = null, repairs = 0} = {}) {
  const items = [], add = (key, say, args, icon, level, act, more, moreArgs = []) => items.push({key, say, args, icon, level, act, more, moreArgs});
  for (const panel of list) if (panel.online && panel.states.overheated?.state === "on") add("hot" + panel.id, "hot", [panel.name], "sensor_temperature", "alarm", {to: "panel", id: panel.id}, "hot_d");
  const gone = list.filter(panel => panel.status === "off"), twins = list.filter(panel => panel.twin);
  if (gone.length === 1) add("gone", "gone", [1, gone[0].name], "sys_link_off", "warn", {to: "panel", id: gone[0].id}, gone[0].since ? "gone_since" : "gone_d", [gone[0].since]);
  else if (gone.length) add("gone", "gone", [gone.length], "sys_link_off", "warn", {to: "list", panels: gone}, "gone_all_d");
  // Nothing ends it but a person, so it stays on the list until then; who is late first.
  const work = list.filter(panel => panel.work).sort((a, b) => (a.work.until ?? Infinity) - (b.work.until ?? Infinity));
  if (work.length) {
    const {late, until, since} = work[0].work;
    add("work", "working", [work.length, work[0].name], "sys_settings", late ? "warn" : "note", {to: "work"}, late ? "work_late" : until ? "work_until" : since ? "work_since" : undefined, [until || since]);
  }
  if (addon?.state === "on") add("addon", "addon_new", [addon.attributes?.latest_version || ""], "sys_update", "warn", {to: "entity", id: addon.entity_id}, list.length ? "addon_new_d" : undefined);
  const updates = updatesOf(list), waiting = [...new Set(updates.map(({panel}) => panel))];
  if (waiting.length) add("apps", "apps_new", [waiting.length, waiting[0].name], "sys_update", "note", {to: "updates"});
  for (const panel of list) if (panel.online && panel.offer("rom")) add("rom" + panel.id, "rom_new", [panel.name, panel.offer("rom")], "sys_update", "note", {to: "entity", id: panel.states.rom.entity_id}, "rom_new_d");
  for (const panel of list) if (panel.online && signal(panel) !== null && signal(panel) < WEAK) add("weak" + panel.id, "weak", [panel.name, signal(panel)], "sys_network", "note", {to: "panel", id: panel.id}, "weak_d");
  if (twins.length) add("twins", "twins", [twins.length], "sys_display", "note", {to: "names", panels: twins}, "twins_d");
  if (repairs) add("repairs", "repairs", [repairs], "ui_warning", "warn", {to: "repairs"});
  return items;
}

/** What the Home page says about the panels: who is gone or under maintenance, and for administrators who has an update. */
export function news(list, admin) {
  const gone = list.filter(panel => panel.status === "off"), work = list.filter(panel => panel.work), fresh = admin ? list.filter(panel => panel.online && ["app", "core", "rom"].some(key => panel.offer(key))) : [];
  return [gone.length && {say: "panels_off", args: [gone.length, gone[0].name], level: "warn", icon: "sys_link_off"},
    work.length && {say: "panels_work", args: [work.length, work[0].name], level: work.some(panel => panel.work.late) ? "warn" : "note", icon: "sys_settings"},
    fresh.length && {say: "panels_new", args: [fresh.length, fresh[0].name], level: "note", icon: "sys_update"}].filter(Boolean);
}

// ---- one setting for all panels ----

const percentOf = {
  backlight: state => state.state === "off" ? 0 : Number.isFinite(state.attributes?.brightness) ? Math.round(state.attributes.brightness / 2.55) : null,
  volume: state => Number.isFinite(Number(state.state)) ? Math.round(Number(state.state)) : null,
};
/** Brightness ("backlight") or "volume" of one panel in percent, null when it does not say. */
export const levelOf = (panel, key) => known(panel.states[key]) ? percentOf[key](panel.states[key]) : null;

/** A setting across the panels that are there. value: what they all have, else null with mixed: true. @returns {{ids, value, mixed}} */
export function shared(list, key) {
  const here = list.filter(panel => panel.online && known(panel.states[key]));
  const values = [...new Set(here.map(panel => percentOf[key] ? levelOf(panel, key) : panel.states[key].state === "on"))];
  return {ids: here.map(panel => panel.states[key].entity_id), value: values.length === 1 ? values[0] : null, mixed: values.length > 1};
}

/** The service call that sets `key` to `value` on these entities. */
export function setting(key, value, ids) {
  if (key === "backlight") return ["light", value > 0 ? "turn_on" : "turn_off", {...value > 0 && {brightness_pct: value}, entity_id: ids}];
  if (key === "volume") return ["number", "set_value", {value, entity_id: ids}];
  return ["switch", value ? "turn_on" : "turn_off", {entity_id: ids}];
}

/** Who gets it and who is left out, for something sent to all panels through the entity `key`. */
export function reach(list, key) {
  const to = list.filter(panel => panel.online && panel.states[key] && panel.states[key].state !== "unavailable");
  return {to, skipped: list.filter(panel => !panel.online)};
}
