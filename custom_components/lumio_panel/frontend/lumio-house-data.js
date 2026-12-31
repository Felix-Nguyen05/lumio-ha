// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// What the Home page of the dashboard knows, as pure functions without DOM. Names in the results come from the house: put them on
// the page as text, never as HTML. A `say` is a key of lumio-pages-text.js.
import {ON_DOMAINS, groupByArea, isRunning, isThing, roomReading} from "./lumio-room-core.js?v=10";

const domainOf = id => id.split(".")[0];
const number = state => {
  const n = Number.parseFloat(state?.state);
  return Number.isFinite(n) ? n : null;
};
const mean = values => values.length ? values.reduce((a, b) => a + b) / values.length : null;
export const nameOf = state => state.attributes?.friendly_name || state.entity_id;
export const areaOf = (hass, id) => {
  const entry = hass.entities?.[id];
  return hass.areas?.[entry?.area_id ?? hass.devices?.[entry?.device_id]?.area_id];
};

// ---- what needs a look ----

// Class of a sensor or cover → what it says while on, and how much it matters. alarm: act now; warn: go and look; note: good to know.
const DANGER = {smoke: "smoke", gas: "gas", carbon_monoxide: "monoxide", moisture: "leak"};
const OPENINGS = ["door", "garage_door", "opening", "window"];
const GATES = ["door", "garage", "gate"];
const LEVELS = ["alarm", "warn", "note"];
const hiddenBy = entry => !!(entry?.hidden || entry?.hidden_by);
// A group in Home Assistant names its members in this attribute.
const membersOf = state => Array.isArray(state.attributes?.entity_id) ? state.attributes.entity_id : [];
export const LOW_BATTERY = 15;  // percent

/** Does this one watch over the house? Then not hearing from it matters too. */
function watches(id, state) {
  const domain = domainOf(id), kind = state.attributes?.device_class;
  if (["lock", "alarm_control_panel"].includes(domain)) return true;
  return domain === "binary_sensor" ? Object.hasOwn(DANGER, kind) || OPENINGS.includes(kind) : domain === "cover" && GATES.includes(kind);
}

function concern(id, state) {
  const domain = domainOf(id), kind = state.attributes?.device_class, now = state.state;
  if (now === "unavailable" || now === "unknown") return watches(id, state) ? ["warn", "unheard"] : null;
  if (domain === "alarm_control_panel") return now === "triggered" ? ["alarm", "alarm_on"] : now === "pending" ? ["alarm", "alarm_soon"] : null;
  if (domain === "lock") return now === "jammed" ? ["alarm", "jammed"] : ["unlocked", "unlocking", "open", "opening"].includes(now) ? ["warn", "unlocked"] : null;
  if (domain === "cover") return GATES.includes(kind) && ["open", "opening"].includes(now) ? ["note", "open"] : null;
  if (domain !== "binary_sensor" || now !== "on") return null;
  if (Object.hasOwn(DANGER, kind)) return ["alarm", DANGER[kind]];
  return OPENINGS.includes(kind) ? ["note", "open"] : null;
}

// Phones and tablets run low every evening, and their owner sees that on the device.
const NOT_OURS = ["mobile_app", "lumio_panel"];
function lowBattery(id, state, entry) {
  if (state.attributes?.device_class !== "battery" || NOT_OURS.includes(entry?.platform)) return false;
  const domain = domainOf(id);
  return domain === "binary_sensor" ? state.state === "on" : domain === "sensor" && state.attributes.unit_of_measurement === "%" && number(state) !== null && number(state) <= LOW_BATTERY;
}

// Things people switch themselves; a TV that is off at the wall is no fault.
const HANDS = ["light", "switch", "cover", "climate", "fan", "humidifier", "camera", "vacuum", "valve", "water_heater"];

/** Is this a group whose members all stand here by themselves? One that also holds something without a class or out of sight stays. */
function repeats(hass, state) {
  const members = membersOf(state);
  return members.length > 0 && members.every(id => {
    const member = hass.states[id];
    return member && !hiddenBy(hass.entities?.[id]) && (watches(id, member) || member.attributes?.device_class);
  });
}
/** Without the groups whose members are all in the list too, so that nothing counts twice. */
function single(states) {
  const ids = new Set(states.map(state => state.entity_id));
  return states.filter(state => { const members = membersOf(state); return !members.length || !members.every(id => ids.has(id)); });
}

const every = () => true;

