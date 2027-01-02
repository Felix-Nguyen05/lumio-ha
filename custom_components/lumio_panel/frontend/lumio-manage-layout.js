// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// PLAN-098 Q7: where every part of the Devices page stands at each width (D-028 §2, §6), and what no part can do alone: what covers
// what, where the focus goes, Esc, the browser's Back, places kept while scrolling, the strips on top.
import {deviceDetail} from "./lumio-manage-detail.js?v=14";
import {unsavedPanels} from "./lumio-manage-draft.js?v=14";
import {filterMenus, filterSheet, filterSide, groupPicker, results, searchBox} from "./lumio-manage-filters.js?v=14";
import {deviceList} from "./lumio-manage-list.js?v=14";
import {panelPreview} from "./lumio-manage-preview.js?v=15";
import {bottomBar, giveFocus, keepInside, sheets} from "./lumio-manage-sheets.js?v=14";
import {h, icon, notice, openHa, rowName, setAttr, setText, setTone, sync} from "./lumio-manage-ui.js?v=14";
import {voiceSheet} from "./lumio-manage-voice.js?v=13";

const PAIR = "/config/integrations/dashboard/add?domain=lumio_panel";
const widthOf = px => px >= 1320 ? "wide" : px >= 1080 ? "mid" : px >= 700 ? "narrow" : "phone";

/**
 * The whole page. The shell puts `el` in its shadow root and calls app.update() with every hass.
 * @param {{base?: string}} options base: path of the Lumio dashboard, whose view of a panel has the old layout editor
 * @returns {{el: HTMLElement, destroy: () => void}} destroy: when the shell goes for good
 */
