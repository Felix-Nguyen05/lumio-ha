// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// "Copy to…" on the Lumio panels page (C-031): which panels and what, a preview, then one panel after the other, and the way back.
// Home Assistant decides what can be copied; here it only gets its words. Loaded by lumio-panels.js at the first press.
import {h} from "./lumio-dom.js?v=5";

const PARTS = ["layout", "accent", "screensaver", "wallpaper"];
const GOOD = ["same", "ok"], ALIKE = "same", READY = "would_apply";

async function call(hass, service, data) {
  const {response} = await hass.callWS({type: "call_service", domain: "lumio_panel", service, service_data: data, return_response: true});
  return response.targets[0].parts;
}

/** Why a part stays as it is, and what comes along with one that is copied. about: a part of the answer. */
const reasons = (t, {code, count, warnings = []}) => [...code ? [{code, count}] : [], ...warnings].map(why => t("c_" + why.code, why.count));

class Sheet {
  to = new Set();
  parts = new Set(PARTS);
  loss = false;  // photos added on the panels may go

  constructor(page, source, done) {
    this.page = page;
    this.t = page.t;
    this.source = source;
    this.done = done;
    this.others = page.list.filter(({id}) => id !== source.id);
    const near = this.others.filter(({online}) => online);
    if (near.length === 1) this.to.add(near[0].id);
    page.dialog?.close();
    this.el = page.dialog = h("dialog.copy", {});
    this.el.oncancel = event => { if (this.busy) event.preventDefault(); };
    this.el.onclose = () => { this.closed = true; this.el.remove(); };
    this.choose();
    page.el.append(this.el);
    this.el.showModal();
  }

