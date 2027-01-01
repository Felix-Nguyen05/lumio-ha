// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// D-037: opening doors by voice, for the panel on show: the sheet with its question and its list to mark from, and the line in the
// detail of a door. Every change is saved at once, it is no part of the layout. Names of the house go through h(), as text.
import {dialog, draw, giveFocus} from "./lumio-manage-sheets.js?v=11";
import {fold, h, icon, notice, openHa, setAttr} from "./lumio-manage-ui.js?v=11";
import {mayOpen} from "./lumio-manage-voice-data.js?v=1";

const EXPOSE = "/config/voice-assistants/expose";

const isAdmin = app => app.hass.user?.is_admin === true;
const planOf = app => app.voice.plan(app.hass, app.view.panelId);
const panelName = app => app.panels.find(({id}) => id === app.view.panelId)?.name ?? "";
const about = (app, {kind, room}) => [kind && app.t(kind), room].filter(Boolean).join(" · ");

function flip(key, on, name, small, onclick, label, busy, disabled) {
  return h("button.flip", {role: "switch", "aria-checked": String(on), "aria-label": label, "aria-busy": busy && "true", "data-key": key, disabled, onclick}, h("span", {}, h("b", {}, name), small && h("small", {}, small)), h("i"));
}
function warn(key, text, actions) {
  const el = notice("ui_warning", text, actions, ".edge.bad");
  setAttr(el, "role", "alert");
  setAttr(el, "data-key", key);
  return el;
}
const failure = (app, {why}) => warn("failed", app.t(why));

/** What was read before may not be so any more: this instead of it. */
const unread = (app, text = "door_unread") => warn("unread", app.t(text), [[app.t("retry"), () => app.voice.read()]]);

/** The field of the list to mark from. It is never drawn again, or Vietnamese marks would get lost. Like searchBox(), also while a word is composed. */
function finder({t}, found) {
  const input = h("input", {type: "search", autocomplete: "off", spellcheck: "false", enterkeyhint: "search", placeholder: t("door_find"), "aria-label": t("door_find")});
  const empty = () => { input.value = ""; read(); input.focus(); }, clear = h("button.sq", {"aria-label": t("clear_search"), onclick: empty}, icon("ui_close", 18));
  function read() {
    clear.hidden = !input.value;
    found(input.value);
  }
  clear.hidden = true;
  input.addEventListener("input", read);
  input.addEventListener("keydown", event => {
    if (event.key !== "Escape" || event.isComposing || !input.value) return;
    event.preventDefault();
    event.stopPropagation();
    empty();
  });
  return h("div.find", {}, icon("ui_search", 20), input, clear);
}

/** The switch of one door, or the way to share it: the assistant cannot find a lock that is not shared. What was marked by hand may well
    stay unshared, a script can still press it. */
function control(app, {entry}, door, name, small, share, label) {
  const {t, voice} = app;
  if (door.blocked) {
    // Not `disabled`: a screen reader has to find it, with the reason.
    const el = flip("act", false, name, t("door_group"), () => {}, label);
    setAttr(el, "aria-disabled", "true");
    return el;
  }
  if (door.needs.length) small = [small, h("em", {}, t("door_group_need", door.needs.join(", ")))];
  if (door.exposed || door.open || door.marked) return flip("act", door.open, name, small, () => voice.choose(entry, door.id, !door.open), label);
  return [h("span.words", {}, h("b", {}, name), h("small", {}, small)), h("button.btn", {"data-key": "act", "aria-label": `${door.name}: ${t("door_share")}`, onclick: share}, t("door_share"))];
}

