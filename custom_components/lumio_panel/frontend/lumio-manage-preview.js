// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// PLAN-098 Q6: the panel's side of the Devices page: its pages as tabs, a sketch of one page, and the list of that page's
// cards, where everything is done. The layout is only ever read from and changed in app.draft.
import {kindOf} from "./lumio-card-look.js?v=1";
import {CardTaps, tapFlips} from "./lumio-card-tap.js?v=2";
import {PAGE_TILES, boards, canPlace, ownPage} from "./lumio-manage-data.js?v=14";
import {ALL_TILES} from "./lumio-manage-draft.js?v=14";
import {h, icon, iconOf, isOn, notice, pageIcon, pageName, rowName, setAttr, setText, statusOf, sync, tileName} from "./lumio-manage-ui.js?v=14";
import {SIZES, parseWidget, widgetSize} from "./lumio-room-core.js?v=14";

export const LOT = 60;  // cards drawn at a time, in the list and in the sketch
const RAIL = 5;  // pages the sketch's rail has room for
const SOLAR = "energy_solar";
/** The layout editor can arrange this one (C-072), and the panel draws it then. */
export const arrangeable = ({energy}, id) => parseWidget(id)?.form === SOLAR && Object.keys(energy || {}).some(key => key.startsWith(SOLAR + "@custom"));
/** What its panel says can be changed about single cards (C-073); undefined on an older one. */
const lookOf = ({hass, ctx}) => hass.states[ctx.panel.entity]?.attributes.card_look;
/** Whether there is anything to customize about this card on its panel. */
export const canCustomize = (app, id) => app.canEdit && (arrangeable(app.ctx.panel, id) || !!kindOf(lookOf(app), id));
const times = size => size.replace("x", "×");

/** Arrow keys in a tablist or radiogroup move and choose. */
function arrows(event) {
  const step = {ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1}[event.key];
  if (!step || event.altKey || event.ctrlKey || event.metaKey) return;
  const all = [...event.currentTarget.querySelectorAll("button")].filter(button => !button.disabled);
  const next = all.at((all.indexOf(event.target) + step) % all.length);
  event.preventDefault();
  next.focus();
  next.click();
}

/** Scrolls `box` sideways only: scrollIntoView would also move the column. */
function reveal(box, el) {
  const a = el.getBoundingClientRect(), b = box.getBoundingClientRect();
  if (a.left < b.left || a.right > b.right) box.scrollLeft += a.left - b.left;
}

class Preview {
  #key = [];
  #states = null;
  #lot = LOT;
  #next = null;          // data-key of what gets the focus after the coming draw, the first that is there
  #tabs = new Map();     // page: button
  #pieces = new Map();   // card id: {el, svg, icon}
  #rows = new Map();     // card id: {el, nodes, svg, icon}
  #strips = "";
  #taps = new CardTaps();

