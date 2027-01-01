// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// PLAN-098 Q5: finding a device (D-028 §4 "Lọc", "Tìm"). One set of filters in three shells: a column, a row of menus, a sheet from
// below. Each press applies at once. The numbers are those of filterTree: devices, by the other filters, not by the group's own.
import {NO_ROOM, viaName} from "./lumio-manage-data.js?v=13";
import {dialog, draw, giveFocus} from "./lumio-manage-sheets.js?v=13";
import {areaIcon, h, icon, pageName, setAttr, setText, statusOf} from "./lumio-manage-ui.js?v=13";

const TYPING_MS = 150, FEW = 8, MENU_WIDTH = 290;
const STATUSES = ["wrong", "placed", "auto", "not_placed", "unsupported"];
const MORE = ["via", "brand", "label", "state"];
const STATES = {unavailable: "state_mat", disabled: "state_tat"};

const chosen = (app, name) => app.view.filters[name] || [];
const clearAll = app => app.set({query: "", filters: {}});
function toggle(app, name, value) {
  const now = chosen(app, name);
  app.set({filters: {...app.view.filters, [name]: now.includes(value) ? now.filter(other => other !== value) : [...now, value]}});
}

/** What a value is called, on its line and on its chip. */
function valueName(app, name, value) {
  const {t, hass, tree} = app;
  switch (name) {
    case "screen": return t(value);
    case "area": return value === NO_ROOM ? t("no_room") : hass.areas[value]?.name ?? value;
    case "type": return t("type_" + value);
    case "via": return viaName(hass, value);
    case "label": return tree.facets.label.find(({id}) => id === value)?.name ?? value;
    case "state": return t(STATES[value]);
  }
  return value;
}

// ---- the filters, for all three shells ----

/** redraw: draws the shell again after something changed that is only its own. @returns the groups, each a list of nodes or null */
function groupsOf(app, redraw) {
  const whole = new Set();  // groups that show more than the first few values
  let open = false;         // "More filters"

  function line(name, value, picture) {
    const on = chosen(app, name).includes(value);
    // What is turned off is known only once the registry is here: until then no number, and no reason to refuse.
    const count = value === "disabled" && !app.registry ? null : app.found.counts[name][value] || 0;
    return h("button.fitem", {role: "checkbox", "aria-checked": String(on), "data-key": name + ":" + value, disabled: count === 0 && !on,
      onclick: () => toggle(app, name, value)}, picture, h("span", {}, valueName(app, name, value)), h("small", {}, count));
  }

  function screen() {
    // Nothing to tell apart while the layout is unknown. A wrong page is an exception: named only where there is one.
    const known = app.ctx.panel.known, there = value => known && (value !== "wrong" || app.tree.rows.some(row => statusOf(app, row).status === "wrong"));
    const lines = STATUSES.filter(value => chosen(app, "screen").includes(value) || there(value)).map(value => line("screen", value, h("span.mark.m-" + value, {}, h("i"))));
    return lines.length ? [h("h4", {}, app.t("on_panel")), ...lines] : null;
  }

  function area() {
    const {t, tree: {floors}} = app;
    if (!floors.length) return null;
    return [h("h4", {}, t("room")), ...floors.flatMap(floor => [
      (floor.id !== null || floors.length > 1) && h("h5", {}, floor.id === null ? t("other_rooms") : floor.name),
      ...floor.areas.map(({id, name}) => line("area", id, icon(areaIcon(name), 20)))]), line("area", NO_ROOM, icon("ui_devices", 20))];
  }

  const type = () => [h("h4", {}, app.t("type")), ...app.tree.facets.type.map(value => line("type", value))];

  const tech = () => h("button.fitem.switch", {role: "switch", "aria-checked": String(app.view.tech), "data-key": "tech", onclick: () => app.set({tech: !app.view.tech})},
    h("span", {}, app.t("tech")), h("i"));

  function values(name) {
    const {t, tree} = app, all = name === "state" ? Object.keys(STATES) : tree.facets[name].map(value => value.id ?? value);
    if (!all.length) return null;
    const shown = whole.has(name) ? all : all.slice(0, FEW), rest = all.length - shown.length;
    const showAll = event => {
      const shell = event.currentTarget.parentElement;
      whole.add(name);
      redraw();
      giveFocus(shell, [...shell.querySelectorAll(".fitem")].find(item => item.dataset.key === `${name}:${all[FEW]}`));
    };
    return [h("h5", {}, t(name)), ...shown.map(value => line(name, value)),
      rest > 0 && h("button.link", {"data-key": "all:" + name, onclick: showAll}, t("show_more_n", rest))];
  }
  const more = () => MORE.flatMap(name => values(name) || []);
  const fold = () => [h("button.fold", {"aria-expanded": String(open), "data-key": "more", onclick: () => {
    open = !open;
    if (open) app.loadRegistry();
    redraw();
  }}, app.t("more_filters"), icon("ui_chevron_down", 20)), ...(open ? more() : [])];

  return {screen, area, type, tech, more, fold};
}

