// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// D-037, C-038: which doors voice may open, per panel, without DOM. The integration keeps the choice and does the refusing; this
// reads it, changes it and sorts the doors into the lists of the sheet. Names come from the house: put them on the page as text.

const GET = "lumio_panel/voice_unlock/get", SET = "lumio_panel/voice_unlock/set";
// [text, icon]. A cover without a device class is "none": blocked until somebody says what it is.
const KINDS = {lock: ["k_lock", "dev_lock_locked"], switch: ["k_switch", "dev_switch_on"], input_boolean: ["k_switch", "dev_switch_on"],
  button: ["k_button", "dev_switch_on"], input_button: ["k_button", "dev_switch_on"], scene: ["k_scene", "ui_scenes"], script: ["k_script", "ui_scenes"],
  automation: ["k_auto", "ui_scenes"]};
const COVERS = new Map([["door", ["k_door", "sensor_door_closed"]], ["gate", ["k_gate", "sensor_door_closed"]], ["garage", ["k_garage", "room_garage"]],
  ["shutter", ["k_shutter", "room_garage"]], ["window", ["k_window", "sensor_window_closed"]], ["", ["k_none", "dev_curtain_open"]]]);

const domainOf = id => id.split(".")[0];
const list = value => Array.isArray(value) ? value : [];
/** Whether `panel` is already as `make` wants it: then it is saved, whatever became of the answer. */
const has = (panel, make) => {
  const {forget_lost, ...sent} = make(panel);
  return !(forget_lost && panel.marksLost) && !("enabled" in sent && panel.replaced) && !(sent.marked && panel.marksBroken)
    && Object.entries(sent).every(([key, value]) => String([value].flat().sort()) === String([panel[key]].flat().sort()));
};
/** For #change: allows more, whatever else is in the lists. */
const LOOSER = () => false;
/** Whether an entity can be in the list of doors at all. */
export const mayOpen = id => domainOf(id) === "cover" || Object.hasOwn(KINDS, domainOf(id));

/** The name the assistant hears, which has the device's in it. */
const nameOf = (hass, id) => hass.states?.[id]?.attributes?.friendly_name || hass.entities?.[id]?.name || id;
function roomOf(hass, id) {
  const entry = hass.entities?.[id], device = hass.devices?.[entry?.device_id];
  return hass.areas?.[entry?.area_id || device?.area_id || hass.devices?.[device?.parent_device_id]?.area_id]?.name || "";
}
const byName = hass => { const {compare} = new Intl.Collator(hass.locale?.language, {numeric: true}); return (a, b) => compare(a.name, b.name) || (a.id < b.id ? -1 : 1); };

export class VoiceDoors {
  answer = null;       // the last answer of GET
  unread = false;      // the last GET failed: `answer` may be out of date, so nobody may show it as what is
  lost = null;         // (entry, ids, why) => void: a change was not saved; why: see #failed
  #call; #tell;
  #failed = new Map(); // entry id: {ids, make, check, why} of its last change that was not saved; ids: doors, or "all" for the common switch;
                       // make, or check for a class: tells whether it was saved after all;
                       // why: the words for it. door_unknown: it was sent, and nothing could be read since; door_changed: somebody else was first
  #said = new Map();   // cover: {kind, hidden}, what the user said it is since the sheet was opened, kind null after Undo
  #busy = new Set();   // covers whose class is on its way
  #steps = [];         // {entry, ids, make}: changes that are on their way, shown as if they were saved
  #last = Promise.resolve();

  /** call: hass.callWS; changed: draw again. */
  constructor(call, changed) {
    this.#call = call;
    this.#tell = changed;
  }

  // One command after the other: each list that is sent replaces the whole one, so it is made from the answer before it.
  #queue(work) { return this.#last = this.#last.then(work, work); }

  async #read() {
    try { this.answer = await this.#call({type: GET}); this.unread = false; } catch { this.unread = true; }
    for (const [entry, change] of [...this.#failed]) {
      if (this.unread) break;
      const saved = change.check ? await this.#saved(change.check) : has(this.#panel(entry, []), change.make);
      if (this.#failed.get(entry) !== change) continue;
      if (saved) this.#failed.delete(entry); else if (!this.unread && change.why === "door_unknown") change.why = "door_fail";
    }
    this.#tell();
  }
  /** Whether a class was saved whose answer did not come. When that cannot be read either, nobody knows. */
  async #saved(check) {
    try { return await check(); } catch (error) {
      if (error?.code !== "not_found") this.unread = true;
      return false;
    }
  }
  read() { return this.#queue(() => this.#read()); }

  /** The sheet opens or closes: what was said is over, and so is the failure of the panel it showed. */
  start(entry) {
    this.#failed.delete(entry);
    this.#said.clear();
    this.#tell();
  }

  /** door_unknown: it may have been saved, only the answer was lost. */
  #fail(entry, ids, make, why, check) {
    if (why === "door_unknown" && !this.unread) why = "door_fail";
    this.#failed.set(entry, {ids, make, check, why});
    this.#tell();
    this.lost?.(entry, ids, why);
  }

  #panel(entry, steps = this.#steps) {
    const {enabled, entities, marked, marked_lost, marked_broken, blocked_groups, door_groups, group_needs, replaced, rev} = list(this.answer?.panels).find(panel => panel.entry_id === entry) ?? {};
    return steps.filter(step => step.entry === entry).reduce((panel, step) => {
      const sent = step.make(panel);
      return {...panel, ...sent, ...sent.forget_lost && {marksLost: 0}, ...sent.marked && {marksBroken: false}, ..."enabled" in sent && {replaced: false}};
    },
      {enabled: enabled === true, entities: list(entities), marked: list(marked), marksLost: marked_lost ?? 0, marksBroken: marked_broken === true, blocked: list(blocked_groups), doorGroups: list(door_groups), needs: group_needs ?? {}, replaced: replaced === true, rev});
  }

