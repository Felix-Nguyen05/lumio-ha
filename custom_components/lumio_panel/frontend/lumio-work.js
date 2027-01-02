// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// Maintenance of the panels (C-046), for the Lumio panels page and the page of one panel. page: a Page, panel: one of panels(hass).
import {h} from "./lumio-dom.js?v=7";
import {shot} from "./lumio-help.js?v=4";

const TIMES = [0, 30, 60, 120, 240];  // minutes it may take, 0: not said

/** Asks, starts it and tells how it went. others: the panels that may join; those that cannot are left out here. */
export async function startWork(page, panel, others = []) {
  if (!panel) return;
  const {t} = page, more = others.filter(other => other.id !== panel.id && other.online && other.states.maintenance && !other.work);
  const reason = h("input", {type: "text", maxlength: 120, placeholder: t("work_hint"), autocomplete: "off"});
  const times = TIMES.map(minutes => h("input", {type: "radio", name: "work_time", value: minutes, checked: !minutes}));
  const label = minutes => !minutes ? t("work_open") : minutes < 60 ? t("work_minutes", minutes) : t("work_hours", minutes / 60);
  const all = more.length > 0 && h("input", {type: "checkbox"}), open = h("small", {role: "status"});
  const to = () => all && all.checked ? [panel, ...more] : [panel];
  const warn = () => {
    const names = to().filter(({states}) => states.pin_set?.state === "off").map(({name}) => name);
    open.textContent = names.length ? t("work_no_pin", names.join(", ")) : "";
    open.hidden = !names.length;
  };
  if (all) all.onchange = warn;
  warn();
  if (!await page.ask(t("work_ask", panel.name), t("work_go"), [h("small", {}, t("work_ask_d")), shot(page, "maintenance", t("work_shot")),
    h("label.field", {}, h("b", {}, t("work_reason")), reason),
    h("fieldset.field", {}, h("legend", {}, t("work_time")), h("div.chips", {}, times.map((input, i) => h("label.chip", {}, input, h("span", {}, label(TIMES[i])))))),
    all && h("label.tick", {}, all, h("span", {}, t("work_all", more.length))), open].filter(Boolean))) return;
  const minutes = Number(times.find(input => input.checked).value), why = reason.value.trim(), data = {enabled: true};
  if (why) data.reason = why;
  if (minutes) data.until = new Date(Date.now() + minutes * 60000).toISOString();
  await each(page, to(), ({id}) => ["lumio_panel", "set_maintenance", {device_id: id, ...data}], "work_on");
}

export const endWork = (page, list) =>
  each(page, list.filter(panel => panel?.work), ({states}) => ["switch", "turn_off", {entity_id: [states.maintenance.entity_id]}], "work_off");

/** One call for each panel: one that refuses must not hide that the others did it. */
async function each(page, list, call, done) {
  const {t} = page, failed = await Promise.all(list.map(panel => page.send([call(panel)]))), missed = list.filter((_, i) => failed[i]), n = list.length - missed.length;
  if (list.length) page.say([n && t(done, n), missed.length && t("went_failed", missed.map(({name}) => name).join(", "))].filter(Boolean).join(". "));
}
