// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// Behind "Visit" on the device page of Home Assistant: /lumio-screen/<panel>. With a Lumio dashboard it goes on to the page of that
// panel there; without one it shows the same page by itself, so nobody has to add a dashboard to reach the settings of a panel.
import {findDashboard} from "./lumio-add.js?v=2";

const BASE = "/lumio-screen";
const TEXT = {vi: ["Đang mở…", "Chưa mở được trang này", "Kiểm tra kết nối tới Home Assistant rồi tải lại trang.", "Tải lại"],
  en: ["Opening…", "This page did not open", "Check the connection to Home Assistant, then reload the page.", "Reload"]};

/** The device of a panel, by its own id or by the id of the panel (which is what the link carries). */
export function deviceOf(hass, path) {
  const id = decodeURIComponent((path || "").split("/").filter(Boolean)[0] || "");
  return hass.devices?.[id] ? id : Object.values(hass.devices || {}).find(device => device.identifiers?.some(([domain, own]) => domain === "lumio_panel" && own === id))?.id || id;
}

export class LumioScreenPage extends HTMLElement {
  set hass(hass) {
    this.currentHass = hass;
    if (this.shown) {
      try { this.shown.update(hass); } catch (error) { this.fail(error); }
    } else this.go();
  }
  set panel(panel) { this.config = panel?.config || {}; this.go(); }
  set route(route) { this.path = route?.path || ""; this.go(); }
  connectedCallback() { this.go(); }
  disconnectedCallback() { this.close(); }
  close() {
    this.shown?.destroy();
    this.shown = this.at = null;
  }

  async go() {
    const hass = this.currentHass;
    if (!this.isConnected || !hass?.devices || !this.config || this.path === undefined) return;
    const id = deviceOf(hass, this.path);
    if (this.at === id) return;
    this.close();
    this.at = id;
    // C-072: ?card=energy_solar goes straight to where that card is arranged
    const card = new URLSearchParams(location.search).get("card"), go = card ? {to: id, card} : null;
    if (!this.shadowRoot) this.attachShadow({mode: "open"});
    this.tell(0);
    try {
      await Promise.all((this.config.modules || []).map(url => import(new URL(url, location.origin).href)));
      const dashboard = await findDashboard(hass);
      if (!this.isConnected || this.at !== id) return;
      if (dashboard && this.currentHass.panels?.[dashboard]) {
        if (go) globalThis.lumioGo = go;
        history.replaceState(null, "", `/${dashboard}/${id}`);
        window.dispatchEvent(new CustomEvent("location-changed", {detail: {replace: true}}));
        return;
      }
      const {options, look, load} = globalThis.lumioScreen, [{mount}, on] = await Promise.all([load(), look(hass)]);
      if (!this.isConnected || this.at !== id) return;
      this.style.cssText = "display:block;min-height:100vh;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);background:var(--primary-background-color)";
      if (on) globalThis.lumioPaint(this, true);
      this.shown = mount(this.shadowRoot, {hass: this.currentHass, base: BASE, alone: true, ...options(this, id, {go})});
    } catch (error) {
      if (this.at === id) this.fail(error);
    }
  }
  fail(error) {
    console.error("Lumio panel page", error);
    this.shown?.destroy();
    this.shown = null;
    this.tell(1);
  }
  tell(failed) {
    const {currentHass: hass, shadowRoot: root} = this, [opening, title, hint, again] = TEXT[(hass.locale?.language || hass.language || "").startsWith("vi") ? "vi" : "en"];
    root.innerHTML = `<div role="status" style="max-width:560px;margin:0 auto;padding:48px 24px;font-family:var(--ha-font-family-body,sans-serif);color:var(--primary-text-color)">`
      + (failed ? `<h2>${title}</h2><p>${hint}</p><button style="font:inherit;min-height:44px;padding:0 24px;border:0;border-radius:22px;background:var(--primary-color);color:var(--text-primary-color,#fff);cursor:pointer">${again}</button>` : `<p>${opening}</p>`) + "</div>";
    const button = root.querySelector?.("button");
    if (button) button.onclick = () => location.reload();
  }
}

if (!customElements.get("lumio-screen-page")) customElements.define("lumio-screen-page", LumioScreenPage);
