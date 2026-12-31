// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// PLAN-084 T2: the sidebar's "Lumio" entry. HA imports this module when the entry is opened, also in a tab that was
// open before Lumio was set up (Lumio's extra modules load only with the page). It loads those modules, then shows
// the Lumio dashboard; if they do not load it draws Lumio's "still loading" message instead of a blank page.
import {fallbackView} from "./lumio-strategy.js?v=13";

const esc = text => String(text).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"})[c]);

export class LumioHome extends HTMLElement {
  set hass(hass) {
    this._hass = hass;
    this.open();
  }
  set panel(panel) {
    this._panel = panel;
    this.open();
  }
  async open() {
    if (this.opening || !this._hass || !this._panel) return;
    this.opening = true;
    const {modules = [], dashboard = "/lumio"} = this._panel.config || {};
    try {
      await Promise.all(modules.map(url => import(new URL(url, location.origin).href)));
      if (!customElements.get("ll-strategy-dashboard-lumio")) throw new Error("Lumio strategy missing");
      history.replaceState(null, "", dashboard);
      window.dispatchEvent(new CustomEvent("location-changed", {detail: {replace: true}}));
    } catch (err) {
      console.error("Lumio panel", err);
      this.draw();
    }
  }
  draw() {
    const [title, ...rest] = fallbackView(this._hass).views[0].cards[0].content.split("\n").filter(Boolean);
    // BUG-1206-199: padding, not a top margin, which collapsed through the panel and pushed all of HA down.
    this.style.display = "block";
    this.innerHTML = `<div style="max-width:560px;margin:0 auto;padding:48px 24px;box-sizing:border-box;font-family:var(--ha-font-family-body,sans-serif);` +
      `color:var(--primary-text-color)"><h2>${esc(title.replace(/^#+\s*/, ""))}</h2>` +
      rest.map(line => `<p>${esc(line.replace(/\*\*/g, ""))}</p>`).join("") + "</div>";
  }
}

if (!customElements.get("lumio-home")) customElements.define("lumio-home", LumioHome);
