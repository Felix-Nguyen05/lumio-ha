// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// "Backup" on the Lumio panels page (C-060): the copies Home Assistant keeps of every panel, a file to take along, and the way to
// put one back, on the same panel, on another one or in another Home Assistant. Loaded by lumio-panels.js for administrators.
import {h, icon} from "./lumio-dom.js?v=7";
import {panelNames} from "./lumio-room-core.js?v=14";

const FILE = "/api/lumio_panel/backup_file", PARTS = ["layout", "accent", "screensaver", "wallpaper"];
const GOOD = ["same", "ok"], LINK = 60;  // seconds that the address of a file works
const AWAY = 10000;  // ms an open sheet waits for the next page, see Sheet.park
const KEEP = "", REMOVE = "-", MORE = "?";
const own = copy => `${copy.panel}/${copy.copy_id}`;
const byName = (a, b) => a.name.localeCompare(b.name);

/** What went wrong, in the words of the page where it has any. */
const why = (t, error) => t({panel_offline: "c_panel_offline", not_loaded: "c_panel_offline", backup_copy_missing: "b_gone"}[error?.translation_key] || "b_error");

let parked = null;  // the sheet whose page Home Assistant took away

export class Backup {
  constructor(page) {
    this.page = page;
    this.read();
    parked?.move(this);
  }

  async call(command, data = {}) { return this.page.hass.callWS({type: "lumio_panel/backup/" + command, ...data}); }
  async read() {
    try { this.all = await this.call("list"); } catch { this.all = null; }  // the integration may be starting
    const names = panelNames(this.page.hass);  // the names of the page, which tell apart panels called the same
    for (const panel of this.all?.panels || []) panel.label = names.get(panel.device_id) || panel.label;
    this.page.redraw();
  }

  acts = {
    b_now: el => this.#now(el.dataset.id),
    b_open: el => this.open({target: el.dataset.id}),
    b_use: el => this.open({copy: this.all.others.map(([newest]) => newest).find(copy => copy.panel === el.dataset.id)}),
    b_match: el => this.#match(el.dataset.id),
    b_save: () => this.#save(),
    b_load: () => this.#pick(),
  };

  // ---- the section ----

