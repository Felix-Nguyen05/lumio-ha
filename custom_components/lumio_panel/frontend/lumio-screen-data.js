// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// What is on the page of one panel and where, as data: six groups with the names and the order of Settings on the panel (1.2.0),
// each with pages, cards and rows. No DOM. lumio-screen.js draws it, lumio-screen-text.js has the words ("t_" + page, card, row).
// `c` is what a row may look at: {panel, states, admin, alone, heats, voices, is(key, ...values), has(action)}.
import {tapCall} from "./lumio-card-tap.js?v=2";
import {WEAK, levelOf} from "./lumio-panels-data.js?v=6";

export const known = state => !!state && !["unknown", "unavailable"].includes(state.state);

// AccentPalette.java:17
export const COLORS = {red: "#FF5A5F", coral: "#FF7A66", copper: "#D9935F", orange: "#FF9A4D", amber: "#FFB547", lime: "#D4D64A", sprout: "#A6DB5C", green: "#6FCE78",
  teal: "#3DD6A8", sky: "#4CC9E8", blue: "#6EBDFF", indigo: "#8C9CFF", violet: "#8777F9", orchid: "#D77BEA", rose: "#FF6FA3", silver: "#D6DAE0"};
export const DELAYS = [30, 60, 120, 300, 600, 1800];  // seconds; the panel takes steps of 15 up to an hour
export const UNLOCKS = [5, 10, 30, 60];  // minutes
export const LOW = 15;  // %, PanelBattery.LOW_PERCENT
const PHOTO = c => c.is("wallpaper", "image", "album");

const row = kind => (key, more = {}) => ({kind, key, ...more});
const toggle = row("switch"), range = row("range"), pics = row("pics"), chips = row("chips"), fact = row("fact"), act = row("act"), embed = row("embed");
const admin = {admin: true};
// C-053: the kinds of card we have words for, each there when the panel has it.
const TAPS = ["switch", "light", "cover", "climate", "media", "watch", "sensor", "info", "other"];
export const tapOf = panel => panel.states.layout_style?.attributes?.card_tap;
/** C-075: an app before 1.2.2 cannot restart the panel. Of a panel that is away nobody can tell. */
export const cannotRestart = panel => panel.online && panel.states.reboot?.state === "unavailable";
const tapKind = (key, panel) => key.startsWith("tap_") ? tapOf(panel)?.groups.find(({id}) => "tap_" + id === key) : undefined;
const press = (key, more) => act(key, {entity: key, danger: true, admin: true, ...more});

