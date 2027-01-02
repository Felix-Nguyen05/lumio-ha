// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// PLAN-098 Q1: what the Devices page knows, as pure functions without DOM. Names in the results come from the house:
// put them on the page as text, never as HTML. A `why` is a key of lumio-manage-text.js.
//
// The placing rules are the panel's own, read in Panel 0.5.7 and 0.6.0. Line numbers below are 0.5.7 / 0.6.0. What a panel can draw is what it says:
//   energy_tiles           energy tiles, and the Cameras board that came with them; 0.5.7 has neither
//   day_tiles              cards of time and date (C-049), read together with energy_tiles
//   binary_sensor_classes  device classes it draws besides the four both versions know, such as "window"; 1.0.0 is the first to send it
//   entity_domains         domains it draws besides CONTROLS, such as "vacuum" (C-043)
//   sensor_classes         classes of sensor it draws by itself besides the four of AUTO_CLASSES, such as "pm25" (C-043)
//   placed_domains         domains it draws only where somebody put them, such as "person"; with it, a binary_sensor of any class too (C-052)
//   widgets                cards of its own besides the clock, the weather and energy: "lumio_house" (C-048), "lumio_call" (C-059)
// Humidifiers are the one thing it does not say. Panel 1.0.0 is the first to draw them, so there its version tells.
import {arranged, needsNoRoom} from "./lumio-home-rule.js?v=6";
import {CALL, HOUSE, ofPanel, ownTiles, panelSelects, parseWidget, widgetForms, widgetNames, widgetStart} from "./lumio-room-core.js?v=14";
import {isOn, kindOf} from "./lumio-room-tiles.js?v=21";
import {CARDS, VIA_WORDS} from "./lumio-manage-text.js?v=7";

// Every function that takes `ctx` reads {labels, registry, panel} from it, all optional:
//   labels    answer of config/label_registry/list; without it the house has no labels, as on the panel
//   registry  answer of config/entity_registry/list, only needed to show what is turned off in Home Assistant
//   panel     placement(), or {...placement(), pages: the draft's} to look at a draft

// The area filter's value for devices without a room.
export const NO_ROOM = "-";

const SCENES = "scenes", SECURITY = "security", CAMERAS = "lumio_cameras", HOME = "home";
const SCENE_DOMAINS = new Set(["scene", "script"]);
const CONTROLS = new Set(["light", "switch", "input_boolean", "input_number", "cover", "climate", "fan", "media_player", "lock",
  "alarm_control_panel", "camera", ...SCENE_DOMAINS]);
const AUTO_CLASSES = {sensor: ["temperature", "humidity", "power", "energy"],
  binary_sensor: ["door", "garage_door", "opening", "motion"]};
// D-028 §11, in its order: a device with several types is the first of them. Everything else is "other".
const TYPE_DOMAINS = {
  security: ["lock", "camera", "alarm_control_panel", "siren"], air: ["climate", "fan", "humidifier"], cover: ["cover"], media: ["media_player", "remote"],
  light: ["light"], power: ["switch", "input_boolean", "water_heater", "valve"], sensor: ["sensor", "binary_sensor"], scene: ["scene", "script"],
};
const typeOf = domain => Object.keys(TYPE_DOMAINS).find(type => TYPE_DOMAINS[type].includes(domain)) || "other";
const isSensor = domain => domain === "sensor" || domain === "binary_sensor";
// Main part of a device, whether the panel can draw it or not.
const MAIN = new Set([...CONTROLS, "humidifier", "valve", "water_heater", "vacuum", "lawn_mower", "siren", "weather"]);
// An extra of these is no control of its own: the beep switch of a fan, the fan speed of an air conditioner.
const EXTRA_OF = {switch: ["fan", "climate", "humidifier", "vacuum", "media_player"], fan: ["climate"], siren: ["alarm_control_panel", "camera", "lock"]};
const SENSOR_ORDER = ["motion", "door", "garage_door", "opening", "power", "energy", "temperature", "humidity"];
const MOST_SENSORS = 3;
// Without a device these are no things in a house, so they get no row, but for those the panel has a card for (C-052).
const NOT_THINGS = new Set(["ai_task", "automation", "calendar", "conversation", "notify", "person", "stt", "sun", "tag", "todo", "tts",
  "update", "zone"]);

const domainOf = id => id.split(".")[0];
const list = value => Array.isArray(value) ? value : [];
const unique = values => [...new Set(values)];
const without = (key, {[key]: _, ...rest}) => rest;

// Remembers the last answer while every part of the key is the same object.
function memo(make) {
  let last = [], value;
  return (key, ...args) => {
    if (key.length !== last.length || key.some((part, i) => part !== last[i])) {
      value = make(...args);
      last = key;
    }
    return value;
  };
}

// Home Assistant hands out a new `states` with every change. This token only changes when an entity comes, goes, or
// changes its device class or name, the parts of a state that the tree and the placing rules read.
let seen = {states: null, count: 0, token: {}};
function shapeOf(states = {}) {
  if (states === seen.states) return seen.token;
  let count = 0, same = true;
  for (const id in states) {
    count++;
    const now = states[id], old = seen.states?.[id];
    if (same && now !== old) same = !!old && now.attributes?.device_class === old.attributes?.device_class
      && now.attributes?.friendly_name === old.attributes?.friendly_name;
  }
  seen = {states, count, token: same && count === seen.count ? seen.token : {}};
  return seen.token;
}

