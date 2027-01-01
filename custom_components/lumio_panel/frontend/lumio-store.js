// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// PLAN-097 G9: the store of the Lumio dashboard (D-029 part B). Home Assistant loads this on every page, so it only brings the
// element; the page itself comes with its first view.
const PAGE = "lumio-store-page.js?v=11";

export class LumioStoreCard extends HTMLElement {
  #hass; #page; #Page; #failed = false;

  setConfig(config) { globalThis.lumioPaint?.(this, config.look); }  // set by the Lumio strategy, see lumio-panel.js
  set hass(hass) {
    this.#hass = hass;
    if (!this.#page) return void this.#open();
    try { this.#page.update(hass); } catch (err) { this.#fail(err); }
  }
  connectedCallback() { this.#open(); }
  // Leaving the page ends what it knows about earlier presses; the panels go on by themselves.
  disconnectedCallback() {
    this.#close();
    this.#failed = false;
  }
  getCardSize() { return 12; }

  #close() {
    this.#page?.stop();
    this.#page = null;
  }

  async #open() {
    if (!this.isConnected || !this.#hass || this.#page || this.#failed) return;
    if (!this.shadowRoot) this.attachShadow({mode: "open"});
    try {
      this.#Page ||= (await import(new URL(PAGE, import.meta.url).href)).StorePage;
      if (this.isConnected && !this.#page) this.#page = new this.#Page(this, this.#hass);
    } catch (err) {
      this.#fail(err);
    }
  }

  #fail(err) {
    console.error("Lumio store:", err);
    this.#close();
    this.#failed = true;  // not again with every state
    const vi = (this.#hass.locale?.language || this.#hass.language || "en").startsWith("vi");
    const box = document.createElement("div"), text = document.createElement("p"), again = document.createElement("button");
    box.style.padding = "24px";
    box.setAttribute("role", "alert");
    text.textContent = vi ? "Kho giao diện chưa tải được. Hãy tải lại trang." : "The Lumio store did not load. Reload the page.";
    again.textContent = vi ? "Thử lại" : "Try again";
    again.onclick = () => {
      // A file that failed stays failed until the page loads again; a page that broke opens anew.
      if (!this.#Page) return location.reload();
      this.#failed = false;
      this.#open();
    };
    box.append(text, again);
    this.shadowRoot.replaceChildren(box);
  }
}
if (!customElements.get("lumio-store-card")) customElements.define("lumio-store-card", LumioStoreCard);
// Home Assistant replaces window.customElements while it starts and never asks the one before. This file is often there first,
// so what it registered is registered again.
(first => first.whenDefined?.("home-assistant").then(() => {
  if (!customElements.get("lumio-store-card")) customElements.define("lumio-store-card", first.get("lumio-store-card"));
}))(customElements);
