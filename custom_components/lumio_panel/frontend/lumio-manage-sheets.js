// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// PLAN-098 Q4c: what lies over the Devices page or under it (D-028 §4–§6): one dialog frame, the five sheets, the toast and the bar.
// Names come from the house: h() makes text of them, never markup.
import {boards, canPlace, onScreen, ownPage, pagesFor, rowStatus} from "./lumio-manage-data.js?v=12";
import {h, icon, pageIcon, pageName, rowName, setAttr, setText, tileName, valueOf} from "./lumio-manage-ui.js?v=12";
import {parseWidget} from "./lumio-room-core.js?v=14";

const TOAST_MS = 6000;
const OWN = "*";  // "Each to its own room" among the pages of the Add sheet

const unique = values => [...new Set(values)];
const focused = el => el.getRootNode().activeElement ?? null;

// ---- drawing ----

/**
 * Makes `old` look like `next`, a fresh drawing that is thrown away, and answers the node to keep. Children are matched by tag and
 * data-key, so a button that is still there keeps the focus, and a list its scroll position.
 */
export function morph(old, next) {
  if (old.nodeType === 3) { if (old.data !== next.data) old.data = next.data; return old; }
  if (next.dataset.own != null) return old;  // what is in it draws itself
  if (old.nodeName.toLowerCase() === "svg") return old.isEqualNode(next) ? old : next;
  for (const {name} of [...old.attributes]) if (!next.hasAttribute(name)) old.removeAttribute(name);
  for (const {name, value} of [...next.attributes]) if (name !== "disabled") setAttr(old, name, value);
  for (const on of ["onclick", "onkeydown", "onchange"]) old[on] = next[on];
  if (next.hasAttribute("disabled")) {
    // A disabled button drops the focus, and the keys with it: the one in use only says that it is off.
    const used = focused(old) === old;
    setAttr(old, "disabled", !used);
    setAttr(old, "aria-disabled", used);
    if (used) old.onclick = null;
  }
  const left = [...old.childNodes];
  const children = [...next.childNodes].map(child => {
    const i = left.findIndex(other => other.nodeName === child.nodeName && other.dataset?.key === child.dataset?.key);
    return i < 0 ? child : morph(left.splice(i, 1)[0], child);
  });
  for (const child of [...old.childNodes]) if (!children.includes(child)) child.remove();
  children.forEach((child, i) => { if (old.childNodes[i] !== child) old.insertBefore(child, old.childNodes[i] ?? null); });
  return old;
}

/** Draws `children` into el. shortcut: el keeps its own attributes, only what is in it is matched. */
export function draw(el, ...children) {
  const next = el.cloneNode(false);
  next.append(...children.flat(Infinity).filter(Boolean));
  morph(el, next);
}

/** Focus for the first of `wanted` that takes it, else for the first device of the list, so that the keyboard never falls off the page. */
export function giveFocus(el, ...wanted) {
  const root = el.getRootNode();
  for (const to of [...wanted, root.querySelector?.(".body")]) {
    to?.focus({preventScroll: true});
    if (to && root.activeElement === to) return;
  }
}

/** Tab goes round inside `el`. For everything that covers the page: the sheets here, the sliding panel and the phone's detail. */
export function keepInside(event, el) {
  if (event.key !== "Tab") return;
  const stops = [...el.querySelectorAll("button, select, input")].filter(stop => !stop.disabled && stop.tabIndex >= 0 && !stop.closest("[hidden], [inert]"));
  const held = focused(el), at = stops.indexOf(held);
  if (at < 0 && held?.localName === "li") return;  // a row of a list, never first nor last: the browser knows what is next
  if (event.shiftKey ? at > 0 : at >= 0 && at < stops.length - 1) return;
  event.preventDefault();
  stops.at(event.shiftKey ? -1 : 0)?.focus();
}

// Arrows choose within a radiogroup, over what cannot be chosen.
function arrows(event) {
  const step = {ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1}[event.key], group = step && event.target.closest("[role=radiogroup]");
  if (!group) return;
  event.preventDefault();
  const choices = [...group.querySelectorAll("[role=radio]")].filter(choice => !choice.disabled);
  const to = choices[(choices.indexOf(event.target) + step + choices.length) % choices.length];
  to?.focus();
  to?.click();
}

