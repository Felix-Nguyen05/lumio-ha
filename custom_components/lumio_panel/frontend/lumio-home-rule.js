// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// C-044: only devices that are set up come to the main screen by themselves: the Home page of the panels, which home_rule.py keeps, and
// the Home page of the dashboard. Set up: it has a room in Home Assistant, or somebody put it on a page of a panel. Pure functions but for
// the rule itself, one for the whole house, which the backend stores.
import {isThing, panelSelects} from "./lumio-room-core.js?v=13";

const COMMAND = "lumio_panel/home_rule/";
let last = false;  // of this page load: a page starts with it instead of changing in front of the user

/** @returns {?boolean} everything allowed? null: this Home Assistant has no such rule yet, all is as before. */
export const lastRule = () => last;
export async function readRule(hass) {
  try {
    last = (await hass.callWS({type: COMMAND + "get"})).all;
  } catch (error) {
    if (error?.code === "unknown_command") last = null;
  }
  return last;
}
export async function writeRule(hass, all) {
  last = (await hass.callWS({type: COMMAND + "set", all})).all;
  return last;
}

/** A part of a device is in the room of that device. */
export function hasRoom(hass, id) {
  const entry = hass.entities?.[id], device = hass.devices?.[entry?.device_id], parent = hass.devices?.[device?.parent_device_id];
  return entry?.area_id ? Object.hasOwn(hass.areas || {}, entry.area_id) : [device, parent].some(part => part?.area_id && Object.hasOwn(hass.areas || {}, part.area_id));
}

const DANGER = ["smoke", "gas", "carbon_monoxide", "moisture"];
/** Never kept back: nobody should miss smoke because the sensor has no room yet. */
export const needsNoRoom = (hass, id) => id.startsWith("alarm_control_panel.") || id.startsWith("binary_sensor.") && DANGER.includes(hass.states?.[id]?.attributes?.device_class);

/** Is anything in a room? Until then there is nothing to choose by, and everything shows. */
export const anyRoom = hass => Object.entries(hass.entities || {}).some(([id, entry]) => entry.platform !== "lumio_panel" && isThing(id, entry) && hasRoom(hass, id));

const layouts = hass => panelSelects(hass).filter(([, entry]) => entry.translation_key === "layout_style").map(([id, entry]) => ({id: entry.device_id, attrs: hass.states?.[id]?.attributes || {}}));
const ownPages = ({attrs}) => Object.entries(attrs.pages || {}).filter(([page]) => page !== "home" || !attrs.home_auto);

/** What somebody put on a page of a panel. */
export const arranged = hass => new Set(layouts(hass).flatMap(layout => ownPages(layout).flatMap(([, tiles]) => tiles.map(tile => tile.id))));
/** Device ids of the panels whose Home page somebody arranged: the rule leaves them alone. */
export const ownHomes = hass => layouts(hass).filter(layout => ownPages(layout).some(([page]) => page === "home")).map(({id}) => id);

// Scenes, scripts and the weather have no room to be given: whoever put them there meant it. So with what a panel sees and plays itself.
const roomless = (hass, id) => hass.states?.[id] && hass.entities?.[id]?.platform !== "lumio_panel" && !["scene", "script", "weather"].includes(id.split(".")[0])
  && !hasRoom(hass, id) && !needsNoRoom(hass, id);
/** What the rule would not have put on the Home pages somebody arranged. @returns {{id: string, ids: string[]}[]} by device id of the panel */
export const leftovers = hass => !anyRoom(hass) ? [] : layouts(hass)
  .map(layout => ({id: layout.id, ids: ownPages(layout).flatMap(([page, tiles]) => page === "home" ? tiles.map(tile => tile.id).filter(id => roomless(hass, id)) : [])}))
  .filter(({ids}) => ids.length);

/** @returns {(id: string) => boolean} which entities stand on the Home page of the dashboard */
export function onMain(hass, all) {
  if (all !== false || !anyRoom(hass)) return () => true;
  const placed = arranged(hass);
  return id => hasRoom(hass, id) || placed.has(id) || needsNoRoom(hass, id);
}

/** Opens the Devices page with what is left to set up. */
export function review(page) {
  globalThis.lumioGo = {to: "devices", unset: true};
  page.open("devices");
}