// ---- the layout of one panel ----

const layouts = new Map();  // device id of the panel: {attrs, panel}, the last layout read

// The app of each panel as its update entity knows it: the version in the device registry is that of Home Assistant's last start.
const apps = memo(entities => new Map(Object.entries(entities || {})
  .filter(([id, entry]) => id.startsWith("update.") && entry.platform === "lumio_panel" && entry.translation_key === "app").map(([id, entry]) => [entry.device_id, id])));
const drawsHumidifiers = (hass, panelId) => parseInt(hass.states?.[apps([hass.entities], hass.entities).get(panelId)]?.attributes?.installed_version
  || hass.devices?.[panelId]?.sw_version, 10) >= 1;

/**
 * autoHome: the tiles Home Assistant keeps on a Home page nobody arranged (C-044), else null; `pages` then has no Home page.
 * tap: what a touch on a card does (C-053, lumio-card-tap.js), null on an older panel.
 * @returns {{panelId, entity, online, known, revision, version, pages, autoHome, grids, rail, energy, binary, domains, sensors, placed, widgets, tap, humidifier}}
 */
export function placement(hass, panelId) {
  const entity = panelSelects(hass).find(([, entry]) => entry.device_id === panelId && entry.translation_key === "layout_style")?.[0];
  // An unavailable entity loses its attributes: only one that still has a revision tells whether a page was saved.
  const attrs = hass.states?.[entity]?.attributes, online = Number.isSafeInteger(attrs?.revision), last = layouts.get(panelId);
  const humidifier = drawsHumidifiers(hass, panelId);
  if (last && (online ? last.attrs === attrs && last.panel.humidifier === humidifier : !last.panel.online)) return last.panel;
  const panel = online ? {panelId, entity, online, known: true, revision: attrs.revision, version: Number(attrs.layout_version) || 1,
    pages: attrs.home_auto ? without(HOME, attrs.pages) : attrs.pages || {}, autoHome: attrs.home_auto ? attrs.pages[HOME] : null, grids: attrs.grids || {}, rail: list(attrs.rail?.boards), energy: ownTiles(attrs),
    binary: list(attrs.binary_sensor_classes), domains: list(attrs.entity_domains), sensors: list(attrs.sensor_classes), placed: list(attrs.placed_domains), widgets: list(attrs.widgets), tap: attrs.card_tap ?? null, humidifier}
    : last ? {...last.panel, online: false}
    : {panelId, entity: entity || null, online, known: false, revision: null, version: 1, pages: {}, autoHome: null, grids: {}, rail: [], energy: null, binary: [], domains: [], sensors: [], placed: [], widgets: [], tap: null, humidifier};
  if (panel.known) layouts.set(panelId, {attrs, panel});
  return panel;
}

/** TileRules.boards 110-124 / 116-130: every room until a rail is saved, then the saved ones that still exist. */
export function boards(hass, panel) {
  const areas = hass.areas || {};
  if (!panel?.rail?.length) {
    return [{id: HOME, name: "", icon: "ic_ui_home"},
      ...Object.values(areas).map(area => ({id: area.area_id, name: area.name, icon: ""})),
      {id: SCENES, name: "", icon: "ic_ui_scenes"}];
  }
  const own = [HOME, SCENES, SECURITY, ...(panel.energy ? [CAMERAS] : [])];
  return panel.rail.filter(board => board.show !== false && (own.includes(board.id) || Object.hasOwn(areas, board.id)))
    .map(({id, name, icon}) => ({id, name: name || areas[id]?.name || "", icon: icon || ""}));
}

// ---- what the panel takes ----

const turnedOff = memo(registry => new Map(list(registry).filter(entry => entry.disabled_by).map(entry => [entry.entity_id, entry])));
const offOf = ctx => turnedOff([ctx.registry], ctx.registry);

/** HaRegistry.lumioScenes 60-82 / 73-95: once a scene has a label named "lumio", only such scenes show, hidden ones too. */
const taggedScenes = memo((hass, labels) => {
  const ids = new Set(list(labels).filter(label => label.name?.trim().toLowerCase() === "lumio").map(label => label.label_id));
  return new Set(ids.size ? Object.entries(hass.entities || {})
    .filter(([id, entry]) => SCENE_DOMAINS.has(domainOf(id)) && entry.labels?.some(label => ids.has(label))).map(([id]) => id) : []);
});
const taggedOf = (hass, ctx) => taggedScenes([hass.entities, ctx.labels], hass, ctx.labels);

/** A number of the inverter a panel reads (C-068): a device of the house like any other, but no card comes by itself. */
const ofInverter = entry => entry?.platform === "lumio_panel" && !!entry.translation_key?.startsWith("inverter_");

