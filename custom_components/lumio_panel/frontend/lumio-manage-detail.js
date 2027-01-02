// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// PLAN-098 Q4b: one device with all its items (D-028 §4 "Chi tiết"). The same element in the side column, the drawer and on a page
// of its own on a phone: the shell only decides where it stands. It shows view.open and draws nothing while that is null.
import {canPlace, onScreen, ownPage, pagesFor, rowNow, rowStatus, viaName} from "./lumio-manage-data.js?v=14";
import {h, icon, iconOf, mark, notice, openHa, pageName, rowName, setAttr, setText, sync, tileName, valueOf} from "./lumio-manage-ui.js?v=14";
import {arrangeable, canCustomize} from "./lumio-manage-preview.js?v=15";
import {voiceLine} from "./lumio-manage-voice.js?v=13";

const GROUPS = [["main", "main_items"], ["more", "more_items"], ["tech", "tech_items"]];

/** @returns {{el: HTMLElement, update: () => void, focus: () => void}} focus: for where it covers the list, on the way in */
export function deviceDetail(app) {
  const back = h("button.sq", {onclick: () => app.set({open: null})}, icon("ui_chevron_left", 24)), pic = h("span.pic"), title = h("h2"), sub = h("p");
  const voice = voiceLine(app), above = h("div"), other = h("button.btn.add.full", {onclick: () => app.act.add([row.id])});
  const ids = h("button.link", {onclick: () => { showIds = !showIds; draw(); }}), ha = h("button.link", {onclick: () => openInHa(row)});
  const groups = GROUPS.map(([key, text]) => {
    const group = {key, text, name: h("span"), count: h("small"), note: h("p.note"), list: h("ul.items"), lines: new Map()};
    group.fold = h("button.fold", {onclick: () => { folds.set(row.id + " " + key, !isOpen(group)); draw(); }}, group.name, group.count, icon("ui_chevron_down", 20));
    group.el = h("section", {}, group.fold, group.note, group.list);
    return group;
  });
  const el = h("div.detail", {}, h("header.dhead", {}, back, pic, h("div", {}, title, sub)), voice.el, above, other, groups.map(group => group.el), h("p.links", {}, ids, ha));

  let row = null, drawn = [], states = null, picture = "", said = "", spoken = null;
  let showIds = false;
  const folds = new Map();  // "row group": what the user chose, for as long as the page is open

  const hits = () => app.found.hits.get(row.id) || new Set();
  const itemsOf = group => row.items.filter(item => item.group === group.key);
  const isOpen = group => folds.get(row.id + " " + group.key)
    ?? (group.key === "main" || group.key === "tech" && app.view.tech || itemsOf(group).some(({id}) => hits().has(id)));

  function openInHa({deviceIds, id}) {
    if (deviceIds.length) openHa("/config/devices/device/" + deviceIds[0]);
    else el.dispatchEvent(new CustomEvent("hass-more-info", {detail: {entityId: id}, bubbles: true, composed: true}));
  }

  /** Why no page takes it, "" when one does. */
  function reason(id) {
    const {why, pages} = canPlace(app.hass, id, undefined, app.ctx);
    return !why ? "" : why === "off_in_ha" ? app.t("state_tat") : app.t(why, tileName(app, id), pages.map(page => pageName(app, page)).join(", "));
  }
  const hasRoomFor = id => pagesFor(app.hass, [id], app.ctx).some(({ok, has, full}) => ok && !has && !full);

  // ---- one item ----

  function makeLine() {
    const line = {name: h("b"), value: h("small"), code: h("code"), why: h("small"), mark: null};
    line.tune = h("button.link", {onclick: () => app.act.customize(line.card.id, line.card.page)});
    line.words = h("span.words", {}, line.name, line.value, line.code, line.why, line.tune);
    line.act = h("button.btn", {onclick: () => line.does()});
    line.plus = h("button.btn.add.sq", {onclick: () => app.act.add([row.id], [line.item.id])}, icon("ui_add", 18));
    line.el = h("li", {}, line.words, line.act, line.plus);
    return line;
  }

  function drawLine(line, item, screen) {
    const {t, canEdit} = app, tech = item.group === "tech", why = tech ? "" : reason(item.id), name = tileName(app, item.id);
    const status = rowStatus({items: [item], leads: why ? [] : [item.id]}, screen), placed = status.pages.length > 0;
    const more = canEdit && !tech && !why && hasRoomFor(item.id);
    line.item = item;
    setText(line.name, name);
    setText(line.code, item.id);
    line.code.hidden = !showIds;
    setText(line.why, why);
    line.el.classList.toggle("hit", hits().has(item.id));
    if (line.mark) mark(app, status, line.mark); else line.words.insertBefore(line.mark = mark(app, status), line.tune);
    line.mark.hidden = !placed;
    // What is on that card: the same as on its line under the picture of the panel, where not everybody looks for it.
    line.card = status.pages.flatMap(({page, ids}) => ids.map(id => ({id, page}))).find(({id}) => canCustomize(app, id));
    line.tune.hidden = !line.card;
    line.tune.disabled = !!line.card && !app.ctx.panel.online && !arrangeable(app.ctx.panel, line.card.id);
    setText(line.tune, t("arrange"));
    setAttr(line.tune, "aria-label", `${t("arrange")}: ${name}`);
    // As on the box: one button that keeps the focus, plus one for a further page.
    line.act.hidden = !canEdit || !placed && !more;
    line.plus.hidden = !placed || !more;
    const kind = placed ? "remove" : "add";
    if (line.kind !== kind + app.lang) {
      line.kind = kind + app.lang;
      line.act.className = "btn " + (placed ? "plain" : "add");
      line.act.replaceChildren(...placed ? [t("remove")] : [icon("ui_add", 18), t("add")]);
    }
    setAttr(line.act, "aria-label", `${t(kind)} ${name}`);
    setAttr(line.plus, "aria-label", `${t("add_other")}: ${name}`);
    line.does = placed ? () => app.act.remove(status.pages.flatMap(page => page.ids), name) : () => app.act.add([row.id], [item.id]);
    drawValue(line);
  }

  function drawValue({item, value}) {
    setText(value, [valueOf(app, item.id), row.areas.length > 1 && item.area && app.hass.areas[item.area]?.name].filter(Boolean).join(" · "));
  }

  // ---- above the items: what stands in the way ----

  function move({id, page}) {
    const {draft, t} = app, to = ownPage(app.hass, id, app.ctx), why = draft.moveTo(id, page, to);
    app.update();
    app.act.say(why ? t(why, pageName(app, to)) : t("moved", tileName(app, id), pageName(app, to)), {undo: !why});
  }

  function drawAbove({wrong}) {
    const {t, canEdit, hass, ctx} = app, admin = hass.user?.is_admin === true;
    const first = groups.map(itemsOf).find(items => items.length)?.[0];
    const stuck = row.disabled ? t("off_in_ha")
      : row.blocked ? row.leads.length ? t("partial", row.leads.map(id => tileName(app, id)).join(", ")) : t("why_unsupported")
      : !row.leads.length && first && (first.group === "tech" ? t("why_tech") : reason(first.id));
    const roomless = row.kind === "device" && !row.area && !row.disabled;
    const misplaced = wrong.map(({id, page, why}) => {
      const to = ownPage(hass, id, ctx), room = hass.areas?.[app.tree.byEntity.get(id)?.item.area]?.name || t("no_room").toLowerCase();
      const text = !["why_only", "why_noroom"].includes(why) ? t(why, tileName(app, id))
        : /^(scene|script)\./.test(id) ? t("why_only", tileName(app, id), pageName(app, to)) : t("wrong_why", pageName(app, page), room);
      return {id, page, text, to: canEdit && canPlace(hass, id, to, ctx).ok && to};
    });
    const now = JSON.stringify([app.lang, row.id, stuck, roomless, admin, misplaced]);
    if (now === said) return;
    said = now;
    above.replaceChildren(...[
      stuck && notice("sys_info", stuck, row.disabled ? [[t("open_ha"), () => openInHa(row)]] : []),
      ...misplaced.map(tile => notice("ui_warning", tile.text, tile.to ? [[t("move_to", pageName(app, tile.to)), () => move(tile)]] : [], ".edge.bad")),
      roomless && notice("ui_home", t("why_noroom"), admin ? [[t("assign_room"), () => openInHa(row)]] : []),
    ].filter(Boolean));
  }

  // ---- drawing ----

  function draw() {
    const {t, hass, ctx, canEdit} = app, screen = onScreen(hass, ctx), status = rowStatus(row, screen);
    const held = el.getRootNode().activeElement, had = el.contains(held);
    setAttr(back, "aria-label", t("back"));
    setText(title, rowName(app, row));
    setText(sub, row.kind === "lumio" ? t("lumio_cards") : [
      row.areas.length > 1 ? t("n_rooms", row.areas.length) : row.area ? hass.areas[row.area].name : row.type !== "scene" && t("no_room"),
      [row.brand, row.model].filter(Boolean).join(" "),
      row.via.length > 0 && `${t("via")} ${row.via.map(via => viaName(hass, via)).join(", ")}`].filter(Boolean).join(" · "));
    drawAbove(status);
    other.hidden = !canEdit || !status.pages.length || !row.leads.some(hasRoomFor);
    if (spoken !== app.lang) other.replaceChildren(icon("ui_add", 18), t("add_other"));
    spoken = app.lang;
    for (const group of groups) {
      const items = itemsOf(group), open = isOpen(group);
      group.el.hidden = !items.length;
      setText(group.name, t(group.text));
      setText(group.count, String(items.length));
      setAttr(group.fold, "aria-expanded", String(open));
      setText(group.note, t("why_tech"));
      group.note.hidden = !open || group.key !== "tech";
      // The lines of a closed group are not made: a meter can have dozens.
      group.lines = new Map((open ? items : []).map(item => [item.id, group.lines.get(item.id) || makeLine()]));
      if (open) for (const item of items) drawLine(group.lines.get(item.id), item, screen);
      sync(group.list, [...group.lines.values()].map(line => line.el));
    }
    setText(ids, t("show_ids"));
    setAttr(ids, "aria-pressed", String(showIds));
    setText(ha, t("open_ha"));
    ids.hidden = ha.hidden = row.kind === "lumio";
    drawPicture();
    // The button that was pressed can be gone, for example "Move to": stay in the detail.
    if (had && (!held.isConnected || held.closest("[hidden]"))) back.focus({preventScroll: true});
  }

  function drawPicture() {
    const now = rowNow(app.hass, row), id = row.kind === "lumio" ? row.id : now.icon, name = id ? iconOf(app, id) : "ui_devices";
    if (picture !== name) pic.replaceChildren(icon(picture = name, 30));
    pic.classList.toggle("on", now.on > 0 && row.kind !== "lumio");
  }

  function update() {
    const {view, hass, ctx} = app, next = app.tree.byId.get(view.open) || null, opened = next?.id !== row?.id;
    el.hidden = !next;
    row = next;
    if (!row) return;
    if (opened) {
      drawn = [];
      for (const group of groups) group.lines = new Map();
    }
    const now = [row, app.lang, app.tree, app.found, ctx.panel.known && ctx.panel, app.canEdit, hass.user?.is_admin, view.tech];
    if (now.length !== drawn.length || now.some((part, i) => part !== drawn[i])) {
      drawn = now;
      draw();
    } else if (states !== hass.states) {
      for (const {lines} of groups) for (const line of lines.values()) {
        if (row.kind === "lumio" || hass.states[line.item.id] !== states[line.item.id]) drawValue(line);
      }
      drawPicture();
    }
    states = hass.states;
    voice.update(row, opened);
    // Found by one of its items: go there, once the shell has put the detail in its place.
    if (opened && hits().size) requestAnimationFrame(() => el.querySelector(".hit")?.scrollIntoView({block: "center"}));
  }

  return {el, update, focus: () => back.focus()};
}