/**
 * The frame of every sheet. show() draws it, also again while it is open. close() is what ✕, the veil and Esc do; it must call hide().
 * The shell may set app.act.covered(close) and app.act.uncovered(close) for the Back button (D-028 §11, 15).
 */
export function dialog(app, close) {
  const el = h("div", {style: "display:contents"});
  let back = null;  // what had the focus before
  return {
    el,
    get open() { return el.childNodes.length > 0; },
    show(title, inside, foot, cls = "") {
      const first = !this.open;
      if (first) back = focused(el);
      const keys = event => {
        event.stopPropagation();  // the page behind has keys of its own
        if (event.isComposing) return;
        const sheet = el.lastChild;
        if (event.key === "Escape") { event.preventDefault(); close(); } else { keepInside(event, sheet); arrows(event); }
      };
      draw(el, h("div.veil", {onclick: close}),
        h("div.sheet" + cls, {role: "dialog", "aria-modal": "true", "aria-label": title, tabindex: "-1", onkeydown: keys},
          h("header", {}, h("h2", {}, title), h("button.sq", {"data-key": "close", "aria-label": app.t("close"), onclick: close}, icon("ui_close"))),
          h("div.inside", {}, ...inside.flat(Infinity)), h("footer", {}, foot)));
      const sheet = el.lastChild;
      if (first) app.act.covered?.(close);
      if (first || !sheet.contains(focused(el))) {
        // data-last: a button nobody should press by an Enter too many.
        const body = sheet.querySelector(".inside button:not([disabled]):not([data-last])"), main = sheet.querySelector(".main:not([disabled])");
        giveFocus(el, ...(cls ? [body, main] : [main, body]), sheet);
      }
    },
    hide() {
      if (!this.open) return;
      const held = focused(el), take = !held || el.contains(held);
      el.replaceChildren();
      app.act.uncovered?.(close);
      if (take) giveFocus(el, back);
      back = null;
    },
  };
}

// ---- the sheets and the toast ----

/**
 * Sets app.act.add(rowIds, itemIds?), remove(ids, name), clear(page), diff(), save() and say(text, {undo, action}).
 * @returns {{el, update, escape: () => boolean}} escape: closes the sheet if there is one, for keys pressed outside of it
 */