// Everything the lines above are made from; `own` is what only the shell knows.
function watcher(app) {
  let seen = [];
  return (...own) => {
    const now = [app.lang, app.tree, app.found, app.view.filters, app.view.tech, app.registry, app.group, app.hass.localize, ...own];
    const same = now.length === seen.length && now.every((part, i) => part === seen[i]);
    seen = now;
    return !same;
  };
}

/** The column, from 1320 px. */
export function filterSide(app) {
  const el = h("nav.side"), changed = watcher(app);
  let own = 0;
  const groups = groupsOf(app, () => { own++; update(); });
  function update() {
    if (!changed(own)) return;
    setAttr(el, "aria-label", app.t("filter"));
    draw(el, groups.screen(), groups.area(), groups.type(), groups.tech(), groups.fold());
  }
  return {el, update};
}

/** The row of menus, 700 to 1319 px. @returns {{el, update, escape: () => boolean}} escape: closes the open menu, if any */
export function filterMenus(app) {
  const el = h("div.menus"), changed = watcher(app);
  let own = 0, menu = null;  // {name, style, root} the open one
  const redraw = () => { own++; update(); };
  const groups = groupsOf(app, redraw);
  const inside = {screen: groups.screen, area: groups.area, type: groups.type, more: () => [groups.tech(), ...groups.more()]};

  const outside = event => { if (!event.composedPath().includes(el)) shut(); };
  function shut() {
    if (!menu) return false;
    menu.root.removeEventListener("pointerdown", outside);
    menu = null;
    redraw();
    return true;
  }
  function toggleMenu(name, button) {
    const other = menu?.name !== name;
    shut();
    if (!other) return;
    if (name === "more") app.loadRegistry();
    const left = Math.max(0, Math.min(button.offsetLeft, el.clientWidth - MENU_WIDTH));
    menu = {name, style: `left:${left}px;top:${button.offsetTop + button.offsetHeight + 8}px`, root: el.getRootNode()};
    menu.root.addEventListener("pointerdown", outside);
    redraw();
  }
  function escape() {
    const name = menu?.name;
    if (!shut()) return false;
    [...el.children].find(button => button.dataset.key === "menu:" + name)?.focus();
    return true;
  }
  el.addEventListener("keydown", event => {
    if (event.key === "Escape" && escape()) { event.preventDefault(); event.stopPropagation(); }
  });
  // Tab out of the menu closes it; a click on something without focus is for `outside`.
  el.addEventListener("focusout", event => { if (event.relatedTarget && !el.contains(event.relatedTarget)) shut(); });

  function update() {
    if (!changed(own)) return;
    const {t} = app, title = {screen: "on_panel", area: "room", type: "type", more: "more_filters"};
    const count = name => (name === "more" ? MORE : [name]).reduce((sum, one) => sum + chosen(app, one).length, 0);
    draw(el, Object.keys(title).flatMap(name => {
      const lines = name === "more" ? true : inside[name](), n = count(name), on = menu?.name === name;
      if (!lines) return [];
      return [h("button.btn", {"data-key": "menu:" + name, "aria-expanded": String(on), onclick: event => toggleMenu(name, event.currentTarget)},
        t(title[name]) + (n ? " · " + n : ""), icon("ui_chevron_down", 18)),
      on && h("div.menu", {"data-key": "open:" + name, role: "group", "aria-label": t(title[name]), style: menu.style}, (lines === true ? inside.more() : lines).filter(Boolean))];
    }));
  }
  return {el, update, escape};
}

/**
 * The sheet from below, under 700 px. button: "Filter · 2", which opens it; the shell puts it beside the search box.
 * @returns {{el, button, update, open: () => void, escape: () => boolean}}
 */
export function filterSheet(app) {
  const changed = watcher(app), group = groupPicker(app), text = h("span"), button = h("button.btn", {onclick: open, "aria-haspopup": "dialog"}, icon("ui_menu", 20), text);
  let own = 0, shown = false;
  const frame = dialog(app, close), groups = groupsOf(app, () => { own++; update(); });

  function open() {
    shown = true;
    update();
  }
  function close() {
    shown = false;
    frame.hide();
    update();
  }
  function update() {
    if (!changed(own, shown)) return;
    const {t, found, view: {filters}} = app, n = Object.values(filters).flat().filter(value => value && value !== true).length;
    setText(text, n ? t("filter_n", n) : t("filter"));
    if (!shown) return;
    group.update();
    frame.show(t("filter"), [...[groups.screen(), groups.area(), groups.type()].filter(Boolean).map(lines => h("div.set", {}, lines)),
      h("div", {"data-key": "group", "data-own": ""}), groups.tech(), ...groups.fold()], [
      h("button.btn", {"data-key": "clear", onclick: () => clearAll(app)}, t("clear_all")),
      h("button.btn.main", {"data-key": "go", onclick: close}, t("show_n", found.rows.length))], ".drawer");
    const place = frame.el.querySelector("[data-own]");
    if (group.el.parentElement !== place) place.append(group.el);
  }
  return {el: frame.el, button, update, open, escape: () => { const was = shown; close(); return was; }};
}