/** DomainMap.kind 60-93 / 66-99 and HaRegistry.tileKind 247 / 283: 2 = arranged by the panel itself, 1 = only once placed, 0 = never. */
function drawn(hass, id, ctx) {
  const domain = domainOf(id), kind = hass.states?.[id]?.attributes?.device_class;
  if (ofInverter(hass.entities?.[id])) return domain === "sensor" ? 1 : 0;
  if (CONTROLS.has(domain) || domain === "humidifier" && ctx.panel?.humidifier || ctx.panel?.domains?.includes(domain) || AUTO_CLASSES[domain]?.includes(kind)) return 2;
  if (domain === "binary_sensor" && ctx.panel?.binary?.includes(kind) || domain === "sensor" && ctx.panel?.sensors?.includes(kind)) return 2;
  // C-052: a panel that names such domains also takes a binary_sensor of any class, and both only where they were put.
  return domain === "sensor" || ctx.panel?.placed?.includes(domain) || domain === "binary_sensor" && ctx.panel?.placed?.length ? 1 : 0;
}

/** Why no page takes this entity, or "". HaRegistry.entities 138-169 / 151-183, dashboardEntries 107-117 / 120-130. */
function refusal(hass, id, ctx) {
  const entry = hass.entities?.[id], domain = domainOf(id), tagged = taggedOf(hass, ctx);
  if (!entry) {
    if (offOf(ctx).has(id)) return "off_in_ha";
    if (!hass.states?.[id]) return "missing_card";
  }
  if (tagged.has(id)) return "";
  if (entry?.entity_category) return "why_tech";
  if (domain === "weather") return "why_weather";
  if (!drawn(hass, id, ctx) || entry?.device_id && entry.device_id === ctx.panel?.panelId) return "why_unsupported";
  if (!entry) return "why_yaml";
  // The panel takes hidden and technical entities that were ticked in its own setup; Home Assistant cannot see that choice.
  if (entry.hidden) return "why_hidden";
  return SCENE_DOMAINS.has(domain) && tagged.size ? "why_label" : "";
}

/** HaRegistry.area 226-229 / 262-265: the panel does not know that a child device is in its parent's room. */
function panelArea(hass, id) {
  const entry = hass.entities?.[id], area = entry?.area_id || hass.devices?.[entry?.device_id]?.area_id;
  return Object.hasOwn(hass.areas || {}, area) ? area : null;
}

/** BoardsView.tilesFor 151-165 / 247-262. */
function takes(page, domain, area) {
  if (page === SCENES || SCENE_DOMAINS.has(domain)) return page === SCENES && SCENE_DOMAINS.has(domain);
  if (page === HOME) return true;
  if (page === SECURITY) return domain === "lock" || domain === "binary_sensor";
  if (page === CAMERAS) return domain === "camera";
  return page === area;
}

/** Without a page: can it go anywhere. `pages`: every page that takes it, or the one that would if the rail had it. */
export function canPlace(hass, id, page, ctx = {}) {
  const on = boards(hass, ctx.panel).map(board => board.id);
  const form = parseWidget(id)?.form;
  if (form || Object.hasOwn(CARDS, id)) {  // TileRules.tiles 92 / 99: 0.5.7 drops every widget but the clock and the weather
    const ok = form ? Object.keys(ctx.panel?.energy || {}).some(key => parseWidget(key)?.form === form) : ![HOUSE, CALL].includes(id) || list(ctx.panel?.widgets).includes(id);
    return {ok: ok && (page === undefined || on.includes(page)), why: ok ? "" : "why_unsupported", pages: ok ? on : []};
  }
  const why = refusal(hass, id, ctx);
  if (why) return {ok: false, why, pages: []};
  const domain = domainOf(id), area = panelArea(hass, id), pages = on.filter(key => takes(key, domain, area));
  if (page === undefined ? pages.length : pages.includes(page)) return {ok: true, why: "", pages};
  return {ok: false, why: !area && Object.hasOwn(hass.areas || {}, page) && !SCENE_DOMAINS.has(domain) ? "why_noroom" : "why_only",
    pages: pages.length ? pages : [SCENE_DOMAINS.has(domain) ? SCENES : HOME]};
}

/** The page "Each to its own room" puts it on: scenes to Scenes, a device to its room if that has a page, all else to Home. */
export function ownPage(hass, id, ctx = {}) {
  const {pages} = canPlace(hass, id, undefined, ctx), area = panelArea(hass, id);
  return SCENE_DOMAINS.has(domainOf(id)) ? SCENES : area && pages.includes(area) ? area : HOME;
}

const COUNTED = new Set(["light", "climate", "lock", "camera", "cover", "fan"]);
/** C-048: under the clock on a Home page nobody arranged, when there is something for it to count. */
const leadsHome = (id, hass, ctx) => id === "clock" || id === HOUSE && canPlace(hass, id, HOME, ctx).ok
  && Object.keys(hass.entities || {}).some(key => COUNTED.has(domainOf(key)) && drawn(hass, key, ctx) === 2 && !refusal(hass, key, ctx));

/** On pages without a saved layout the clock leads Home, then come all devices of the page: TileRules.tiles 84-103 / 91-109. */
export function isAuto(hass, id, page, ctx = {}) {
  if (parseWidget(id) || Object.hasOwn(CARDS, id)) return page === HOME && leadsHome(id, hass, ctx);
  return drawn(hass, id, ctx) === 2 && !!hass.entities?.[id] && canPlace(hass, id, page, ctx).ok;
}