/** entity: the row is there when the panel has it (default: the key itself). admin: only for administrators, like the services behind it (C-018). */
export const GROUPS = [
  {id: "look", icon: "sys_theme", pages: [
    {id: "home", show: "home", cards: [
      {id: "simple_mode", rows: [pics("simple_mode", {options: ["off", "on"], bare: true})]},
      {id: "rail", when: c => !c.is("simple_mode", "on"), rows: [toggle("rail_mic"), toggle("rail_motion"), toggle("show_settings", admin)]},
      {id: "edits", rows: [toggle("allow_edit", admin)]},
      {id: "card_tap", rows: TAPS.map(id => toggle("tap_" + id, {entity: "layout_style", admin: true, when: c => !!tapKind("tap_" + id, c.panel)}))}]},
    {id: "theme", show: "home", cards: [
      {id: "theme", rows: [pics("theme", {bare: true})]},
      {id: "accent", rows: [{kind: "colors", key: "accent", bare: true}, range("accent_shade", {signed: true}), range("accent_tone", {signed: true})]},
      {id: "wallpaper", rows: [pics("wallpaper", {bare: true}), {kind: "photos", key: "photos", entity: "wallpaper", admin: true},
        {kind: "color", key: "color_pick", entity: "wallpaper", admin: true, when: c => c.is("wallpaper", "color")},
        range("wallpaper_blur", {when: PHOTO}), range("wallpaper_dim", {when: c => !c.is("wallpaper", "default")})]},
      {id: "dash", rows: [toggle("dash_look", {own: true})]}]},
    {id: "tiles", own: true, cards: [
      {id: "arrange", rows: [act("arrange", {entity: "layout_style", admin: true, when: c => !c.alone, button: "arrange_go", icon: "ui_grid", always: true, bare: true})]},
      {id: "layout", plain: true, rows: [embed("layout", {entity: "layout_style", admin: true})]}]}]},
  {id: "display", icon: "sys_display", pages: [
    {id: "light", show: "home", cards: [
      {id: "level", rows: [toggle("power", {entity: "backlight"}), range("level", {entity: "backlight", min: 1, max: 100, unit: "%", when: c => !c.panel.dark})]},
      {id: "flip_180", rows: [pics("flip_180", {options: ["off", "on"], bare: true})]}]},
    {id: "saver", show: "saver", cards: [
      {id: "saver", rows: [toggle("screensaver"), {kind: "delay", key: "screensaver_delay", when: c => c.is("screensaver", "on")}]},
      {id: "screensaver_theme", when: c => !c.states.screensaver_preset, rows: [pics("screensaver_theme", {bare: true})]},
      // Without the right to save there is no draft to edit: a style and a face go to the panel at once.
      {id: "screensaver_preset", when: c => !c.admin, rows: [pics("screensaver_preset", {bare: true, skip: ["custom"]})]},
      {id: "screensaver_clock", when: c => !c.admin, rows: [pics("screensaver_clock", {bare: true})]},
      {id: "screensaver", plain: true, rows: [embed("screensaver", {entity: "screensaver_preset", admin: true})]}]},
    {id: "sense", cards: [
      {id: "camera_mode", rows: [pics("camera_mode", {bare: true}), chips("camera_light", {when: c => !c.is("camera_mode", "off")}),
        chips("camera_light_level", {when: c => !c.is("camera_mode", "off") && c.is("camera_light", "manual")}), range("camera_fps", {when: c => c.is("camera_mode", "stream")}), toggle("camera", {when: c => !c.states.camera_mode})]},
      {id: "sees", when: c => !c.is("camera_mode", "off"), rows: [fact("motion"), act("picture", {entity: "picture", button: "picture_go", when: c => c.is("camera_mode", "stream")})]}]}]},
  {id: "sound", icon: "dev_speaker_on", pages: [
    {id: "volume", cards: [{id: "speaker", rows: [range("volume", {unit: "%"}), toggle("sfx")]}]},
    {id: "voice", cards: [
      {id: "live", rows: [{kind: "live", key: "live", own: true, admin: true, bare: true, when: c => !!c.states.live}]},
      {id: "reader", rows: [{kind: "reader", key: "reader", own: true, admin: true, bare: true, when: c => c.voices}]},
      {id: "speak", rows: [{kind: "speak", key: "speak", own: true, admin: true, bare: true, when: c => c.has("speak") || !!c.states.speaker}]},
      {id: "voice", rows: [act("voice_open", {own: true, admin: true, always: true, button: "open"})]}]}]},
  {id: "link", icon: "sys_network", pages: [
    {id: "link", cards: [
      {id: "wifi", rows: [fact("wifi_ssid"), fact("wifi_signal"), act("wifi_change", {own: true, admin: true, button: "change", when: c => c.has("set_wifi")})]},
      {id: "ha", rows: [fact("ha_link", {own: true}), act("address", {own: true, admin: true, always: true, button: "change"})]}]}]},
  {id: "system", icon: "sys_lock", pages: [
    {id: "pin", cards: [
      {id: "pin", rows: [fact("pin_set"), act("pin_new", {own: true, admin: true, button: "open", when: c => c.has("set_pin")}),
        act("pin_reset", {entity: "pin_reset_pending", admin: true, button: "pin_reset_go", when: c => c.is("pin_reset_pending", "off") && c.is("pin_set", "on")})]},
      {id: "lock", rows: [toggle("settings_escape", {admin: true, entity: "settings_escape", needs: "settings_visible"}), {kind: "kiosk", key: "kiosk", entity: "kiosk_locked", admin: true}]},
      {id: "privacy", rows: [toggle("share_analytics", admin), toggle("share_crash_reports", admin)]}]},
    {id: "work", cards: [
      {id: "work", rows: [{kind: "work", key: "work", entity: "maintenance", admin: true, bare: true}]},
      {id: "restart", rows: [press("restart_app", {button: "restart"}), press("reboot", {button: "restart"})]},
      {id: "careful", careful: true, rows: [press("revoke_access", {button: "revoke_go", red: true})]}]}]},
  {id: "machine", icon: "sys_update", pages: [
    {id: "update", cards: [
      {id: "versions", rows: [...["addon", "core", "app", "rom"].map(key => ({kind: "version", key: "v_" + key, entity: key, admin: true})), fact("update_checked_at", admin)]}]},
    {id: "about", cards: [
      {id: "about", rows: [fact("model", {own: true}), fact("area", {own: true}), fact("boot_time"), act("ha_page", {own: true, admin: true, always: true, button: "open"})]},
      {id: "feedback", plain: true, rows: [embed("feedback", {own: true, admin: true})]}]},
    {id: "check", cards: [
      {id: "self_test", rows: [{kind: "test", key: "self_test", bare: true}]},
      {id: "screenshot", rows: [{kind: "shot", key: "screenshot", admin: true, bare: true}]}]},
    {id: "power", cards: [
      {id: "electric", rows: [fact("power_mode"), fact("voltage")]},
      {id: "battery", rows: [fact("battery_level"), fact("battery_state")]},
      {id: "heat", rows: [fact("overheated"), {kind: "heat", key: "heat", own: true, bare: true, when: c => c.heats.length > 0}]}]}]},
];

