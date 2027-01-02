// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// C-053: whether a touch on a card opens its page over the whole screen of the panel. `tap` is what the panel reports in `card_tap` of its
// layout select: the kinds of card it has, each with one answer, and the cards that have an answer of their own. Nothing here is part of
// the layout: a change goes to the panel at once, and a saved layout leaves it alone.

const keyOf = tile => tile.split("@")[0];  // another style of an energy card is the same card

/** The kind of a tile as the panel sorts it. null: it opens nothing anyway, such as a scene or the clock, or the panel is older. */
export function tapKind(tap, tile) {
  const card = keyOf(tile), domain = card.includes(".") && card.slice(0, card.indexOf("."));
  return tap?.groups?.find(({domains, widgets = []}) => domain ? domains.includes(domain)
    : widgets.some(name => name.endsWith("_") ? card.startsWith(name) : card === name)) ?? null;
}

/** What it does while it has no answer of its own: a number among the switches still opens, there is nothing on it to switch. */
const asKind = (kind, tile) => kind.open || (kind.open_domains || []).includes(tile.split(".")[0]);

/** @returns {?boolean} null where there is nothing to choose */
export function tapOpens(tap, tile) {
  const kind = tapKind(tap, tile);
  return kind && (tap.cards?.[keyOf(tile)] ?? asKind(kind, tile));
}

/** Whether a tap that opens nothing turns it on and off instead, from app 1.2.2. */
export const tapFlips = tile => /^(switch|input_boolean)\./.test(tile);

/** How many cards do not do as their kind does. */
export const tapApart = (tap, kind) => Object.entries(tap?.cards || {}).filter(([card, opens]) => {
  const own = tapKind(tap, card);
  return own?.id === kind && asKind(own, card) !== opens;
}).length;

/** The service call. part: {groups: {kind: boolean}} or {cards: {tile: boolean}} */
export const tapCall = (device, part) => ["lumio_panel", "set_card_tap", {device_id: device, ...part}];

/** The answers of single cards, with what the user has just chosen until the panel reports anew. */
export class CardTaps {
  #asked = new Map();  // card: {tap, opens}
  opens(tap, tile) {
    const asked = this.#asked.get(keyOf(tile));
    return asked && asked.tap === tap ? asked.opens : tapOpens(tap, tile);
  }
  /** send(...tapCall()) ; draw() is called as soon as the switch may move, and again when it has to go back. @returns {Promise<boolean>} it went through */
  async set(tap, device, tile, opens, send, draw) {
    const card = keyOf(tile), asked = {tap, opens};
    this.#asked.set(card, asked);
    draw();
    try {
      await send(...tapCall(device, {cards: {[card]: opens}}));
      return true;
    } catch {
      if (this.#asked.get(card) === asked) this.#asked.delete(card);
      draw();
      return false;
    }
  }
}
