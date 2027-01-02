// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// C-073: what single cards of a panel show, as data. `look` is what the panel reports in `card_look` of its layout select: kinds: what each kind of card
// can be asked for, pictures, and cards: what differs from how Lumio draws them. No DOM; lumio-card-arranger.js is the dialog.

/** Another style of a card of the panel's own is the same card. */
export const cardOf = tile => tile.split("@")[0];
/** What the panel says such a card can be asked for. null: nothing, or the panel is older. */
export function kindOf(look, tile) {
  const card = cardOf(tile), domain = card.includes(".") && card.slice(0, card.indexOf("."));
  const kind = look?.kinds?.find(({domains = [], widgets = []}) => domain ? domains.includes(domain) : widgets.includes(card));
  return kind && (kind.has.length || kind.rows?.length || kind.hide?.length) ? kind : null;
}

export const FIELDS = ["name", "color", "picture", "decimals", "number", "rows", "hide"];
/** What the panel is asked to change to get from one look to the other; null = nothing. What is not known here is not touched. */
export function changeOf(before, after) {
  const out = {};
  for (const field of FIELDS) if (JSON.stringify(before[field]) !== JSON.stringify(after[field])) out[field] = after[field] ?? null;
  return Object.keys(out).length ? out : null;
}
/** The look without what is as Lumio has it. own: the name of the device. */
export function tidy(look, own) {
  const out = {}, name = (look.name ?? "").trim();
  for (const field of FIELDS) if (look[field] != null && look[field] !== "" && look[field] !== "room" && !(Array.isArray(look[field]) && !look[field].length)) out[field] = look[field];
  delete out.name;
  if (name && name !== own) out.name = name;
  return out;
}