/** TileRules.defaultSize 66-72 / 68-74 of TileCard.kindOf 141-150 / 184-193: a media player has no kind, so 1×1. */
export function defaultSize(id) {
  const domain = domainOf(id);
  if (["light", "scene", "script", "alarm_control_panel", HOUSE, CALL].includes(domain)) return {w: 2, h: 1};
  const large = ["cover", "climate", "camera"].includes(domain) || Object.hasOwn(CARDS, id);
  return widgetStart(id) || (large ? {w: 2, h: 2} : {w: 1, h: 1});
}

const collator = hass => new Intl.Collator(hass.locale?.language || hass.language || undefined, {numeric: true});
const deviceName = device => device?.name_by_user || device?.name || "";
const entityName = (hass, id, entry) => entry?.name || entry?.original_name || deviceName(hass.devices?.[entry?.device_id])
  || hass.states?.[id]?.attributes?.friendly_name || id;

/** What the panel shows on a page nobody arranged, in its order: the registry's; labelled scenes by name (HaHome 531-534 / 591-594). */
export function autoTiles(hass, page, ctx = {}) {
  // isAuto for each entity would ask for the pages of the panel every time.
  if (!boards(hass, ctx.panel).some(board => board.id === page)) return [];
  if (page === HOME && ctx.panel?.autoHome) return ctx.panel.autoHome;
  const ids = Object.keys(hass.entities || {}).filter(id => drawn(hass, id, ctx) === 2 && takes(page, domainOf(id), panelArea(hass, id)) && !refusal(hass, id, ctx));
  // HaRegistry.newOnesLast: what it learnt to draw since 0.6.0 comes behind all others, so that no tile moves: windows, humidifiers, then what came with C-043.
  const late = id => {
    const domain = domainOf(id), kind = hass.states[id]?.attributes?.device_class;
    if (domain === "humidifier") return 2;
    if (isSensor(domain)) return AUTO_CLASSES[domain].includes(kind) ? 0 : kind === "window" ? 1 : 3;
    return CONTROLS.has(domain) ? 0 : 4;
  };
  ids.sort((a, b) => late(a) - late(b));
  if (page === SCENES && taggedOf(hass, ctx).size) {
    const {compare} = collator(hass);
    ids.sort((a, b) => compare(entityName(hass, a, hass.entities[a]), entityName(hass, b, hass.entities[b])));
  }
  return (page === HOME ? [...["clock", HOUSE].filter(id => leadsHome(id, hass, ctx)), ...ids] : ids).map(id => ({id, ...defaultSize(id)}));
}

// ---- rooms > devices > items ----

const fold = text => text.normalize("NFD").replace(/\p{M}/gu, "").replace(/đ/gi, "d").toLowerCase();

// One device often has a record per integration. Records of different config entries that share a connection or an
// identifier are one row; the parts of a power strip are in the row of the strip. via_device_id would pull a house into its hub.
function deviceRoots(devices) {
  const root = {}, order = Object.keys(devices), rank = new Map(order.map((id, i) => [id, i])), holders = new Map();
  const find = id => { while (root[id] !== id) id = root[id]; return id; };
  for (const id of order) root[id] = id;
  for (const device of Object.values(devices)) {
    if (device.parent_device_id) continue;
    const keys = [...list(device.connections).map(pair => "c" + JSON.stringify(pair)), ...list(device.identifiers).map(pair => "i" + JSON.stringify(pair))];
    for (const key of keys) {
      const other = holders.get(key);
      if (!other) holders.set(key, device);
      else if (entryOf(other) !== entryOf(device)) {
        const [first, second] = [find(other.id), find(device.id)].sort((a, b) => rank.get(a) - rank.get(b));
        root[second] = first;
      }
    }
  }
  return device => find(Object.hasOwn(devices, device.parent_device_id) ? device.parent_device_id : device.id);
}

function itemOf(hass, id, entry, disabled) {
  const device = hass.devices?.[entry?.device_id], parent = hass.devices?.[device?.parent_device_id];
  const area = entry?.area_id || device?.area_id || parent?.area_id, domain = domainOf(id);
  const item = {id, name: entityName(hass, id, entry), part: parent ? deviceName(device) : "",
    area: Object.hasOwn(hass.areas || {}, area) ? area : null, domain,
    group: entry?.entity_category ? "tech" : MAIN.has(domain) ? "main" : "more",
    hidden: !!(entry?.hidden || entry?.hidden_by), disabled};
  item.text = fold(`${item.name} ${item.part} ${id}`);
  return item;
}

const entryOf = device => device?.config_entry_id ?? device?.primary_config_entry ?? device?.config_entries?.[0];

// The same light or TV can come from two integrations, and a player can list itself twice: one of them stands for the device.
// Since 2026.8 Home Assistant keeps a device record per config entry, so "the device's main entry" is that of the row's first record.
function twins(hass, items, mainEntry) {
  const extra = new Set(), least = list => list.reduce((a, b) => a.id < b.id ? a : b);
  for (const domain of unique(items.map(item => item.domain))) {
    const same = items.filter(item => item.domain === domain), entry = item => entryOf(hass.devices?.[hass.entities?.[item.id]?.device_id]);
    let keep = same;
    if (new Set(same.map(entry)).size > 1) {
      const main = same.filter(item => mainEntry !== undefined && entry(item) === mainEntry);
      keep = main.length ? main : same.filter(item => entry(item) === entry(least(same)));
    }
    if (domain === "media_player") keep = [least(keep)];
    for (const item of same) if (!keep.includes(item)) extra.add(item);
  }
  return extra;
}

