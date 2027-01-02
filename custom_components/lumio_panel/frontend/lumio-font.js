// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// Be Vietnam Pro for Lumio's own pages (brand book 2.0). The document declares it, once: a @font-face inside a shadow root does
// nothing. A browser loads a file when a page uses it, so dashboards that keep the font of Home Assistant load none.
const ID = "lumio-font";
// Medium is the heaviest Lumio has; without the range a browser would draw its own bold for <b>.
const face = (file, weight) => `@font-face { font-family: "Lumio Be Vietnam Pro"; font-weight: ${weight}; font-display: swap; ` +
  `src: url("${new URL(`./fonts/BeVietnamPro-${file}.woff`, import.meta.url).href}") format("woff"); }`;

if (globalThis.document?.head && !document.getElementById?.(ID)) {
  const style = document.createElement("style");
  style.id = ID;
  style.textContent = face("Regular", 400) + "\n" + face("Medium", "500 900");
  document.head.append(style);
}