export function pageLayout(app, {base = "/lumio"} = {}) {
  const over = sheets(app), voice = voiceSheet(app), search = searchBox(app), group = groupPicker(app), side = filterSide(app), menus = filterMenus(app), drawer = filterSheet(app);
  const found = results(app), list = deviceList(app), detail = deviceDetail(app), preview = panelPreview(app), bar = bottomBar(app);

  const panel = h("select", {onchange: () => app.set({panelId: panel.value})}), panels = h("label.panels", {}, icon("sys_display"), panel);
  const selectWords = h("span"), select = h("button.btn", {onclick: () => app.view.selecting ? endSelect() : app.set({selecting: true, selected: new Set(), open: null, screen: false})}, selectWords);
  const voiceWords = h("span"), speak = h("button.btn.speak", {"aria-haspopup": "dialog", onclick: () => app.act.voice()}, icon("sys_mic", 20), voiceWords);
  const seeWords = h("span"), see = h("button.btn", {"aria-haspopup": "dialog", onclick: () => app.set({screen: true, open: null})}, icon("sys_display", 20), seeWords);
  const shut = h("button.sq.shut", {onclick: () => uncover()}, icon("ui_close"));

  const strips = h("div.strips"), top = h("div.top"), row = h("div.row"), main = h("main", {}, strips, found.el, list.el);
  const screen = h("div.pane", {}, preview.el), info = h("div.pane", {}, detail.el), aside = h("aside", {}, shut, screen, info), foot = h("div.foot", {}, bar.el);
  const veil = h("div.veil.low", {onclick: () => uncover()}), none = h("div.empty.none");
  // In the order of the keyboard (D-028 §6). It takes the focus of a click on nothing, so that Esc and / still arrive here.
  const el = h("div.manage", {tabindex: "-1", onkeydown: keys}, top, row, side.el, main, veil, aside, foot, over.el, voice.el, drawer.el, none, app.live.news, app.live.count);

  let w = "mid", themes = null, chosen = null;
  let cover = "", open = null;       // what covers the page as last drawn: "detail", "screen" or nothing; the device that was open
  let held = null, opener = null;    // what had the focus before this drawing; before the page was covered
  let strip = "", asking = false;
  // How far each page of the panel and each device was scrolled, for as long as this page is open. The list just stays where it is.
  const places = new Map();
  let at = {}, turned = {};          // {screen, info}: what stands in the two panes; whether that is new

  // ---- where everything is ----

  const columns = () => w === "wide" || w === "mid";
  const covering = () => columns() ? "" : app.view.open ? "detail" : w === "narrow" && app.view.screen ? "screen" : "";
  const uncover = () => app.set(w === "narrow" ? {open: null, screen: false} : {open: null});
  const endSelect = () => app.set({selecting: false, selected: new Set()});
  const only = (part, seen) => ({update: () => { if (seen()) part.update(); }});

  // Before the parts draw: they read data-w, and measure where they stand.
  function place() {
    const {view, t, panels: all, canEdit} = app, had = w;
    held = el.getRootNode().activeElement;
    if (el.clientWidth) w = widthOf(el.clientWidth);
    if (had !== w) { menus.escape(); drawer.escape(); }
    setAttr(el, "data-w", w);
    setAttr(el, "data-large", columns() && view.large);
    setAttr(el, "data-none", !all.length);
    if (el.isConnected && (themes !== app.hass.themes || chosen !== app.hass.selectedTheme)) {
      ({themes, selectedTheme: chosen} = app.hass);
      setTone(el);
    }
    const phone = w === "phone", now = covering(), tab = phone && view.screen && !now;
    sync(top, [panels, ...phone ? [] : [search.el, group.el], speak, select, ...w === "narrow" ? [see] : []]);
    sync(row, phone ? [search.el, drawer.button] : [menus.el]);
    row.hidden = side.el.hidden = false;
    (w === "wide" ? row : side.el).hidden = true;

    // What is covered stays where it is, out of reach: hiding it would lose how far it was scrolled.
    for (const [part, off] of [[top, now], [row, now || tab], [main, now || tab], [foot, now && w === "narrow"]]) setAttr(part, "inert", !!off);
    const seen = columns() || !!now || tab, next = {screen: seen && !view.open ? `${view.panelId} ${view.page}` : null, info: view.open};
    if (at.screen && at.screen !== next.screen) places.set(at.screen, screen.scrollTop);
    if (at.info && at.info !== next.info) places.set(at.info, info.scrollTop);
    turned = {screen: next.screen !== at.screen, info: next.info !== at.info};
    at = next;
    aside.hidden = !seen;
    screen.hidden = !!view.open;
    info.hidden = !view.open;
    veil.hidden = !now || phone;
    shut.hidden = now !== "screen";
    const dialog = !!now && !phone, device = view.open && app.tree.byId.get(view.open);
    setAttr(aside, "class", dialog ? "slide" : now ? "page" : null);
    setAttr(aside, "role", dialog && "dialog");
    setAttr(aside, "aria-modal", dialog && "true");
    setAttr(aside, "aria-label", device ? rowName(app, device) : t("see_screen"));

    setAttr(panel, "aria-label", t("panel"));
    const unsaved = unsavedPanels(), names = all.map(({id, name}) => name + (unsaved.includes(id) ? " •" : ""));
    if (JSON.stringify([...panel.children].map(option => [option.value, option.textContent])) !== JSON.stringify(all.map(({id}, i) => [id, names[i]]))) {
      panel.replaceChildren(...all.map(({id}, i) => h("option", {value: id}, names[i])));
    }
    if (panel.value !== view.panelId) panel.value = view.panelId;
    // Not part of the layout: also while the panel is offline.
    speak.hidden = app.hass.user?.is_admin !== true;
    setAttr(speak, "aria-label", t("door_title"));
    setText(voiceWords, t("door_btn"));
    select.hidden = !canEdit;
    setAttr(select, "aria-pressed", String(view.selecting));
    setText(selectWords, t(view.selecting ? "select_done" : "select"));
    setText(seeWords, t("see_screen"));
    setAttr(shut, "aria-label", t("close"));
    drawStrips(tab ? screen : main);
    none.hidden = all.length > 0;
  }

  function drawStrips(where) {
    const {t, ctx, draft, panels: all, view} = app, admin = app.hass.user?.is_admin === true, name = all.find(({id}) => id === view.panelId)?.name;
    if (strips.parentElement !== where) where.insertBefore(strips, where.firstChild);
    const old = !all.length && Object.values(app.hass.entities || {}).some(entry => entry.platform === "lumio_panel" && entry.translation_key === "screen");
    // Not before the first reading: a page that opens would flash a warning.
    const now = JSON.stringify([app.lang, app.ready, all.length, old, name, ctx.panel.online, ctx.panel.known, admin, draft.stale, asking]);
    if (now === strip) return;
    strip = now;
    strips.replaceChildren(...!app.ready ? [] : [
      !ctx.panel.online && notice("sys_link_off", t(ctx.panel.known ? "off_last" : "off_none", name), admin ? [[t("retry"), retry]] : [], ".edge"),
      !admin && notice("sys_lock", t("not_admin")),
      draft.stale && notice("ui_warning", t("changed"), [[t("see_diff"), () => app.act.diff()]], ".edge"),
    ].filter(Boolean));
    if (asking) setAttr(strips.querySelector("button"), "aria-disabled", "true");
    none.replaceChildren(h("span.pic", {}, icon(old ? "sys_update" : "sys_pairing", 30)), h("h2", {}, t(old ? "old_app" : "no_panel")), h("p", {}, t(old ? "old_app_d" : "no_panel_d")),
      h("button.btn.main", {onclick: () => openHa(old ? base + "/panels" : PAIR)}, t(old ? "to_panels" : "pair")));
  }

  // The integration tries again by itself, at most 15 seconds later; this makes it try now. Drafts stay.
  async function retry() {
    if (asking) return;
    asking = true;
    app.update();
    try { await app.hass.callService("homeassistant", "reload_config_entry", {}, {device_id: app.view.panelId}, false); } catch { /* the strip still says it is offline */ }
    asking = false;
    app.update();
  }

  // ---- after the parts: focus ----

  const lost = () => { const {activeElement} = el.getRootNode(); return !activeElement || activeElement === el || !!activeElement.closest("[hidden], [inert]"); };
  const enter = () => { if (layers.at(-1) === uncover) cover === "detail" ? detail.focus() : shut.focus(); };  // unless a sheet lies over it
  function toList(...wanted) {
    giveFocus(el, ...wanted);
    if (lost()) el.focus({preventScroll: true});
  }

  function settle() {
    const was = cover, before = open;
    cover = covering();
    open = app.view.open;
    if (turned.screen && !app.view.card) screen.scrollTop = places.get(at.screen) ?? 0;  // a card that is chosen was scrolled to already
    if (turned.info) info.scrollTop = places.get(at.info) ?? 0;
    if (cover && !was) {
      opener = held;
      layers.unshift(uncover);  // a sheet is always over it, also one that was there first
      follow();
    }
    if (!cover && was) app.act.uncovered(uncover);
    if (cover) { if (cover !== was || open !== before) enter(); }
    else if ((was || before && !open) && lost()) {
      if (before) list.focus(before);
      if (lost()) toList(opener);
    }
  }

  // ---- the browser's Back closes what lies on top (D-028 §11, 15): one entry of the history for each layer ----

  const layers = [];  // how to close each, the top one last
  let depth = history.state?.lumioLayer ?? 0, moving = false, timer = null;  // depth: the entry the browser is on
  function follow() {
    // Later: one press may close a layer and open the next, which is no step at all.
    timer ??= setTimeout(() => {
      timer = null;
      if (cover && lost()) enter();  // a sheet over the slide went, and what had opened it with it
      if (moving) return;
      if ((history.state?.lumioLayer ?? 0) !== depth) { depth = layers.length; return; }  // on another page already
      while (depth < layers.length) history.pushState({lumioLayer: ++depth}, "");  // without the keys Home Assistant's dialogs look for
      if (depth > layers.length) {
        moving = true;
        history.go(layers.length - depth);
      }
    });
  }
  function went(event) {
    moving = false;
    depth = event.state?.lumioLayer ?? 0;
    if (!el.isConnected) return;
    while (layers.length > depth) layers.pop()();
    follow();  // Forward to a layer that is gone: back again
  }
  window.addEventListener("popstate", went);
  if (depth) follow();  // Back from another page, or a reload, to a layer that is not there any more

  // ---- keys ----

  function keys(event) {
    if (event.isComposing || event.defaultPrevented) return;
    if (event.key === "Tab" && cover) keepInside(event, el);
    let done = false;
    if (event.key === "Escape") {
      const {view} = app;
      done = over.escape() || voice.escape() || drawer.escape() || menus.escape();
      if (!done && (done = !!(cover || view.open || view.selecting))) cover ? uncover() : view.open ? app.set({open: null}) : endSelect();
    } else if (event.key === "/" && !event.ctrlKey && !event.metaKey && !event.altKey && !event.target.matches("input, select, textarea") && !main.inert) {
      search.focus();
      done = true;
    }
    if (done) { event.preventDefault(); event.stopPropagation(); }
  }

  Object.assign(app.act, {
    pick(page) {
      app.set({query: "", filters: {page}, page, open: null, card: null, skipped: false, screen: false, selecting: false, selected: new Set()});
      main.scrollTop = 0;
      toList();
    },
    showCard(id, page) {
      app.set({page, card: id, open: null, skipped: false, screen: !columns()});
      toList([...screen.querySelectorAll("[data-key]")].find(({dataset}) => dataset.key === "card:" + id));
    },
    // Where the old layout editor of that panel opens; it takes this from there (arrival() in lumio-panel.js).
    editor(page, card) {  // card: straight to where that one is arranged
      globalThis.lumioGo = {to: app.view.panelId, page, ...card && {card}};
      openHa(`${base}/${app.view.panelId}`);
    },
    covered(close) { layers.push(close); follow(); },
    uncovered(close) {
      const at = layers.lastIndexOf(close);
      if (at >= 0) { layers.splice(at, 1); follow(); }
    },
  });

  app.parts.push({el, update: place}, search, only(group, () => w !== "phone"), only(side, () => w === "wide"), only(menus, () => w === "mid" || w === "narrow"), drawer,
    found, list, only(preview, () => !aside.hidden && !screen.hidden), detail, over, voice, bar, {el, update: settle});
  // The first call comes when the page is on screen. After that only another arrangement is worth drawing.
  const watch = new ResizeObserver(() => { if (el.clientWidth && (themes === null || widthOf(el.clientWidth) !== w)) app.update(); });
  watch.observe(el);

  return {el, destroy() {
    preview.arranger?.close();
    watch.disconnect();
    clearTimeout(timer);
    window.removeEventListener("popstate", went);
  }};
}
