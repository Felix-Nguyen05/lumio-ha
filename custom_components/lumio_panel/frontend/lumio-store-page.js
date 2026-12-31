// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// PLAN-097 G9: the store page on screen (D-029 part B). Every change builds the page again and moves only the differences into the
// one on screen, so a press, the focus and an open dialog survive a panel that reports its progress.
// Names of packs and panels only ever become text nodes and attributes (h() of lumio-manage-ui.js).
import {h, icon, openHa, setAttr, setText, setTone} from "./lumio-manage-ui.js?v=3";
import {Store} from "./lumio-store-data.js?v=3";

const file = path => new URL(path, import.meta.url).href;
const SHEETS = [file("./lumio-manage.css?v=2"), file("./lumio-store.css?v=1")];
const SAMPLES = {theme: [file("./store/default-1.jpg"), file("./store/default-2.jpg")], sfx: [file("./store/default-sfx.jpg")]};
// The samples of an icon set; the first four stand for devices that are on.
const EIGHT = ["dev_bulb_on", "dev_fan", "dev_ac_on", "dev_tv_on", "dev_bulb_off", "dev_curtain_open", "room_living", "room_bedroom"];
const FILTERS = [["all", "all"], ["theme", "themes"], ["icons", "icon_sets"], ["sfx", "sounds"]];
const DROPPED = {withdrawn: "p_revoked", unstable: "p_dropped", needs_app: "p_need"};
const SEEN = "lumio-store";  // this browser remembers which packs it has shown, for the "New" label
const WIDE = 900;

const attr = (node, name) => node.getAttribute?.(name) ?? "";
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

const btn = (action, text, cls = "", props = {}) => h("button.btn" + cls, {"data-a": action, ...props}, text);
const square = (action, name, label) => h("button.sq", {"data-a": action, "aria-label": label}, icon(name));
const tick = () => h("span.tick", {}, icon("ui_check", 16), icon("ui_minus", 16));