  constructor(app) {
    this.app = app;
    this.tabs = h("div.tabs", {role: "tablist", onkeydown: arrows});
    this.rail = h("div.rail");
    // Not for the keyboard, and one picture for a screen reader: the list below has it all.
    this.stage = h("div.stage", {tabindex: -1, onscroll: () => {
      const {scrollLeft, clientWidth, scrollWidth} = this.stage;
      if (this.#lot < this.tiles.length && scrollLeft + 2 * clientWidth > scrollWidth) this.#more();
    }});
    this.screen = h("div.screen", {role: "img"}, this.rail, this.stage);
    this.sketch = h("span");
    this.large = h("button.link", {"data-key": "large", onclick: () => app.set({large: !app.view.large})});
    this.notices = h("div");
    this.count = h("h4");
    this.add = h("button.btn.add", {"data-key": "add", onclick: () => app.act.pick(this.page)}, icon("ui_add", 18), h("span"));
    this.all = h("button.link", {"data-key": "all", onclick: () => app.set({skipped: false})});
    this.list = h("ol.cards");
    this.more = h("button.link", {"data-key": "more", onclick: () => this.#more(true)});
    this.auto = h("button.link", {"data-key": "auto", onclick: () => this.#backToAuto()});
    this.body = h("div", {role: "tabpanel"}, this.screen, h("p.under", {}, this.sketch, this.large), this.notices,
      h("div.chead", {}, this.count, this.all, this.add), this.list, h("p.links", {}, this.more, this.auto));
    this.unread = notice("sys_link_off", "");
    this.el = h("section", {}, this.tabs, this.unread, this.body);
    // Also from the detail of a device: first to the card, so that closing ends where the card is.
    app.act.customize = (id, page) => {
      app.act.showCard(id, page);
      const tile = this.page === page && this.tiles.find(tile => tile.id === id);
      if (tile) this.#customize(tile);
    };
  }

  /** Called with every hass and after every change of the draft or of app.view. */
  update() {
    const {app} = this, {view, draft, ctx, hass} = app, next = this.#next;
    this.#next = null;
    // Enlarging takes room from the boxes beside it, so only where the panel is a column: from 1080 px on (D-028, 8).
    setAttr(this.large, "hidden", ["wide", "mid"].includes(this.el.closest("[data-w]")?.getAttribute("data-w")) ? null : "");
    this.arranger?.update(hass);
    const key = [app.tree, ctx, app.lang, app.canEdit, view.page, view.card, view.large, view.skipped, draft.skipped, this.#lot];
    if (key.every((part, i) => part === this.#key[i])) {
      if (hass.states !== this.#states) this.#paint();
      return;
    }
    const pages = boards(hass, ctx.panel).map(({id}) => id), page = pages.includes(view.page) ? view.page : pages[0];
    const turned = page !== this.page || ctx.panel.panelId !== this.panelId, picked = view.card !== this.card || turned;
    Object.assign(this, {page, panelId: ctx.panel.panelId, card: view.card, now: draft.page(page)});
    this.tiles = this.now.tiles;
    if (turned) this.#lot = key[key.length - 1] = LOT;
    const at = this.tiles.findIndex(({id}) => id === view.card);
    if (at >= this.#lot) this.#lot = key[key.length - 1] = Math.ceil((at + 1) / LOT) * LOT;
    this.#key = key;

    const focused = this.el.contains(this.#active) && this.#active.getAttribute("data-key");
    this.#drawTabs(pages);
    setText(this.unread.lastElementChild, app.t("unknown_layout"));
    setAttr(this.unread, "hidden", ctx.panel.known ? "" : null);
    setAttr(this.body, "hidden", ctx.panel.known ? null : "");
    if (ctx.panel.known) this.#drawPage(pages);
    if (next || focused) this.#focus(next || [focused], focused);
    if (turned && this.#tabs.has(page)) reveal(this.tabs, this.#tabs.get(page));
    if (picked && at >= 0) {
      reveal(this.stage, this.#pieces.get(view.card).el);
      this.#rows.get(view.card)?.el.scrollIntoView({block: "nearest"});
    }
  }

  // ---- drawing ----

  #drawTabs(pages) {
    const {app} = this;
    for (const page of this.#tabs.keys()) if (!pages.includes(page)) this.#tabs.delete(page);
    for (const page of pages) {
      if (!this.#tabs.has(page)) this.#tabs.set(page, h("button", {role: "tab", "data-key": "tab:" + page, onclick: () => app.set({page, card: null, skipped: false})}));
      const tab = this.#tabs.get(page), on = page === this.page;
      setText(tab, pageName(app, page));
      setAttr(tab, "aria-selected", String(on));
      setAttr(tab, "tabindex", on ? 0 : -1);
    }
    setAttr(this.tabs, "aria-label", app.t("by_page"));
    sync(this.tabs, pages.map(page => this.#tabs.get(page)));
  }

  #drawPage(pages) {
    const {app, page, tiles} = this, {t, draft, ctx, view, canEdit} = app, {auto, grid} = this.now, count = tiles.length, name = pageName(app, page);
    this.missing = new Set(draft.missing(page));
    if (this.missing.size && !app.registry) app.loadRegistry();
    const total = Object.values(ctx.panel.pages).reduce((sum, tiles) => sum + tiles.length, page === "home" || ctx.panel.pages.home ? 0 : ctx.panel.autoHome?.length || 0);
    // Taking over an arranged page copies it: one that is too long for that can only be cleared.
    const locked = !auto ? "" : count > PAGE_TILES ? "auto_long" : total + count > ALL_TILES ? "total_full" : "";
    const full = locked || (count >= PAGE_TILES ? "full" : total >= ALL_TILES ? "total_full" : "");
    this.edit = canEdit && !locked;

    this.#drawSketch(pages, name);
    setText(this.sketch, t("sketch"));
    setText(this.large, t(view.large ? "shrink" : "enlarge"));

    const strips = [], strip = (icon, text, cls, ...actions) => strips.push([icon, text, cls, canEdit ? actions : []]);
    const clear = count ? [["clear", "start_over"]] : [];
    // Without the registry a card whose entity is only turned off looks gone, too.
    if (this.missing.size && app.registry) strip("ui_warning", t("missing_n", this.missing.size), ".edge", ["gone", "remove_them"]);
    if (full) strip("ui_warning", t(full, name), ".edge", ...clear);
    if (!count && !auto) strip("sys_info", t("empty_page"), "", ["auto", "back_auto"], ["pick", "pick_cards"]);
    else if (auto && !locked) strip("ui_auto", t(draft.losesCameraWall(page) ? "camera_auto" : "auto_page"), "", ...full ? [] : clear);
    if (grid) strip("ui_grid", t("fine_grid"), "", ["editor", "open_editor"]);
    const sign = JSON.stringify([app.lang, page, strips]);
    if (sign !== this.#strips) {
      this.#strips = sign;
      const run = {clear: () => app.act.clear(this.page), gone: () => this.#removeMissing(), auto: () => this.#backToAuto(),
        pick: () => app.act.pick(this.page), editor: () => app.act.editor(this.page)};
      this.notices.replaceChildren(...strips.map(([icon, text, cls, actions]) => {
        const el = notice(icon, text, actions.map(([key, label]) => [t(label), run[key]]), cls);
        [...el.querySelectorAll("button")].forEach((button, i) => setAttr(button, "data-key", actions[i][0]));
        return el;
      }));
    }

    const skipped = view.skipped ? new Set(draft.skipped.filter(tile => tile.page === page).map(({id}) => id)) : new Set();
    const wanted = skipped.size ? tiles.filter(({id}) => skipped.has(id)) : tiles, shown = wanted.slice(0, this.#lot);
    setText(this.count, t("cards_on", count));
    setText(this.add.lastChild, t("add_card"));
    setAttr(this.add, "hidden", canEdit && !full ? null : "");
    setText(this.all, t("clear_all"));
    setAttr(this.all, "hidden", skipped.size ? null : "");
    setText(this.more, t("show_more_n", Math.min(LOT, wanted.length - shown.length)));
    setAttr(this.more, "hidden", wanted.length > shown.length ? null : "");
    setText(this.auto, t("back_auto"));
    setAttr(this.auto, "hidden", canEdit && !auto && count ? null : "");
    this.shown = shown.map(({id}) => id);
    const place = new Map(tiles.map(({id}, i) => [id, i]));
    for (const tile of shown) this.#drawRow(tile, place.get(tile.id));
    for (const id of this.#rows.keys()) if (!this.shown.includes(id)) this.#rows.delete(id);
    sync(this.list, this.shown.map(id => this.#rows.get(id).el));
    this.#paint();
  }

  #drawSketch(pages, name) {
    const {app, tiles} = this, {grid} = this.now, {t, view} = app;
    setAttr(this.screen, "aria-label", `${name}: ${t("n_cards", tiles.length)}`);
    const from = Math.max(0, pages.indexOf(this.page) + 1 - RAIL);
    this.rail.replaceChildren(icon("brand_lumio", 20), ...pages.slice(from, from + RAIL).map(page => h("span" + (page === this.page ? ".on" : ""), {}, icon(pageIcon(app, page), 18))));
    setAttr(this.stage, "style", !grid ? null : `grid-template:repeat(${grid.rows},minmax(0,1fr))/repeat(${grid.cols},minmax(0,1fr));gap:${6 / grid.cols}cqw`);
    const spots = grid ? tiles.map(({x, y, w, h}) => ({col: x, row: y, w, h})) : app.grid.packTiles(tiles);
    const drawn = tiles.slice(0, this.#lot).map(({id}, i) => {
      if (!this.#pieces.has(id)) this.#pieces.set(id, this.#withIcon(h("div.piece", {onclick: () => app.set({card: id})}, h("b")), 18));
      const piece = this.#pieces.get(id), {col, row, w, h: high} = spots[i];
      setAttr(piece.el, "style", `grid-column:${col + 1}/span ${w};grid-row:${row + 1}/span ${high}`);
      setText(piece.el.lastChild, this.#name(id));
      // A few cells of a fine grid have room for the icon only.
      setAttr(piece.el.lastChild, "hidden", grid && (w / grid.cols < .2 || high / grid.rows < .3) ? "" : null);
      piece.lit = view.card === id;
      return id;
    });
    const keep = new Set(drawn);
    for (const id of this.#pieces.keys()) if (!keep.has(id)) this.#pieces.delete(id);
    sync(this.stage, drawn.map(id => this.#pieces.get(id).el));
  }

  #withIcon(el, size) {
    const part = {el, size, icon: "", svg: icon("", size)};
    el.prepend(part.svg);
    return part;
  }

  /** Only what the live states change: icons, and which pieces are lit up. Same state, no write. */
  #paint() {
    const {app} = this;
    this.#states = app.hass.states;
    if (!app.ctx.panel.known) return;
    const set = (part, name) => {
      if (part.icon === name) return;
      const svg = icon(name, part.size);
      part.svg.replaceWith(svg);
      Object.assign(part, {icon: name, svg});
    };
    const iconFor = id => this.missing.has(id) ? "ui_warning" : iconOf(app, id);
    for (const [id, part] of this.#pieces) {
      set(part, iconFor(id));
      setAttr(part.el, "class", `piece${isOn(app, id) ? " on" : ""}${part.lit ? " lit" : ""}`);
    }
    for (const [id, part] of this.#rows) set(part, iconFor(id));
  }

  #rowOf(id) { return this.app.tree.byEntity.get(parseWidget(id)?.form ?? id)?.row; }
  #name(id) {
    const {app} = this, known = this.missing.has(id) || this.#rowOf(id);
    return known ? tileName(app, id) : app.hass.states[id]?.attributes.friendly_name || id;  // such as an entity of a Lumio panel
  }

  #drawRow(tile, i) {
    const {app, page, edit} = this, {t, ctx, hass, view} = app, {id} = tile, {grid} = this.now;
    const gone = this.missing.has(id), row = this.#rowOf(id), name = this.#name(id), lit = view.card === id;
    const wrong = !gone && (row ? statusOf(app, row).wrong.some(at => at.id === id && at.page === page) : !canPlace(hass, id, page, ctx).ok);
    const home = wrong && edit ? ownPage(hass, id, ctx) : page, moves = home !== page && canPlace(hass, id, home, ctx).ok;
    const of = row && !gone && row.items.length > 1 && rowName(app, row) !== name ? rowName(app, row) : "", size = `${tile.w}x${tile.h}`;
    if (!this.#rows.has(id)) {
      const words = [h("span"), h("small"), h("small.m-wrong")], card = h("button.cname", {"data-key": "card:" + id}, h("span", {}, words), h("small.csize"));
      this.#rows.set(id, {...this.#withIcon(card, 20), el: h("li", {}, card), nodes: {card}, words});
    }
    const {el, nodes, words} = this.#rows.get(id);
    // Made once, after that only what differs changes: a button keeps the focus while its card moves or gets another size.
    const node = (key, tag, props, ...children) => {
      const made = nodes[key] ||= h(tag, {"data-key": `${key}:${id}`}, ...children);
      for (const [prop, value] of Object.entries(props)) if (prop.startsWith("on")) made[prop] = value; else setAttr(made, prop, value);
      return made;
    };
    const say = (el, text) => { setText(el, text); setAttr(el, "hidden", text ? null : ""); };

    setAttr(el, "class", lit ? "lit" : null);
    say(words[0], name);
    say(words[1], of);
    say(words[2], wrong ? t("wrong_page") : "");
    say(nodes.card.lastElementChild, grid ? "" : times(size));  // cells of a fine grid are no sizes the user knows
    // What a touch does is no part of the layout: also on a fine grid, and on a page that is too long to be taken over.
    const tap = app.canEdit && !gone ? this.#taps.opens(ctx.panel.tap, id) : null, sizes = edit && !grid, solar = arrangeable(ctx.panel, id), own = !gone && canCustomize(app, id), opens = sizes || tap !== null || own;
    node("card", "", {"aria-expanded": opens ? String(lit) : null, "aria-pressed": opens ? null : String(lit), onclick: () => app.set({card: lit ? null : id})});
    const tools = [];
    if (lit && sizes) {
      const {all, only} = this.#sizes(tile), group = node("sizes", "span.sizes", {role: "radiogroup", "aria-label": `${t("size")} ${name}`, onkeydown: arrows});
      sync(group, all.map(({size: other, fits}) => node("size:" + other, "button", {role: "radio", "aria-checked": String(other === size), tabindex: other === size ? 0 : -1,
        disabled: fits ? null : "", onclick: () => this.#resize(id, other)}, times(other))));
      tools.push(group, node("up", "button.sq", {"aria-label": `${t("up")} ${name}`, disabled: i ? null : "", onclick: () => this.#move(id, -1)}, icon("ui_arrow_up", 18)),
        node("down", "button.sq", {"aria-label": `${t("down")} ${name}`, disabled: i < this.tiles.length - 1 ? null : "", onclick: () => this.#move(id, 1)}, icon("ui_arrow_down", 18)));
      if (only) { tools.push(node("only", "small", {})); setText(nodes.only, t("only_sizes", only)); }
    }
    if (lit && own) { tools.push(node("arrange", "button.btn", {disabled: solar || ctx.panel.online ? null : "", onclick: () => this.#customize(tile)})); setText(nodes.arrange, t("arrange")); }
    if (lit && tap !== null) {
      tools.push(node("tap", "button.fitem.switch", {role: "switch", "aria-checked": String(tap), "aria-label": `${t("tap")} ${name}`, disabled: ctx.panel.online ? null : "",
        onclick: () => this.#tap(id, !tap)}, h("span", {}, h("span"), h("small")), h("i")));
      setText(nodes.tap.firstChild.firstChild, t("tap"));
      setText(nodes.tap.firstChild.lastChild, t((tap ? "tap_on" : "tap_off") + (tapFlips(id) ? "_switch" : "")));
    }
    if (moves) { tools.push(node("home", "button.btn", {onclick: () => this.#moveHome(id, home)})); setText(nodes.home, t("move_to", pageName(app, home))); }
    if (tools.length) sync(node("edit", "div.edit", {}), tools);
    const drop = edit && node("drop", "button.sq", {"aria-label": `${t("remove")} ${name}`, onclick: () => this.#remove(id)}, icon("ui_close", 18));
    sync(el, [nodes.card, drop, tools.length > 0 && nodes.edit].filter(Boolean));
  }

  /** The four sizes, and after them any other this card has or had when it was saved: nobody loses a size by trying another one. */
  #sizes({id, w, h}) {
    const {panel} = this.app.ctx, before = this.app.draft.source.panel.grids[this.page] ? null : this.now.saved?.find(tile => tile.id === id);
    const all = new Map([...SIZES, [w, h], ...before ? [[before.w, before.h]] : []].map(([w, h]) => [`${w}x${h}`, {w, h}]));
    const steps = panel.energy?.[id], only = Array.isArray(steps) && steps.length ? steps : null;
    return {all: [...all].map(([size, wh]) => ({size, fits: !only || size === `${w}x${h}` || only.includes(widgetSize(wh))})), only: only && only.map(times).join(", ")};
  }

  // ---- focus ----

  get #active() { return this.el.getRootNode().activeElement; }

  /** The first of `keys` that can take the focus; what it was on may be gone, or cannot be pressed any more. */
  #focus(keys, was) {
    const [part] = (was || "").split(":"), id = was?.includes(":") && part !== "tab" && was.slice(was.lastIndexOf(":") + 1), other = {up: "down", down: "up"}[part];
    const all = [...this.el.querySelectorAll("[data-key]")].filter(el => !el.disabled && !el.hasAttribute("hidden"));
    for (const key of [...keys, other && `${other}:${id}`, id && "card:" + id, "pick", "add", "clear", "tab:" + this.page]) {
      const el = all.find(el => el.getAttribute("data-key") === key);
      if (!el) continue;
      if (el !== this.#active) el.focus();
      return;
    }
  }

  #more(byHand) {
    const first = this.shown.length;
    this.#lot += LOT;
    this.update();
    if (byHand) this.#focus(["card:" + this.shown[first]]);
  }

  // ---- changes: each is one call of the draft, then everybody draws ----

  /** says: the sentence for the toast; "" for none. */
  #done(focus, says, undo = true) {
    this.#next = focus;
    this.app.update();
    if (says) this.app.act.say(says, {undo});
  }
  #refused(why) { this.#done(null, this.app.t(why, pageName(this.app, this.page)), false); }

  /** Where the focus goes when these cards leave the list: the next one, else the one before. */
  #after(ids) {
    const gone = new Set(ids), last = this.shown.findLastIndex(id => gone.has(id));
    const left = [...this.shown.slice(last + 1), ...this.shown.slice(0, Math.max(0, last)).reverse()].filter(id => !gone.has(id));
    return left.length ? ["drop:" + left[0]] : [];
  }

  #removed(name, focus, {emptied, refused}) {
    const {app} = this;
    if (refused.length) this.#refused(refused[0].why);
    else this.#done(focus, app.t(emptied.length ? "removed_empty" : "removed_from", name, pageName(app, this.page)));
  }
  #remove(id) { this.#removed(this.#name(id), this.#after([id]), this.app.draft.remove([id], [this.page])); }
  #removeMissing() {
    const ids = [...this.missing];
    this.#removed(this.app.t("n_cards", ids.length), this.#after(ids), this.app.draft.removeMissing(this.page));
  }

  #resize(id, size) {
    const why = this.app.draft.resize(this.page, id, ...size.split("x").map(Number));
    if (why) this.#refused(why); else this.#done([`size:${size}:${id}`]);
  }
  #move(id, by) {
    const why = this.app.draft.move(this.page, id, by);
    if (why) this.#refused(why); else this.#done(by < 0 ? [`up:${id}`, `down:${id}`] : [`down:${id}`, `up:${id}`]);
  }
  #moveHome(id, to) {
    const {app} = this, name = this.#name(id), focus = this.#after([id]), why = app.draft.moveTo(id, this.page, to);
    if (why) { this.#done(null, app.t(why, pageName(app, why === "auto_long" ? this.page : to)), false); return; }
    this.#done(focus, app.t("moved", name, pageName(app, to)));
  }
  #customize(tile) { if (arrangeable(this.app.ctx.panel, tile.id)) this.#arrange(tile.id); else this.#look(tile, this.#name(tile.id)); }
  /** C-072: in the layout editor, which has what is saved. */
  #arrange(id) {
    const {app} = this;
    if (app.draft.dirty) app.act.say(app.t("arrange_first")); else app.act.editor(this.page, parseWidget(id).form);
  }
  /** C-073: at once as well, and right here: what is on a card is no part of the layout. */
  async #look({id, w, h}, name) {
    const {app, page} = this, {grid} = this.now;
    if (this.arranger?.isOpen) return;
    try {
      const {arrangeCard} = await import("./lumio-card-arranger.js?v=2");
      if (!this.el.isConnected || this.arranger?.isOpen) return;
      this.arranger = arrangeCard({from: this.el, hass: app.hass, lang: app.lang, panel: app.ctx.panel.panelId, name: `${name} · ${pageName(app, page)}`, tile: {id, w, h}, grid, look: lookOf(app),
        closed: said => { this.arranger = null; if (said) app.act.say(said); }});
    } catch (error) {
      console.error("Lumio card look", error);
      app.act.say(app.t("tap_fail"));
    }
  }
  /** At once, not with Save: see lumio-card-tap.js. */
  async #tap(id, opens) {
    const {app} = this, {panelId, tap} = app.ctx.panel;
    const went = await this.#taps.set(tap, panelId, id, opens, (...call) => app.hass.callService(...call, undefined, false), () => { this.#key = []; app.update(); });
    if (!went) app.act.say(app.t("tap_fail"));
  }
  #backToAuto() {
    this.app.draft.backToAuto(this.page);
    this.#done(["clear"], this.app.t("back_auto_done", pageName(this.app, this.page)));
  }
}

/** @returns {{el: HTMLElement, update: () => void}} a part of the page, see App.parts */
export const panelPreview = app => new Preview(app);
