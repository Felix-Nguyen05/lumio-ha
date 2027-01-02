// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// The voices the assistant of a panel can answer with (C-054), on the page of that panel: every engine Home Assistant has, each voice
// with a button to hear it on the device at hand. Nothing is saved by listening. Above it the switch of the other way to talk, live with
// Gemini (C-076), and its voices. Used by lumio-screen.js.
import {h, icon} from "./lumio-dom.js?v=7";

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
  talk = null;       // live talk: its voices, the minutes of today, whether somebody has agreed to it; null: no key yet
  talkWho = "";

  /** page: the page of the panel (lumio-screen.js). */
  constructor(page) { this.page = page; this.load(); }

  async load() {
    const {page} = this;
    try { this.list = await page.hass.callWS({type: "lumio_panel/voice_readers", device_id: page.id, lang: page.lang ? "en" : "vi"}); }
    catch { this.list = null; }
    try { this.talk = page.panel && !page.panel.states.live ? null : await page.hass.callWS({type: "lumio_panel/live/voices", device_id: page.id, lang: page.lang ? "en" : "vi"}); }
    catch { this.talk = null; }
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

  #configure(live) { return this.page.hass.callWS({type: "call_service", domain: "lumio_panel", service: "configure_voice", service_data: {device_id: this.page.id, live}, return_response: true}); }
  get live() { return this.turning ?? this.page.value("live") === "on"; }

  /** The first time somebody has to know three things; the answer is kept for this panel, whoever asks next and wherever. */
  async turn() {
    const {page, talk} = this, on = !this.live;
    if (!talk || this.turning !== undefined) return;
    if (on && !talk.agreed && !await this.#agree()) return;
    this.turning = on;
    page.draw();
    let failed = "";
    try { await this.#configure({on}); this.talk = {...talk, agreed: talk.agreed || on}; page.held.set("live", {value: on ? "on" : "off", until: Date.now() + 2500}); }
    catch (error) { failed = error?.message || page.t("failed"); }
    this.turning = undefined;
    page.say(failed || page.s(on ? "live_is_on" : "live_is_off"));
    page.draw();
  }
  #agree() {
    const {page, page: {s}} = this;
    page.dialog?.close();
    return new Promise(answer => {
      const close = value => () => { answer(value); dialog.close(); dialog.remove(); };
      const line = (name, key) => h("div.v-ask", {}, icon(name, 26), h("div", {}, h("b", {}, s(key)), h("small", {}, s(key + "b"))));
      const no = h("button.btn", {onclick: close(false)}, s("live_ask_no"));
      const dialog = page.dialog = h("dialog", {"aria-label": s("live_ask")}, h("h2", {}, s("live_ask")), line("sys_network", "live_ask_1"), line("sys_info", "live_ask_2"), line("sys_user", "live_ask_3"),
        h("div.line", {}, no, h("button.btn.main", {onclick: close(true)}, s("live_ask_yes"))));
      dialog.onclose = () => { answer(false); dialog.remove(); };
      page.el.append(dialog);
      dialog.showModal();
      no.focus();
    });
  }
  /** id: a voice, or "" for one like that of the assistant. */
  async chooseLive(id) {
    const {page, talk} = this, own = id || null;
    if (!talk || this.saving || own === talk.own) return;
    this.saving = true;
    this.talk = {...talk, own, now: own || talk.same};
    page.draw();
    let failed = "";
    try { await this.#configure({voice: own}); }
    catch (error) { failed = error?.message || page.t("failed"); this.talk = talk; }
    this.saving = false;
    page.say(failed || page.s("live_voice_saved"));
    page.draw();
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

  #button(id, name) {
    if (!id) return null;
    const {s} = this.page, on = this.hearing === id, text = s(on ? this.ready ? "reader_stop" : "reader_making" : "reader_hear");
    return h("button.btn.v-hear" + (on ? ".on" : ""), {"data-a": "hear", "data-id": id, "aria-label": `${text}: ${name}`, "aria-busy": on && !this.ready && "true"}, icon(on && this.ready ? "ui_pause" : "media_play", 18), h("span", {}, text));
  }
  /** key: names the list and what a press on a voice does; filter: what one on the kind of voice does. */
  #listOf(groups, {key, label, filter, now, who, off}) {
    const {s} = this.page;
    return h("div.v-list", {"data-k": key},
      hasBoth(groups) && h("div.s-chips.v-who", {"data-k": "who", role: "radiogroup", "aria-label": s("reader_who")}, ["", "female", "male"].map(kind =>
        h("button", {role: "radio", "data-a": filter, "data-id": kind, "data-k": "who" + kind, "aria-checked": String(kind === who)}, s("reader_" + (kind || "all"))))),
      h("div", {"data-k": "all", role: "radiogroup", "aria-label": label}, shownOf(groups, {now, who, open: this.open}).map(({id: engine, name: title, about, readers, more}) => h("section.v-group", {"data-k": engine},
        title && h("h4", {}, title), about && h("p", {}, about),
        readers.map(one => h("div.v-row", {"data-k": one.id},
          h("button.v-pick", {role: "radio", "data-a": key, "data-id": one.id, "aria-checked": String(one.id === now), disabled: off}, h("i"), h("span.s-what", {}, h("b", {}, one.name), one.about && h("small", {}, one.about))), this.#button(one.reader === undefined ? one.id : one.reader, one.name))),
        more > 0 && h("button.btn.v-more", {"data-a": "readers", "data-id": engine, "data-k": "more"}, s("reader_more", more))))));
  }
  view(off) {
    const {list: {groups, now}, who} = this;
    return this.#listOf(groups, {key: "reader", label: this.page.s("reader"), filter: "who", now, who, off});
  }
  liveView(off) {
    const {talk, live, page: {s}} = this, line = (key, text, control) => h("div.s-row", {"data-k": key}, h("div.s-what", {}, h("b", {}, s(key)), text && h("small", {}, text)), control);
    const rows = [line("live_on", !talk ? s("live_need_key") : live ? s("live_used", talk.used, talk.day) : "",
      h("button.switch", {"data-a": "live", role: "switch", "aria-checked": String(live), "aria-label": s("live"), disabled: !talk || this.turning !== undefined}, h("i")))];
    if (!talk || !live) return rows;
    const same = talk.voices.find(({id}) => id === talk.same);
    const groups = [{id: "same", name: "", about: "", readers: [{id: "", name: s("live_same"), about: s("live_same_d", talk.same), gender: null, reader: same?.reader ?? null}]}, {id: "live", name: "", about: "", readers: talk.voices}];
    return [...rows, line("live_voice", s("live_first")), this.#listOf(groups, {key: "live_pick", label: s("live_voice"), filter: "live_who", now: talk.own || "", who: this.talkWho, off})];
  }
}
