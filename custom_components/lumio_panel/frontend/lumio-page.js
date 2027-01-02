// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// What the Home and the Lumio panels page have in common. A page says in view() how it looks now; draw() moves only the differences
// into the one on screen (morph), so a press, the focus and an open list survive the next state. Presses go by data-a: the name of
// a method in `acts`, with the pressed element.
import {h, icon, morph, openHa} from "./lumio-dom.js?v=7";
import {textsFor} from "./lumio-pages-text.js?v=10";

const CSS = new URL("./lumio-pages.css?v=7", import.meta.url).href;
const QUIET = 150;  // ms between two drawings: a busy house reports many states a second
const ASK = 500;    // ms after the last change of rooms, devices or entities; one edit often changes several
const NEWS = 5000, NEWS_BACK = 9000;

export class Page {
  acts = {};

  constructor(root, {hass, base, fail}, name) {
    this.root = root;
    this.fail = fail;
    this.base = base;
    this.body = h("main.body", {});
    this.news = h("div.toast", {role: "status"});
    this.el = h("div.page." + name, {}, this.body, this.news);
    this.el.onclick = event => this.#press(event);
    this.el.style.visibility = "hidden";  // until its styles are there, or did not come
    const css = h("link", {rel: "stylesheet", href: CSS});
    css.onload = css.onerror = () => { this.el.style.visibility = ""; };
    root.replaceChildren(css, this.el);
    this.minute = setInterval(() => this.draw(), 60000);
    this.#take(hass);
  }

  /** The nodes of the page as it should be now. */
  view() { return []; }
  /** After the nodes are in place: what is no attribute, such as the value of a slider. */
  settle() {}
  /** Reads what the page asks Home Assistant for and a new hass does not bring. Again after rooms, devices or entities changed. */
  read() {}

  update(hass) {
    const before = this.hass;
    this.#take(hass);
    if (["entities", "devices", "areas"].some(key => before[key] !== hass[key])) {
      clearTimeout(this.again);
      this.again = setTimeout(() => this.read(), ASK);
    }
    this.redraw();
  }
  /** Draws soon, once for everything that came in the meantime. */
  redraw() {
    if (this.waiting) return;
    this.waiting = setTimeout(() => { this.waiting = null; this.draw(); }, this.drawn ? QUIET : 0);
  }
  draw() {
    if (this.gone) return;
    try {
      morph(this.body, this.view());
      this.settle();
      this.drawn = true;
    } catch (error) {
      if (!this.fail || !this.drawn) throw error;  // the first drawing is part of opening the page
      this.fail(error);
    }
  }
  destroy() {
    this.gone = true;
    clearTimeout(this.waiting);
    clearTimeout(this.quiet);
    clearTimeout(this.again);
    clearInterval(this.minute);
    this.dialog?.close();
  }

  #take(hass) {
    this.hass = hass;
    this.lang = (hass.locale?.language || hass.language || "en").startsWith("vi") ? 0 : 1;
    this.t = textsFor(this.lang);
    this.admin = hass.user?.is_admin === true;
    this.el.lang = this.lang ? "en" : "vi";
  }
  #press(event) {
    const target = event.target.closest?.("[data-a]");
    if (!target || target.disabled || target.getAttribute("aria-disabled") === "true") return;
    this.acts[target.getAttribute("data-a")]?.call(this, target);
  }

  // ---- numbers ----

  number(value, digits = 0) { return value.toLocaleString(this.hass.locale?.language, {maximumFractionDigits: digits}); }
  degrees(value) { return this.number(value, 1) + "°"; }
  /** "18:20" today, "18:20 30/12" before that, in the time of the house. */
  moment(time) {
    const zone = {timeZone: this.hass.config?.time_zone}, language = this.hass.locale?.language, date = new Date(time);
    const day = at => at.toLocaleDateString("en-CA", zone), clock = date.toLocaleTimeString(language, {hour: "2-digit", minute: "2-digit", ...zone});
    return day(date) === day(new Date()) ? clock : clock + " " + date.toLocaleDateString(language, {day: "numeric", month: "numeric", ...zone});
  }

  // ---- leaving ----

  info(entityId) { this.root.host.dispatchEvent(new CustomEvent("hass-more-info", {detail: {entityId}, bubbles: true, composed: true})); }
  open(path) { openHa(`${this.base}/${path}`); }

  // ---- doing ----

  /** calls: [domain, service, data][]. @returns {Promise<string>} "" when all went through, else what went wrong */
  async send(calls) {
    const sent = await Promise.allSettled(calls.map(([domain, service, data]) => this.hass.callService(domain, service, data)));
    const failed = sent.find(({status}) => status === "rejected");
    return failed ? failed.reason?.message || this.t("failed") : "";
  }
  /** Sends and tells: `text`, with a way back when `back` is given as calls. */
  async tell(calls, text, back = []) {
    const failed = await this.send(calls);
    if (failed) return this.say(this.t("failed"));
    this.say(text, back.length && {label: this.t("back_on"), run: () => this.tell(back, this.t("sent"))});
  }
  say(text, action) {
    if (this.gone) return;
    clearTimeout(this.quiet);
    this.news.replaceChildren(h("span", {}, text), action ? h("button", {onclick: action.run}, action.label) : "");
    this.quiet = setTimeout(() => this.news.replaceChildren(), action ? NEWS_BACK : NEWS);
  }
  /** Asks before something that cannot be taken back, or with fields in `more`. @returns {Promise<boolean>} */
  ask(text, yes, more = []) {
    this.dialog?.close();
    return new Promise(answer => {
      const close = value => () => { answer(value); dialog.close(); dialog.remove(); };
      const dialog = this.dialog = h("dialog", {"aria-label": text}, h("p", {}, text), ...more, h("div.line", {},
        h("button.btn", {onclick: close(false)}, this.t("cancel")), h("button.btn.main", {onclick: close(true)}, yes)));
      dialog.onclose = () => { answer(false); dialog.remove(); };
      this.el.append(dialog);
      dialog.showModal();
    });
  }
}

/** A line that opens to more lines, one for each of `rows`: [props, title, text][]. props: how a press on the line is told. */
export const fold = (level, name, title, text, props, open, rows) => [
  h("button.item." + level, {...props, "aria-expanded": open}, h("span.pic", {}, icon(name)), h("span.what", {}, h("b", {}, title), text && h("small", {}, text)), icon("ui_chevron_down", 18)),
  ...open ? rows.map(([own, title, text]) => h("button.item.sub", own, h("span.what", {}, h("b", {}, title), text && h("small", {}, text)), icon("ui_chevron_right", 18))) : []];

/** A line of the lists "Needs a look" and "To do". action: a button's text, or the whole line is the button. */
export const line = (level, name, title, text, props, action) => action
  ? h("div.item." + level, {"data-k": props["data-k"]}, h("span.pic", {}, icon(name)), h("span.what", {}, h("b", {}, title), text && h("small", {}, text)), h("button.btn", {...props, "data-k": null}, action))
  : h("button.item." + level, props, h("span.pic", {}, icon(name)), h("span.what", {}, h("b", {}, title), text && h("small", {}, text)), icon("ui_chevron_right", 18));
