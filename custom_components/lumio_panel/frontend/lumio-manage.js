// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// PLAN-098 Q9: opens the Devices page in the shadow root of its card (lumio-manage-card in lumio-panel.js, which loads this file).
import {boards} from "./lumio-manage-data.js?v=2";
import {pageLayout} from "./lumio-manage-layout.js?v=2";
import {createApp, h} from "./lumio-manage-ui.js?v=2";

const CSS = new URL("./lumio-manage.css?v=2", import.meta.url).href;

/**
 * @param {ShadowRoot} root
 * @param {{hass: object, base: string, grid: {gridSpot, packTiles}, go?: {panelId, page}}} options base: path of the dashboard;
 *   go: the panel and page the layout editor asks devices for
 * @returns {{update: (hass) => void, destroy: () => void}}
 */
export function mount(root, {hass, base, grid, go}) {
  const app = createApp(hass, {panelId: go?.panelId, grid}), page = pageLayout(app, {base}), css = h("link", {rel: "stylesheet", href: CSS});
  let open = true;
  page.el.style.visibility = "hidden";  // until its styles are there, or did not come
  css.onload = css.onerror = () => {
    if (!open) return;
    page.el.style.visibility = "";
    app.update();
    if (boards(app.hass, app.ctx.panel).some(({id}) => id === go?.page)) app.act.pick(go.page);
  };
  root.replaceChildren(css, page.el);
  return {update: next => app.update(next), destroy() { open = false; page.destroy(); }};
}