export class StorePage {
  /** host: the card's element; its shadow root becomes the page. */
  constructor(host, hass) {
    this.host = host;
    this.root = h("div.manage.store", {});
    this.body = h("div.whole", {});
    this.live = h("div.sr", {"aria-live": "polite"});
    this.root.append(this.body, this.live);
    const sheets = SHEETS.map(href => h("link", {rel: "stylesheet", href}));
    this.root.style.visibility = "hidden";  // until its styles are there, or did not come
    Promise.all(sheets.map(link => new Promise(done => { link.onload = link.onerror = done; }))).then(() => { this.root.style.visibility = ""; });
    host.shadowRoot.replaceChildren(...sheets, this.root);
    this.store = new Store({call: message => this.hass.callWS(message), seen: this.#remembered(), onChange: () => this.draw()});
    this.pictures = new Map();  // hash -> URL of the picture, "" while it is on its way, null when it did not come
    this.scrolled = {};
    this.steps = 0;  // how many entries of the browser's history are ours
    this.root.onclick = event => this.#click(event);
    this.root.onkeydown = event => this.#key(event);
    this.#popped = () => this.#wentBack();
    window.addEventListener("popstate", this.#popped);
    this.sized = new ResizeObserver(() => { setTone(this.root); if (this.#width() !== this.width) this.draw(); });
    this.sized.observe(this.root);
    this.update(hass);
  }
  #popped; #over = false; #rows = null;

  /** With every hass; the page only follows a few things of it. */
  update(hass) {
    const before = this.hass, {store} = this;
    this.hass = hass;
    if (before && ["devices", "connected", "config", "themes", "locale", "user"].every(key => before[key] === hass[key])) return;
    this.admin = hass.user?.is_admin === true;
    store.language((hass.locale?.language || hass.language || "en").startsWith("vi") ? 0 : 1);
    store.takeNames(Object.fromEntries(Object.values(hass.devices || {}).map(device => [device.id, device.name_by_user || device.name || ""])));
    // After a restart the integration comes later than the connection, and only then can the page ask again.
    if (hass.connected === false) { this.lost = true; this.#rows = null; }
    else if ((hass.config?.state ?? "RUNNING") === "RUNNING") this.lost = false;
    store.online(!this.lost);
    if (this.admin && !this.lost && !this.#rows) this.#load().then(() => this.#over || this.#load(true));
    this.draw();
    setTone(this.root);
  }

  stop() {
    this.#over = true;
    this.sized.disconnect();
    window.removeEventListener("popstate", this.#popped);
    this.#rows?.then(off => off(), () => {});
    for (const url of this.pictures.values()) if (url) URL.revokeObjectURL(url);
  }

  async #load(refresh = false) {
    const {store, hass} = this;
    this.#rows ||= hass.connection.subscribeMessage(row => { if (this.#over) return; store.takePanel(row); if (store.ready) this.draw(); }, {type: "lumio_panel/packs/subscribe"}, {resubscribe: false});
    const [rows, list] = await Promise.allSettled([this.#rows, hass.callWS({type: "lumio_panel/packs/list", ...refresh && {refresh}})]);
    if (this.#over) return;
    if (rows.status === "rejected") this.#rows = null;
    if (list.status === "fulfilled") { store.takeCatalog(list.value); this.listed = true; this.#remember(); }
    store.broken = !this.#rows || !this.listed;
    store.ready = true;
    this.draw();
  }

  #remembered() {
    try { const list = JSON.parse(localStorage.getItem(SEEN) || "[]"); return Array.isArray(list) ? list : []; } catch { return null; }
  }
  #remember() {
    const {fresh, catalog: {packs}} = this.store;
    if (packs.length) try { localStorage.setItem(SEEN, JSON.stringify(packs.map(({id}) => id).filter(id => !fresh.has(id)))); } catch { /* no labels then */ }
  }

  // ---- drawing ----

  #width() { return this.root.clientWidth >= WIDE ? "wide" : "phone"; }
  get #focused() { const at = this.root.getRootNode().activeElement; return at && this.root.contains(at) ? at : null; }

  /** jump: what gets the focus, by data-a or id; the first that is there wins. */
  draw(jump = null) {
    if (this.#over) return;
    const hadFocus = this.#focused, {root, body, store} = this;
    for (const el of body.querySelectorAll("[data-scroll]")) this.scrolled[attr(el, "data-scroll")] = el.scrollTop;
    this.width = this.#width();
    setAttr(root, "data-w", this.width);
    setAttr(root, "lang", store.lang ? "en" : "vi");
    morph(body, this.#page().filter(Boolean));
    for (const el of body.querySelectorAll("[data-scroll]")) {
      const top = this.scrolled[attr(el, "data-scroll")] || 0;
      if (el.scrollTop !== top) el.scrollTop = top;
    }
    setText(this.live, store.ready ? store.heard : "");
    if (!jump && (!hadFocus || (this.#focused && !hadFocus.disabled))) return;
    const {filter, tab, asking} = store, places = asking ? ["no"] : ["pack-name", "filter:" + filter, "tab:" + tab];
    const found = [...jump || [], ...places].map(key => this.#at(key)).find(Boolean);
    found?.focus({preventScroll: !jump});
  }
  #at(key) {
    return [...this.body.querySelectorAll("[data-a]"), ...this.body.querySelectorAll("[id]")]
      .find(el => (attr(el, "data-a") === key || attr(el, "id") === key) && !el.disabled);
  }

  #page() {
    const {store, store: {t}} = this;
    if (!this.admin) return [this.#nothing("x_admin", "sys_lock")];
    if (!store.ready) {
      return [h("div.scroll", {"aria-busy": "true"}, h("p.sr", {role: "status"}, t("loading")), h("ul.packs", {}, EIGHT.map(() => h("li", {}, h("div.bone")))))];
    }
    const {blocked} = store;
    if (blocked) return [this.#nothing(blocked, blocked === "x_old" ? "sys_update" : "sys_display", blocked === "x_old" && btn("updates", t("open_updates"), ".main"))];
    const pack = store.open && store.pack(store.open), bar = this.#bar(pack), dialog = this.#dialog();
    if (this.width === "wide") {
      return [h("div.two-sides", {}, this.#library(),
        h("aside", {"aria-label": pack ? pack.name : t("panels")},
          pack && h("div.top", {}, this.#title(pack), square("close", "ui_close", t("close"))),
          h("div.scroll", pack ? {"data-k": pack.id, "data-scroll": "pack:" + pack.id} : {"data-k": "panels", "data-scroll": "panels"}, pack ? this.#details(pack) : this.#panels()),
          pack && this.#foot(pack))), bar, ...dialog];
    }
    if (pack) {
      return [h("div.top", {}, square("close", "ui_arrow_left", t("back")), this.#title(pack)),
        h("div.scroll", {"data-k": pack.id, "data-scroll": "pack:" + pack.id}, this.#strip(), this.#details(pack)), bar, this.#foot(pack), ...dialog];
    }
    return [store.tab === "store" ? this.#library() : h("div.scroll", {"data-k": "panels", "data-scroll": "panels"}, this.#strip(), this.#panels()), bar,
      h("nav.below", {}, [["store", "tab_store", "sys_theme"], ["panels", "tab_panels", "sys_display"]].map(([key, text, name]) =>
        h("button", {"data-a": "tab:" + key, "aria-current": store.tab === key && "page"}, icon(name), h("span", {}, t(text))))), ...dialog];
  }
  #nothing(key, name, button) {
    const {t} = this.store;
    return h("div.middle", {}, h("div.empty", {}, h("span.pic", {}, icon(name, 30)), h("h2", {}, t(key)), h("p", {}, t(key + "_d")), button));
  }
  #strip() {
    const {store: {strip, t}} = this;
    return strip && h("div.notice", {role: "status", "data-k": "strip"}, icon(strip === "b_stale" ? "ui_warning" : "sys_link_off"), h("p", {}, t(strip)));
  }

  // the packs

  #library() {
    const {store, store: {t, empty}} = this;
    return h("div.scroll", {"data-k": "library", "data-scroll": "library"}, this.#strip(),
      h("div.filter", {role: "radiogroup", "aria-label": t("pack_type")}, FILTERS.map(([key, text]) =>
        h("button", {role: "radio", "aria-checked": String(store.filter === key), tabindex: store.filter === key ? 0 : -1, "data-a": "filter:" + key}, t(text)))),
      empty && h("div.notice", {role: "status", "data-k": "empty"}, icon(empty === "x_empty" ? "sys_info" : "ui_warning"),
        h("p", {}, h("b", {}, t(empty)), h("span", {}, t(empty + "_d"))), empty !== "x_empty" && btn("reload", t("retry"), "", {disabled: this.loading})),
      FILTERS.slice(1).filter(([key]) => store.filter === "all" || store.filter === key).map(([key, text]) =>
        h("section", {"data-k": key}, h("h2", {}, t(text)), h("ul.packs", {}, store.list(key).map(pack => this.#tile(pack))))));
  }
  #tile(pack) {
    const {store, store: {t}} = this, [style, text] = store.status(pack);
    return h("li", {"data-k": pack.id}, h("button.pack" + (style === "dim" ? ".dim" : ""), {"data-a": "open:" + pack.id, "aria-current": store.open === pack.id && "true"},
      h("span.look", {}, this.#thumb(pack)),
      h("span.about", {}, h("b", {}, pack.name), store.fresh.has(pack.id) && h("em", {}, t("badge_new")),
        h("small" + (style && "." + style), {}, style === "used" && icon("ui_check", 16), h("span", {}, text)))));
  }
  #thumb(pack) {
    if (pack.base) return pack.type === "icons" ? this.#eight() : h("img", {src: SAMPLES[pack.type][0], alt: ""});
    return this.#picture(pack.listed && pack.thumb);
  }
  #eight() { return h("span.eight", {}, EIGHT.map((name, i) => h("i" + (i < 4 ? ".lit" : ""), {}, icon(name)))); }
  /** A picture of the catalog. Nothing while it is on its way; the list has no colours to draw instead of one that did not come. */
  #picture(sha) {
    const {pictures} = this, url = sha ? pictures.get(sha) : null;
    if (url) return h("img", {src: url, alt: ""});
    if (url === null) return h("span.none", {}, icon("sys_theme", 26));
    if (url === undefined) {
      pictures.set(sha, "");
      this.hass.fetchWithAuth("/api/lumio_panel/packs/image/" + sha).then(response => { if (!response.ok) throw new Error(response.status); return response.blob(); })
        .then(blob => URL.createObjectURL(blob), () => null)
        .then(found => { if (this.#over) { if (found) URL.revokeObjectURL(found); } else { pictures.set(sha, found); this.draw(); } });
    }
    return null;
  }

  // one pack

  #title(pack) { return h("div.name", {}, h("h2", {id: "pack-name", tabindex: -1}, pack.name), h("p", {}, this.store.t("type_" + pack.type))); }
  #details(pack) {
    const {store, store: {t, panels, single}} = this, can = store.changeable(pack), ticked = store.chosen(pack).length;
    const facts = pack.base ? [] : [t("size", store.mb(pack.size)), pack.license && t("license", pack.license), ...pack.icons ? [t("replaces", pack.icons), t("still")] : []].filter(Boolean);
    return h("div.details", {}, pack.type === "icons" ? this.#compare(pack) : this.#pictures(pack),
      pack.text && h("p", {}, pack.text), facts.length > 0 && h("p.facts", {}, facts.join(" · ")),
      h("h3", {}, t(single ? "where_one" : "where")),
      !single && can.length > 1 && h("button.choice.every", {role: "checkbox", "aria-checked": ticked === can.length ? "true" : ticked ? "mixed" : "false", "data-a": "every"}, tick(),
        h("span.words", {}, h("b", {}, t("whole")), h("small", {}, t("whole_d", can.length)))),
      h("ul.where", {}, panels.map(panel => this.#line(panel, pack))));
  }
  #pictures(pack) {
    const {store, store: {t, picture}} = this, all = pack.base ? SAMPLES[pack.type] : pack.pictures?.slice(0, 2) || [];
    const shown = pack.base ? h("img", {src: all[picture], alt: ""}) : this.#picture(all[picture] ?? pack.thumb);
    return h("div.big", {}, h("span.look", {}, shown), h("div.dots", {}, all.length > 1 && all.map((_, i) =>
      h("button", {"data-a": "picture:" + i, "aria-label": t(i ? "pic_light" : "pic_home"), "aria-pressed": String(picture === i)}, h("i"))), h("small", {}, t(pack.type === "sfx" ? "sample_sfx" : "sample_home"))));
  }
  /** Beside the set that is on the panel of a home with one, else beside Lumio's own. */
  #compare(pack) {
    const {store, store: {t, panels: [panel], single}} = this, now = single && !store.uses(panel, pack) && store.pack(store.current(panel, "icons"));
    const other = now?.listed ? now : store.pack("icons-default");
    return h("div.compare", {}, (pack.base ? [pack] : [other, pack]).map(set =>
      h("div", {"data-k": set.id}, h("p", {}, t(set === pack ? "this_set" : now ? "now" : "def_short")), h("span.look", {}, this.#thumb(set)))));
  }
  #line(panel, pack) {
    const {store, store: {t, single}} = this, {id, name} = panel, row = store.row(panel, pack), [action, text] = row.action || [];
    const words = h("span.words", {}, h("b", {}, name),
      h("small" + (row.bad ? ".bad" : row.used ? ".used" : ""), {}, row.bad && icon("ui_warning", 16), h("span", {}, row.text)),
      row.percent !== undefined && h("progress", {max: 100, value: row.percent, "aria-label": t("p_loading", pack.name)}));
    const label = {try: () => t("try_on", name), cancel: () => t("cancel_on", name)}[action];
    return h("li" + (row.kind === "off" ? ".dim" : ""), {"data-k": id},
      row.kind === "can" && !single ? h("button.choice", {role: "checkbox", "aria-checked": String(store.picked.has(id)), "data-a": "pick:" + id}, tick(), words)
        : h("div.choice", {}, h("span.lead", {}, row.used && icon("ui_check")), words),
      action && !(single && action === "try") && btn(`${action}:${id}`, t(text), "", {"aria-label": label ? label() : `${t(text)}, ${name}`}));
  }
  /** The switch stands right above the button because it changes what the button does. */
  #foot(pack) {
    const {store, store: {t, single, panels: [first]}} = this, own = store.ownWallpaper(pack), alone = single && store.row(first, pack);
    return h("footer.foot", {}, own.length > 0 && h("button.switch", {role: "switch", "aria-checked": String(store.keep), "data-a": "keep"},
      h("span.words", {}, h("b", {}, t("keep")), h("small", {}, t("keep_d", own.length === 1 ? own[0].name : t("n_panels", own.length)))), h("i")),
      h("div", {}, btn("use", store.button(pack), ".main", {disabled: !store.chosen(pack).length}), alone?.action?.[0] === "try" && btn("try:" + first.id, t("try"))));
  }

  // the panels

  #panels() {
    const {store: {t, panels}} = this;
    return h("div.panels", {}, h("h2", {}, t("panels")), this.width === "wide" && h("p.facts", {}, t("panels_d")), h("ul", {}, panels.map(panel => this.#panel(panel))));
  }
  #panel(panel) {
    const {store, store: {t, unfolded, catalog, connected}} = this, {id, name, packs, available} = panel, at = "panel-" + id, open = unfolded.has(id);
    const work = store.work(panel), old = panel.supported === false, installed = packs?.installed || [], busy = !available || !!work || !connected;
    const doing = () => work.mode === "back" || work.phase === "reverting" ? t("s_back")
      : t({previewing: "p_trying", waiting: work.mode === "try" ? "p_waiting_try" : "p_waiting", downloading: "p_loading"}[work.phase] || "s_apply", store.pack(work.id).name);
    const state = pack => store.withdrawn(pack.id, store.installed(panel, pack.id).v) ? "withdrawn" : !pack.listed && catalog.packs.length ? "gone" : store.uses(panel, pack) ? "t_using" : "type_" + pack.type;
    const kb = list => t("size", store.mb(list.reduce((sum, pack) => sum + pack.kb, 0) * 1024));
    return h("li", {"data-k": id},
      h("div.head", {}, h("span.look", {}, this.#thumb(store.pack(store.current(panel, "theme")))),
        h("span.words", {}, h("b", {id: at, tabindex: -1}, name), h("small", {}, !available ? t("s_offline") : old ? t("p_old") : work ? doing() : t("ver", panel.version)))),
      ...old ? [available && btn("updates:" + id, t("open_updates"), "", {"aria-describedby": at})] : [
        h("dl", {}, ["theme", "icons", "sfx"].filter(type => store.knows(panel, type)).flatMap(type => [h("dt", {}, t("p_" + type)), h("dd", {}, store.pack(store.current(panel, type)).name)])),
        ...(packs?.dropped || []).map(({id: gone, type, reason}) => h("div.notice.edge", {"data-k": "dropped:" + gone}, icon("sys_info"),
          h("p", {}, `${t(DROPPED[reason] || "p_dropped", store.pack(gone).name)} ${t({icons: "p_def_icons", sfx: "p_def_sfx"}[type] || "p_def_theme")}`))),
        installed.length ? h("button.fold", {"aria-expanded": String(open), "aria-describedby": at, "data-a": "fold:" + id},
          h("span", {}, h("span", {}, t("mine")), h("small", {}, t("mine_d", installed.length, kb(installed)))), icon("ui_chevron_down")) : h("p.facts", {}, t("mine_none")),
        open && installed.length > 0 && h("ul.mine", {}, installed.map(kept => {
          const pack = store.pack(kept.id);
          return h("li", {"data-k": kept.id}, h("span.words", {}, h("b", {}, pack.name), h("small", {}, `${t(state(pack))} · ${kb([kept])}`)),
            btn(`remove:${id}:${kept.id}`, t("remove"), "", {"aria-label": t("remove_x", pack.name, name), disabled: busy}));
        }))]);
  }

  // what lies over the page

  #bar(open) {
    const {store, store: {t, batch, connected}} = this, bar = store.bar();
    // On a phone the button above the bar may say the very same.
    if (!bar || (this.width === "phone" && open && bar.busy && bar.text === store.button(open))) return null;
    const view = bar.view && store.open !== batch.pack && store.pack(batch.pack).listed;
    return h("div.result" + (bar.icon === "ui_warning" ? ".bad" : ""), {"data-k": "result"}, icon(bar.icon), h("b", {}, bar.text),
      view && btn("open:" + batch.pack, t("view")), bar.undo && btn("undo", t("undo"), "", {disabled: !connected}), !bar.busy && square("hush", "ui_close", t("close")));
  }
  #dialog() {
    const {store, store: {t, asking, catalog}} = this;
    if (!asking) return [];
    const panel = store.panel(asking.panel), pack = store.pack(asking.pack);
    if (!panel) { store.asking = null; return []; }
    const using = store.uses(panel, pack), kept = store.installed(panel, pack.id);
    const gone = (!pack.listed && catalog.packs.length > 0) || (!!kept && store.withdrawn(pack.id, kept.v));
    const text = [using && t("remove_using_" + pack.type[0]), gone ? t("remove_gone") : !using && t("remove_d")].filter(Boolean).join(" ");
    return [h("div.veil", {"data-a": "veil"}), h("div.sheet", {role: "alertdialog", "aria-modal": "true", "aria-labelledby": "ask", "aria-describedby": "why"},
      h("header", {}, h("h2", {id: "ask"}, t("remove_q", pack.name, panel.name))), h("div.inside", {}, h("p", {id: "why"}, text)),
      h("footer", {}, btn("no", t("cancel")), btn("yes", t("remove"), ".main")))];
  }

  // ---- what people do ----

  #click(event) {
    const button = event.target.closest("[data-a]");
    if (!button || button.disabled) return;
    const [action, ...args] = attr(button, "data-a").split(":");
    this.#act(action, ...args);
  }
  #act(action, id, more) {
    const {store} = this, {open, batch} = store, pack = open && store.pack(open), panel = id && store.panel(id);
    switch (action) {
      case "open": store.show(id); if (id !== open) this.scrolled["pack:" + id] = 0; this.#remember(); return this.#after(["pack-name"]);
      case "close": store.close(); return this.#after(["open:" + open]);
      case "filter": store.filter = id; this.scrolled.library = 0; this.#top("library"); return this.draw(["filter:" + id]);
      case "tab": store.tab = id; return this.draw();
      case "picture": store.picture = Number(id); return this.draw();
      case "pick": store.pick(id); return this.draw();
      case "every": store.pickAll(pack); return this.draw();
      case "keep": store.keep = !store.keep; return this.draw();
      case "use": return store.install(pack, store.chosen(pack), "use");
      case "try": return store.install(pack, [panel], "try");
      case "retry": return store.retry(pack, panel);
      case "cancel": return void store.cancel(panel);
      case "undo": return store.undo();
      case "see": store.seePacks(id); return this.#after(["fold:" + id]);
      case "fold": if (!store.unfolded.delete(id)) store.unfolded.add(id); return this.draw();
      case "hush": if (store.news) store.news = null; else store.batch = null; return this.draw(["pack-name", "tab:" + store.tab]);
      case "remove": store.asking = {panel: id, pack: more}; return this.#after(["no"]);
      case "veil":
      case "no": { const {asking} = store; store.asking = null; return this.#after([`remove:${asking.panel}:${asking.pack}`]); }
      case "yes": {
        const {asking} = store;
        store.asking = null;
        this.#after([`remove:${asking.panel}:${asking.pack}`]);
        return void store.remove(store.panel(asking.panel), store.pack(asking.pack)).then(() => this.draw(["fold:" + asking.panel, "panel-" + asking.panel]));
      }
      case "reload": {
        this.loading = true;
        for (const [sha, url] of this.pictures) if (url === null) this.pictures.delete(sha);
        this.draw();
        return void this.#load(true).then(() => { this.loading = false; this.draw(); });
      }
      case "updates": return this.#updates(id);
    }
  }
  #top(name) { for (const el of this.body.querySelectorAll("[data-scroll]")) if (attr(el, "data-scroll") === name) el.scrollTop = 0; }

  /** The update of the one old panel, else Home Assistant's list of all updates. */
  #updates(id) {
    const {store: {panels}, hass, host} = this, device = id || (panels.length === 1 && panels[0].id);
    const entityId = device && Object.values(hass.entities || {}).find(entry => entry.device_id === device && entry.platform === "lumio_panel"
      && entry.translation_key === "app" && entry.entity_id.startsWith("update."))?.entity_id;
    if (entityId) host.dispatchEvent(new CustomEvent("hass-more-info", {bubbles: true, composed: true, detail: {entityId}}));
    else openHa("/config/updates");
  }

  #key(event) {
    const {store} = this, {key} = event, target = event.target, radio = target.closest("[role=radio]");
    if (key === "Escape" && (store.asking || store.open)) { event.stopPropagation(); return this.#act(store.asking ? "no" : "close"); }
    if (radio && key.startsWith("Arrow")) {
      event.preventDefault();
      const at = FILTERS.findIndex(([name]) => name === store.filter) + (["ArrowRight", "ArrowDown"].includes(key) ? 1 : -1);
      return this.#act("filter", FILTERS[(at + FILTERS.length) % FILTERS.length][0]);
    }
    if (store.asking && key === "Tab") {  // two buttons: either direction leads to the other one
      event.preventDefault();
      this.#at(this.#focused === this.#at("no") ? "yes" : "no").focus();
    }
  }

  // ---- "Back" of a phone ----

  /** What lies over the lists: the details of a pack (also while "Downloaded packs" waits to go back to it), the question. */
  get #layers() { const {open, back, asking} = this.store; return (open || back ? 1 : 0) + (asking ? 1 : 0); }
  /** Draws, and brings the browser's history in line: one entry for every layer on a phone. */
  #after(jump) {
    this.draw(jump);
    const layers = this.#layers, here = history.state?.lumioStore === this.steps;
    if (this.width === "phone" && layers > this.steps) {
      while (this.steps < layers) history.pushState({...history.state, lumioStore: ++this.steps}, "");
    } else if (layers < this.steps) {
      const extra = this.steps - layers;
      this.steps = layers;
      if (here) history.go(-extra);
    }
  }
  #wentBack() {
    const {store} = this;
    if (history.state?.dialog) return;  // a dialog of Home Assistant closed, not ours
    const left = Math.min(this.steps, history.state?.lumioStore || 0);
    if (left === this.steps) return;
    this.steps = left;
    if (this.#layers <= left) return;
    const {asking, back, open} = store;
    if (asking) { store.asking = null; return this.#after([`remove:${asking.panel}:${asking.pack}`]); }
    if (back) { store.show(back); return this.#after(["pack-name"]); }
    store.close();
    this.#after(["open:" + open]);
  }
}