/** What a row may look at. addon: the update entity of the integration itself; alone: outside the Lumio dashboard; voices: there is a list of voices. */
export function contextOf(panel, {admin = false, alone = false, addon = null, heats = [], voices = false} = {}) {
  const states = addon ? {...panel.states, addon} : panel.states, actions = states.screen?.attributes?.panel_actions || [];
  return {panel, states, admin, alone, heats, voices, is: (key, ...values) => values.includes(states[key]?.state), has: action => actions.includes(action)};
}

const there = (item, c) => (!item.admin || c.admin) && (item.own || !!c.states[item.entity || item.key]) && (!item.needs || !!c.states[item.needs]) && (!item.when || item.when(c));
// A panel that is gone has no attributes: what it was asked for last still shows, greyed out.
const rowsOf = (card, c) => card.when && !card.when(c) ? [] : card.rows.filter(item => there(item, c));

/** The groups of this panel: pages, cards and rows without anything to show are left out. */
export const outline = c => GROUPS.map(group => ({...group, pages: group.pages.map(page => ({...page,
  cards: page.cards.map(card => ({...card, rows: rowsOf(card, c)})).filter(card => card.rows.length)})).filter(page => page.cards.length)})).filter(group => group.pages.length);

/** The temperature sensors of a panel that have a value: [{id, name, state}]. Their names carry the group in front, "Device · Board". */
export const heatsOf = (hass, id) => Object.entries(hass.entities || {}).filter(([entity, entry]) => entry.device_id === id && entry.platform === "lumio_panel" && entity.startsWith("sensor."))
  .map(([entity, entry]) => ({id: entity, state: hass.states?.[entity], name: (entry.name || hass.states?.[entity]?.attributes?.friendly_name || entity).split(" · ").pop()}))
  .filter(({state}) => known(state) && state.attributes?.device_class === "temperature" && Number.isFinite(Number(state.state))).sort((a, b) => a.name < b.name ? -1 : 1);

const fold = text => text.normalize("NFD").replace(/\p{M}/gu, "").replace(/đ/gi, "d").toLowerCase().split(/[^\p{L}\p{N}]+/u).filter(Boolean);
/**
 * Settings whose name, card or page has a word that starts like each of these, accents or not; "find_" + key are more words for a row.
 * The words together in the name come first, then all of them in the name, then a mention. s: the words of the page.
 * @returns {{group, page, key, title, where}[]}
 */