  section() {
    const {t} = this.page, {panels = [], others = []} = this.all || {};
    if (!panels.length) return null;
    const ready = panels.some(({supported}) => supported);
    return h("section", {"data-k": "backup"}, h("h2", {}, t("backup")), h("div.everyone", {},
      h("small", {"data-k": "b_d"}, t("b_d")),
      panels.flatMap(panel => this.#row(panel)),
      others.map(([copy]) => h("p.foot.keep", {"data-k": "b" + copy.panel}, icon("sys_display"), h("span", {}, h("b", {}, copy.name || "Lumio"), h("small", {}, t(copy.imported ? "b_file" : "b_away", this.#when(copy)))),
        h("button.btn", {"data-a": "b_use", "data-id": copy.panel, disabled: !ready}, t("b_use")))),
      h("div.line.files", {"data-k": "b_files"}, h("button.btn", {"data-a": "b_save", disabled: !!this.busy}, t("b_save")), h("button.btn", {"data-a": "b_load", disabled: !!this.busy}, t("b_load"))),
      h("small", {"data-k": "b_note"}, t("b_note"))));
  }

  #when({at}) { return at ? this.page.moment(at * 1000) : "–"; }

  #row({device_id: id, label, online, supported, waiting, lost, copies}) {
    const {t} = this.page, text = waiting ? t("b_waiting") : copies.length ? t("b_last", this.#when(copies[0])) : t(!online ? "b_none" : supported ? "b_soon" : "b_old");
    return [h("p.foot.keep", {"data-k": "b" + id}, icon("sys_display"), h("span", {}, h("b", {}, label), h("small", {}, text)),
      supported && h("button.btn", {"data-a": "b_now", "data-id": id, disabled: !!this.busy, "aria-label": `${t("b_now")}: ${label}`}, t("b_now")),
      supported && !waiting && h("button.btn", {"data-a": "b_open", "data-id": id, "aria-label": `${t("b_open")}: ${label}`}, t("b_open"))),
    !waiting && supported && lost > 0 && h("p.foot.keep.lost", {"data-k": "l" + id}, icon("ui_warning"), h("span", {}, h("b", {}, t("b_lost", lost, label)), h("small", {}, t("b_lost_d"))),
      h("button.btn", {"data-a": "b_match", "data-id": id, disabled: !!this.busy}, t("b_match")))];
  }

  // ---- making copies, and files ----

  async #busy(work) {
    if (this.busy) return;
    this.busy = true;
    this.page.draw();
    try { return await work(); } catch (error) { this.page.say(why(this.page.t, error)); } finally { this.busy = false; await this.read(); }
  }
  #now(id) {
    return this.#busy(async () => { await this.call("now", {device_id: id}); this.page.say(this.page.t("b_saved")); });
  }
  async #match(id) {
    const ref = await this.#busy(() => this.call("now", {device_id: id}));
    if (ref && !this.page.gone) new Sheet(this, {target: id, copy: ref}).preview();
  }
  /** Every panel that is there is asked first, so the file is as new as it can be. */
  #save() {
    return this.#busy(async () => {
      const {t} = this.page, list = this.all.panels.filter(({supported}) => supported);
      for (const [i, panel] of list.entries()) {
        this.page.say(t("b_saving", panel.label, i + 1, list.length));
        try { await this.call("now", {device_id: panel.device_id}); } catch { /* its last copy goes along */ }
      }
      if (!list.length && !this.all.panels.some(({copies}) => copies.length) && !this.all.others.length) return this.page.say(t("b_none"));
      await this.download(FILE);
      this.page.say(t("b_ready"));
    });
  }
  /** A link for a minute: the apps of Home Assistant save a file only from an address. */
  async download(path) {
    const {hass} = this.page, signed = await hass.callWS({type: "auth/sign_path", path, expires: LINK});
    const link = this.page.el.appendChild(h("a", {href: hass.hassUrl ? hass.hassUrl(signed.path) : signed.path, download: "", hidden: true}));
    link.click();
    link.remove();
  }
  #pick() {
    const input = h("input", {type: "file", accept: ".zip,application/zip"});
    input.onchange = () => { if (input.files[0]) this.load(input.files[0]); };
    input.click();
  }
  async load(file) {
    const {t, hass} = this.page;
    const copies = await this.#busy(async () => {
      const body = new FormData();
      body.append("file", file);
      const response = await hass.fetchWithAuth(FILE, {method: "POST", body}), answer = await response.json().catch(() => ({}));
      if (response.ok) return answer.copies;
      this.page.say(t({too_large: "b_too_large", newer_version: "b_newer", disk_error: "c_disk_error"}[answer.error?.code] || "b_no_backup"));
    });
    if (!copies || this.page.gone) return;
    this.page.say(t("b_loaded", copies.length));
    if (this.all?.panels.some(({supported}) => supported)) this.open({copy: copies[0]});
  }

  open(start) { new Sheet(this, start).choose(); }
}

class Sheet {
  choice = new Map();  // entity id of the copy → what stands in for it here: KEEP its place, REMOVE the card, or a device
  loss = false;        // photos added on the panel may go

  constructor(backup, {target, copy}) {
    const {panels, others} = backup.all;
    Object.assign(this, {backup, page: backup.page, t: backup.page.t});
    this.targets = panels.filter(({supported}) => supported);
    this.groups = [...panels.map(({label, copies, device_id}) => ({label, copies, id: device_id})), ...others.map(copies => ({label: copies[0].name || "Lumio", copies}))].filter(({copies}) => copies.length);
    const copies = this.groups.flatMap(group => group.copies), from = copy && this.groups.find(group => group.copies.some(one => own(one) === own(copy)));
    this.target = target || (this.targets.find(({device_id}) => device_id === from?.id) || this.targets[0]).device_id;
    this.copy = copy && copies.find(one => own(one) === own(copy)) || this.groups.find(({id}) => id === this.target)?.copies[0] || copies[0];
    this.page.dialog?.close();
    this.el = h("dialog.copy", {});
    this.el.oncancel = event => { if (this.busy) event.preventDefault(); };
    this.el.onclose = () => { this.closed = true; this.el.remove(); };
    this.#own();
  }

  get #name() { return this.targets.find(({device_id}) => device_id === this.target).label; }