  /**
   * make: what to send, made from {enabled, entities, marked}. A change that is not saved goes back to what the server has.
   * looser: only for what lets voice do more: that is never sent again by itself, somebody has to look at the new lists first.
   * looser(shown, now): whether it would do more by now than what was on show said.
   */
  #change(entry, ids, make, looser) {
    const shown = this.#panel(entry);
    this.#failed.delete(entry);
    this.#steps.push({entry, ids, make});
    this.#tell();
    return this.#queue(async () => {
      // Another browser may have changed the lists, so read them first. If it does so between this and SET, the integration refuses the
      // old rev: then once more, from the new answer, unless it is looser. An older integration has no rev, there that change is lost.
      let told = null, sent = {}, again = true, why = "door_fail";
      for (let tries = 0; again && tries < 2; tries++) {
        again = false;
        await this.#read();
        if (this.unread) break;
        const panel = this.#panel(entry, []);
        if (looser && looser(shown, panel)) {
          why = "door_changed";
          break;
        }
        sent = make(panel);
        try { told = await this.#call({type: SET, entry_id: entry, ...panel.rev && {rev: panel.rev}, ...sent}); }
        catch (error) {
          why = error?.code === "changed" ? "door_changed" : "door_unknown";  // unknown: the answer may be lost and the change saved, so read
          again = why === "door_changed" && !looser;
        }
      }
      if (told) why = "door_fail";
      if (told) this.answer = {...this.answer, panels: list(this.answer.panels).map(panel => panel.entry_id === entry ? told : panel)};
      if (!this.unread && (!told || sent.marked)) await this.#read();  // `entities` has what is marked
      this.#steps.shift();  // this one: they go in order
      // A yes is not enough: with damaged data the integration takes `enabled` and stays off.
      if (has(this.#panel(entry, []), make)) this.#tell(); else this.#fail(entry, ids, make, why);
    });
  }
  /** Turning on opens every chosen door at once: only those the question named. */
  allow(entry, enabled) { return this.#change(entry, ["all"], () => ({enabled}), enabled && ((shown, now) => now.entities.some(id => !shown.entities.includes(id)))); }
  choose(entry, id, on) { return this.#change(entry, [id], ({entities}) => ({entities: on ? [...new Set([...entities, id])] : entities.filter(other => other !== id)}), on && LOOSER); }
  /** No ids: there is nothing to mark, for marks that cannot be read. */
  mark(entry, ids) { return this.#change(entry, [...ids], ({marked}) => ({marked: [...new Set([...marked, ...ids])]}), ![...ids].length && LOOSER); }
  unmark(entry, id) { return this.#change(entry, [id], ({marked}) => ({marked: marked.filter(other => other !== id)}), LOOSER); }

  /** Gives up the marks of what is gone from Home Assistant. */
  forget(entry) { return this.#change(entry, ["gone"], () => ({forget_lost: true}), (shown, now) => now.marksLost > shown.marksLost); }

  /** Writes what a cover is into Home Assistant, for every panel: "curtain", "door" or null. */
  classify(entry, id, kind) {
    if (this.#busy.has(id)) return this.#last;
    this.#busy.add(id);
    this.#failed.delete(entry);
    this.#tell();
    return this.#queue(async () => {
      // A curtain is no longer in the next answer, and with it whether it is shared.
      const hidden = list(this.answer?.entities).some(item => item.entity_id === id && item.exposed === false);
      const said = () => this.#said.set(id, {kind, hidden});
      const check = async () => {
        const {device_class: now} = await this.#call({type: "config/entity_registry/get", entity_id: id});
        return (now ?? null) === kind && !!said();
      };
      let saved = false;
      try {
        await this.#call({type: "config/entity_registry/update", entity_id: id, device_class: kind});
        saved = !!said();
      } catch { /* told below */ }
      await this.#read();
      saved ||= !this.unread && await this.#saved(check);
      this.#busy.delete(id);
      if (saved) this.#tell(); else this.#fail(entry, [id], null, "door_unknown", check);
    });
  }
  /** Takes back "Door": first out of what this panel may open, so that it is blocked again. */
  async unsay(entry, id) {
    if (this.#panel(entry).entities.includes(id)) {
      await this.choose(entry, id, false);
      if (this.#failed.has(entry)) return;
    }
    await this.classify(entry, id, null);
  }

  /**
   * What the sheet and the detail show of one panel; plain data. null: not read yet, or the integration does not know this panel.
   * failed: what the last change that was not saved was about, see #failed; why: the words for it. marksLost: how many marks are of things that are gone;
   * marksBroken: the marks cannot be read, so everything is refused. blocked: a group of two doors, voice never opens it; needs: names of what has to
   * be chosen before this group opens. replaced: turned off because the panel took the place of another, and nobody has answered yet. busy: on its way; closing: turned off here, not yet there.
   * @returns {?{entry, on, busy, closing, failed: ?string[], why: ?string, marking, marksLost: number, marksBroken: boolean, replaced: boolean, doors: {id, name, room, kind, icon, exposed, open, marked, said, busy, blocked, needs: string[]}[], unsure: {id, name, room, icon, exposed, curtain, busy}[]}}
   */
  plan(hass, panelId) {
    const device = hass.devices?.[panelId], entries = [device?.config_entry_id, device?.primary_config_entry, ...list(device?.config_entries)];
    const entry = list(this.answer?.panels).find(panel => entries.includes(panel.entry_id))?.entry_id;
    if (!entry) return null;
    const {enabled, entities, marked, marksLost, marksBroken, blocked, doorGroups, needs, replaced} = this.#panel(entry), told = new Map(list(this.answer.entities).map(item => [item.entity_id, item]));
    const states = hass.states || {}, order = byName(hass), busy = new Set(this.#steps.filter(step => step.entry === entry).flatMap(({ids}) => ids));
    // Home Assistant sends the state with the new class a moment after its answer.
    const classOf = id => (this.#said.has(id) ? this.#said.get(id).kind : states[id]?.attributes?.device_class) || "";
    const curtain = id => this.#said.get(id)?.kind === "curtain";
    // Without a registry entry there is nowhere to write the class: a switch like any door. So is a group with a door in it: as a curtain it stays shut.
    // A group whose members are all away does not name them: not asked before it is back.
    const unsure = id => domainOf(id) === "cover" && !blocked.includes(id) && (curtain(id) || !classOf(id) && !entities.includes(id) && !!hass.entities?.[id]
      && !doorGroups.includes(id) && states[id]?.state !== "unavailable");
    const base = id => {
      const [kind, icon] = domainOf(id) !== "cover" ? KINDS[domainOf(id)] ?? ["", "ui_devices"] : states[id] && COVERS.get(classOf(id)) || ["", "sensor_door_closed"];
      return {id, name: nameOf(hass, id), room: roomOf(hass, id), kind, icon, exposed: told.get(id)?.exposed ?? !this.#said.get(id)?.hidden};
    };
    const guarded = [...told.keys()].filter(id => ["lock", "cover"].includes(domainOf(id)));
    // What another panel marked is not here; what was chosen here and is gone for now is, or it would open unseen when it is back.
    const doors = new Set([...guarded, ...entities.filter(id => !states[id])].filter(id => !unsure(id) && !marked.includes(id)));
    const row = id => ({...base(id), open: entities.includes(id), marked: marked.includes(id), said: this.#said.get(id)?.kind === "door", busy: busy.has(id),
      blocked: blocked.includes(id), needs: entities.includes(id) ? list(needs[id]).filter(other => !entities.includes(other)).map(other => nameOf(hass, other)) : []});
    return {entry, on: enabled, busy: busy.has("all"), closing: !enabled && this.#panel(entry, []).enabled, failed: this.#failed.get(entry)?.ids ?? null, why: this.#failed.get(entry)?.why, marking: Array.isArray(this.answer.mark_domains), marksLost, marksBroken, replaced,
      doors: [...[...doors].map(row).sort(order), ...marked.map(row).sort(order)],
      unsure: [...new Set([...guarded, ...this.#said.keys()])].filter(unsure).map(id => ({...base(id), curtain: curtain(id), busy: this.#busy.has(id)})).sort(order)};
  }

  /** What can still be marked for this panel. Technical and hidden things come last, none is left out. */
  candidates(hass, entry) {
    const {marked} = this.#panel(entry), domains = list(this.answer?.mark_domains), late = id => +!!(hass.entities?.[id]?.entity_category || hass.entities?.[id]?.hidden);
    const order = byName(hass);
    return Object.keys(hass.states || {}).filter(id => domains.includes(domainOf(id)) && !marked.includes(id))
      .map(id => ({id, name: nameOf(hass, id), room: roomOf(hass, id), kind: KINDS[domainOf(id)]?.[0] ?? ""}))
      .sort((a, b) => late(a.id) - late(b.id) || order(a, b));
  }
}
