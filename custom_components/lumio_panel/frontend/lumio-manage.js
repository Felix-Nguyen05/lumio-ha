// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// PLAN-098 Q9: opens the Devices page in the shadow root of its card (lumio-manage-card in lumio-panel.js, which loads this file).
import {leftovers} from "./lumio-home-rule.js?v=6";
import {NO_ROOM, boards} from "./lumio-manage-data.js?v=12";
import {pageLayout} from "./lumio-manage-layout.js?v=12";
import {createApp, h, pageName} from "./lumio-manage-ui.js?v=12";

const CSS = new URL("./lumio-manage.css?v=3", import.meta.url).href;

function tidy(app) {
  const ids = leftovers(app.hass).find(panel => panel.id === app.view.panelId)?.ids || [];
  const {pages, emptied} = app.draft.remove(ids, ["home"]);
  app.act.showCard(null, "home");
  if (!pages.length) return;
  app.act.say(app.t(emptied.length ? "removed_empty" : "removed_from", app.t("n_cards", ids.length), pageName(app, "home")), {undo: true});
}

/**
 * @param {ShadowRoot} root
 * @param {{hass: object, base: string, grid: {gridSpot, packTiles}, go?: {panelId, page, unset, tidy}}} options base: path of the dashboard;
 *   go: the panel and page the layout editor asks devices for; unset: show what has no room and is not on the panel;
 *   tidy: take what has no room off the main screen, for the user to look at and save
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
    if (go?.unset) app.set({query: "", filters: {area: [NO_ROOM], screen: ["not_placed"]}});
    if (go?.tidy) tidy(app);
    else if (boards(app.hass, app.ctx.panel).some(({id}) => id === go?.page)) app.act.pick(go.page);
  };
  root.replaceChildren(css, page.el);
  return {update: next => app.update(next), destroy() { open = false; page.destroy(); }};
}