export function search(groups, query, s, most = 8) {
  const words = fold(query), found = [];
  if (!words.length) return found;
  const has = list => words.every(word => list.some(other => other.startsWith(word)));
  for (const group of groups) for (const page of group.pages) for (const card of page.cards) for (const item of card.rows) {
    const title = (!item.bare && s(item.key)) || s(card.id) || s("t_" + page.id), where = [s(group.id), group.pages.length > 1 && s("t_" + page.id)].filter(Boolean).join(" · ");
    const name = fold(title);
    if (!has([...name, ...[item.key + "_d", "find_" + item.key, card.id, group.id, "t_" + page.id].flatMap(key => fold(s(key)))]) || found.some(hit => hit.title === title && hit.where === where)) continue;
    found.push({group: group.id, page: page.id, key: item.key, title, where, rank: ` ${name.join(" ")}`.includes(` ${words.join(" ")}`) ? 0 : has(name) ? 1 : 2});
  }
  return found.sort((a, b) => a.rank - b.rank).slice(0, most);
}

/** The four small ones under the name: {id, say, args, level, to: [group, page]}. null: the panel says nothing about it. */
export function health(c) {
  const {states, panel} = c, signal = known(states.wifi_signal) ? Number(states.wifi_signal.state) : null, items = [];
  if (states.wifi_ssid) items.push({id: "h_wifi", icon: "sys_network", say: signal === null ? "linked" : signal < WEAK ? "weak_wifi" : "good_wifi", level: signal !== null && signal < WEAK ? "warn" : "good", to: ["link", "link"]});
  // C-074: there while the panel itself shows its battery.
  if (known(states.battery_level) && known(states.battery_state)) {
    const at = Number(states.battery_level.state), {state} = states.battery_state, alone = state === "discharging";
    items.push({id: "h_battery", mark: [at, state === "charging"], say: "battery_" + state, args: [at], level: alone && at <= LOW ? "warn" : alone ? "note" : "good", to: ["machine", "power"]});
  } else if (known(states.power_mode)) items.push({id: "h_power", icon: "sys_power", say: "wall", level: "good", to: ["machine", "power"]});
  if (states.overheated) items.push({id: "h_heat", icon: "sensor_temperature", say: states.overheated.state === "on" ? "too_hot" : known(states.overheated) ? "fine" : "unknown", level: states.overheated.state === "on" ? "warn" : "good", to: ["machine", "power"]});
  if (c.admin) {
    const all = ["addon", "core", "app", "rom"].map(key => states[key]).filter(Boolean), waiting = all.filter(({state}) => state === "on").length;
    if (all.length) items.push({id: "h_new", icon: "sys_update", say: waiting > 1 ? "new_n" : waiting ? "new_1" : all.every(known) ? "newest" : "unknown", args: [waiting],
      level: waiting ? "note" : all.every(known) ? "good" : "", to: ["machine", "update"]});
  }
  return panel.online ? items : [];
}

/** What a row shows now, in the words of its control: "on"/"off", a number, an option. */
export function valueOf(key, panel) {
  if (key === "power") return panel.dark ? "off" : "on";
  if (key === "level") return levelOf(panel, "backlight");
  const kind = tapKind(key, panel);
  if (kind) return kind.open ? "on" : "off";
  const state = panel.states[key];
  if (!known(state)) return null;
  return state.entity_id.startsWith("number.") ? Number(state.state) : state.state;
}

/** The service call that sets it. */
export function callFor(key, value, panel) {
  if (tapKind(key, panel)) return tapCall(panel.id, {groups: {[key.slice(4)]: value === "on"}});
  const state = panel.states[key === "power" || key === "level" ? "backlight" : key], ids = {entity_id: [state.entity_id]};
  if (key === "power") return ["light", "turn_" + value, ids];
  if (key === "level") return ["light", "turn_on", {brightness_pct: value, ...ids}];
  if (key === "settings_escape") return ["lumio_panel", "set_settings_visible", {device_id: panel.id, visible: panel.states.settings_visible?.state === "on", escape: value === "on"}];
  const domain = state.entity_id.split(".")[0];
  return domain === "switch" ? ["switch", "turn_" + value, ids] : domain === "select" ? ["select", "select_option", {option: value, ...ids}] : ["number", "set_value", {value, ...ids}];
}