// Which items are the main ones, and `leads`: those ticked when the user presses Add.
function rank(hass, row, ctx, mainEntry) {
  const live = row.items.filter(item => !item.hidden && !item.disabled && item.group !== "tech");
  const has = new Set(live.map(item => item.domain));
  const controls = [...has].some(domain => MAIN.has(domain) && !SCENE_DOMAINS.has(domain));
  for (const item of row.items) {
    if (item.group === "main" && (EXTRA_OF[item.domain]?.some(domain => has.has(domain)) || controls && SCENE_DOMAINS.has(item.domain))) item.group = "more";
  }
  const fits = item => !refusal(hass, item.id, ctx);
  for (const item of twins(hass, live.filter(item => item.group === "main" && fits(item)), mainEntry)) item.group = "more";
  row.leads = live.filter(item => item.group === "main" && fits(item)).map(item => item.id);
  row.blocked = false;
  if (!row.leads.length) {
    const classRank = item => (SENSOR_ORDER.indexOf(hass.states?.[item.id]?.attributes?.device_class) + 1) || SENSOR_ORDER.length + 1;
    const sensors = live.filter(item => isSensor(item.domain)).map(item => ({item, fits: fits(item), rank: classRank(item)}))
      .sort((a, b) => b.fits - a.fits || a.rank - b.rank || a.item.name.length - b.item.name.length || (a.item.id < b.item.id ? -1 : 1))
      .slice(0, MOST_SENSORS);
    // C-052: a helper, a person, a push button, with nothing better to show for the device.
    const best = sensors.length ? sensors : live.filter(item => ctx.panel?.placed?.includes(item.domain) && fits(item)).slice(0, MOST_SENSORS).map(item => ({item, fits: true}));
    for (const {item} of best) item.group = "main";
    row.items = unique([...best.map(({item}) => item), ...row.items]);
    if (best[0]?.fits) row.leads = [best[0].item.id];
    row.blocked = live.some(item => item.group === "main" && item.domain !== "weather" && !drawn(hass, item.id, ctx));
  }
  // By the main items, also those the panel cannot draw: a vacuum that can only show its battery is no sensor.
  const all = live.length ? live : row.items.filter(item => item.group !== "tech"), main = all.filter(item => item.group === "main" && !isSensor(item.domain));
  const types = new Set((main.length ? main : all).map(item => typeOf(item.domain)));
  row.type = Object.keys(TYPE_DOMAINS).find(type => types.has(type)) || "other";
  // Parts of a strip stand together; a part with one item in a group goes by the part's name alone.
  const parts = unique(row.items.map(item => item.part));
  if (parts.length > 1) row.items = parts.flatMap(part => row.items.filter(item => item.part === part));
  for (const item of row.items) {
    const several = row.items.filter(other => other.part === item.part && other.group === item.group).length > 1;
    item.label = !item.part ? item.name : several && item.name !== item.part ? item.part + " · " + item.name : item.part;
  }
}

/** The integration's name as Home Assistant shows it; its code while the titles are not loaded. */
export function viaName(hass, domain) {
  return hass.localize?.(`component.${domain}.title`) || domain.charAt(0).toUpperCase() + domain.slice(1);
}

function finish(hass, row, area, ctx, mainEntry) {
  rank(hass, row, ctx, mainEntry);
  const live = row.items.filter(item => !item.hidden && !item.disabled && item.group !== "tech");
  row.areas = unique([area, ...live.map(item => item.area)].filter(Boolean));
  row.area = row.areas[0] ?? null;
  row.via = unique(row.items.map(item => item.via).filter(Boolean));
  for (const item of row.items) delete item.via;
  row.text = fold([row.name, ...row.areas.map(id => hass.areas[id].name), row.brand, row.model,
    ...row.via.flatMap(domain => [domain, viaName(hass, domain), ...(Object.hasOwn(VIA_WORDS, domain) ? VIA_WORDS[domain] : [])])].join(" "));
  return row;
}

function lumioRows(panel) {
  return ["clock", "weather", ...list(panel?.widgets).filter(id => id === HOUSE || id === CALL), ...widgetForms(panel?.energy, [])].map(id => {
    const names = CARDS[id] || [0, 1].map(lang => widgetNames(id, lang).form), text = fold(names.join(" "));
    return {id, kind: "lumio", name: id, area: null, areas: [], type: "lumio", brand: "", model: "", via: [], labels: [], deviceIds: [],
      links: 0, disabled: false, blocked: false, leads: [id], text,
      items: [{id, name: id, label: id, part: "", area: null, domain: "", group: "main", hidden: false, disabled: false, text}]};
  });
}

function countBy(rows, valuesOf) {
  const counts = new Map();
  for (const row of rows) for (const value of valuesOf(row)) counts.set(value, (counts.get(value) || 0) + 1);
  return [...counts].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1)).map(([value]) => value);
}

