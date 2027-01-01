// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// PLAN-084: registers the Lumio dashboard strategy first and small. HA waits only 5 s for the element
// (frontend get-strategy.ts MAX_WAIT_STRATEGY_LOAD) and shows its own English error card for any error from
// generate(); this file loads the large module itself and always answers with a Lumio view.
const PANEL = new URL("lumio-panel.js?v=44", import.meta.url).href;
const WAIT = 30000;

export function fallbackView(hass) {
  const vi = (hass?.locale?.language || hass?.language || "").startsWith("vi");
  const content = vi ?
    "## Lumio chưa tải xong\nGiao diện Lumio chưa tải được. Hãy tải lại trang (trên app: kéo màn hình xuống).\n\n" +
      "Vẫn thấy thông báo này thì mở **Cài đặt › Thiết bị & dịch vụ › Lumio Panel** để kiểm tra tích hợp." :
    "## Lumio is still loading\nThe Lumio interface did not load. Reload the page (in the app: pull the screen down).\n\n" +
      "If this message stays, open **Settings › Devices & services › Lumio Panel** to check the integration.";
  return {views: [{title: "Lumio", path: "lumio", cards: [{type: "markdown", content}]}]};
}

export class LumioStrategy extends HTMLElement {
  /** Does a changed registry need a new dashboard? HA makes one after every change unless asked here, and that closes open dialogs. */
  static shouldRegenerate(config, before, now) {
    if (["entities", "devices", "areas", "floors"].every(key => before[key] === now[key])) return false;
    try { return globalThis.lumioDashboard.shouldRegenerate(config, before, now); } catch { return true; }
  }
  static async generate(config, hass) {
    try {
      if (!globalThis.lumioDashboard) {
        let timer;
        await Promise.race([import(PANEL),
          new Promise((_, fail) => { timer = setTimeout(() => fail(new Error("Lumio module timeout")), WAIT); })])
          .finally(() => clearTimeout(timer));
      }
      return await globalThis.lumioDashboard.generate(config, hass);
    } catch (err) {
      console.error("Lumio dashboard", err);
      return fallbackView(hass);
    }
  }
}

if (!customElements.get("ll-strategy-dashboard-lumio")) customElements.define("ll-strategy-dashboard-lumio", LumioStrategy);
// Home Assistant replaces window.customElements while it starts and never asks the one before. This file is often there first,
// so what it registered is registered again.
(first => first.whenDefined?.("home-assistant").then(() => {
  if (!customElements.get("ll-strategy-dashboard-lumio")) customElements.define("ll-strategy-dashboard-lumio", first.get("ll-strategy-dashboard-lumio"));
}))(customElements);