export function sheets(app) {
  const frame = dialog(app, close), toast = h("div", {style: "display:contents"});
  const el = h("div", {style: "display:contents"}, frame.el, toast);
  let sheet = null;  // {kind, …} the open one
  let drawn = [];
  let news = null;   // {text, undo, action, timer, layout, back} the toast

  function open(next) {
    sheet = next;
    drawn = [];
    update();
  }
  function close() {
    sheet = null;
    frame.hide();
  }

  // What an energy tile is on the panel as, whatever its style.
  const tilesOf = id => onScreen(app.hass, app.ctx)?.get(parseWidget(id)?.form ?? id) || [];
  const isOnPage = (id, page) => tilesOf(id).some(tile => tile.page === page);
  const names = pages => pages.map(page => pageName(app, page)).join(", ");
  const reasons = refused => unique(refused.map(({why, page}) => app.t(why, pageName(app, page))));
  const wall = pages => pages.some(page => app.draft.losesCameraWall(page)) && h("p.note", {}, app.t("camera_auto"));
  const cancel = () => h("button.btn", {"data-key": "cancel", onclick: close}, app.t("cancel"));
  const endSelect = change => app.set({...change, selecting: false, selected: new Set()});

  // ---- add ----

  function add(rowIds, itemIds) {
    const rows = rowIds.map(id => app.tree.byId.get(id)).filter(Boolean), able = itemIds ? rows : rows.filter(row => row.leads.length);
    const picked = new Set(itemIds ?? able.flatMap(row => row.leads));
    if (able.length) open({kind: "add", rows: able.map(row => row.id), skipped: rows.length - able.length, picked, first: picked, more: false, page: null});
  }

  /** The pages for what is ticked, and the one that is chosen: the user's as long as it can be, else the best one. */
  function places(ids) {
    const {hass, ctx} = app, pages = pagesFor(hass, ids, ctx), own = ids.map(id => ownPage(hass, id, ctx)), apart = new Set(own).size > 1;
    const full = pages.filter(page => page.full).map(({page}) => page);
    const wanted = page => ids.map((id, i) => ({id, page: page === OWN ? own[i] : page}))
      .filter(tile => !isOnPage(tile.id, tile.page) && !full.includes(tile.page) && canPlace(hass, tile.id, tile.page, ctx).ok);
    const free = pages.filter(({ok, has, full}) => ok && !has && !full).map(({page}) => page), split = apart && wanted(OWN).length > 0;
    const can = page => page === OWN ? split : free.includes(page);
    const page = can(sheet.page) ? sheet.page : split ? OWN : free.includes(own[0]) ? own[0] : free.find(page => page !== "home") ?? free[0] ?? "";
    return {pages, apart, split, page, wanted: page ? wanted(page) : []};
  }

  // One sentence for the pages that are off.
  function whyNot(ids, {pages, apart}, name) {
    const {t, hass, ctx} = app, ok = pages.filter(page => page.ok).map(({page}) => page), off = pages.find(page => !page.ok);
    if (!off) return "";
    if (apart) return ok.length ? t("why_many", names(ok)) : t("why_split");
    const {why, pages: only} = canPlace(hass, ids[0], off.page, ctx);
    return why === "why_noroom" ? t(why) : t("why_only", name, names(ok.length ? ok : only));
  }

  function drawAdd() {
    const {t, hass, ctx, tree} = app, rows = sheet.rows.map(id => tree.byId.get(id)).filter(Boolean), one = rows.length === 1 && rows[0];
    if (!rows.length) return close();
    const ids = [...sheet.picked], at = places(ids), title = one ? rowName(app, one) : t("n_devices", rows.length);
    const all = one ? one.items.filter(item => sheet.first.has(item.id) || !item.hidden && !item.disabled && item.group !== "tech") : [];
    const shown = all.filter(item => sheet.more || item.group === "main" || sheet.first.has(item.id)), rest = all.length - shown.length;
    const toggle = id => {
      const picked = new Set(sheet.picked);
      if (!picked.delete(id)) picked.add(id);
      open({...sheet, picked});
    };
    const item = ({id}) => {
      const {why, pages} = canPlace(hass, id, undefined, ctx), name = tileName(app, id), off = !!why && why !== "why_only";
      return h("button.fitem", {role: "checkbox", "aria-checked": String(sheet.picked.has(id)), "data-key": id, disabled: off, onclick: () => toggle(id)},
        h("span.tick", {}, icon("ui_check", 18), icon("ui_minus", 18)), h("span", {}, name), h("small", {}, why ? t(why, name, names(pages)) : valueOf(app, id)));
    };
    const more = () => {
      const at = shown.length;
      open({...sheet, more: true});
      giveFocus(el, ...[...frame.el.querySelectorAll(".ticks button")].slice(at));
    };
    const spot = (page, picture, name, off, says) => h("button.spot", {role: "radio", "aria-checked": String(page === at.page), "data-key": page, disabled: off,
      tabindex: page === at.page ? "0" : "-1", onclick: () => open({...sheet, page})}, icon(picture), h("span", {}, name, says && h("small", {}, says)));
    const why = ids.length > 0 && whyNot(ids, at, ids.length === 1 ? tileName(app, ids[0]) : title), n = at.wanted.length;
    const go = !ids.length ? t("pick_one") : at.page === OWN && n > 1 ? t("add_go_own", n) : at.page ? t("add_go", n, pageName(app, at.wanted[0].page))
      : !at.pages.some(page => page.ok) ? t("add") : t(at.pages.some(page => page.ok && page.full && !page.has) ? "full_s" : "no_page_left");
    frame.show(t("add_title", title), [
      one ? [h("h4", {}, t("add_what")), h("div.ticks", {}, shown.map(item)),
        rest > 0 && h("button.link", {"data-key": "more", onclick: more}, t("add_more_items", rest))] : h("p.note", {}, rows.map(row => rowName(app, row)).join(", ")),
      sheet.skipped > 0 && h("p.note", {}, t("skipped", sheet.skipped)),
      h("h4", {}, t("add_where")),
      h("div.spots", {role: "radiogroup", "aria-label": t("add_where")}, at.apart && spot(OWN, "ui_grid", t("own_rooms"), !at.split),
        at.pages.map(({page, ok, has, full}) => spot(page, pageIcon(app, page), pageName(app, page), !ok || has || full, has ? t("has_it") : full && t("full_s")))),
      why && h("p.note", {}, why),
      at.page && wall([at.page]),
    ], [cancel(), h("button.btn.main", {"data-key": "go", disabled: !ids.length || !at.page, onclick: () => put(at)}, go)]);
  }

  function put({page, wanted}) {
    const {added, refused} = app.draft.add(wanted), {t, tree} = app;
    sheet = null;
    endSelect(page === OWN ? {} : {page});
    frame.hide();
    const rows = unique(added.map(({id}) => tree.byEntity.get(id).row)), [first] = added;
    const what = rows.length > 1 ? t("n_devices", rows.length) : added.length > 1 ? rowName(app, rows[0]) : first && tileName(app, first.id);
    const where = page === OWN && added.length > 1 ? t("own_rooms_s") : first && pageName(app, first.page);
    say([first && t("added", what, where), ...reasons(refused)].filter(Boolean).join(". "), {undo: added.length > 0});
  }

  // ---- remove ----

  function remove(ids, name) {
    const pages = boards(app.hass, app.ctx.panel).map(({id}) => id).filter(page => ids.some(id => isOnPage(id, page)));
    // One page needs no question, unless the panel divides that page itself: then the sheet says what the first edit ends.
    if (pages.length === 1 && !app.draft.losesCameraWall(pages[0])) take(ids, name, pages);
    else if (pages.length) open({kind: "remove", ids, name, pages});
  }

  function take(ids, name, pages) {
    const {t} = app, all = sheet?.pages ?? pages;
    const {pages: done, emptied, refused} = app.draft.remove(unique(ids.flatMap(id => tilesOf(id).map(tile => tile.id))), pages);
    sheet = null;
    endSelect(done.length === 1 ? {page: done[0]} : {});
    frame.hide();
    const text = emptied.length ? t("removed_empty", name, names(emptied)) : done.length > 1 && done.length === all.length ? t("removed", name)
      : done.length > 0 && t("removed_from", name, names(done));
    say([text, ...reasons(refused)].filter(Boolean).join(". "), {undo: done.length > 0});
  }

  function drawRemove() {
    const {t} = app, {ids, name, pages} = sheet;
    const choice = (key, picture, label, chosen) => h("button.fitem", {"data-key": key, onclick: () => take(ids, name, chosen)}, icon(picture), h("span", {}, label), h("small"));
    frame.show(t("remove_title", name), [h("div.ticks", {}, pages.map(page => choice(page, pageIcon(app, page), pageName(app, page), [page])),
      pages.length > 1 && choice(OWN, "ui_grid", t("remove_all_pages"), pages)), wall(pages)], [cancel()]);
  }

  // ---- clear a page, save with an empty page, changed elsewhere ----

  function drawClear() {
    const {t} = app, {page} = sheet, go = () => {
      app.draft.clear(page);
      sheet = null;
      app.update();
      frame.hide();
      say(t("cleared", pageName(app, page)), {undo: true});
    };
    frame.show(t("start_over_q", pageName(app, page)), [h("p", {}, t("start_over_d")), wall([page])],
      [cancel(), h("button.btn.main", {"data-key": "go", onclick: go}, t("start_over_go"))]);
  }

  function drawEmpty() {
    const {t, draft} = app, pages = draft.emptyPages;
    if (!pages.length) return close();
    frame.show(t("empty_title", names(pages)), [h("p", {}, t("empty_text"))], [
      h("button.btn", {"data-key": "pick", onclick: () => { close(); app.act.pick(pages[0]); }}, t("pick_cards")),
      h("button.btn.main", {"data-key": "go", onclick: () => { close(); save(true); }}, t("empty_go"))]);
  }

  function drawDiff() {
    const {t, draft} = app;
    if (!draft.stale) return close();
    const times = size => size.replace("x", "×"), diff = draft.diff();
    const line = ({what, id, from, to}) => ({manual: () => t("diff_manual"), auto: () => t("diff_auto"), added: () => "+ " + tileName(app, id),
      removed: () => "− " + tileName(app, id), resized: () => `${tileName(app, id)}: ${times(from)} → ${times(to)}`, order: () => t("diff_order")})[what]();
    const side = (title, changes) => h("section", {}, h("h4", {}, title), changes.length
      ? h("ul", {}, changes.map(change => h("li", {}, h("small", {}, pageName(app, change.page)), line(change)))) : h("p.note", {}, t("diff_none")));
    const choose = what => () => {
      draft[what]();
      sheet = null;
      app.update();
      frame.hide();
    };
    frame.show(t("diff_title"), [h("div.two", {}, side(t("diff_panel"), diff.panel), side(t("diff_mine"), diff.mine)), h("p.note", {}, t("diff_note"))], [
      h("button.btn", {"data-key": "take", onclick: choose("takeRemote")}, t("diff_take")),
      h("button.btn.main", {"data-key": "go", onclick: choose("keepMine")}, t("diff_keep"))]);
  }

  // ---- save ----

  async function save(emptyOk = false) {
    const {draft, hass} = app;
    if (draft.blocked?.why === "empty" && !emptyOk) return open({kind: "empty"});
    hush();
    const panel = app.panels.find(({id}) => id === app.view.panelId), {panelId} = draft.ctx.panel;
    const sent = draft.save(async layout => (await hass.callService("lumio_panel", "set_layout", {device_id: panelId, layout}, undefined, false, true))?.response, {emptyOk});
    app.update();
    const blocked = await sent, {t} = app;
    app.update();
    if (blocked) {
      if (!["saving", "clean"].includes(blocked.why)) say(t(blocked.why, blocked.page && pageName(app, blocked.page)));
    } else if (draft.state === "failed") {
      const text = failure(app, draft);
      // The phone's bar has room for "Could not save" only.
      if (onPhone(el)) say(text); else setText(app.live.news, `${t("save_fail")}. ${text}`);
    } else setText(app.live.news, savedText(app, draft, panel?.name));
  }

  // ---- toast ----

  function say(text, {undo = false, action} = {}) {
    if (!text) return;
    hush();
    // Undo takes back the last step, so the toast goes when another one follows.
    news = {text, undo, action, layout: app.draft.ctx.panel.pages, back: focused(el)};
    setText(app.live.news, text);
    wait();
    drawToast();
  }
  function wait() {
    news.timer = setTimeout(() => { if (toast.contains(focused(el))) wait(); else hush(); }, TOAST_MS);
  }
  function hush() {
    if (!news) return;
    clearTimeout(news.timer);
    const {back} = news, held = toast.contains(focused(el));
    news = null;
    toast.replaceChildren();
    setText(app.live.news, "");
    if (held) giveFocus(el, back);
  }
  function drawToast() {
    const {t, draft} = app, {text, undo, action} = news;
    const press = work => () => { work(); hush(); };
    draw(toast, h("div.toast", {}, h("span", {}, text), action && h("button", {"data-key": "action", onclick: press(action[1])}, action[0]),
      undo && draft.canUndo && h("button", {"data-key": "undo", onclick: press(() => { draft.undo(); app.update(); })}, t("undo"))));
  }

  function update() {
    if (news?.undo && news.layout !== app.draft.ctx.panel.pages) hush();
    if (!sheet) return;
    const {hass, ctx, tree, lang, view} = app, now = [ctx, tree, lang, view.panelId, sheet, sheet.rows?.length === 1 && hass.states];
    if (now.length === drawn.length && now.every((part, i) => part === drawn[i])) return;
    drawn = now;
    ({add: drawAdd, remove: drawRemove, clear: drawClear, empty: drawEmpty, diff: drawDiff})[sheet.kind]();
  }

  Object.assign(app.act, {add, remove, say, save: () => save(), clear: page => open({kind: "clear", page}), diff: () => open({kind: "diff"})});
  return {el, update, escape: () => { const {open} = frame; close(); return open; }};
}