function buildTree(hass, ctx) {
  const devices = hass.devices || {}, rootOf = deviceRoots(devices);
  const ours = device => list(device?.identifiers).some(pair => pair[0] === "lumio_panel");
  const byRoot = new Map(), loose = [];
  for (const device of Object.values(devices)) {
    if (ours(device)) continue;
    const root = rootOf(device), row = byRoot.get(root) || {records: [], parts: [], items: [], tops: new Set()};
    (Object.hasOwn(devices, device.parent_device_id) ? row.parts : row.records).push(device);
    byRoot.set(root, row);
  }
  const add = (id, entry, disabled) => {
    const device = devices[entry?.device_id];
    if (ofPanel(entry) && !ofInverter(entry) || ours(device) || !device && NOT_THINGS.has(domainOf(id)) && !ctx.panel?.placed?.includes(domainOf(id))) return;
    const item = itemOf(hass, id, entry, disabled);
    item.via = entry?.platform === "lumio_panel" && !ofInverter(entry) ? entry.translation_key : entry?.platform;  // what is left of ours is Tuya, or an inverter
    if (!device) { loose.push([item, entry]); return; }
    const row = byRoot.get(rootOf(device));
    row.items.push(item);
    row.tops.add(Object.hasOwn(devices, device.parent_device_id) ? device.parent_device_id : device.id);
    row.labels = [...(row.labels || []), ...list(entry.labels)];
  };
  const entities = hass.entities || {}, off = offOf(ctx);
  for (const [id, entry] of Object.entries(entities)) add(id, entry, false);
  for (const [id, entry] of off) if (!Object.hasOwn(entities, id)) add(id, entry, true);
  for (const id of Object.keys(hass.states || {})) if (!Object.hasOwn(entities, id) && !off.has(id)) add(id, null, false);

  const rows = [];
  for (const [id, {records, parts, items, tops, labels = []}] of byRoot) {
    const disabled = items.length ? items.every(item => item.disabled) : records.every(device => device.disabled_by);
    if (!items.length && !disabled) continue;  // a hub or a service without entities
    const first = key => records.map(device => device[key]).find(Boolean) || "";
    const area = records.map(device => device.area_id).find(area => Object.hasOwn(hass.areas || {}, area));
    rows.push(finish(hass, {id, kind: "device", name: first("name_by_user") || first("name") || items[0]?.name || id,
      brand: first("manufacturer"), model: first("model"), labels: unique([...records.flatMap(device => list(device.labels)), ...labels]),
      deviceIds: [...records, ...parts].map(device => device.id), links: tops.size, disabled, items}, area, ctx, records[0]?.primary_config_entry));
  }
  for (const [item, entry] of loose) {
    rows.push(finish(hass, {id: item.id, kind: "entity", name: item.name, brand: "", model: "", labels: [...list(entry?.labels)], deviceIds: [],
      links: 0, disabled: item.disabled, items: [item]}, item.area, ctx));
  }

  // Floors by level, rooms in Home Assistant's order, devices by name.
  const {compare} = collator(hass);
  const areas = Object.values(hass.areas || {}).map(({area_id: id, name, icon, floor_id: floor}) => ({id, name, icon: icon || "", floor}));
  const strip = ({floor, ...area}) => area;
  const floors = Object.values(hass.floors || {}).sort((a, b) => (a.level ?? Infinity) - (b.level ?? Infinity) || compare(a.name, b.name)).map(({floor_id: id, name}) => ({id, name, areas: areas.filter(area => area.floor === id).map(strip)}))
    .filter(floor => floor.areas.length);
  const rest = areas.filter(area => !Object.hasOwn(hass.floors || {}, area.floor)).map(strip);
  if (rest.length) floors.push({id: null, name: "", areas: rest});
  const place = new Map(floors.flatMap(floor => floor.areas).map((area, i) => [area.id, i]));
  const at = row => place.get(row.area) ?? place.size + (row.kind === "entity");
  rows.sort((a, b) => at(a) - at(b) || compare(a.name, b.name) || (a.id < b.id ? -1 : 1));
  rows.unshift(...lumioRows(ctx.panel));

  const labelNames = new Map(list(ctx.labels).map(label => [label.label_id, label.name]));
  return {rows, floors, byId: new Map(rows.map(row => [row.id, row])),
    byEntity: new Map(rows.flatMap(row => row.items.map(item => [item.id, {row, item}]))),
    facets: {type: countBy(rows, row => [row.type]), via: countBy(rows, row => row.via), brand: countBy(rows, row => row.brand ? [row.brand] : []),
      label: countBy(rows, row => row.labels).map(id => ({id, name: labelNames.get(id) || id}))}};
}
const treeMemo = memo(buildTree);

/** @returns {{rows, byId, byEntity, floors, facets}}, the same object until something it is made of changes. */
export function deviceTree(hass, ctx = {}) {
  return treeMemo([hass.entities, hass.devices, hass.areas, hass.floors, shapeOf(hass.states), ctx.labels, ctx.registry,
    widgetForms(ctx.panel?.energy, []).join(), ...["binary", "domains", "sensors", "placed", "widgets"].map(key => list(ctx.panel?.[key]).join()), !!ctx.panel?.humidifier, hass.locale?.language, hass.localize], hass, ctx);
}

const waiting = memo((hass, panel, placed) => deviceTree(hass, {panel}).rows.filter(row => row.leads.some(id => drawn(hass, id, {panel}) === 2) && !row.disabled && !row.areas.length
  && row.kind !== "lumio" && row.type !== "scene" && !row.items.some(({id}) => placed.has(id)) && !row.leads.every(id => needsNoRoom(hass, id))));
