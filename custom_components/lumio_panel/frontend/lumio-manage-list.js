// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// PLAN-098 Q4a: the devices as boxes, a group per room (D-028 §4–§6). A box is kept as long as its device is on show, so that a
// state, an Add that becomes a Remove or another filter only changes what differs and the focus stays where it was.
import {groupRows, onScreen, rowNow, rowStatus, toAdd, viaName} from "./lumio-manage-data.js?v=12";
import {areaIcon, h, icon, iconOf, mark, notice, openHa, pageIcon, pageName, rowName, rowValue, setAttr, setText, sync} from "./lumio-manage-ui.js?v=12";

export const BATCH = 60;
const HOLD_MS = 500, HOLD_PX = 10;

const tick = () => h("span.tick", {}, icon("ui_check", 18), icon("ui_minus", 18));

/** @returns {{el: HTMLElement, update: () => void, focus: (rowId: string) => void}} focus: where a closed detail returns to */
export function deviceList(app) {
  const notices = h("div"), groups = h("div"), tail = h("div.tail"), el = h("div.list", {}, notices, groups, tail);
  const sections = new Map();  // kind + id of the group: {el, …, boxes: Map(row id → box)}
  let limit = BATCH, total = 0;
  let query = [], drawn = [], states = null;  // what the last drawing was made from
  let order = [], anchor = null;              // row ids as shown; the box Shift counts from
  let hint = [];

  // ---- one box ----

  function makeBox(row) {
    const box = {row, pic: h("span.pic"), name: h("b"), value: h("small"), hit: h("small"), mark: null, icon: ""};
    box.words = h("span.words", {}, box.name, box.value, box.hit);
    box.body = h("button.body", {onclick: event => app.view.selecting ? select(box.row.id, event.shiftKey) : app.set({open: box.row.id})}, tick(), box.pic, box.words);
    box.act = h("button.btn", {onclick: () => box.does()});
    box.el = h("li.box", {}, box.body, box.act);
    box.el.box = box;
    return box;
  }

  function drawBox(box, row, screen) {
    const {t, view, canEdit} = app, status = rowStatus(row, screen), name = rowName(app, row);
    box.row = row;
    setText(box.name, name);
    const inside = [...app.found.hits.get(row.id) || []][0];
    setText(box.hit, inside ? t("match_in", app.tree.byEntity.get(inside).item.label) : "");
    if (box.mark) mark(app, status, box.mark); else box.words.append(box.mark = mark(app, status));
    const picked = view.selected.has(row.id);
    box.el.classList.toggle("open", view.open === row.id);
    box.el.classList.toggle("picked", view.selecting && picked);
    box.body.firstChild.hidden = !view.selecting;
    setAttr(box.body, "role", view.selecting ? "checkbox" : null);
    setAttr(box.body, "aria-checked", view.selecting ? String(picked) : null);
    setAttr(box.body, "aria-current", view.open === row.id ? "true" : null);

    // One button, whose work changes: it keeps the focus when Add becomes Remove.
    box.act.hidden = !canEdit || view.selecting;
    const kind = view.filters.page ? "add" : status.pages.length ? "remove" : row.leads.length ? "add" : "locked";
    if (box.kind !== kind + app.lang) {
      box.kind = kind + app.lang;
      box.act.className = "btn " + {add: "add", remove: "plain", locked: "locked"}[kind];
      box.act.replaceChildren(...{add: [icon("ui_add", 18), t("add")], remove: [t("remove")], locked: [icon("sys_lock", 18)]}[kind]);
    }
    setAttr(box.act, "aria-label", kind === "locked" ? `${t("locked")}: ${name}`
      : `${t(kind)} ${name}` + (view.filters.page ? `: ${pageName(app, view.filters.page)}` : ""));
    box.does = {
      locked: () => app.set({open: row.id}),  // the reason is in the detail
      remove: () => app.act.remove(status.pages.flatMap(({ids}) => ids), name),
      add: () => view.filters.page ? addHere(row, view.filters.page) : app.act.add([row.id]),
    }[kind];
    drawNow(box);
  }

  // The part of a box that follows the live states.
  function drawNow(box) {
    const {row} = box, {t} = app, now = rowNow(app.hass, row), name = row.kind === "lumio" ? row.id : now.icon;
    const picture = name ? iconOf(app, name) : "ui_devices";
    if (box.icon !== picture) box.pic.replaceChildren(icon(box.icon = picture, 26));
    box.pic.classList.toggle("on", now.on > 0 && row.kind !== "lumio");
    setText(box.value, [rowValue(app, row, now), row.kind === "entity" && app.group !== "room" && t("not_device"),
      row.areas.length > 1 && t("n_rooms", row.areas.length), row.links > 1 && t("n_links", row.links)].filter(Boolean).join(" · "));
  }

  // "Picking cards for a page": one press, straight onto that page.
  function addHere(row, page) {
    const {added, refused} = app.draft.add(toAdd(app.hass, row, page, app.ctx).map(id => ({id, page})));
    app.update();
    if (added.length) app.act.say(app.t("added", rowName(app, row), pageName(app, page)), {undo: true});
    else if (refused.length) app.act.say(app.t(refused[0].why, pageName(app, page)), {});
  }

  // ---- one group ----

  function makeSection() {
    const section = {boxes: new Map(), pic: h("span"), name: h("span"), count: h("small"), icon: "", ids: []};
    section.all = h("button.sq", {role: "checkbox", onclick: () => {
      const selected = new Set(app.view.selected), all = section.ids.every(id => selected.has(id));
      for (const id of section.ids) if (all) selected.delete(id); else selected.add(id);
      app.set({selected});
    }}, tick());
    section.head = h("h3.ghead", {}, section.all, section.pic, section.name, section.count);
    section.grid = h("ul.grid");
    section.el = h("section.group", {}, section.head, section.grid);
    return section;
  }

  function titleOf({kind, id, rows}) {
    const {t, hass} = app, first = () => iconOf(app, rowNow(hass, rows[0]).icon ?? "");
    switch (kind) {
      case "lumio": return [t("lumio_cards"), "brand_lumio"];
      case "area": return [hass.areas[id].name, areaIcon(hass.areas[id].name)];
      case "no_room": return [t("no_room"), "ui_devices"];
      case "loose": return [t("standalone"), "ui_scenes"];
      case "type": return [t("type_" + id), first()];
      case "via": return [viaName(hass, id), "sys_network"];
      case "page": return [pageName(app, id), pageIcon(app, id)];
      case "not_placed": return [t("not_placed"), "ui_devices"];
    }
    return ["", ""];
  }

  function drawSection(section, group, rows, screen) {
    const {t, view} = app, [title, picture] = titleOf(group), selected = group.rows.filter(row => view.selected.has(row.id)).length;
    section.ids = group.rows.map(row => row.id);
    section.head.hidden = !title;
    setAttr(section.el, "aria-label", title || null);
    setText(section.name, title);
    if (section.icon !== picture && picture) section.pic.replaceChildren(icon(section.icon = picture));
    section.pic.hidden = view.selecting;
    section.all.hidden = !view.selecting;
    setAttr(section.all, "aria-checked", !selected ? "false" : selected === group.rows.length ? "true" : "mixed");
    setAttr(section.all, "aria-label", t("select_group", title));
    const on = screen && group.rows.filter(row => rowStatus(row, screen).pages.length).length;
    setText(section.count, t({lumio: "n_cards", loose: "n_items"}[group.kind] || "n_devices", group.rows.length) + (screen ? " · " + t("n_on", on) : ""));

    const boxes = new Map(rows.map(row => [row.id, section.boxes.get(row.id) || makeBox(row)]));
    section.boxes = boxes;
    for (const row of rows) drawBox(boxes.get(row.id), row, screen);
    sync(section.grid, [...boxes.values()].map(box => box.el));
  }

  // ---- what stands above the boxes ----

  function drawNotices() {
    const {t, view, tree, found, ctx, canEdit} = app, admin = app.hass.user?.is_admin === true, page = view.filters.page;
    const roomless = app.group === "room" && !app.filtered ? tree.rows.filter(row => row.kind === "device" && !row.area && !row.disabled).length : 0;
    const next = [
      ["hint", canEdit && !view.hinted && !Object.keys(ctx.panel.pages).length],
      ["wall", canEdit && !!page && app.draft.losesCameraWall(page)],
      ["hidden", !!view.query.trim() && found.hidden],
      ["rooms", admin && roomless],
      ["none", !found.rows.length],
      ["lang", app.lang],
    ];
    if (JSON.stringify(next) === JSON.stringify(hint)) return;
    hint = next;
    const {hint: first, wall, hidden, rooms, none} = Object.fromEntries(next);
    notices.replaceChildren(...[
      first && h("div.notice.hint", {}, h("span.pic", {}, icon("ui_grid", 24)), h("p", {}, h("b", {}, t("first_title")), t("first_text")),
        h("button.btn", {onclick: () => app.set({hinted: true})}, t("got_it"))),
      wall && notice("ui_warning", t("camera_auto"), [], ".edge"),
      hidden && notice("sys_eye", t("hidden_n", hidden), [[t("show_them"), () => app.set({filters: {...app.view.filters, hidden: true}})]]),
      rooms && notice("ui_home", t("no_room_n", rooms), [[t("assign_room"), () => openHa("/config/devices/dashboard")]]),
      none && h("div.empty", {}, h("span.pic", {}, icon("ui_search", 30)), h("h3", {}, t("none_found")), h("p", {}, t("none_found_d")),
        h("button.btn", {onclick: () => app.set({query: "", filters: {}})}, t("clear_all"))),
    ].filter(Boolean));
  }

  // ---- drawing ----

  const focused = () => { const at = el.getRootNode().activeElement; return el.contains(at) ? at : null; };
  const bodies = () => [...groups.querySelectorAll(".body")];

  function draw() {
    const {hass, view, found, tree, ctx} = app, screen = onScreen(hass, ctx);
    const held = focused(), box = held?.closest(".box")?.box, at = box ? bodies().indexOf(box.body) : -1;
    const plan = groupRows(hass, tree, found.rows, app.group, ctx), shown = [];
    order = plan.flatMap(group => group.rows.map(row => row.id));
    total = order.length;
    let room = limit;
    for (const group of plan) {
      if (room <= 0) break;
      const key = group.kind + ":" + group.id, rows = group.rows.slice(0, room);
      if (!sections.has(key)) sections.set(key, makeSection());
      drawSection(sections.get(key), group, rows, screen);
      shown.push(key);
      room -= rows.length;
    }
    for (const key of sections.keys()) if (!shown.includes(key)) sections.delete(key);
    drawNotices();
    sync(groups, shown.map(key => sections.get(key).el));
    tail.hidden = limit >= total;
    watchTail();
    if (!held || focused() === held && !held.hidden) return;
    // It went, for example the device just added while picking for a page: on to the one that took its place.
    const all = bodies().map(body => body.parentElement.box), next = all.find(other => other.row.id === box?.row.id) || all[Math.max(0, Math.min(at, all.length - 1))];
    if (next) (held === box?.act && !next.act.hidden ? next.act : next.body).focus({preventScroll: true});
    else notices.querySelector("button")?.focus();
  }

  function skeleton() {
    if (!groups.querySelector(".bone")) groups.replaceChildren(h("div.grid", {role: "status", "aria-label": app.t("loading")}, Array.from({length: 12}, () => h("div.bone"))));
    tail.hidden = true;
  }

  function update() {
    const {view, hass, ctx} = app;
    if (!app.ready) return skeleton();
    const asked = [view.panelId, app.group, view.filters, view.query];
    if (asked.some((part, i) => part !== query[i])) limit = BATCH;
    query = asked;
    const now = [...asked, app.lang, app.tree, app.found, ctx.panel.known && ctx.panel, app.canEdit, view.open, view.selecting, view.selected, view.hinted, limit];
    if (now.length !== drawn.length || now.some((part, i) => part !== drawn[i])) {
      drawn = now;
      draw();
    } else if (states !== hass.states) {
      // Only the boxes one of whose items changed; Lumio's own cards tell the time and the weather.
      for (const {boxes} of sections.values()) for (const box of boxes.values()) {
        if (box.row.kind === "lumio" || box.row.items.some(({id}) => hass.states[id] !== states[id])) drawNow(box);
      }
    }
    states = hass.states;
  }

  function grow() {
    if (limit >= total) return false;
    limit += BATCH;
    update();
    return true;
  }
  // The tail reaches 800 px up from the end of the list, so the next boxes are there before the user is.
  const watch = new IntersectionObserver(entries => { if (entries.at(-1).isIntersecting) grow(); });
  // After every drawing: what was seen before it no longer holds, and a tail that is still in sight is no change to report.
  function watchTail() {
    watch.takeRecords();
    watch.unobserve(tail);
    if (!tail.hidden) watch.observe(tail);
  }

  // ---- select ----

  function select(id, range) {
    const selected = new Set(app.view.selected);
    if (range && order.includes(anchor)) {
      const [from, to] = [order.indexOf(anchor), order.indexOf(id)].sort((a, b) => a - b);
      for (const other of order.slice(from, to + 1)) selected.add(other);
    } else if (!selected.delete(id)) selected.add(id);
    anchor = id;
    app.set({selected});
  }

  // Holding a box on a touch screen starts selecting with that box.
  let press = null, held = false;
  const release = () => { clearTimeout(press?.timer); press = null; };
  groups.addEventListener("pointerdown", event => {
    held = false;
    const box = event.target.closest(".body")?.parentElement.box;
    if (event.pointerType !== "touch" || !box || !app.canEdit || app.view.selecting) return;
    press = {x: event.clientX, y: event.clientY, timer: setTimeout(() => {
      held = true;
      anchor = box.row.id;
      app.set({selecting: true, selected: new Set([anchor]), open: null});
    }, HOLD_MS)};
  });
  groups.addEventListener("pointermove", event => { if (press && Math.hypot(event.clientX - press.x, event.clientY - press.y) > HOLD_PX) release(); });
  for (const type of ["pointerup", "pointercancel"]) groups.addEventListener(type, release);
  groups.addEventListener("contextmenu", event => { if (press) event.preventDefault(); });
  groups.addEventListener("click", event => { if (held) { held = false; event.stopPropagation(); } }, true);  // the release of that hold

  // ---- arrows: along the rows and columns as they are on screen ----

  function neighbour(from, key) {
    const all = bodies(), at = all.indexOf(from), down = key === "ArrowDown";
    if (key === "ArrowLeft" || key === "ArrowRight") return all[at + (key === "ArrowRight" ? 1 : -1)];
    // The boxes of a row are as high as the highest one; what is in them stands in the middle, so it has no common edge.
    const place = body => body.parentElement.getBoundingClientRect(), here = place(from), places = all.map(body => [body, place(body)])
      .filter(([, place]) => down ? place.top >= here.bottom - 4 : place.bottom <= here.top + 4);
    if (!places.length) return null;
    const row = down ? Math.min(...places.map(([, place]) => place.top)) : Math.max(...places.map(([, place]) => place.top));
    return places.filter(([, place]) => Math.abs(place.top - row) < 4).reduce((a, b) => Math.abs(b[1].left - here.left) < Math.abs(a[1].left - here.left) ? b : a)[0];
  }
  groups.addEventListener("keydown", event => {
    if (!/^Arrow/.test(event.key) || !event.target.matches(".body")) return;
    const next = neighbour(event.target, event.key) || /Down|Right/.test(event.key) && grow() && neighbour(event.target, event.key);
    event.preventDefault();
    next?.focus();
  });

  return {el, update, focus: id => [...groups.querySelectorAll(".box")].find(({box}) => box.row.id === id)?.box.body.focus()};
}
