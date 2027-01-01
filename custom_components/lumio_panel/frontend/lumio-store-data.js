// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// PLAN-097 G9: what the store page knows and does, without a DOM (D-029 part B, contract C-036). The panel is the source of truth:
// a command only gives a number `n`; how it went is read from the panel's state.
import {textsFor} from "./lumio-store-text.js?v=5";

export const FIRST = "1.0.0";  // the first Lumio with the store
export const DEFAULTS = {theme: "theme-default", icons: "icons-default", sfx: "sfx-default", tiles: "tiles-default", scene: "scene-default"};  // a set has none: it is only a list of the others
const NAMES = {theme: "def_theme", icons: "def_icons", sfx: "def_sfx", tiles: "def_tiles", scene: "def_scene"};
const HERE = ["sfx", "scene"];  // these are tried on the panel itself
// How long a job may be gone from the state before its outcome must have shown: theme, packs and pack_job come in frames of their own.
const GRACE = 3000, UNSEEN = 10000, NEWS = 6000;
const ERRORS = {storage_full: "e_space", bad_signature: "e_bad", bad_pack: "e_bad", network: "e_net", ha_offline: "e_net",
  busy: "e_busy", wait_timeout: "e_wait", just_updated: "e_new", lost: "e_lost", too_many: "e_many", up_to_date: "e_have", io_error: "e_save"};
const FULL = ["storage_full", "too_many"];  // a pack less on the panel helps
const UNSURE = ["timeout", "disconnected"];  // the panel may have taken the command: read its state first

const older = (a, b) => {
  const [x, y] = [a, b].map(text => String(text).split(/[.-]/).slice(0, 3).map(part => parseInt(part, 10) || 0));
  for (let i = 0; i < 3; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) < (y[i] || 0);
  return false;
};

/** @param {{call: (message: object) => Promise, lang?: number, seen?: string[]|null, onChange?: () => void, now?: () => number,
 *    later?: (run: () => void, ms: number) => any}} options seen: packs this browser has shown, null when it cannot remember */
export class Store {
  ready = false; broken = false; connected = true;
  catalog = {packs: [], revoked: [], fetched_at: null, stale: false, status: "offline"};
  panels = [];             // sorted by name: {id, name, available, supported, version, packs, job, error, theme, icons, sfx, tiles, scene, set}
  ops = new Map();         // panel -> the command of this page that is still going on
  failures = new Map();    // "panel pack" -> {code, needKb, limit, mode, keep}
  batch = null;            // the last press of "Use": {pack, entries: Map(panel -> {n, result, undone}), undone: null|number, previous}
  news = null;             // a short sentence at the bottom: {text, icon}
  spoken = "";             // what screen readers hear instead of the bottom line
  // what is on screen
  filter = "all"; everyone = false; open = null; back = null; picture = 0; picked = new Set(); keep = false; tab = "store"; unfolded = new Set(); asking = null;
  fresh = new Set(); first = new Set();
  #rows = new Map(); #names = {};

  constructor({call, lang = 0, seen = null, onChange = () => {}, now = Date.now, later = (run, ms) => setTimeout(run, ms)}) {
    Object.assign(this, {call, seen, onChange, now, later});
    this.language(lang);
  }
  language(lang) { this.lang = lang; this.t = textsFor(lang); }

  // ---- what comes in ----

  /** Without Home Assistant nothing here can end: what the panels did meanwhile comes with their next rows. */
  online(connected) {
    if (this.connected && !connected) for (const op of this.ops.values()) Object.assign(op, {dropped: true, gone: 0});
    this.connected = connected;
  }