// ---- search, group by, what applies ----

/** The search box. Its field is never drawn again and never written to while someone types: Vietnamese marks would get lost. */
export function searchBox(app) {
  const input = h("input", {type: "search", autocomplete: "off", spellcheck: "false", enterkeyhint: "search"});
  const clear = h("button.sq", {onclick: () => { put(""); input.focus(); }}, icon("ui_close", 18)), el = h("div.find", {}, icon("ui_search", 20), input, clear);
  let timer = null, composing = false, last = "";  // last: the query this box knows of

  function send() {
    clearTimeout(timer);
    clear.hidden = !input.value;
    if (input.value === last) return;
    last = input.value;
    app.set({query: last});
  }
  function put(text) {
    input.value = text;
    send();
  }
  function later() {
    clear.hidden = !input.value;
    clearTimeout(timer);
    timer = setTimeout(send, TYPING_MS);
  }
  // Also while a word is being composed: phone keyboards compose every word, so waiting for its end would show nothing.
  input.addEventListener("input", later);
  input.addEventListener("compositionstart", () => { composing = true; });
  input.addEventListener("compositionend", () => { composing = false; later(); });
  input.addEventListener("keydown", event => {
    if (event.isComposing) return;
    if (event.key === "Enter") send();
    if (event.key === "Escape" && input.value) { event.preventDefault(); event.stopPropagation(); put(""); }
  });

  function update() {
    const {t, view: {query}} = app;
    for (const name of ["placeholder", "aria-label"]) setAttr(input, name, t("search"));
    setAttr(clear, "aria-label", t("clear_search"));
    if (query !== last && !composing) {  // changed elsewhere, as by "Clear filters": that wins over what is still to be sent
      clearTimeout(timer);
      last = query;
      input.value = query;
    }
    clear.hidden = !input.value;
  }
  update();
  return {el, update, focus: () => input.focus()};
}

/** "Group by". A house without rooms has no groups by room. */
export function groupPicker(app) {
  const label = h("span"), select = h("select", {onchange: () => app.set({group: select.value})}), el = h("label.pick", {}, label, select);
  let drawn = "";
  function update() {
    const {t, lang, group, tree} = app, names = ["room", "type", "via", "page", "none"].filter(name => name !== "room" || tree.floors.length);
    if (drawn !== lang + names.join()) {
      drawn = lang + names.join();
      setText(label, t("group_by"));
      select.replaceChildren(...names.map(name => h("option", {value: name}, t("by_" + name))));
    }
    if (select.value !== group) select.value = group;
  }
  return {el, update};
}

/** The line above the devices: how many there are, and a chip for each filter that applies. */
export function results(app) {
  const count = h("p.count"), chips = h("div.chips"), el = h("div.results", {}, count, chips);
  let drawn = [];
  function drop(event, change) {
    const at = [...chips.children].indexOf(event.currentTarget);
    app.set(change);
    const left = [...chips.children];
    giveFocus(chips, left[at] === left.at(-1) ? left[at - 1] : left[at], left[at]);  // the next chip, "Clear filters" only when none is left
  }
  function update() {
    const {t, lang, tree, view: {filters}, hass} = app;
    setText(count, app.ready ? app.countText : "");
    const now = [lang, tree, filters, hass.localize, hass.areas, filters.page && pageName(app, filters.page)];
    if (now.length === drawn.length && now.every((part, i) => part === drawn[i])) return;
    drawn = now;
    const chip = (key, text, change) => h("button.chip", {"data-key": key, "aria-label": t("remove_filter", text), onclick: event => drop(event, change())}, text, icon("ui_close", 16));
    const without = (name, value) => () => ({filters: {...app.view.filters, [name]: chosen(app, name).filter(other => other !== value)}});
    const all = [filters.page && chip("page", t("for_page", pageName(app, filters.page)), () => ({filters: {...app.view.filters, page: undefined}})),
      ...["screen", "area", "type", ...MORE].flatMap(name => chosen(app, name).map(value => chip(name + ":" + value, valueName(app, name, value), without(name, value))))].filter(Boolean);
    draw(chips, all, (all.length > 0 || filters.hidden) && h("button.link", {"data-key": "clear", onclick: event => drop(event, {query: "", filters: {}})}, t("clear_all")));
    chips.hidden = !chips.children.length;
  }
  return {el, update};
}
