// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// The voices the assistant of a panel can answer with (C-054), on the page of that panel: every engine Home Assistant has, each voice
// with a button to hear it on the device at hand. Nothing is saved by listening. Used by lumio-screen.js.
import {h, icon} from "./lumio-dom.js?v=6";

export const FEW = 8;  // voices of an engine shown before "more"
const QUIET = "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=";

/** What of a list is on the page: the kind of voice asked for, the chosen one always, the first few unless opened. */
export function shownOf(groups, {now, who = "", open = new Set()} = {}) {
  return groups.map(group => {
    const all = group.readers.filter(({id, gender}) => !who || gender === who || id === now);
    const few = open.has(group.id) || all.length <= FEW + 1 ? all : all.filter(({id}, i) => i < FEW || id === now);
    return {...group, readers: few, more: all.length - few.length};
  }).filter(({readers}) => readers.length);
}
export const hasBoth = groups => ["female", "male"].every(who => groups.some(({readers}) => readers.some(({gender}) => gender === who)));

export class Voices {
  list = null;       // what Home Assistant answered; null: no assistant yet, or an older integration
  who = "";          // "", "female", "male"
  open = new Set();  // engines whose whole list is shown
  hearing = "";      // the voice that plays, or is being made
  ready = false;     // it plays now

  /** page: the page of the panel (lumio-screen.js). */
  constructor(page) { this.page = page; this.load(); }

  async load() {
    const {page} = this;
    try { this.list = await page.hass.callWS({type: "lumio_panel/voice_readers", device_id: page.id, lang: page.lang ? "en" : "vi"}); }
    catch { this.list = null; }
    page.redraw();
  }

  // ---- presses ----

  async choose(id) {
    const {page, list} = this;
    if (!list || this.saving || id === list.now) return;
    const before = list.now;
    this.saving = true;
    this.list = {...list, now: id};
    page.draw();
    let failed = "";
    try { await page.hass.callWS({type: "call_service", domain: "lumio_panel", service: "configure_voice", service_data: {device_id: page.id, reader: id}, return_response: true}); }
    catch (error) { failed = error?.message || page.t("failed"); this.list = {...this.list, now: before}; }
    this.saving = false;
    page.say(failed || page.s("reader_saved"));
    page.draw();
    if (failed) this.load();
  }

  /** A second press on the same one ends it. */
  async hear(id) {
    const {page} = this, again = this.hearing === id;
    this.stop();
    if (again) return page.draw();
    const turn = this.turn = {}, mine = () => this.turn === turn && !page.gone;
    Object.assign(this, {hearing: id, ready: false});
    page.draw();
    const player = this.player ||= new Audio();
    // Safari lets only a press start sound, and the sentence is not made yet: start with nothing.
    player.src = QUIET;
    player.play()?.catch?.(() => {});
    let wrong = "";
    try {
      const {url} = await page.hass.callWS({type: "lumio_panel/voice_readers/listen", device_id: page.id, reader: id});
      if (!mine()) return;
      player.onended = player.onerror = () => { if (mine()) { this.stop(); page.draw(); } };
      player.src = page.hass.hassUrl(url);
      await player.play();
      this.ready = true;
    } catch (error) { wrong = error?.code === "gone" ? "reader_gone" : "reader_silent"; }
    if (!mine()) return;
    if (wrong) { this.stop(); page.say(page.s(wrong)); }
    page.draw();
  }
  stop() {
    this.turn = null;
    this.hearing = "";
    if (!this.player) return;
    this.player.onended = this.player.onerror = null;
    this.player.pause();
  }

  // ---- drawing ----

  view(off) {
    const {list, who, page: {s}} = this, {groups, now} = list;
    const button = ({id, name}) => {
      const on = this.hearing === id, text = s(on ? this.ready ? "reader_stop" : "reader_making" : "reader_hear");
      return h("button.btn.v-hear" + (on ? ".on" : ""), {"data-a": "hear", "data-id": id, "aria-label": `${text}: ${name}`, "aria-busy": on && !this.ready && "true"}, icon(on && this.ready ? "ui_pause" : "media_play", 18), h("span", {}, text));
    };
    return h("div.v-list", {"data-k": "reader"},
      hasBoth(groups) && h("div.s-chips.v-who", {"data-k": "who", role: "radiogroup", "aria-label": s("reader_who")}, ["", "female", "male"].map(kind =>
        h("button", {role: "radio", "data-a": "who", "data-id": kind, "data-k": "who" + kind, "aria-checked": String(kind === who)}, s("reader_" + (kind || "all"))))),
      h("div", {"data-k": "all", role: "radiogroup", "aria-label": s("reader")}, shownOf(groups, {now, who, open: this.open}).map(({id: engine, name: title, about, readers, more}) => h("section.v-group", {"data-k": engine},
        title && h("h4", {}, title), about && h("p", {}, about),
        readers.map(reader => h("div.v-row", {"data-k": reader.id},
          h("button.v-pick", {role: "radio", "data-a": "reader", "data-id": reader.id, "aria-checked": String(reader.id === now), disabled: off}, h("i"), h("span.s-what", {}, h("b", {}, reader.name), reader.about && h("small", {}, reader.about))), button(reader))),
        more > 0 && h("button.btn.v-more", {"data-a": "readers", "data-id": engine, "data-k": "more"}, s("reader_more", more))))));
  }
}
