// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// Small DOM helpers shared by Lumio's own pages: Home, Lumio panels, Devices and the store.
// Names come from the house, so they only ever become text nodes and attributes. The one innerHTML here takes Lumio's own icons.
import "./lumio-font.js?v=1";
import {svg} from "./lumio-room-tiles.js?v=21";

/** h("button.btn.add", {onclick, "aria-label": name}, icon("ui_add"), "text"). null and false leave an attribute or child out. */
export function h(tag, props = {}, ...children) {
  const [name, ...classes] = tag.split("."), el = document.createElement(name);
  if (classes.length) el.className = classes.join(" ");
  if (name === "button") el.type = "button";
  for (const [key, value] of Object.entries(props)) if (key.startsWith("on")) el[key] = value; else setAttr(el, key, value);
  el.append(...children.flat().filter(child => child != null && child !== false));
  return el;
}

/** Writes only what differs, so a state that did not change touches no node. */
export function setAttr(el, name, value) {
  if (value == null || value === false) { if (el.hasAttribute(name)) el.removeAttribute(name); }
  else if (el.getAttribute(name) !== String(value)) el.setAttribute(name, value);
}
export function setText(el, text) { if (el.textContent !== text) el.textContent = text; }

/** Makes `children` the children of `parent` and leaves those that stay where they are alone: moving a node takes its focus. */
export function sync(parent, children) {
  const keep = new Set(children);
  for (const child of [...parent.children]) if (!keep.has(child)) child.remove();
  children.forEach((child, i) => { if (parent.children[i] !== child) parent.insertBefore(child, parent.children[i] ?? null); });
}

export const attr = (node, name) => node.getAttribute?.(name) ?? "";
const keyOf = node => node.tagName ? [node.tagName, attr(node, "id"), attr(node, "data-a"), attr(node, "data-k")].join(" ") : "";

/** Makes the children of `parent` look like `next`. A node that is there already stays, with its focus and its place. */
export function morph(parent, next) {
  const free = new Map(), old = [...parent.childNodes];
  for (const node of old) free.set(keyOf(node), [...free.get(keyOf(node)) || [], node]);
  const kept = next.map(node => {
    const twin = free.get(keyOf(node))?.shift();
    if (!twin) return node;
    if (!node.tagName) { if (twin.data !== node.data) twin.data = node.data; return twin; }
    for (const name of twin.getAttributeNames()) if (!node.hasAttribute(name)) twin.removeAttribute(name);
    for (const name of node.getAttributeNames()) setAttr(twin, name, node.getAttribute(name));
    morph(twin, [...node.childNodes]);
    return twin;
  });
  for (const node of old) if (!kept.includes(node)) node.remove();
  kept.forEach((node, i) => { if (parent.childNodes[i] !== node) parent.insertBefore(node, parent.childNodes[i] ?? null); });
}

/** "ui_home" or "ic_ui_home". An icon the set does not have yet still takes its place. */
export function icon(name, size = 22) {
  const holder = document.createElement("template");
  holder.innerHTML = svg(String(name).replace(/^ic_/, ""), size) || `<svg class="i" width="${size}" height="${size}" aria-hidden="true"></svg>`;
  return holder.content.firstChild;
}

/** A strip with a sentence and buttons. actions: [[text, onclick]]. */
export const notice = (name, text, actions = [], cls = "") =>
  h("div.notice" + cls, {}, icon(name), h("p", {}, text), actions.map(([label, onclick]) => h("button.btn", {onclick}, label)));

/** Leaves for another page of Home Assistant. Drafts stay in memory. */
export function openHa(path) {
  history.pushState(null, "", path);
  window.dispatchEvent(new CustomEvent("location-changed", {detail: {replace: false}}));
}

/** D-028 §3: the colours follow how bright the theme's cards are, not its name. root: the .manage element. */
export function setTone(root) {
  const probe = root.appendChild(h("i", {style: "display:none;color:var(--card-background-color,#fff)"}));
  const {color} = getComputedStyle(probe), scale = color.startsWith("color(") ? 255 : 1;  // color(srgb 0…1) or rgb(0…255)
  const [r, g, b] = color.match(/[\d.]+/g).map(Number);
  probe.remove();
  setAttr(root, "data-tone", (r * .299 + g * .587 + b * .114) * scale > 128 ? "light" : "dark");
}

// ---- names ----

export const fold = text => text.normalize("NFD").replace(/\p{M}/gu, "").replace(/đ/gi, "d").toLowerCase();
// TileRules.areaIcon of the panel: whole words of the room's name.
const ROOM_WORDS = {room_living: ["khach", "living", "lounge"], room_bedroom: ["ngu", "bed", "bedroom"], room_kitchen: ["bep", "kitchen"],
  room_office: ["lam viec", "office", "study"], room_bathroom: ["tam", "ve sinh", "bath", "bathroom", "wc", "toilet"],
  room_balcony: ["ban cong", "balcony"], room_garage: ["nha xe", "garage"], room_yard: ["san", "vuon", "yard", "garden"]};
export function areaIcon(name) {
  const words = ` ${fold(name || "").replace(/[^a-z0-9]+/g, " ").trim()} `;
  return Object.keys(ROOM_WORDS).find(key => ROOM_WORDS[key].some(word => words.includes(` ${word} `))) || "ui_grid";
}
