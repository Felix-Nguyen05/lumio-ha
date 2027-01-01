// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// PLAN-098 Q2: what the user changed on the Devices page and has not saved. One draft per panel, kept while the page is
// open, also when Home Assistant builds the card anew. A `why` is a key of lumio-manage-text.js.
//
// A page is {tiles, grid}: tiles null = the panel arranges it; grid null = the ordinary board, else a fine grid (layout v3)
// whose tiles have x and y. The draft holds the edited pages only, each as a whole; everything else is the panel's.
import {PAGE_TILES, autoTiles, boards, canPlace, defaultSize, onScreen, ownPage} from "./lumio-manage-data.js?v=13";
import {parseWidget} from "./lumio-room-core.js?v=14";

// LayoutConfig 25: MAX_TOTAL_TILES, MAX_PAGES. The panel counts every saved page, also those that are not on its rail.
export const ALL_TILES = 512, ALL_PAGES = 64;
// client.py sends at most 64 KiB, and a signed frame carries the command in base64 (4/3) with some claims around it.
export const MAX_CHARS = 48000;
const CAMERAS = "lumio_cameras", HOME = "home", SAVED_MS = 2500;

const AUTO = Object.freeze({tiles: null, grid: null});
const sorted = value => value && Object.entries(value).sort();
const same = (a, b) => a === b || JSON.stringify([a.tiles && a.tiles.map(sorted), sorted(a.grid)]) === JSON.stringify([b.tiles && b.tiles.map(sorted), sorted(b.grid)]);
const pageOf = (layout, page) => Object.hasOwn(layout.pages, page) ? {tiles: layout.pages[page], grid: layout.grids[page] ?? null} : AUTO;
// A page takes one energy tile of each form, whatever its style (C-034).
const keyOf = id => parseWidget(id)?.form ?? id;
const flow = ({id, w, h}) => ({id, w, h});
const unique = values => [...new Set(values)];
// The layout with the edited pages in it.
function laid(layout, edits) {
  const pages = {...layout.pages}, grids = {...layout.grids};
  for (const [page, {tiles, grid}] of Object.entries(edits)) {
    if (tiles) pages[page] = tiles; else delete pages[page];
    if (grid) grids[page] = grid; else delete grids[page];
  }
  return {pages, grids};
}

const FAILURES = {not_loaded: "fail_offline", disconnected: "fail_offline", timeout: "fail_timeout", busy: "fail_busy", stale_revision: "changed",
  invalid_args: "fail_rejected", unsupported: "fail_rejected", layout_v3_unsupported: "fail_rejected", command_failed: "fail_rejected"};

class Draft {
  state = "idle";    // idle, saving, saved (for 2.5 s), failed
  error = "";        // why it failed
  skipped = [];      // [{page, id}] the panel took the last save but not everything of these tiles
  onChange = null;   // called when a save ends, which no hass update tells
  #base = null;      // {revision, pages, grids} the edits start from
  #edits = {};       // page: {tiles, grid}
  #undo = [];        // earlier #edits, one per step of the user
  #flight = null;    // the last save: {revision, edits, mark, done, landed}
  #auto = {screen: null, pages: {}};
  #view = {};

  /** Called with every hass: takes over what the panel reports. */
  sync(hass, ctx, grid) {
    Object.assign(this, {hass, source: ctx, grid});
    const {panel} = ctx, flight = this.#flight;
    if (!panel?.known) return;
    if (!this.#base) this.#base = panel;
    // The panel counts each accepted save up by one, so that revision is ours. After a time-out only the content can tell.
    const ours = flight && !flight.landed && panel.revision === flight.revision + 1
      && (flight.done || Object.entries(flight.edits).every(([page, value]) => same(value, pageOf(panel, page))));
    if (ours) {
      this.#land(panel);
      if (this.state === "failed") this.#end("saved", "", false);
    } else this.#follow();
  }

  // Someone else changed the layout. Without edits, or when they made the same ones, there is nothing to ask the user.
  #follow() {
    const {panel} = this.source, flight = this.#flight;
    if (this.state === "saving" || !panel?.known || panel.revision === this.#base.revision) return;
    if (flight?.done && !flight.landed && panel.revision === flight.revision) return;  // our save is on its way back to us
    if (this.#dirtyPages().every(page => same(this.#edits[page], pageOf(panel, page)))) this.#rebase(panel);
  }

  // Edits are whole pages: one that says what the old layout said must not hold on to it, one that says what the new one says is done.
  #rebase(next) {
    const old = this.#base;
    const keep = edits => Object.fromEntries(Object.entries(edits).filter(([page, value]) => !same(value, pageOf(old, page)) && !same(value, pageOf(next, page))));
    this.#base = next;
    this.#edits = keep(this.#edits);
    this.#undo = this.#undo.map(keep);
  }

  // The save is the panel's layout now. An edit since then that went back to the old layout is an edit against the saved one.
  #land(next) {
    const flight = this.#flight;
    this.#base = {revision: flight.revision + 1, ...laid(this.#base, flight.edits)};
    this.#undo = this.#undo.slice(flight.mark);  // what was saved is no longer undone, what came after it is
    flight.mark = 0;
    flight.landed = !!next;
    this.#rebase(next || this.#base);
  }