/** Sets app.act.voice(), which opens the sheet. @returns {{el, update, escape: () => boolean}} as sheets() */
export function voiceSheet(app) {
  const {voice} = app, frame = dialog(app, close);
  let sheet = null;  // {kind: "main" | "ask" | "mark", entry, picked, query, find: the field}
  let drawn = "";

  function close() {
    if (!sheet) return;
    const {entry} = sheet;
    sheet = null;
    frame.hide();
    voice.start(voice.unread ? null : entry);  // a failure that was not on show is kept
  }
  function show(kind, focus) {
    sheet = {kind, entry: planOf(app)?.entry, picked: new Set(), query: "", find: kind === "mark" && finder(app, text => { sheet.query = text; redraw(); })};
    redraw();
    const to = focus && frame.el.querySelector(`[data-key=${focus}]:not([disabled])`);
    if (to) giveFocus(frame.el, to);
  }
  function redraw() {
    drawn = "";
    update();
  }
  const share = () => { close(); openHa(EXPOSE); };
  const cancel = () => h("button.btn", {"data-key": "cancel", onclick: () => show("main", "all")}, app.t("cancel"));
  const done = () => h("button.btn.main", {"data-key": "done", onclick: close}, app.t("door_done"));

  function doorRow(plan, door) {
    const {t} = app, small = door.exposed ? about(app, door) : t("door_hidden");
    return h("li", {"data-key": door.id, "aria-label": door.name, "aria-busy": door.busy && "true", tabindex: "-1"}, h("span.pic", {}, icon(door.icon, 24)),
      plan.on ? control(app, plan, door, door.name, small, share) : h("span.words", {}, h("b", {}, door.name), h("small", {}, small)),
      (door.marked || door.said) && h("button.sq", {"data-key": "off", "aria-label": t("door_unmark", door.name),
        onclick: () => door.marked ? voice.unmark(plan.entry, door.id) : voice.unsay(plan.entry, door.id)}, icon("ui_close", 20)));
  }

  function unsureRow({entry}, {id, name, room, icon: picture, exposed, curtain, busy}) {
    const {t} = app, say = (key, text, kind) => h("button.btn", {"data-key": key, "aria-label": `${name}: ${t(text)}`, disabled: busy, onclick: () => tell(entry, id, kind)}, t(text));
    return h("li", {"data-key": id}, h("span.pic", {}, icon(picture, 24)),
      h("span.words", {}, h("b", {}, name), h("small", {}, !exposed ? t("door_hidden") : curtain ? t("door_curtain_ok") : room)),
      h("span.both", {}, curtain ? say("act", "undo", null) : [say("act", "door_curtain", "curtain"), say("door", "door_is", "door")]));
  }
  async function tell(entry, id, kind) {
    await voice.classify(entry, id, kind);
    // "Door" moves the row to the list above: the focus goes along, to the row, for one more Enter must not change anything.
    const row = kind === "door" && [...frame.el.querySelectorAll(".doors:not(.unsure) li")].find(row => row.dataset.key === id);
    if (row) giveFocus(frame.el, row);
  }

  function drawMain(plan) {
    const {t} = app, {entry, on, busy, closing, failed, doors, unsure, marking, marksLost, marksBroken, replaced} = plan, again = [t("door_remark"), () => show("mark")];
    const swapped = replaced && notice("sys_info", t("door_replaced"), [[t("door_keep_off"), () => voice.allow(entry, false)]]);
    if (swapped) for (const [name, value] of [["role", "status"], ["data-key", "replaced"]]) setAttr(swapped, name, value);
    frame.show(t("door_title"), [
      flip("all", on, t("door_switch"), t("door_switch_d", panelName(app)), () => on ? voice.allow(entry, false) : show("ask", "cancel"), null, busy, marksBroken),
      marksBroken && warn("broken", t("door_broken", panelName(app)), [again]),
      swapped,
      marksLost > 0 && warn("gone", marksLost === 1 ? t("door_gone_1") : t("door_gone", marksLost), [again, [t("door_forget"), () => voice.forget(entry)]]),
      failed && failure(app, plan),
      notice("sys_mic", t("door_warn")),
      doors.length ? [h("h4", {}, t(on ? "door_list_on" : closing ? "saving" : "door_list_off")), on && h("p.note", {}, t("door_many")), on && !doors.some(door => door.open) && h("p.none-yet", {}, t("door_none_on")),
        h("ul.doors", {"data-key": "doors"}, doors.map(door => doorRow(plan, door)))] : h("p.note", {}, t("door_empty")),
      unsure.length > 0 && [h("h4", {}, t("door_unsure")), h("p.note", {}, t("door_unsure_d")), h("ul.doors.unsure", {"data-key": "unsure"}, unsure.map(row => unsureRow(plan, row)))],
      h("p.note", {}, marking ? `${t("door_mark_d")} ${t("door_mark_safe")}` : t("door_mark_old")),
      marking && !marksBroken && h("button.btn.full", {"data-key": "mark", onclick: () => show("mark")}, icon("ui_add", 18), t("door_mark")),
    ], done(), ".voice");
  }

  function drawAsk({entry, doors}) {
    const {t} = app, chosen = doors.filter(door => door.open).map(door => door.name).join(", ");
    frame.show(t("door_ask"), [h("p", {}, t("door_warn")), h("p.note", {}, chosen ? t("door_ask_prev", chosen) : t("door_ask_next"))],
      [cancel(), h("button.btn.main", {"data-key": "go", onclick: () => { voice.allow(entry, true); show("main", "all"); }}, t("door_ask_go"))]);
  }

  function drawMark({entry, marksBroken}, all) {
    const {t} = app, {picked, query, find} = sheet, toggle = id => () => {
      if (!picked.delete(id)) picked.add(id);
      redraw();
    };
    const save = ids => () => { voice.mark(entry, ids); show("main", "mark"); };
    const words = fold(query).split(/\s+/), found = all.filter(item => { const text = fold(`${item.name} ${about(app, item)}`); return words.every(word => text.includes(word)); });
    const start = marksBroken && warn("remark", t("door_remark_d"), picked.size ? [] : [[t("door_remark_0"), save([])]]);
    if (start) for (const none of start.querySelectorAll("button")) setAttr(none, "data-last", "");
    frame.show(t("door_mark_t"), [start, h("div", {"data-key": "find", "data-own": ""}), !found.length && h("p.note", {}, t("none_found")),
      h("div.ticks", {}, found.map(item => h("button.fitem", {role: "checkbox", "aria-checked": String(picked.has(item.id)), "data-key": item.id, onclick: toggle(item.id)},
        h("span.tick", {}, icon("ui_check", 18), icon("ui_minus", 18)), h("span", {}, item.name), h("small", {}, about(app, item)))))],
    [cancel(), h("button.btn.main", {"data-key": "go", disabled: !picked.size, onclick: save(picked)},
      !picked.size ? t("door_add") : marksBroken ? t("door_remark_go", picked.size) : t("door_add_n", picked.size))], ".voice");
    const place = frame.el.querySelector("[data-own]");
    if (find.parentElement !== place) place.append(find);
  }

  /** Nothing to show yet, or no answer. */
  function drawWait() {
    const {t} = app;
    frame.show(t("door_title"), [voice.answer || voice.unread ? unread(app) : h("div.bone", {role: "status", "aria-label": t("loading")})], done(), ".voice");
  }

  function update() {
    if (!sheet) return;
    if (!isAdmin(app)) return close();
    const plan = planOf(app);
    // Another panel came on show: a question about the one before is not about this one.
    if (sheet.entry !== plan?.entry) sheet = {kind: "main", entry: plan?.entry, picked: new Set()};
    const found = sheet.kind === "mark" && voice.candidates(app.hass, plan.entry);
    const now = JSON.stringify([app.lang, sheet.kind, panelName(app), voice.unread, !!voice.answer, plan, found]);
    if (now === drawn) return;
    drawn = now;
    if (!plan || voice.unread) drawWait(); else if (sheet.kind === "ask") drawAsk(plan); else if (found) drawMark(plan, found); else drawMain(plan);
  }

  // Not saved, and nowhere on show: the sheet was closed before the answer came, or another panel or device is there now.
  voice.lost = (entry, ids, why) => {
    const {t, view: {open}} = app, row = !sheet && app.tree.byId.get(open), here = planOf(app)?.entry === entry && (sheet || row?.items.some(({id}) => ids.includes(id)));
    const name = app.panels.find(({id}) => voice.plan(app.hass, id)?.entry === entry)?.name ?? "";
    if (!here) app.act.say(`${name}: ${t(why)}`);
  };
  app.act.voice = () => {
    if (!isAdmin(app)) return;
    voice.start();
    show("main");
    voice.read();
  };
  return {el: frame.el, update, escape: () => { const {open} = frame; close(); return open; }};
}