/** @returns {{items: {level, say, id, args}[], seen: {openings, locks, danger}, lost: string[]}} lost: one entity per device that is gone. shown: which entities count. */
export function attention(hass, shown = every) {
  const items = [], seen = {openings: 0, locks: 0, danger: 0}, lost = new Map();
  for (const [id, state] of Object.entries(hass.states || {})) {
    const entry = hass.entities?.[id];
    if (hiddenBy(entry) || entry?.platform === "lumio_panel" || repeats(hass, state) || !shown(id)) continue;
    if (lowBattery(id, state, entry)) items.push({level: "note", say: number(state) === null ? "battery" : "battery_at", id, args: number(state) === null ? [] : [Math.round(number(state))]});
    if (entry?.entity_category) continue;
    const found = concern(id, state);
    if (found) items.push({level: found[0], say: found[1], id, args: []});
    else if (watches(id, state)) seen[domainOf(id) === "lock" ? "locks" : Object.hasOwn(DANGER, state.attributes?.device_class) ? "danger" : domainOf(id) === "alarm_control_panel" ? "locks" : "openings"]++;
    else if (state.state === "unavailable" && entry && HANDS.includes(domainOf(id))) {
      const key = entry.device_id || id;
      if (!lost.has(key)) lost.set(key, id);
    }
  }
  items.sort((a, b) => LEVELS.indexOf(a.level) - LEVELS.indexOf(b.level) || (a.say === "unheard") - (b.say === "unheard") || (a.id < b.id ? -1 : 1));
  return {items, seen, lost: [...lost.values()].sort()};
}

// ---- scenes ----

/** The same scenes as on the panel: with a label named "lumio" only what has it, hidden ones too, else every scene and script in sight. */
export function scenes(hass, labels) {
  const tags = new Set((labels || []).filter(label => label.name?.trim().toLowerCase() === "lumio").map(label => label.label_id));
  const all = Object.values(hass.states || {}).filter(({entity_id: id}) => ["scene", "script"].includes(domainOf(id)));
  const tagged = tags.size ? all.filter(({entity_id: id}) => hass.entities?.[id]?.labels?.some(label => tags.has(label))) : [];
  const list = tagged.length ? tagged : all.filter(({entity_id: id}) => !hass.entities?.[id] || isThing(id, hass.entities[id]));
  const order = new Intl.Collator(hass.locale?.language, {numeric: true});
  return list.filter(state => state.state !== "unavailable")
    .sort((a, b) => domainOf(a.entity_id).localeCompare(domainOf(b.entity_id)) || order.compare(nameOf(a), nameOf(b)));
}

// ---- rooms ----

const isLight = state => state.entity_id.startsWith("light.");

/** Rooms with something in them, in Home Assistant's own order: floor by floor, then those without a floor. */
export function rooms(hass) {
  const groups = groupByArea(hass), floors = Object.keys(hass.floors || {});
  const rank = area => floors.includes(area.floor_id) ? floors.indexOf(area.floor_id) : floors.length;
  return Object.entries(hass.areas || {}).filter(([id]) => groups[id].length)
    .map(([id, area], i) => {
      const states = single(groups[id]), climate = states.find(state => state.entity_id.startsWith("climate.") && Number.isFinite(state.attributes?.current_temperature));
      const lights = states.filter(state => isLight(state) && state.state !== "unavailable");
      return {id, i, name: area.name || id, icon: area.icon || null, rank: rank(area), floor: hass.floors?.[area.floor_id]?.name || null,
        temperature: roomReading(hass, area, states, "temperature") ?? climate?.attributes.current_temperature ?? null, humidity: roomReading(hass, area, states, "humidity"),
        running: states.filter(state => ON_DOMAINS.includes(domainOf(state.entity_id)) && isRunning(state)),
        lights, lit: lights.filter(state => state.state === "on")};
    }).sort((a, b) => a.rank - b.rank || a.i - b.i);
}

/** Everything that runs, in a room or not: lights first, then by name. shown: which entities count. */
export function running(hass, shown = every) {
  const order = new Intl.Collator(hass.locale?.language, {numeric: true}), rank = id => ON_DOMAINS.indexOf(domainOf(id));
  return single(Object.values(hass.states || {}).filter(({entity_id: id}) => ON_DOMAINS.includes(domainOf(id)) && shown(id) && (!hass.entities?.[id] || isThing(id, hass.entities[id]))))
    .filter(isRunning).sort((a, b) => rank(a.entity_id) - rank(b.entity_id) || order.compare(nameOf(a), nameOf(b)));
}

// ---- the top line ----

/** Mean of the rooms, as on the panel's clock; without rooms there is nothing to say. */
export function indoor(list) {
  const temperature = mean(list.map(room => room.temperature).filter(value => value !== null)), humidity = mean(list.map(room => room.humidity).filter(value => value !== null));
  return temperature === null ? null : {temperature, humidity};
}
export const weather = hass => Object.values(hass.states || {}).filter(state => state.entity_id.startsWith("weather.") && state.state !== "unavailable")
  .sort((a, b) => a.entity_id < b.entity_id ? -1 : 1)[0] || null;

/** Key of the greeting for an hour of the day at home. */
export const greeting = hour => hour < 4 ? "evening" : hour < 11 ? "morning" : hour < 13 ? "noon" : hour < 18 ? "afternoon" : "evening";
export function hourAt(hass, date = new Date()) {
  return Number(new Intl.DateTimeFormat("en-GB", {hour: "2-digit", hour12: false, timeZone: hass.config?.time_zone}).format(date)) % 24;
}
