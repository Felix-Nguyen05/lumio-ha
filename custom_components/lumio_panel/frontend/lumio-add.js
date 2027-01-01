// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// C-045: the page behind "Add the Lumio page to the sidebar". Lumio makes no dashboard by itself; opening this link
// does, with Home Assistant's own commands, then shows it. A page of its own because Home Assistant imports the module
// of a page when it is opened, also in a tab from before Lumio was set up, where Lumio's extra modules are missing.

const WAIT = 15000;
const STRATEGY = "custom:lumio";
const TEXT = {
  en: ["Adding the Lumio page…", "The Lumio page was not added", "Check the connection to Home Assistant, then try again.", "Try again"],
  vi: ["Đang thêm trang Lumio…", "Chưa thêm được trang Lumio", "Kiểm tra kết nối tới Home Assistant rồi thử lại.", "Thử lại"],
};

async function lumioAmong(hass, all) {
  const configs = await Promise.all(all.map(({mode, url_path}) => mode === "storage" ?
    hass.callWS({type: "lovelace/config", url_path, force: false}).catch(() => null) : null));
  return all.find((_, i) => configs[i]?.strategy?.type === STRATEGY)?.url_path;
}

// The address of the Lumio dashboard, undefined when nobody added one.
export const findDashboard = async hass => lumioAmong(hass, await hass.callWS({type: "lovelace/dashboards/list"}));

// The Lumio dashboard that is there, or a new one.
export async function addDashboard(hass) {
  const all = await hass.callWS({type: "lovelace/dashboards/list"});
  const found = await lumioAmong(hass, all);
  if (found) return found;
  const taken = new Set([...all.map(({url_path}) => url_path), ...Object.keys(hass.panels || {})]);
  let url_path = "lumio-dashboard";
  for (let i = 2; taken.has(url_path); i++) url_path = `lumio-dashboard-${i}`;
  const made = await hass.callWS({type: "lovelace/dashboards/create", url_path, title: "Lumio",
    icon: "mdi:tablet-dashboard", show_in_sidebar: true, require_admin: false, mode: "storage"});
  try {
    await hass.callWS({type: "lovelace/config/save", url_path, config: {strategy: {type: STRATEGY}}});
  } catch (err) {
    // An empty dashboard is worse than none.
    await hass.callWS({type: "lovelace/dashboards/delete", dashboard_id: made.id}).catch(() => {});
    throw err;
  }
  return url_path;
}

export class LumioAdd extends HTMLElement {
  set hass(hass) {
    this._hass = hass;
    this.go();
  }
  set panel(panel) {
    this._panel = panel;
    this.go();
  }
  async go() {
    if (!this._hass || !this._panel) return;
    if (this._path) this.show();
    if (this._busy) return;
    this._busy = true;
    this.draw(false);
    try {
      await Promise.all((this._panel.config?.modules || []).map(url => import(new URL(url, location.origin).href)));
      this._path = await addDashboard(this._hass);
      // Home Assistant tells the page about a new dashboard a moment later, through `hass`.
      this._timer = setTimeout(() => location.assign(`/${this._path}`), WAIT);
      this.show();
    } catch (err) {
      console.error("Lumio dashboard", err);
      this.draw(true);
    }
  }
  show() {
    if (!this._hass.panels?.[this._path] || !this._timer) return;
    clearTimeout(this._timer);
    this._timer = null;
    history.replaceState(null, "", `/${this._path}`);
    window.dispatchEvent(new CustomEvent("location-changed", {detail: {replace: true}}));
  }
  disconnectedCallback() {
    clearTimeout(this._timer);
  }
  draw(failed) {
    const [adding, title, hint, again] = TEXT[(this._hass.locale?.language || this._hass.language || "").startsWith("vi") ? "vi" : "en"];
    this.style.display = "block";
    this.innerHTML = `<div style="max-width:560px;margin:0 auto;padding:48px 24px;box-sizing:border-box;` +
      `font-family:var(--ha-font-family-body,sans-serif);color:var(--primary-text-color)" role="status">` +
      (failed ? `<h2>${title}</h2><p>${hint}</p><button style="font:inherit;min-height:44px;padding:0 24px;border:0;` +
        `border-radius:22px;background:var(--primary-color);color:var(--text-primary-color,#fff);cursor:pointer">${again}</button>` :
        `<h2>${adding}</h2>`) + "</div>";
    const button = this.querySelector?.("button");
    if (button) button.onclick = () => { this._busy = false; this.go(); };
  }
}

if (!customElements.get("lumio-add")) customElements.define("lumio-add", LumioAdd);