  #value(page) { return this.#edits[page] ?? pageOf(this.#base, page); }
  #dirtyPages() { return Object.keys(this.#edits).filter(page => !same(this.#edits[page], pageOf(this.#base, page))); }

  // autoTiles walks through the whole house: once per page until something it depends on changes.
  #autoTiles(page) {
    const screen = onScreen(this.hass, this.ctx);
    if (this.#auto.screen !== screen) this.#auto = {screen, pages: {}};
    return this.#auto.pages[page] ||= autoTiles(this.hass, page, this.source);
  }

  /** ctx for lumio-manage-data.js with the draft as the panel's layout; the same object until something changes. */
  get ctx() {
    const {labels, registry, panel} = this.source, key = [labels, registry, panel, this.#base, this.#edits];
    if (this.#view.key?.every((part, i) => part === key[i])) return this.#view.ctx;
    if (!this.#base) return this.source;
    this.#view = {key, ctx: {labels, registry, panel: {...panel, ...laid(this.#base, this.#edits)}}};
    return this.#view.ctx;
  }

  /** What a page shows. auto: arranged by the panel, `tiles` is what it puts there. saved: the tiles before the edits, or null. */
  page(page) {
    if (!this.#base) return {tiles: [], auto: false, grid: null, saved: null};
    const {tiles, grid} = this.#value(page);
    return {tiles: tiles ?? this.#autoTiles(page), auto: !tiles, grid, saved: pageOf(this.#base, page).tiles};
  }

  /** The Cameras board divides itself by the number of cameras until it is saved. The first edit ends that: tell the user before. */
  losesCameraWall(page) {
    return page === CAMERAS && !!this.#base && !this.#value(page).tiles && this.#autoTiles(page).length > 0;
  }

  // ---- editing: every call below is one step to undo, and none when nothing changed ----

  #commit(changes) {
    const changed = [...changes].filter(([page, value]) => !same(value, this.#value(page)));
    if (!changed.length) return false;
    this.#undo.push(this.#edits);
    this.#edits = {...this.#edits, ...Object.fromEntries(changed)};
    if (this.state !== "saving") Object.assign(this, {state: "idle", error: "", skipped: []});
    return true;
  }

  #count(changes) {
    let tiles = 0;
    for (const page of new Set([...Object.keys(this.#base.pages), ...Object.keys(this.#edits), ...changes.keys()])) tiles += (changes.get(page) ?? this.#value(page)).tiles?.length || 0;
    // The Home page Home Assistant keeps takes its place too, until the user's own replaces it.
    return tiles + ((changes.get(HOME) ?? this.#value(HOME)).tiles ? 0 : this.source.panel.autoHome?.length || 0);
  }

  // The page as a list to change. An arranged one is copied first, as the panel's own editor does; a too long one cannot be.
  #open(changes, page) {
    const now = changes.get(page) ?? this.#value(page);
    if (now.tiles) return {value: now, why: ""};
    const tiles = this.#autoTiles(page), value = {tiles, grid: null};
    const why = tiles.length > PAGE_TILES ? "auto_long" : this.#count(new Map(changes).set(page, value)) > ALL_TILES ? "total_full" : "";
    return {value, why};
  }

  // A tile with a place on this page's grid, or null. Sizes are those of the 4×3 board, given in cells of the grid.
  #placed(value, tile) {
    if (!value.grid) return flow(tile);
    const {cols, rows} = value.grid;
    for (const {w, h} of [tile, {w: 1, h: 1}]) {
      const size = {w: Math.max(1, Math.round(w * cols / 4)), h: Math.max(1, Math.round(h * rows / 3))};
      const spot = this.grid.gridSpot(value.tiles, value.grid, size.w, size.h);
      if (spot) return {...tile, ...spot, ...size};
    }
    return null;
  }

  // Puts a tile at the end of a page of `changes`; answers why not.
  #put(changes, page, tile) {
    const {value, why} = this.#open(changes, page);
    if (why) return why;
    if (value.tiles.length >= PAGE_TILES) return "full";
    if (this.#count(new Map(changes).set(page, value)) >= ALL_TILES) return "total_full";
    const put = this.#placed(value, tile);
    if (!put) return "grid_full";
    changes.set(page, {...value, tiles: [...value.tiles, put]});
    return "";
  }

  #has(changes, page, id) {
    const {tiles} = changes.get(page) ?? this.#value(page);
    return (tiles ?? this.#autoTiles(page)).some(tile => keyOf(tile.id) === keyOf(id));
  }

  /** wanted: [{id, page}]. What fits is added, also when other parts do not. @returns {{added, already, refused: {id, page, why}[]}} */
  add(wanted) {
    const result = {added: [], already: [], refused: []}, changes = new Map();
    if (!this.#base) return result;
    for (const {id, page} of wanted) {
      if (this.#has(changes, page, id)) { result.already.push({id, page}); continue; }
      const why = this.#put(changes, page, {id, ...defaultSize(id)});
      if (why) result.refused.push({id, page, why}); else result.added.push({id, page});
    }
    this.#commit(changes);
    return result;
  }

  /** From the given pages, or from every page on the rail. @returns {{pages: string[], emptied: string[], refused: {page, why}[]}} */
  remove(ids, pages) {
    const result = {pages: [], emptied: [], refused: []}, changes = new Map(), gone = new Set(ids);
    if (!this.#base) return result;
    for (const page of pages ?? boards(this.hass, this.source.panel).map(board => board.id)) {
      if (!this.page(page).tiles.some(tile => gone.has(tile.id))) continue;
      const {value, why} = this.#open(changes, page);
      if (why) { result.refused.push({page, why}); continue; }
      const tiles = value.tiles.filter(tile => !gone.has(tile.id));
      changes.set(page, {...value, tiles});
      result.pages.push(page);
      if (!tiles.length) result.emptied.push(page);
    }
    this.#commit(changes);
    return result;
  }

  /** From a page that cannot show it to one that can, by default the one it belongs on. @returns {string} why not, or "" */
  moveTo(id, from, to = ownPage(this.hass, id, this.source)) {
    if (!this.#base || from === to) return "";
    const changes = new Map(), {value, why} = this.#open(changes, from), tile = value.tiles.find(tile => tile.id === id);
    if (why || !tile) return why;
    changes.set(from, {...value, tiles: value.tiles.filter(other => other !== tile)});
    if (!this.#has(changes, to, id)) {
      const scale = (cells, all, most) => value.grid ? Math.min(most, Math.max(1, Math.round(cells * most / all))) : cells;
      const refused = this.#put(changes, to, {...tile, w: scale(tile.w, value.grid?.cols, 4), h: scale(tile.h, value.grid?.rows, 3)});
      if (refused) return refused;
    }
    this.#commit(changes);
    return "";
  }

  /** Tiles whose entity Home Assistant no longer has. Give ctx.registry, else what is only turned off counts as gone too. */
  missing(page) {
    return (this.#base && this.#value(page).tiles || []).map(tile => tile.id).filter(id => canPlace(this.hass, id, undefined, this.source).why === "missing_card");
  }

  removeMissing(page) { return this.remove(this.missing(page), [page]); }

  // Changes the list of one page; `change` gets a copy and may answer false.
  #edit(page, change) {
    if (!this.#base) return "";
    const {value, why} = this.#open(new Map(), page);
    if (why) return why;
    const tiles = [...value.tiles];
    if (change(tiles, value) !== false) this.#commit([[page, {...value, tiles}]]);
    return "";
  }

  /** Not on a fine grid, where sizes and places are the layout editor's. @returns {string} why not, or "" */
  resize(page, id, w, h) {
    return this.#edit(page, (tiles, {grid}) => {
      const at = tiles.findIndex(tile => tile.id === id);
      if (grid || at < 0) return false;
      tiles[at] = {...tiles[at], w, h};
    });
  }

  /** by: -1 one up, 1 one down. */
  move(page, id, by) {
    return this.#edit(page, (tiles, {grid}) => {
      const at = tiles.findIndex(tile => tile.id === id);
      if (grid || at < 0 || !tiles[at + by]) return false;
      tiles.splice(at + by, 0, ...tiles.splice(at, 1));
    });
  }

  clear(page) { if (this.#base) this.#commit([[page, {tiles: [], grid: this.#value(page).grid}]]); }

  backToAuto(page) { if (this.#base) this.#commit([[page, AUTO]]); }

  undo() {
    if (this.state === "saving" || !this.#undo.length) return;
    this.#edits = this.#undo.pop();
    Object.assign(this, {state: "idle", error: "", skipped: []});
    this.#follow();
  }

  get canUndo() { return this.state !== "saving" && this.#undo.length > 0; }

  // ---- against what is saved ----

  get dirty() { return !!this.#base && this.#dirtyPages().length > 0; }

  /** Steps left to undo (D-028 §11, 13); 0 when the draft is what is saved. */
  get changeCount() { return this.dirty ? Math.max(1, this.#undo.length) : 0; }

  /** The layout was changed elsewhere while there are edits: saving waits for takeRemote or keepMine. */
  get stale() {
    const {panel} = this.source, flight = this.#flight;
    return !!this.#base && panel.known && this.state !== "saving" && panel.revision !== this.#base.revision
      && !(flight?.done && !flight.landed && panel.revision === flight.revision);
  }

  /** Pages left without tiles. The panel cannot keep one: saving makes it arrange the page again. */
  get emptyPages() { return this.#base ? this.#dirtyPages().filter(page => this.#edits[page].tiles?.length === 0) : []; }

  /** Both sides against the layout the edits started from. what: manual, auto, added, removed, resized {from, to}, or order. */
  diff() {
    if (!this.#base) return {panel: [], mine: []};
    const read = layout => page => pageOf(layout, page);
    return {panel: this.#compare(read(this.source.panel), Object.keys(this.source.panel.pages)), mine: this.#compare(page => this.#value(page), Object.keys(this.#edits))};
  }

  #compare(read, pages) {
    return unique([...Object.keys(this.#base.pages), ...pages]).flatMap(page => {
      const old = pageOf(this.#base, page), now = read(page);
      if (same(old, now)) return [];
      if (!old.tiles || !now.tiles) return [{page, what: now.tiles ? "manual" : "auto"}];
      const before = new Map(old.tiles.map(tile => [tile.id, tile])), after = new Map(now.tiles.map(tile => [tile.id, tile]));
      const size = ({w, h}) => w + "x" + h, stay = ids => ids.filter(id => before.has(id) && after.has(id));
      const found = [
        ...now.tiles.filter(({id}) => !before.has(id)).map(({id}) => ({page, what: "added", id})),
        ...old.tiles.filter(({id}) => !after.has(id)).map(({id}) => ({page, what: "removed", id})),
        ...stay([...after.keys()]).filter(id => size(before.get(id)) !== size(after.get(id))).map(id => ({page, what: "resized", id, from: size(before.get(id)), to: size(after.get(id))}))];
      // Also a tile that only moved on a grid, or got another name there: the pages differ and nothing above says so.
      const reordered = stay([...before.keys()]).join() !== stay([...after.keys()]).join();
      return reordered || !found.length ? [...found, {page, what: "order"}] : found;
    });
  }

  takeRemote() {
    if (!this.#base || this.state === "saving") return;
    this.#base = this.source.panel;
    this.#edits = {};
    this.#undo = [];
    Object.assign(this, {state: "idle", error: "", skipped: []});
  }

  /** The next save replaces the pages the user edited, and only those: the others are the panel's new ones. */
  keepMine() {
    if (!this.#base || this.state === "saving") return;
    this.#rebase(this.source.panel);
    Object.assign(this, {state: "idle", error: ""});
  }

  // ---- saving ----

  /** Why Save does nothing now, or null. "empty" only asks: save() takes it with emptyOk. @returns {?{why, page?}} */
  get blocked() {
    if (this.state === "saving") return {why: "saving"};
    if (!this.dirty) return {why: "clean"};
    if (!this.source.panel.online) return {why: "fail_offline"};
    if (this.stale) return {why: "changed"};
    const long = this.#dirtyPages().find(page => this.#edits[page].tiles?.length > PAGE_TILES);
    if (long) return {why: "full", page: long};
    if (this.#count(new Map()) > ALL_TILES) return {why: "total_full"};
    if (Object.keys(this.ctx.panel.pages).length > ALL_PAGES) return {why: "pages_full"};
    if (JSON.stringify(this.payload()).replace(/[^\0-\x7f]/g, "\\u0000").length > MAX_CHARS) return {why: "too_big"};
    return this.emptyPages.length ? {why: "empty", page: this.emptyPages[0]} : null;
  }

  /** `layout` for lumio_panel.set_layout: the edited pages only. */
  payload() {
    const pages = {}, grids = {}, changed = this.#dirtyPages();
    for (const page of changed) {
      const {tiles, grid} = this.#edits[page], kept = tiles?.length ? grid : null;  // the panel refuses a grid without tiles
      pages[page] = tiles || [];
      if (!same({tiles: null, grid: kept}, {tiles: null, grid: pageOf(this.#base, page).grid})) grids[page] = kept || {};
    }
    const fine = Object.keys(grids).length > 0 || Object.keys(this.#base.grids).length > 0 || changed.some(page => this.#edits[page].grid);
    return {version: fine && this.source.panel.version >= 3 ? 3 : 2, revision: this.#base.revision, pages, ...(Object.keys(grids).length ? {grids} : {})};
  }

  /**
   * send(layout) calls the service and answers its response. Edits made meanwhile stay unsaved.
   * @returns {Promise<?{why, page?}>} what `blocked` says, or null when it was sent; the outcome is in state and error.
   */
  async save(send, {emptyOk = false} = {}) {
    const empty = this.emptyPages;
    if (this.blocked && !(this.blocked.why === "empty" && emptyOk)) return this.blocked;
    if (empty.length) this.#commit(empty.map(page => [page, AUTO]));
    if (!this.dirty) { this.#end("saved"); return null; }  // an arranged page was cleared, and now is as it was
    const flight = this.#flight = {revision: this.#base.revision, mark: this.#undo.length, done: false, landed: false,
      edits: Object.fromEntries(this.#dirtyPages().map(page => [page, this.#edits[page]]))};
    const layout = this.payload();
    Object.assign(this, {state: "saving", error: "", skipped: []});
    let response, failure = "";
    try {
      response = await send(layout);
    } catch (err) {
      failure = FAILURES[err?.translation_key] || "fail_ha";
    }
    if (!failure || flight.landed) {
      flight.done = true;
      if (!flight.landed) {
        this.#land();  // the panel's own report follows; until then the layout is what was sent, one revision on
      }
      const ignored = Array.isArray(response?.ignored) ? response.ignored : [];
      const tiles = ignored.map(path => /^pages\/([^/]+)\/([^/]+)\//.exec(path)).filter(Boolean).map(([, page, id]) => page + "/" + id);
      this.skipped = unique(tiles).map(tile => ({page: tile.slice(0, tile.indexOf("/")), id: tile.slice(tile.indexOf("/") + 1)}));
      this.#end("saved");
    } else this.#end("failed", failure);
    return null;
  }

  #end(state, error = "", tell = true) {
    Object.assign(this, {state, error});
    this.#follow();
    if (state === "saved") {
      const {skipped} = this;
      setTimeout(() => {
        if (this.state !== "saved" || this.skipped !== skipped || skipped.length) return;  // skipped tiles stay on show until the next edit
        this.state = "idle";
        this.onChange?.();
      }, SAVED_MS);
    }
    if (tell) this.onChange?.();
  }
}

const drafts = new Map();  // device id of the panel: Draft

/** The panel's draft, brought up to date. grid: {gridSpot} of lumio-panel.js. Call it with every hass. */
export function draftFor(hass, ctx, grid) {
  const {panelId} = ctx.panel;
  if (!drafts.has(panelId)) drafts.set(panelId, new Draft());
  const draft = drafts.get(panelId);
  draft.sync(hass, ctx, grid);
  return draft;
}

/** Panels with unsaved changes, for the dot in the panel picker. */
export const unsavedPanels = () => [...drafts].filter(([, draft]) => draft.dirty).map(([panelId]) => panelId);