/** C-044: what is left to set up before it comes to the main screen by itself. @returns {object[]} rows; scenes have a page of their own */
export function unset(hass) {
  const panels = panelSelects(hass).filter(([, entry]) => entry.translation_key === "layout_style").map(([, entry]) => placement(hass, entry.device_id));
  return waiting([hass.entities, hass.devices, hass.areas, shapeOf(hass.states), ...panels], hass, panels.find(({online}) => online) || panels[0], arranged(hass));
}

// ---- where things are on the panel ----

const screenKey = id => parseWidget(id)?.form ?? id;
const screenMemo = memo((hass, ctx) => {
  const screen = new Map();
  const put = (id, page, auto, why = "") => {
    const key = screenKey(id);
    if (!screen.has(key)) screen.set(key, []);
    screen.get(key).push({id, page, auto, why});
  };
  const on = boards(hass, ctx.panel).map(board => board.id), open = on.filter(page => !Array.isArray(ctx.panel.pages[page]));
  // One pass over the house for all pages: isAuto for each entity and page would ask the same questions again and again.
  // The Home page Home Assistant keeps has less on it than the panel would put there (C-044).
  const kept = open.includes(HOME) && ctx.panel.autoHome;
  if (kept) {
    open.splice(open.indexOf(HOME), 1);
    for (const {id} of kept) put(id, HOME, true, canPlace(hass, id, HOME, ctx).why);
  } else if (open.includes(HOME)) for (const id of ["clock", HOUSE]) if (leadsHome(id, hass, ctx)) put(id, HOME, true);
  if (open.length) for (const id of Object.keys(hass.entities || {})) {
    if (drawn(hass, id, ctx) !== 2 || refusal(hass, id, ctx)) continue;
    const domain = domainOf(id), area = panelArea(hass, id);
    for (const page of open) if (takes(page, domain, area)) put(id, page, true);
  }
  for (const page of on) if (Array.isArray(ctx.panel.pages[page])) for (const tile of ctx.panel.pages[page]) put(tile.id, page, false, canPlace(hass, tile.id, page, ctx).why);
  return screen;
});

/** @returns {?Map<string, {id, page, auto, why}[]>} null: this panel's layout was never read. */
export function onScreen(hass, ctx = {}) {
  const panel = ctx.panel;
  if (!panel?.known) return null;
  return screenMemo([hass.entities, hass.devices, hass.areas, shapeOf(hass.states), ctx.labels, ctx.registry, panel.panelId, panel.pages,
    panel.rail, panel.energy, panel.binary, panel.widgets, panel.humidifier], hass, ctx);
}

// Placed all the same, these may show: the panel's own setup can have ticked them.
const MAY_SHOW = new Set(["", "why_hidden", "why_tech", "why_yaml"]);

/** @returns {{status, pages: {page, auto, ids}[], wrong: {id, page, why}[]}} */
export function rowStatus(row, screen) {
  if (!screen) return {status: "unknown_layout", pages: [], wrong: []};
  const pages = new Map(), wrong = [];
  for (const item of row.items) for (const {id, page, auto, why} of screen.get(screenKey(item.id)) || []) {
    if (!pages.has(page)) pages.set(page, {page, auto, ids: []});
    pages.get(page).ids.push(id);
    if (!MAY_SHOW.has(why)) wrong.push({id, page, why});
  }
  const found = [...pages.values()];
  const status = wrong.length ? "wrong" : found.length ? (found.every(({auto}) => auto) ? "auto" : "placed")
    : row.leads.length ? "not_placed" : "unsupported";
  return {status, pages: found, wrong};
}

/** @returns {string[]} the leads that `page` takes and does not have. */
export function toAdd(hass, row, page, ctx = {}) {
  const screen = onScreen(hass, ctx);
  return row.leads.filter(id => canPlace(hass, id, page, ctx).ok && !screen?.get(screenKey(id))?.some(tile => tile.page === page));
}

export const PAGE_TILES = 256;  // LayoutConfig.MAX_TILES 25: a page with that many can be saved, not added to

/** Every page for the Add sheet. ok: takes all of `ids`; has: they are all there; full: no room for one more. */
export function pagesFor(hass, ids, ctx = {}) {
  const screen = onScreen(hass, ctx), count = {}, there = {};
  for (const [key, tiles] of screen || []) for (const {page} of tiles) {
    count[page] = (count[page] || 0) + 1;
    (there[page] ||= new Set()).add(key);
  }
  return boards(hass, ctx.panel).map(({id: page}) => ({page, ok: ids.every(id => canPlace(hass, id, page, ctx).ok),
    has: ids.length > 0 && ids.every(id => !!there[page]?.has(screenKey(id))), full: (count[page] || 0) >= PAGE_TILES}));
}

/**
 * What a box shows of the live states, so not in the tree (D-028 §11, 7 and 8). icon: the entity whose icon to draw.
 * show: "unavailable"; "status" of ids[0]; "count": `on` of `total` are on; "fan_light": status of the fan ids[0], then the light
 * ids[1] on or off; "two": status of both ids.
 */
