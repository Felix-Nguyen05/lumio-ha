// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// One request in flight per visible preview. Keep its deadline across room changes.
export class RoomSnapshot {
  constructor(card, slot, id) {
    this.card = card;
    this.slot = slot;
    this.id = id;
    this.image = new Image();
    this.image.hidden = true;
    slot.append(this.image);
    this.visible = !window.IntersectionObserver;
    if (window.IntersectionObserver) {
      this.observer = new IntersectionObserver(entries => {
        if (this.disposed) return;
        this.visible = entries[entries.length - 1].isIntersecting;
        if (!this.visible && this.card.expanded === this.id) this.card.closeCamera();
        this.sync();
      });
      this.observer.observe(slot);
    }
  }

  // onDemand: a battery camera, woken by every picture. Load one only when somebody asks.
  update(url, label, onDemand = false) {
    if (onDemand && !this.onDemand) this.complete = true;
    this.onDemand = onDemand;
    this.url = url;
    this.image.alt = label;
    this.sync();
  }

  sync() {
    clearTimeout(this.timer);
    const active = this.url && this.visible && this.card.isConnected && this.card.awake && !this.disposed;
    if (!active) {
      if (this.pending) {
        this.pending.onload = this.pending.onerror = null;
        this.pending.removeAttribute("src");
        this.pending = null;
      }
      if (!this.url) {
        this.image.hidden = true;
        this.image.removeAttribute("src");
        this.complete = this.onDemand;
      }
      return;
    }
    const automatic = !this.onDemand && !this.card.config.low_power && !!this.observer;
    const expandedStill = this.card.expanded === this.id && !this.card.live;
    if ((this.card.dialog.open && !expandedStill) || this.pending || (!automatic && this.complete)) return;
    const last = this.card.cameraTimes.get(this.id) ?? -Infinity;
    const wait = last + 10000 - performance.now();
    if (wait > 0) {
      if (automatic || expandedStill) this.timer = setTimeout(() => this.sync(), wait);
      return;
    }
    const src = new URL(this.url);
    src.searchParams.set("_lumio", Date.now());
    const next = this.pending = new Image();
    this.card.cameraTimes.set(this.id, performance.now());
    next.alt = this.image.alt;
    next.onload = next.onerror = event => {
      if (next !== this.pending) return;
      this.pending = null;
      next.onload = next.onerror = null;
      this.complete = true;
      if (event.type === "load") {
        this.image.replaceWith(next);
        this.image = next;
        if (this.card.expanded === this.id && !this.card.live) this.card.showStill(next);
      }
      this.sync();
    };
    next.src = src.href;
  }

  dispose() {
    this.disposed = true;
    this.observer?.disconnect();
    this.sync();
  }
}