  /** The page closes its dialog when it goes. This one stays for the page that comes. */
  #own() { this.page.dialog = {close: () => { if (this.page.gone) this.park(); else this.el.close(); }}; }
  /**
   * Home Assistant builds the whole dashboard anew when an area or a device changes, and a restore gives the panel the area of the
   * old one: without this the sheet would vanish before it says how it went.
   */
  park() {
    if (this.closed) return;
    parked = this;
    this.away = setTimeout(() => { parked = null; this.closed = true; }, AWAY);
  }
  move(backup) {
    parked = null;
    clearTimeout(this.away);
    Object.assign(this, {backup, page: backup.page});
    this.#own();
    this.#mount();
  }
  #mount() {
    if (this.page.gone) return;
    this.page.el.append(this.el);
    this.el.removeAttribute("open");  // still there from the page before
    this.el.showModal();
  }

  /** One step of the sheet. buttons: [text, press, main?, disabled?][] */
  #show(title, nodes, buttons = []) {
    const head = h("h2", {tabindex: -1}, title);
    this.el.setAttribute("aria-label", title);
    this.el.replaceChildren(head, ...nodes.flat().filter(Boolean), h("div.line", {}, buttons.map(([text, onclick, main, disabled]) => h("button.btn" + (main ? ".main" : ""), {onclick, disabled}, text))));
    if (!this.el.isConnected) this.#mount();
    this.el.scrollTop = 0;
    head.focus();
  }
  #close = () => this.el.close();

  #select(name, options, value, change) {
    const select = h("select", {"data-k": name, onchange: event => change(event.target.value, event.target)}, options);
    select.value = value;
    return select;
  }
  #label(copy) {
    const {t, page} = this;
    return [copy.at ? page.moment(copy.at * 1000) : "–", t(copy.imported ? "b_by_file" : "b_by_" + copy.kind), t("b_cards", copy.cards)].join(" · ");
  }

  // ---- which copy, on which panel ----

  choose() {
    const {t, copy} = this, all = this.groups.flatMap(({copies}) => copies);
    if (!copy) return this.#show(t("b_title"), [h("p", {}, t("b_none"))], [[t("copy_close"), this.#close, true]]);
    this.choice.clear();
    this.loss = false;
    this.#show(t("b_title"), [h("small", {}, t("b_title_d")),
      h("label.field", {}, h("b", {}, t("b_from")), this.#select("from", this.groups.map(({label, copies}) => h("optgroup", {label}, copies.map(one => h("option", {value: own(one)}, this.#label(one))))),
        own(copy), value => { this.copy = all.find(one => own(one) === value); })),
      h("label.field", {}, h("b", {}, t("b_to")), this.#select("to", this.targets.map(({device_id: id, label}) => h("option", {value: id}, label)), this.target, value => { this.target = value; })),
      h("div.line.small", {}, h("button.btn", {onclick: () => this.backup.download(`${FILE}/${own(this.copy)}`).catch(() => this.page.say(t("b_error")))}, t("b_save_one")), h("button.btn", {onclick: () => this.#delete()}, t("b_delete")))],
    [[t("cancel"), this.#close], [t("copy_look"), () => this.preview(), true]]);
  }

  #delete() {
    const {t, copy} = this;
    this.#show(t("b_delete_ask"), [h("small", {}, this.#label(copy))], [[t("copy_back"), () => this.choose()], [t("b_delete"), async () => {
      try { await this.backup.call("delete", {panel: copy.panel, copy_id: copy.copy_id}); } catch { /* somebody else did */ }
      await this.backup.read();
      this.#close();
      this.page.say(t("b_deleted"));
    }, true]]);
  }

  #ask(command, more = {}) {
    const choice = Object.fromEntries([...this.choice].map(([id, to]) => [id, to === REMOVE ? null : to || id]));
    return this.backup.call(command, {device_id: this.target, panel: this.copy.panel, copy_id: this.copy.copy_id, choice, allow_device_image_loss: this.loss, ...more});
  }
  #failed(error, back) {
    this.busy = false;
    if (!this.closed) this.#show(this.t("b_title"), [h("p", {role: "alert"}, why(this.t, error))], [[this.t("cancel"), this.#close], [this.t("copy_again"), back, true]]);
  }

  // ---- what it will do ----

  async preview() {
    const {t} = this;
    this.#show(t("b_wait"), [h("progress", {})], [[t("cancel"), this.#close]]);
    let plan;
    try { plan = await this.#ask("preview"); } catch (error) { return this.#failed(error, () => this.preview()); }
    if (this.closed) return;
    const {devices, parts, packs, settings} = plan, lost = parts.screensaver?.code === "target_device_images" ? parts.screensaver.count : 0;
    const check = devices.lines.filter(({to}) => to), missing = devices.lines.filter(({to}) => !to);
    this.#show(t("b_preview", this.#name), [this.#parts(parts, settings),
      devices.same > 0 && h("p.calm", {}, icon("ui_success"), h("span", {}, t("b_same", devices.same))),
      this.#devices("b_missing", missing), this.#devices("b_check", check),
      packs.length > 0 && h("small", {}, t("b_packs", packs.length)),
      (lost > 0 || this.loss) && h("label.tick", {}, h("input", {type: "checkbox", checked: this.loss, onchange: event => { this.loss = event.target.checked; this.preview(); }}), h("span", {}, t("b_loss")))],
    [[t("copy_back"), () => this.choose()], [t("b_go"), () => this.#run(), true]]);
  }

  #parts(parts, settings) {
    const {t} = this, lines = new Map();
    for (const part of PARTS.filter(part => parts[part])) {
      const {status, code, count, warnings} = parts[part];
      // Devices that are not here have a list of their own; of the photos one tick asks.
      const notes = [...code ? [{code, count}] : [], ...warnings].filter(({code}) => code !== "entities_missing").map(one => t("c_" + one.code, one.count)), key = [status, ...notes].join("\n");
      if (lines.has(key)) lines.get(key).names.push(t("part_" + part)); else lines.set(key, {status, notes, names: [t("part_" + part)]});
    }
    return h("section.got", {}, h("dl", {}, [...lines.values()].map(({status, notes, names}) => h("div." + status, {}, h("dt", {}, names.join(", ")), h("dd", {}, t("b_is_" + status)), notes.map(text => h("small", {}, text)))),
      settings !== null && h("div." + (settings ? "ok" : "skipped"), {}, h("dt", {}, t("b_settings")), h("dd", {}, t("b_items", settings)))));
  }

  /** One line for each device that is not surely found, with what takes its place. */
  #devices(title, lines) {
    const {t} = this;
    return lines.length > 0 && h("section.got", {}, h("b", {}, t(title, lines.length)), h("small", {}, t(title + "_d")), h("div.pairs", {}, lines.map(line => h("label", {}, h("span", {}, h("b", {}, line.name || line.entity_id), h("small", {}, line.area || (line.name ? line.entity_id : ""))),
      this.#places(line)))));
  }
  #places(line) {
    const {t, choice} = this, id = line.entity_id, {states} = this.page.hass, domain = id.split(".")[0];
    const option = (value, text) => h("option", {value}, text), known = new Set([line.to, ...line.near].filter(Boolean));
    const device = one => option(one, [states[one]?.attributes.friendly_name || one, one === line.to && line.to_area].filter(Boolean).join(" · "));
    const now = choice.has(id) ? choice.get(id) : line.to || KEEP;
    if (now && now !== REMOVE) known.add(now);
    const select = this.#select(id, [[...known].map(device), option(KEEP, t("b_keep")), option(REMOVE, t("b_remove")), option(MORE, t("b_more"))].flat(), now, value => {
      if (value !== MORE) {
        // What Home Assistant found by itself needs no word of ours.
        if (value === (line.to || KEEP)) choice.delete(id); else choice.set(id, value);
        return;
      }
      // All of its kind, only now: a house has hundreds.
      const all = Object.keys(states).filter(one => one.startsWith(domain + ".") && !known.has(one)).map(one => ({one, name: states[one].attributes.friendly_name || one})).sort(byName);
      select.lastChild.remove();
      select.append(h("optgroup", {label: t("b_more")}, all.map(({one}) => device(one))));
      select.value = choice.has(id) ? choice.get(id) : line.to || KEEP;
      select.focus();
      try { select.showPicker?.(); } catch { /* not after a press of the user */ }
    });
    return select;
  }

  // ---- doing it ----

  async #run(more = {}) {
    const {t} = this;
    this.busy = true;
    this.#show(t("b_running", this.#name), [h("progress", {}), h("small", {}, t("b_running_d"))]);
    let done;
    try { done = await this.#ask("restore", more); } catch (error) { return this.#failed(error, () => this.#run(more)); }
    this.busy = false;
    await this.backup.read();
    const fine = Object.values(done.parts).every(({status}) => GOOD.includes(status));
    const title = t(more.back ? "b_undone" : fine ? "b_done" : "b_partly", this.#name);
    if (this.closed) return this.page.say(title);
    this.#show(title, [this.#parts(done.parts, done.settings), done.missing > 0 && h("small", {}, t("b_left", done.missing))],
      [!more.back && [t("copy_undo"), () => { this.copy = done.before; this.choice.clear(); this.loss = true; this.#run({back: true}); }], [t("copy_close"), this.#close, true]].filter(Boolean));
  }
}