  /** One step of the sheet. buttons: [text, press, main?, disabled?][] */
  #show(title, nodes, buttons = []) {
    const head = h("h2", {tabindex: -1}, title);
    this.el.setAttribute("aria-label", title);
    this.el.replaceChildren(head, ...nodes.flat().filter(Boolean), h("div.line", {}, buttons.map(([text, onclick, main, disabled]) => h("button.btn" + (main ? ".main" : ""), {onclick, disabled}, text))));
    if (this.el.open) head.focus();
  }
  #close = () => this.el.close();

  choose() {
    const {t, source} = this;
    const go = () => { this.el.querySelector(".btn.main").disabled = !this.to.size || !this.parts.size; };
    const pick = (set, key) => event => { if (event.target.checked) set.add(key); else set.delete(key); go(); };
    this.loss = false;
    this.#show(t("copy_title", source.name), [h("small", {}, t("copy_d")),
      h("fieldset.field", {}, h("legend", {}, t("copy_which")), this.others.map(({id, name, area, online}) => h("label.tick", {"aria-disabled": !online},
        h("input", {type: "checkbox", value: id, checked: this.to.has(id), disabled: !online, onchange: pick(this.to, id)}),
        h("span.what", {}, h("b", {}, name), h("small", {}, [!online && t("st_off"), area !== name && area].filter(Boolean).join(" · ")))))),
      h("fieldset.field", {}, h("legend", {}, t("copy_what")), h("div.chips", {}, PARTS.map(part => h("label.chip", {},
        h("input", {type: "checkbox", value: part, checked: this.parts.has(part), onchange: pick(this.parts, part)}), h("span", {}, t("part_" + part)))))),
    ], [[t("cancel"), this.#close], [t("copy_look"), () => this.preview(), true, !this.to.size || !this.parts.size]]);
  }

  /** The panels in this copy, in the order of the page. */
  get #chosen() { return this.others.filter(({id}) => this.to.has(id)); }

  #ask(panel, dry) {
    return call(this.page.hass, "copy_settings", {source_device_id: this.source.id, target_device_id: [panel.id], parts: PARTS.filter(part => this.parts.has(part)), dry_run: dry, allow_device_image_loss: this.loss});
  }

  #failed(back) {
    this.busy = false;
    if (!this.closed) this.#show(this.t("copy_title", this.source.name), [h("p", {role: "alert"}, this.t("copy_error"))], [[this.t("cancel"), this.#close], [this.t("copy_again"), back, true]]);
  }

  async preview() {
    const {t} = this, list = this.#chosen;
    this.#show(t("copy_wait"), [h("progress", {})], [[t("cancel"), this.#close]]);
    let found;
    try { found = await Promise.all(list.map(panel => this.#ask(panel, true))); } catch { return this.#failed(() => this.preview()); }
    if (this.closed) return;
    const go = list.filter((_, i) => Object.values(found[i]).some(({status}) => status === READY));
    const lost = found.flatMap(parts => Object.values(parts).flatMap(({code, count, warnings}) => [{code, count}, ...warnings])).filter(({code}) => ["target_device_images", "device_images_lost"].includes(code)).reduce((sum, {count}) => sum + count, 0);
    const alike = found.every(parts => Object.values(parts).every(({status}) => status === ALIKE));
    this.#show(t(alike ? "copy_alike" : go.length ? "copy_preview" : "copy_none"), [list.map((panel, i) => this.#about(panel, found[i])),
      lost > 0 && h("label.tick", {}, h("input", {type: "checkbox", checked: this.loss, onchange: event => { this.loss = event.target.checked; this.preview(); }}), h("span", {}, t("copy_loss", lost)))],
    [[t("copy_back"), () => this.choose()], go.length ? [t("copy_go", go.length), () => this.#run(go), true] : [t("copy_close"), this.#close, true]]);
  }

  /** What becomes of the parts of one panel, or became of them. Parts with the same to say share a line. */
  #about(panel, parts, more) {
    const {t} = this, lines = new Map();
    for (const part of PARTS.filter(part => parts[part])) {
      const {status} = parts[part], why = reasons(t, parts[part]), key = [status, ...why].join("\n");
      if (lines.has(key)) lines.get(key).names.push(t("part_" + part)); else lines.set(key, {status, why, names: [t("part_" + part)]});
    }
    return h("section.got", {}, h("div.line", {}, h("b", {}, panel.name), more), h("dl", {}, [...lines.values()].map(({status, why, names}) => h("div." + status, {},
      h("dt", {}, names.join(", ")), h("dd", {}, t("copy_" + status)), why.map(text => h("small", {}, text))))));
  }

  async #run(list) {
    const {t} = this, results = [];
    this.busy = true;
    for (const [i, panel] of list.entries()) {
      if (this.closed && !this.page.gone) break;  // the page may go in the middle; then the rest is still copied
      this.#show(t("copying", panel.name, i + 1, list.length), [h("progress", {max: list.length, value: i})]);
      try { results.push([panel, await this.#ask(panel, false)]); } catch { results.push([panel, null]); }
    }
    this.busy = false;
    await this.done();
    const fine = results.every(([, parts]) => parts && Object.values(parts).every(({status}) => GOOD.includes(status)));
    const title = t(fine ? "copy_done" : "copy_partly", results.length);
    if (this.closed) return this.page.say(title);
    this.#show(title, results.map(([panel, parts]) => !parts ? h("section.got", {}, h("div.line", {}, h("b", {}, panel.name)), h("small", {}, t("copy_error")))
      : this.#about(panel, parts, Object.values(parts).some(({status}) => status === "ok") && h("button.btn", {onclick: () => undo(this.page, panel, this.done)}, t("copy_undo")))),
    [[t("copy_close"), this.#close, true]]);
  }
}

/** @param {Page} page the Lumio panels page @param {object} source the panel to copy from @param {() => Promise} done something was copied */
export const copyFrom = (page, source, done) => new Sheet(page, source, done);

/** Asks, then brings a panel back to before its last copy. done: the way back is used up. */
export async function undo(page, panel, done) {
  const {t, hass} = page, back = force => call(hass, "undo_copy", {target_device_id: panel.id, force});
  if (!await page.ask(t("undo_ask", panel.name), t("copy_undo"), [h("small", {}, t("undo_ask_d"))])) return;
  try {
    let parts = await back(false);
    if (Object.values(parts).some(({code}) => code === "changed_since_copy")) {
      if (!await page.ask(t("undo_changed", panel.name), t("undo_force"), [h("small", {}, t("undo_changed_d"))])) return;
      parts = await back(true);
    }
    const bad = Object.values(parts).find(({status}) => !GOOD.includes(status));
    page.say(bad ? t("undo_failed", panel.name, reasons(t, bad)[0]) : t("undone", panel.name));
  } catch { page.say(t("failed")); }
  await done();
}
