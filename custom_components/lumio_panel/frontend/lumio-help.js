// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// Pictures of the panel's own screens with a number where to touch, in Vietnamese and English (help/). The steps of the
// config flow show the same files.
import {h} from "./lumio-dom.js?v=6";

const WIDE = {"pair-code": 540, "wifi": 540};  // height at 960 px; the others are whole screens
const TEXT = {larger: ["Xem ảnh to", "See it larger"], close: ["Đóng", "Close"]};

/** The picture as a button that shows it large. page: whose dialogs and language it uses. */
export function shot(page, name, alt) {
  const {lang} = page, src = new URL(`help/${name}-${lang ? "en" : "vi"}.webp`, import.meta.url).href;
  const img = more => h("img", {src, alt, width: 960, height: WIDE[name] || 569, ...more});
  return h("button.shot", {"data-k": "shot" + name, title: TEXT.larger[lang], onclick: () => {
    const dialog = h("dialog.zoom", {"aria-label": alt}, h("div.scroll", {tabindex: 0}, img()), h("div.line", {}, h("button.btn", {onclick: () => dialog.close()}, TEXT.close[lang])));
    dialog.onclose = () => dialog.remove();
    dialog.onclick = event => { if (event.target === dialog) dialog.close(); };  // beside it
    page.el.append(dialog);
    dialog.showModal();
  }}, img({loading: "lazy"}));
}