// ---- the bar ----

const onPhone = el => el.closest(".manage")?.dataset.w === "phone";
const failure = ({t}, {error}) => error === "changed" ? t("changed") : `${t(error)} ${t("save_fail_d")}`;
const savedText = ({t}, {skipped}, name) => skipped.length ? t("saved_skip", skipped.length) : t("saved", name);

/**
 * The one bar at the bottom, in six states: nothing to say, unsaved, saving, saved, failed, selecting. On a phone it also holds the two
 * tabs: view.screen = true shows the panel instead of the devices. With a detail over the whole phone the tabs make way.
 */
export function bottomBar(app) {
  const el = h("div", {style: "display:contents"});
  let drawn = [];

  const saveButton = (label, cls = "", small) => h("button.btn.main" + cls, {"data-key": "save", onclick: () => app.act.save(),
    disabled: ["saving", "fail_offline", "changed"].includes(app.draft.blocked?.why)}, small && h("small", {}, small), label);
  const undo = () => { app.draft.undo(); app.update(); };
  const which = () => {
    const [{id, page}] = app.draft.skipped;
    app.act.showCard(id, page);
    app.set({skipped: true});
  };

  function selecting(phone) {
    const {t, hass, ctx, found} = app, rows = app.selectedRows, screen = onScreen(hass, ctx), shown = new Set(found.rows.map(row => row.id));
    const hidden = rows.filter(row => !shown.has(row.id)).length, tiles = row => rowStatus(row, screen).pages.flatMap(({ids}) => ids);
    const there = rows.filter(row => tiles(row).length);
    return h("div.bar", {"data-key": "select"}, h("b", {}, t("selected_n", rows.length), hidden > 0 && h("small", {}, t("selected_hidden", hidden))),
      h("button.link", {"data-key": "none", disabled: !rows.length, onclick: () => app.set({selected: new Set()})}, t("unselect")), h("span.gap"),
      h("button.btn", {"data-key": "remove", disabled: !there.length,
        onclick: () => app.act.remove(there.flatMap(tiles), there.length === 1 ? rowName(app, there[0]) : t("n_devices", there.length))}, t(phone ? "remove" : "remove_from")),
      h("button.btn.main", {"data-key": "add", disabled: !rows.some(row => row.leads.length), onclick: () => app.act.add(rows.map(row => row.id))}, t(phone ? "add" : "add_to")));
  }

  function saving() {
    const {t, draft, panels, view} = app, {state, changeCount} = draft;
    if (state === "saved") {
      return h("div.bar", {"data-key": "save"}, icon("ui_success", 24), h("b", {}, savedText(app, draft, panels.find(({id}) => id === view.panelId)?.name)),
        draft.skipped.length > 0 && [h("span.gap"), h("button.btn", {"data-key": "which", onclick: which}, t("see_which"))]);
    }
    if (state === "failed") {
      return h("div.bar.bad", {"data-key": "save"}, icon("ui_warning", 24), h("b", {}, t("save_fail"), h("small", {}, failure(app, draft))), h("span.gap"), saveButton(t("retry")));
    }
    if (!changeCount) return null;
    return h("div.bar", {"data-key": "save"}, h("b", {}, t("unsaved", changeCount)), h("span.gap"),
      h("button.btn", {"data-key": "undo", disabled: !draft.canUndo, onclick: undo}, t("undo")), saveButton(t(state === "saving" ? "saving" : "save")));
  }

  function dock() {
    const {t, draft, view} = app, {state, changeCount} = draft;
    const tab = (on, name, picture) => h("button", {"data-key": name, "aria-current": !!view.screen === on && "page", onclick: () => app.set({screen: on})},
      icon(picture), h("span", {}, t(name)));
    const label = t(state === "saving" ? "saving" : state === "failed" ? "retry" : "save");
    return h("nav.dock", {"data-key": "dock"}, tab(false, "devices", "ui_devices"), tab(true, "see_screen", "sys_display"),
      app.canEdit && (state === "saved" ? draft.skipped.length ? h("button.btn", {"data-key": "which", onclick: which}, t("see_which"))
        : h("span.done", {}, icon("ui_success"), t("saved_s"))
        : changeCount > 0 && [h("button.sq", {"data-key": "undo", "aria-label": t("undo"), disabled: !draft.canUndo, onclick: undo}, icon("sys_rollback")),
          saveButton(label, ".store", t(state === "failed" ? "save_fail" : "unsaved", changeCount))]));
  }

  function update() {
    const {view, draft, ctx, lang, found, tree, canEdit} = app, phone = onPhone(el);
    const now = [ctx, tree, found, lang, canEdit, phone, view.selecting, view.selected, view.screen, !!view.open, view.panelId, draft.state, draft.error, draft.skipped];
    if (now.length === drawn.length && now.every((part, i) => part === drawn[i])) return;
    drawn = now;
    const held = el.contains(focused(el));
    draw(el, view.selecting && canEdit ? selecting(phone) : phone && !view.open ? dock() : canEdit && saving());
    if (held && !el.contains(focused(el))) giveFocus(el, el.querySelector("button:not([disabled])"));
  }
  return {el, update};
}