  takeCatalog(list) {
    const known = this.seen && new Set(this.seen);
    this.catalog = {...list, packs: list.packs.filter(row => row.type !== "intro").map(row => ({id: row.package.slice("lumio-pack-".length), type: row.type, names: row.name, desc: row.desc, size: row.size,
      version: row.versionCode, needs: row.min_panel_name, license: row.license, icons: row.icon_count, thumb: row.thumb?.sha256,
      pictures: (row.images || []).map(image => image.sha256), cached: row.cached}))};
    // New ones stand first, and stay there after they were opened. The first visit has nothing to compare with.
    if (known?.size) for (const {id} of this.catalog.packs) if (!known.has(id) && !this.first.has(id)) { this.fresh.add(id); this.first.add(id); }
    if (this.open && !this.pack(this.open).listed) this.close();
  }
  takePanel(row) {
    const before = this.#rows.get(row.device_id);
    // Right after a panel connects its packs are still on their way.
    this.#rows.set(row.device_id, {...row, packs: row.packs ?? before?.packs ?? null});
    this.#sort();
    this.#settle(row.device_id);
  }
  /** names: {device_id: name} of the devices Home Assistant still has. */
  takeNames(names) { this.#names = names; this.#sort(); }
  #sort() {
    this.panels = [...this.#rows.values()].filter(row => Object.hasOwn(this.#names, row.device_id)).map(row => ({
      id: row.device_id, name: this.#names[row.device_id], available: row.available && (row.supported === false || !!row.packs), supported: row.supported,
      version: row.sw_version || "", packs: row.packs, job: row.pack_job?.job ?? null, error: row.pack_job?.error ?? null,
      theme: row.theme, icons: row.icon_set, sfx: row.sfx_set, tiles: row.tile_set, scene: row.scene_set, set: row.look_set})).sort((a, b) => a.name.localeCompare(b.name) || (a.id < b.id ? -1 : 1));
    if (this.single) this.picked = new Set([this.panels[0].id]);
  }

  // ---- packs and panels ----

  get single() { return this.panels.length === 1; }
  panel(id) { return this.panels.find(panel => panel.id === id); }
  #default(type) {
    return {id: DEFAULTS[type], type, base: true, listed: true, cached: true, version: null, size: 0,
      name: this.t(NAMES[type]), text: this.t(NAMES[type] + "_d")};
  }
  /** Also one that left the store: a panel still knows its name. */
  pack(id) {
    const type = Object.keys(DEFAULTS).find(key => DEFAULTS[key] === id), language = this.lang ? "en" : "vi";
    if (type) return this.#default(type);
    const row = this.catalog.packs.find(pack => pack.id === id);
    if (row) return {...row, listed: true, name: row.names[language], text: row.desc[language]};
    const kept = this.panels.map(panel => this.installed(panel, id)).find(Boolean);
    return {id, type: kept?.type || String(id).split("-")[0], listed: false, name: kept?.name?.[language] || String(id), text: "", size: (kept?.kb || 0) * 1024};
  }
  list(type) {
    const packs = this.catalog.packs.filter(pack => pack.type === type).map(pack => this.pack(pack.id));
    return [...packs.sort((a, b) => this.first.has(b.id) - this.first.has(a.id)), ...DEFAULTS[type] ? [this.#default(type)] : []];
  }
  installed(panel, id) { return panel.packs?.installed.find(pack => pack.id === id); }
  withdrawn(id, version) { return this.catalog.revoked.some(row => row.id === id && version <= row.max_version); }
  /** The version on the panel that it may use without the network. */
  has(panel, pack) { const kept = this.installed(panel, pack.id); return kept && !this.withdrawn(pack.id, kept.v) ? kept : null; }
  /** What a panel uses of a type; undefined: no set as a whole. */
  current(panel, type) { const id = panel[type]; return !id || id === "default" ? DEFAULTS[type] : id; }
  /** A panel of before a type says nothing about it: it has its own, and none of these. */
  knows(panel, type) { return ["theme", "icons"].includes(type) || !!panel[type]; }
  uses(panel, pack) { return this.knows(panel, pack.type) && this.current(panel, pack.type) === pack.id; }
  fits(panel, pack) { return !pack.needs || !older(panel.version, pack.needs); }
  away(pack) { return !pack.cached && this.catalog.status === "offline"; }
  behind(panel, pack) { return !pack.base && (this.installed(panel, pack.id)?.v ?? pack.version) < pack.version; }
  /** The panel has an old version and can get the new one now. */
  updatable(panel, pack) { return this.behind(panel, pack) && this.fits(panel, pack) && !this.away(pack); }
  get reachable() { return this.panels.filter(panel => panel.available && panel.supported); }

  /** What a panel is doing: its own report, or the command of this page that it has not reported yet. */
  work(panel) {
    if (panel.job) return panel.job;
    const op = this.ops.get(panel.id);
    return op ? {id: op.pack, mode: op.mode, phase: op.seen || op.ready ? "applying" : "downloading", pct: 0, unsaid: true} : null;
  }

  /** One panel for one pack (D-029 part B §4): {kind: off|can|busy|used, text, action?, percent?, bad?, update?}. */
  row(panel, pack) {
    const {t} = this, work = this.work(panel), using = this.uses(panel, pack), id = this.current(panel, pack.type), now = id ? t("s_now", this.pack(id).name) : t("s_free");
    if (!this.connected) return using ? {kind: "off", text: t("s_this"), used: true} : {kind: "off", text: now};
    if (!panel.available) return {kind: "off", text: t("s_offline")};
    if (!panel.supported) return {kind: "off", text: t("s_need", FIRST)};
    if (!this.knows(panel, pack.type)) return {kind: "off", text: pack.needs ? t("s_need", pack.needs) : t("s_no_" + pack.type)};
    if (work && (work.id !== pack.id || work.mode === "back" || work.phase === "reverting")) return {kind: "off", text: this.#elsewhere(work)};
    if (work) {
      const cancel = work.unsaid ? undefined : ["cancel", "cancel"];
      if (work.phase === "previewing") return {kind: "busy", text: t("s_trying")};
      if (work.phase === "waiting") return {kind: "busy", text: t(work.mode === "try" ? "s_wait_try" : "s_wait"), action: cancel};
      if (work.phase === "downloading" && !pack.base) return {kind: "busy", text: t("s_loading", work.pct ?? 0), percent: work.pct ?? 0, action: cancel};
      return {kind: "busy", text: t("s_apply")};
    }
    const failure = this.failures.get(panel.id + " " + pack.id);
    if (using && (failure?.code === "up_to_date" || !this.updatable(panel, pack))) {
      return {kind: "used", used: true, text: t("s_this") + (this.behind(panel, pack) && !this.fits(panel, pack) ? ` · ${t("s_new_need", pack.needs)}` : "")};
    }
    if (!pack.base && !this.has(panel, pack)) {
      if (!this.fits(panel, pack)) return {kind: "off", text: t("s_need", pack.needs)};
      if (this.away(pack)) return {kind: "off", text: t("s_net")};
    }
    if (failure) {
      const {code} = failure, full = FULL.includes(code);
      return {kind: "can", bad: code !== "up_to_date", update: using, text: this.failure(failure, pack),
        action: ["just_updated", "needs_app", "up_to_date"].includes(code) ? undefined : full && panel.packs.installed.length ? ["see", "see_packs"] : ["retry", "retry"]};
    }
    if (using) return {kind: "can", update: true, text: t("s_update")};
    return {kind: "can", text: now, action: pack.base || HERE.includes(pack.type) ? undefined : ["try", "try"]};
  }
  #elsewhere({mode, phase}) {
    return this.t(mode === "back" || phase === "reverting" ? "s_back" : phase === "previewing" ? "s_other_try"
      : phase === "waiting" ? mode === "try" ? "s_other_wait_try" : "s_other_wait" : phase === "downloading" ? "s_other" : "s_apply");
  }
  failure({code, needKb, limit}, pack) {
    if (code === "needs_app" && pack.needs) return this.t("s_need", pack.needs);
    return this.t(Object.hasOwn(ERRORS, code) ? ERRORS[code] : "e_other", code === "too_many" ? limit || 32 : this.mb((needKb || 1) * 1024));
  }
  /** Megabytes with one decimal, never less than what is asked for. */
  mb(bytes) { return (Math.max(1, Math.ceil(bytes / 1048576 * 10 - 1e-9)) / 10).toFixed(1).replace(".", this.lang ? "." : ","); }

  changeable(pack) { return this.panels.filter(panel => this.row(panel, pack).kind === "can"); }
  chosen(pack) { return this.changeable(pack).filter(panel => this.picked.has(panel.id)); }
  /** Panels whose own wallpaper this pack would replace, also those not ticked: "Try" follows the switch, too. */
  ownWallpaper(pack) {
    return pack.type !== "theme" || pack.base || !this.connected ? [] : this.changeable(pack).filter(panel => panel.packs.custom_wallpaper && !this.row(panel, pack).update);
  }

  // ---- commands ----

  #send(panel, op, cmd, args) {
    this.ops.set(panel.id, op);
    Object.assign(op, {n: null, before: {job: panel.job?.n, error: panel.error?.n}});
    this.call({type: "lumio_panel/packs/command", device_id: panel.id, cmd, args}).then(reply => {
      if (Number.isInteger(reply?.n)) op.n = reply.n; else op.unsure = true;
    }, err => {
      // A string is the panel's answer. A number is the connection of this page: nobody knows whether the command arrived.
      if (typeof err?.code === "string" && !UNSURE.includes(err.code)) op.refused = err.code; else op.unsure = true;
    }).then(() => {
      if (this.ops.get(panel.id) !== op) return;
      if (op.refused) this.#finish(panel.id, op, op.refused); else this.#settle(panel.id);
      this.onChange();
    });
  }

  /** "Use" on the ticked panels, "Try" or a second attempt on one of them. */
  install(pack, panels, mode, {retry = false} = {}) {
    if (!panels.length) return;
    let batch = null;
    if (mode === "use") {
      if (retry && this.batch?.pack === pack.id && this.batch.undone === null) batch = this.batch;
      else this.batch = batch = {pack: pack.id, entries: new Map(), undone: null, previous: this.batch};
      this.news = null;
    }
    this.spoken = "";
    for (const panel of panels) {
      const key = panel.id + " " + pack.id, failure = this.failures.get(key), keep = this.keep || (retry && !!failure?.keep), kept = this.has(panel, pack);
      // Without the network, when the new version needs a newer app or has left the store, the panel uses the version it has.
      const version = !pack.base && kept && (failure?.code === "up_to_date" || !this.updatable(panel, pack)) ? kept.v : pack.version;
      const args = {id: pack.id, mode, ...pack.base ? {} : {version}};
      // Missing means "keep" to the panel, and then the picture of the theme does not show either.
      if (pack.type === "theme" && !pack.base) args.keep_wallpaper = keep && panel.packs.custom_wallpaper;
      this.failures.delete(key);
      batch?.entries.set(panel.id, {n: null, result: null, undone: false});
      if (!this.single) this.picked.delete(panel.id);
      this.#send(panel, {pack: pack.id, mode, version, keep, batch, ready: pack.base || kept?.v === version, update: this.uses(panel, pack)}, "pack_install", args);
    }
    if (mode === "use" && !retry) this.keep = false;
    this.onChange();
  }
  retry(pack, panel) { this.install(pack, [panel], this.failures.get(panel.id + " " + pack.id)?.mode || "use", {retry: true}); }

  async cancel(panel) {
    const n = panel.job?.n, op = this.ops.get(panel.id);
    this.spoken = "";
    const reply = await this.call({type: "lumio_panel/packs/command", device_id: panel.id, cmd: "pack_cancel", args: {n}}).catch(() => null);
    if (reply?.cancelled === true) {  // anything else: the panel had begun, and its state tells the rest
      if (op?.n === n && this.ops.get(panel.id) === op) this.ops.delete(panel.id);
      for (const batch of [op?.batch, this.batch]) if (batch?.entries.get(panel.id)?.n === n) this.#leave(batch, panel.id);
    }
    this.onChange();
  }

  /** Takes a panel out of a batch. When all were cancelled, the press never happened and the batch before is back. */
  #leave(batch, id) {
    batch.entries.delete(id);
    if (this.batch === batch && (!batch.entries.size || (batch.undone !== null && !this.undoable(batch).length && !this.#undoing(batch).length))) {
      this.batch = batch.undone === null ? batch.previous : null;
    }
  }

  /** Panels that still have the look this batch gave them, and the one before to go back to. */
  undoable(batch = this.batch) {
    return batch ? [...batch.entries].filter(([id, entry]) => {
      const prev = this.panel(id)?.packs?.prev;
      return entry.result === "changed" && !entry.undone && prev?.live && prev.n === entry.n;
    }).map(([id]) => id) : [];
  }
  #undoing(batch) { return [...batch.entries.keys()].filter(id => { const op = this.ops.get(id); return op?.batch === batch && op.mode === "back"; }); }

  undo() {
    const {batch} = this;
    batch.undone ??= 0;
    this.spoken = "";
    for (const id of batch.entries.keys()) if (this.panel(id)?.job?.phase === "waiting" && this.ops.get(id)?.batch === batch) this.cancel(this.panel(id));
    for (const id of this.undoable(batch)) {
      const panel = this.panel(id), {n} = batch.entries.get(id);
      if (panel.available && !this.work(panel)) this.#send(panel, {pack: batch.pack, mode: "back", from: n, batch, ready: true}, "pack_look_back", {n});
    }
    this.onChange();
  }

  async remove(panel, pack) {
    const wasUsing = this.uses(panel, pack);
    let gone = true;
    try { await this.call({type: "lumio_panel/packs/command", device_id: panel.id, cmd: "pack_remove", args: {id: pack.id}}); }
    catch { gone = !!this.panel(panel.id)?.packs && !this.installed(this.panel(panel.id), pack.id); }
    if (gone) {
      for (const [key, {code}] of this.failures) if (key.startsWith(panel.id + " ") && FULL.includes(code)) this.failures.delete(key);
      if (wasUsing && this.batch?.pack === pack.id && this.batch.entries.get(panel.id)?.result) this.#leave(this.batch, panel.id);
    }
    this.tell(this.t(gone ? "r_removed" : "r_rm_fail", pack.name, panel.name), gone ? "ui_check" : "ui_warning");
    this.onChange();
  }

  // ---- how it went ----

  #settle(id) {
    const op = this.ops.get(id), panel = this.panel(id);
    if (!op || !panel || !this.connected || op.refused || (op.n === null && !op.unsure)) return;
    if (!panel.available) { op.dropped = true; op.gone = 0; return; }
    const {job, error} = panel, mine = report => report && (report.id === op.pack || op.mode === "back") && report.mode === op.mode;
    if (op.n === null) {  // no answer came: what the panel does since then for this pack is the answer
      if (mine(job) && job.n !== op.before.job) op.n = job.n; else if (mine(error) && error.n !== op.before.error) op.n = error.n;
    }
    if (op.n !== null) this.#number(id, op);
    if (job && job.n === op.n) {
      op.seen = true; op.gone = 0;
      if (job.phase === "previewing" && !op.shown) { op.shown = true; this.spoken = this.t("r_try", panel.name); }
      return;
    }
    if (error && error.n === op.n) return this.#finish(id, op, error.code, error);
    if (op.mode === "back" ? panel.packs.prev?.n !== op.from : this.#took(panel, op)) return this.#finish(id, op, null);
    op.gone ||= this.now();
    const left = op.gone + (op.seen ? GRACE : UNSEEN) - this.now();
    if (left > 0) this.later(() => { if (this.ops.get(id) === op) { this.#settle(id); this.onChange(); } }, left);
    else this.#finish(id, op, op.dropped || !op.seen ? "lost" : "gone");
  }
  #took(panel, op) {
    const pack = this.pack(op.pack);
    return this.uses(panel, pack) && (pack.base || this.installed(panel, pack.id)?.v === op.version);
  }
  #number(id, op) { const entry = op.batch?.entries.get(id); if (entry && op.mode === "use") entry.n = op.n; }

  /** code: null = done, "gone" = stopped without a reason, for example at the panel. */
  #finish(id, op, code, {need_kb: needKb, limit} = {}) {
    const {batch, mode} = op, entry = batch?.entries.get(id), panel = this.panel(id), pack = this.pack(op.pack);
    this.ops.delete(id);
    if (mode === "back") {
      if (code === null && entry) { entry.undone = true; batch.undone++; }
      if (code === "stale_revision") this.#leave(batch, id);
      if (this.batch === batch && !this.undoable(batch).length && !this.#undoing(batch).length) {
        this.batch = null;
        if (batch.undone) this.tell(this.t("r_undone", batch.undone), "ui_check");
      }
      return;
    }
    if (code === null) {
      // Without the answer to the command its number is the one the panel can go back from.
      if (entry && op.n === null && panel.packs.prev?.pack === op.pack) entry.n = panel.packs.prev.n;
      if (entry) entry.result = op.update ? "updated" : "changed";
    } else if (code === "gone") {
      if (entry) this.#leave(batch, id);
      if (op.shown) this.spoken = this.t("r_try_end", panel.name);
    } else {
      const failure = {code, needKb, limit, mode, keep: op.keep};
      this.failures.set(id + " " + op.pack, failure);
      if (entry) entry.result = "failed";
      if (mode === "try") this.spoken = `${panel.name}: ${this.failure(failure, pack)}`;
    }
  }

  tell(text, icon) {
    const news = this.news = {text, icon};
    this.spoken = "";
    this.later(() => { if (this.news === news) { this.news = null; this.onChange(); } }, NEWS);
  }

  /** The line at the bottom (§5): {text, icon, busy?, undo?, view?}, null = nothing to say. */
  bar() {
    const {batch, t} = this;
    if (this.news) return this.news;
    if (!batch) return null;
    const name = id => this.panel(id)?.name ?? "", some = (ids, key) => ids.length === 1 ? t(key + "_one", name(ids[0])) : t(key + "_n", ids.length);
    const going = [...batch.entries.keys()].filter(id => this.panel(id)?.available && this.ops.get(id)?.batch === batch);
    const undoing = going.filter(id => this.ops.get(id).mode === "back"), waiting = going.filter(id => this.panel(id).job?.phase === "waiting");
    const changing = going.filter(id => !undoing.includes(id) && !waiting.includes(id));
    if (undoing.length) return {text: t("r_undoing", undoing.length), icon: "ui_refresh", busy: true};
    if (changing.length) return {text: t("r_busy", changing.length), icon: "ui_refresh", busy: true};
    const left = this.undoable(batch);
    if (batch.undone !== null) {
      if (!left.length) return null;
      return {text: batch.undone ? `${t("r_undone", batch.undone)}, ${some(left, "r_ub")}` : t("r_undone0", left.length === 1 ? name(left[0]) : t("n_panels", left.length)),
        icon: "ui_warning", undo: true, view: true};
    }
    const of = test => [...batch.entries].filter(([id, entry]) => !waiting.includes(id) && test(entry)).map(([id]) => id);
    const done = of(entry => ["changed", "updated"].includes(entry.result)), bad = of(entry => !["changed", "updated"].includes(entry.result));
    if (!done.length && !waiting.length && !bad.length) return null;
    const updated = done.length && done.every(id => batch.entries.get(id).result === "updated"), pack = this.pack(batch.pack).name;
    const text = done.length && !waiting.length && !bad.length
      ? done.length === 1 ? t(updated ? "r_upd_one" : "r_one", name(done[0]), pack) : t(updated ? "r_upd_n" : "r_n", done.length, pack)
      : bad.length > 1 && !done.length && !waiting.length ? t("r_fail")
        : [done.length && some(done, "r_ok"), waiting.length && some(waiting, "r_wait"), bad.length && some(bad, "r_bad")].filter(Boolean).join(", ");
    return {text, icon: bad.length ? "ui_warning" : waiting.length ? "ui_refresh" : "ui_check", undo: left.length > 0, view: bad.length > 0};
  }
  get heard() { return this.spoken || this.bar()?.text || ""; }

  /** The words of the main button (§4). */
  button(pack) {
    const {t} = this, chosen = this.chosen(pack);
    if (chosen.length) {
      const update = chosen.every(panel => this.row(panel, pack).update);
      return chosen.length === 1 ? t(update ? "upd_on" : "use_on", chosen[0].name) : t(update ? "upd_n" : "use_n", chosen.length);
    }
    if (this.changeable(pack).length) return t("pick");
    const there = this.panels.filter(panel => panel.available), doing = mode => there.filter(panel => { const work = this.work(panel); return work?.id === pack.id && work.mode === mode; });
    const using = doing("use"), waiting = using.filter(panel => this.work(panel).phase === "waiting");
    if (using.length > waiting.length) return t("r_busy", using.length - waiting.length);
    if (waiting.length) return waiting.length === 1 ? t("r_wait_one", waiting[0].name) : t("r_wait_n", waiting.length);
    if (doing("try").length) return t("trying");
    if (there.length && there.every(panel => panel.supported && this.work(panel)?.mode !== "back" && this.uses(panel, pack))) {
      return t(this.single ? "t_using" : there.length === this.panels.length ? "all_done" : "all_on");
    }
    return t(this.away(pack) ? "t_net" : "none_can");
  }

  /** The line under a pack (§3): [style, words]. */
  status(pack) {
    const {t, reachable} = this, using = reachable.filter(panel => this.uses(panel, pack));
    const sending = reachable.filter(panel => { const work = this.work(panel); return work?.id === pack.id && work.mode === "use" && work.phase !== "waiting"; }).length;
    if (sending) return ["", t("t_sending", sending)];
    if (using.some(panel => this.updatable(panel, pack))) return ["news", t("t_update")];
    if (using.length) return ["used", this.single ? t("t_using") : using.length === this.panels.length ? t("t_all") : using.length === 1 ? t("t_one", using[0].name) : t("t_n", using.length)];
    if (reachable.length && !reachable.some(panel => this.has(panel, pack) || this.fits(panel, pack))) return ["dim", t("t_need", pack.needs)];
    if (this.away(pack) && !reachable.some(panel => this.has(panel, pack))) return ["dim", t("t_net")];
    return ["", pack.base ? t("t_builtin") : pack.type === "set" ? t("t_set") : t("size", this.mb(pack.size))];
  }

  // ---- the whole page ----

  /** Why there is no store to show: null, "x_none" or "x_old". */
  get blocked() { return !this.panels.length ? this.broken ? null : "x_none" : this.panels.every(panel => panel.supported === false) ? "x_old" : null; }
  /** Why there is nothing to download; the default looks and the panels are there all the same. */
  get empty() {
    const {packs, fetched_at: fetched, status} = this.catalog;
    if (this.broken || (fetched === null && status === "offline")) return "x_list";
    return packs.length ? null : status === "bad_signature" ? "x_bad" : "x_empty";
  }
  /** The strip on top. A list that could not be renewed for its signature is an old list. */
  get strip() {
    const {fetched_at: fetched, status, stale} = this.catalog;
    if (!this.connected) return "b_lost";
    if (this.empty) return null;
    return fetched !== null && status === "offline" ? "b_net" : stale || status === "bad_signature" ? "b_stale" : null;
  }

  /** Who came to change all panels finds every one ticked that can change. */
  show(id) {
    this.back = null;
    if (id === this.open) return;
    const picked = this.single ? [this.panels[0]] : this.everyone ? this.changeable(this.pack(id)) : [];
    Object.assign(this, {open: id, picture: 0, keep: false, picked: new Set(picked.map(panel => panel.id))});
    this.fresh.delete(id);
  }
  close() { this.open = this.back = null; }
  /** "Downloaded packs" of a panel that is full; the way back leads to the pack again. */
  seePacks(id) { Object.assign(this, {back: this.open, open: null, tab: "panels"}); this.unfolded.add(id); }
  pick(id) { if (!this.picked.delete(id)) this.picked.add(id); }
  pickAll(pack) { const all = this.changeable(pack), full = all.every(({id}) => this.picked.has(id)); for (const {id} of all) if (full) this.picked.delete(id); else this.picked.add(id); }
}