export function rowNow(hass, row) {
  const live = row.items.filter(item => !item.hidden && !item.disabled), main = live.filter(item => item.group === "main");
  const domains = new Map(live.map(item => [item.id, item.domain])), icon = (main.find(item => typeOf(item.domain) === row.type) || main[0] || live[0])?.id ?? null;
  const ids = row.leads.length ? row.leads : icon ? [icon] : [], on = ids.filter(id => isOn(kindOf(id), hass.states?.[id])).length;
  const state = {icon, on, total: ids.length};
  if (unavailable(hass, row)) return {...state, show: "unavailable", ids: []};
  if (ids.length < 2) return {...state, show: "status", ids};
  if (new Set(ids.map(id => domains.get(id))).size === 1) return {...state, show: "count", ids};
  const fan = ids.find(id => domains.get(id) === "fan"), light = ids.find(id => domains.get(id) === "light");
  return fan && light ? {...state, show: "fan_light", ids: [fan, light]} : {...state, show: "two", ids: ids.slice(0, 2)};
}

// ---- filter, search, count, group ----

function unavailable(hass, row) {
  if (row.kind === "lumio" || row.disabled) return false;
  const live = row.items.filter(item => !item.hidden && !item.disabled), main = live.filter(item => item.group === "main");
  const watched = main.length ? main : live;
  return watched.length > 0 && watched.every(({id}) => (hass.states?.[id]?.state ?? "unavailable") === "unavailable");
}

// null = no match; else the items to open, none when the words are all in the row's own text.
function search(row, items, words) {
  const rest = words.filter(word => !row.text.includes(word));
  if (!rest.length) return [];
  const all = items.filter(item => rest.every(word => item.text.includes(word)));
  if (all.length) return all;
  return rest.every(word => items.some(item => item.text.includes(word))) ? items.filter(item => rest.some(word => item.text.includes(word))) : null;
}

/** @returns {{rows, hits: Map<string, Set<string>>, counts, hidden: number}} */
export function filterTree(hass, tree, filters = {}, query = "", ctx = {}) {
  const screen = onScreen(hass, ctx), words = fold(query).split(/\s+/).filter(Boolean);
  const names = ["screen", "area", "type", "via", "brand", "label", "state"];
  const counts = Object.fromEntries(names.map(name => [name, Object.create(null)]));
  const rows = [], hits = new Map(), showOff = list(filters.state).includes("disabled");
  let hidden = 0;
  for (const row of tree.rows) {
    if (filters.page && screen && !toAdd(hass, row, filters.page, ctx).length) continue;
    const values = {screen: [rowStatus(row, screen).status], area: row.areas.length || row.kind === "lumio" || row.type === "scene" ? row.areas : [NO_ROOM],
      type: [row.type], via: row.via, brand: row.brand ? [row.brand] : [], label: row.labels,
      state: row.disabled ? ["disabled"] : unavailable(hass, row) ? ["unavailable"] : []};
    const missed = names.filter(name => list(filters[name]).length ? !filters[name].some(value => values[name].includes(value)) : name === "state" && row.disabled);
    if (missed.length > 1) continue;
    const listed = row.items.filter(item => !item.disabled || row.disabled || showOff);
    const shown = filters.hidden ? listed : listed.filter(item => !item.hidden);
    if (!missed.length && shown.length < listed.length) {
      const covered = listed.filter(item => item.hidden), found = search(row, covered, words);
      hidden += found ? found.length || covered.length : 0;
    }
    const found = shown.length || !row.items.length ? search(row, shown, words) : null;
    if (!found) continue;
    // A value's number is what pressing it would give: the other filters apply, its own group does not.
    for (const name of missed.length ? missed : names) for (const value of values[name]) counts[name][value] = (counts[name][value] || 0) + 1;
    if (missed.length) continue;
    rows.push(row);
    if (found.length) hits.set(row.id, new Set(found.map(item => item.id)));
  }
  return {rows, hits, counts, hidden};
}

/** by: room, type, via, page or none. @returns {{kind, id, rows}[]} without empty groups. */
export function groupRows(hass, tree, rows, by, ctx = {}) {
  const groups = [], group = (kind, id, members) => { if (members.length) groups.push({kind, id, rows: members}); };
  if (by === "none") group("all", "", rows);
  else if (by === "page") {
    const screen = onScreen(hass, ctx), pages = new Map(rows.map(row => [row, rowStatus(row, screen).pages.map(({page}) => page)]));
    for (const {id} of boards(hass, ctx.panel)) group("page", id, rows.filter(row => pages.get(row).includes(id)));
    group("not_placed", "", rows.filter(row => !pages.get(row).length));
  } else {
    group("lumio", "", rows.filter(row => row.kind === "lumio"));
    const rest = rows.filter(row => row.kind !== "lumio");
    if (by === "room") {
      for (const {id} of tree.floors.flatMap(floor => floor.areas)) group("area", id, rest.filter(row => row.area === id));
      group("no_room", "", rest.filter(row => !row.area && row.kind === "device"));
      group("loose", "", rest.filter(row => !row.area && row.kind === "entity"));
    } else if (by === "type") for (const type of tree.facets.type) group("type", type, rest.filter(row => row.type === type));
    else {
      for (const via of tree.facets.via) group("via", via, rest.filter(row => row.via[0] === via));
      group("loose", "", rest.filter(row => !row.via.length));
    }
  }
  return groups;
}

/** @returns {"room"|"type"} */
export function defaultGroup(tree) {
  return tree.floors.length ? "room" : "type";
}