/** "Open by voice" in the detail of a lock, a gate or anything else in the list of doors. */
export function voiceLine(app) {
  const el = h("div.vline");
  let drawn = "";

  /** row: the device on show; opened: it was not a moment ago. */
  function update(row, opened) {
    const {t, voice} = app, watched = isAdmin(app) && row.items.some(({id}) => mayOpen(id));
    if (watched && opened) voice.read();
    const plan = watched && planOf(app), doors = plan ? plan.doors.filter(door => row.items.some(({id}) => id === door.id)) : [];
    const failed = doors.some(({id}) => plan.failed?.includes(id)), now = JSON.stringify([app.lang, voice.unread, plan?.why, plan && [panelName(app), plan.entry, plan.on, plan.closing], failed, doors]);
    if (now === drawn) return;
    drawn = now;
    const root = el.getRootNode(), held = el.contains(root.activeElement);
    draw(el, !doors.length ? [] : voice.unread ? unread(app, failed && plan.why === "door_unknown" ? "door_unknown" : undefined) : plan.closing ? notice("sys_mic", t("saving"))
      : !plan.on ? notice("sys_mic", t("door_one_off", panelName(app)), [[t("door_setup"), () => app.act.voice()]])
      : [failed && failure(app, plan), doors.map(door => h("div.one", {"data-key": door.id, "aria-busy": door.busy && "true"},
        control(app, plan, door, t("door_one"), door.exposed ? doors.length > 1 && door.name : t("door_hidden"), () => openHa(EXPOSE), `${t("door_one")}: ${door.name}`)))]);
    if (held && !el.contains(root.activeElement)) giveFocus(el, el.querySelector("button"));
  }
  return {el, update};
}
