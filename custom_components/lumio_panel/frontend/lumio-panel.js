// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
const domain = "lumio_panel";
const integrationPath = "/config/integrations/integration/" + domain;
let nextActionRequest = 0;
const isVi = hass => (hass.locale?.language || hass.language || "").startsWith("vi");
const known = state => state && !["unknown", "unavailable"].includes(state.state);
const binary = state => ["on", "off"].includes(state?.state);
const panelEntities = hass => Object.values(hass.entities || {}).filter(entity =>
  entity.platform === domain && entity.device_id && !entity.hidden && !entity.hidden_by &&
  !entity.disabled_by
);
const panelName = device => device?.name_by_user || device?.name || "Lumio";
// Shared tile renderer and CSS live next to this script (HA serves them at /lumio_panel_static/).
// HA loads this file as a module (no currentScript), so fall back to its <script> tag, then the static path.
const ownScript = globalThis.document?.currentScript?.src ||
  globalThis.document?.querySelector?.('script[src*="/lumio-panel.js"]')?.src;
const assetBase = globalThis.location ? new URL(ownScript ? "." : "/lumio_panel_static/", ownScript || location.href).href : "";
const SIZES = [[1, 1], [2, 1], [2, 2], [4, 2]];
// PLAN-052 C-019: screensaver config. The panel owns it; the card edits a local draft and saves a patch with revision.
const SAVER_BLOCKS = ["clock", "date", "lunar", "weather", "aqi", "indoor", "activity", "notices", "sensors"];
const SAVER_ZONES = ["main", "side", "bar"];
// PLAN-063: scenes with a thumbnail in saver/<id>.jpg; any other id the panel lists gets a name tile.
const SAVER_SCENES = {glass: ["Glass & metal", "Kính & kim loại"], shapes: ["Geometric", "Khối hình học"],
  liquid: ["Liquid", "Chất lỏng"], cosmos: ["Cosmos", "Vũ trụ"], bubble: ["Glass bubble", "Bọt thủy tinh"],
  crystal: ["Crystal", "Pha lê"], dune: ["Dune", "Đồi cát"], helix: ["Helix", "Xoắn kép"], kinetic: ["Kinetic", "Lò xo"],
  lantern: ["Lantern", "Đèn lồng"], lotus: ["Lotus", "Hoa sen"], silk: ["Silk", "Dải lụa"], terrazzo: ["Terrazzo", "Đá mài"],
  tourbillon: ["Tourbillon", "Bánh răng"]};
// C-019 1.1 clock faces, drawn as small inline icons (static markup, no user data).
const SAVER_CLOCKS = {
  digital: [["Digital", "Số"], '<rect x="3" y="8" width="26" height="16" rx="3"/><path d="M9 13v6M13 13v6M17 15v.01M17 18v.01M20 13h3v3h-3v3h3"/>'],
  analog: [["Analog", "Kim"], '<circle cx="16" cy="16" r="12"/><path d="M16 9v7l5 3"/>'],
  solar: [["Solar arc", "Cung mặt trời"], '<path d="M4 23h24M7 23a9 9 0 0 1 18 0"/><circle cx="21" cy="15" r="2.5" fill="currentColor"/>'],
  lunar: [["Lunar calendar", "Âm lịch"], '<path d="M21 5a11 11 0 1 0 6 17A9 9 0 0 1 21 5z"/>'],
  bold: [["Bold", "Số lớn"], '<path stroke-width="4" d="M8 9v14M15 9h7v7h-7v7h7"/>'],
};
const saverPoster = id => Object.hasOwn(SAVER_SCENES, id) && assetBase ? new URL(`saver/${id}.jpg`, assetBase).href : null;
// Zones each layout draws (C-019 §1.2.4).
const SAVER_DRAWN = {stack: ["main", "side"], split: ["main", "side"], overlay: ["bar"], center: ["main"]};
// C-019 §1.3: what loading a preset resets.
const SAVER_PRESETS = {
  scene: {layout: "stack", type: "scene", on: {main: ["clock", "date", "lunar"], side: ["weather", "indoor"]}, night: "clock"},
  classic: {layout: "split", type: "color", on: {main: ["clock", "date", "lunar"], side: ["weather", "aqi", "indoor", "activity"]}, night: "dim"},
  photo: {layout: "overlay", type: "album", on: {bar: ["clock", "date", "weather"]}, night: "dim"},
  minimal: {layout: "center", type: "color", on: {main: ["clock"]}, night: "clock"},
  dashboard: {layout: "split", type: "color", on: {main: ["clock", "date"], side: ["weather", "aqi", "sensors", "notices"]}, night: "dim"},
};
const SAVER_HA_IMAGE = /^h-[0-9a-f]{16}\.jpg$/;  // C-019 id of a photo stored by HA
const SAVER_MAX_UPLOAD = 15 * 1024 * 1024;
let saverPanelSeq = 0;
const SAVER_INTERVALS = [10, 15, 30, 60, 120, 300, 600, 1800, 3600];
const SAVER_DIMS = [0, 10, 20, 35, 50, 65, 80];
const SAVER_UPLOAD_ERRORS = {
  unsupported_type: ["This file is not a supported photo. Use JPEG, PNG or WebP.", "Tệp không phải ảnh được hỗ trợ. Dùng JPEG, PNG hoặc WebP."],
  too_large: ["The photo is too large. Use a photo under 15 MB and 40 megapixels.", "Ảnh quá lớn. Dùng ảnh dưới 15 MB và 40 megapixel."],
  library_full: ["The panel already has 24 photos. Remove one first.", "Panel đã có 24 ảnh. Xóa bớt một ảnh trước."],
  not_found: ["The panel was not found in Home Assistant.", "Không tìm thấy panel trong Home Assistant."],
};
const clone = value => JSON.parse(JSON.stringify(value));
const sortBlocks = blocks => [...blocks].sort((a, b) => SAVER_ZONES.indexOf(a.zone) - SAVER_ZONES.indexOf(b.zone) ||
  a.order - b.order || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
// Renumber orders 0..n inside each zone, keeping the list order.
const renumber = blocks => {
  const next = {};
  return blocks.map(block => ({...block, order: next[block.zone] = (next[block.zone] ?? -1) + 1}));
};
function saverPreset(config, name) {
  const preset = SAVER_PRESETS[name], out = clone(config), images = out.background.images;
  const on = Object.entries(preset.on).flatMap(([zone, ids]) => ids.map((id, order) => ({id, on: true, zone, order})));
  const count = {main: preset.on.main?.length || 0, side: preset.on.side?.length || 0};
  const off = SAVER_BLOCKS.filter(id => !on.some(b => b.id === id)).map(id => {
    const zone = ["clock", "date", "lunar"].includes(id) ? "main" : "side";
    return {id, on: false, zone, order: count[zone]++};
  });
  const type = name === "photo" ? (images.length >= 2 ? "album" : "image") : preset.type;
  Object.assign(out, {preset: name, layout: preset.layout, blocks: sortBlocks([...on, ...off])});
  Object.assign(out.background, {type, scene: "glass", color: "#000000", image: type === "image" ? images[0] ?? null : null});
  out.night.mode = preset.night;
  return out;
}
// Patch of the keys that differ (C-019 §2): background and night merge by sub-key, arrays replace.
function saverDiff(before, after) {
  const patch = {};
  for (const key of ["layout", "blocks", "sensors", "brightness", "clock"]) {
    if (JSON.stringify(before[key]) !== JSON.stringify(after[key])) patch[key] = clone(after[key]);
  }
  for (const key of ["background", "night"]) {
    const sub = Object.fromEntries(Object.keys(after[key]).filter(k => JSON.stringify(before[key][k]) !== JSON.stringify(after[key][k]))
      .map(k => [k, clone(after[key][k])]));
    if (Object.keys(sub).length) patch[key] = sub;
  }
  return patch;
}

function element(parent, tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  parent.append(node);
  return node;
}

const styles = `
  :host { display:block; container-type:inline-size; --lumio-accent:var(--primary-color,#ffb547);
    --lumio-grad:linear-gradient(135deg,#ffb547,#ff8438); --lumio-on-accent:#1c1003;
    --lumio-card:var(--ha-card-background,var(--card-background-color,#1a1e25));
    --lumio-field:var(--secondary-background-color,#232832);
    --lumio-text:var(--primary-text-color,#f2f4f7); --lumio-text-dim:var(--secondary-text-color,#8a93a0);
    --lumio-line:var(--divider-color,#2a303a); --lumio-card-pressed:rgba(127,127,127,.16);
    --lumio-radius:22px; --lumio-font:var(--ha-font-family-body,var(--paper-font-body1_-_font-family,Roboto,sans-serif));
    color:var(--lumio-text); font:16px/1.4 var(--lumio-font); }
  * { box-sizing:border-box; } [hidden] { display:none!important; }
  main { max-width:1200px; margin:auto; padding:12px; display:grid; gap:16px; align-items:start; }
  nav.sections { display:flex; gap:6px; overflow:auto; scrollbar-width:none; min-width:0; }
  nav.sections button { flex:none; border:0; background:none; border-radius:16px; min-height:48px; padding:0 14px;
    color:var(--lumio-text-dim); font-weight:500; text-align:start; }
  nav.sections button[aria-current=page] { background:var(--lumio-grad); color:var(--lumio-on-accent); font-weight:600; }
  .column,.pane { display:flex; flex-direction:column; gap:16px; min-width:0; }
  section,details.group { min-width:0; background:var(--lumio-card); border:1px solid var(--lumio-line);
    border-radius:var(--lumio-radius); padding:16px 18px; }
  h2,h3,p,dl,dd { margin:0; } h2 { font-size:22px; overflow-wrap:anywhere; }
  h3,summary { font-weight:600; } h3 { font-size:13px; letter-spacing:.08em;
    text-transform:uppercase; color:var(--lumio-text-dim); margin-bottom:8px; }
  summary { cursor:pointer; min-height:48px; align-content:center; }
  .row,.head,.actions { display:flex; align-items:center; flex-wrap:wrap; gap:6px 12px; min-height:48px; }
  .head,.row { justify-content:space-between; }
  .fields,.metrics { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:6px 16px; }
  .field { display:grid; align-content:start; min-width:0; font-size:14px; }
  .field,.row,.chip,button,a,p,dd { overflow-wrap:anywhere; }
  .metrics { margin-top:6px; } dt,.hint { font-size:14px; color:var(--lumio-text-dim); }
  dd { font-weight:500; } .chip { font-size:13px; font-weight:600; }
  .lock { border-inline-start:4px solid var(--lumio-accent); padding-inline-start:12px; }
  button,a,select,input,summary { font:inherit; } button,a,select,input:not([type=range]) {
    background:var(--lumio-field); color:var(--lumio-text); border:1px solid var(--lumio-line);
    border-radius:14px; padding:6px 14px; }
  select,input { min-width:0; max-width:100%; min-height:48px; }
  textarea { width:100%; min-height:6em; resize:vertical; font:inherit; background:var(--lumio-field);
    color:var(--lumio-text); border:1px solid var(--lumio-line); border-radius:14px; padding:10px 14px; }
  input[type=range] { width:100%; accent-color:var(--lumio-accent); }
  button,a { font-size:15px; font-weight:600; min-width:48px; min-height:48px; cursor:pointer;
    transition:background-color 120ms cubic-bezier(.4,0,.2,1), transform 140ms cubic-bezier(.4,0,.2,1); }
  a { display:inline-flex; align-items:center; text-decoration:none; }
  button[aria-checked=true] { background:var(--lumio-grad); color:var(--lumio-on-accent); border-color:transparent; }
  :is(a,button):active:not(:disabled) { background:var(--lumio-card-pressed); transform:scale(.96); }
  :focus-visible { outline:3px solid var(--lumio-accent); outline-offset:2px; }
  :disabled { opacity:.45; cursor:default; }
  .danger { border-color:var(--error-color,#ff6b6b); } .error { color:var(--error-color,#ff6b6b); }
  .error.stale { display:flex; align-items:center; gap:12px; padding:10px 14px; border-radius:12px; color:#fff;
    background:var(--error-color,#ff6b6b); font-weight:600; } .error.stale button { margin-left:auto; flex:none; }
  .skeleton { height:20px; position:relative; overflow:hidden; background:var(--lumio-card-pressed); border-radius:8px; }
  .skeleton::after { content:""; position:absolute; inset:0; background:linear-gradient(90deg,transparent,var(--lumio-line),transparent);
    animation:sweep 900ms linear infinite; } @keyframes sweep { from { transform:translateX(-100%); } to { transform:translateX(100%); } }
  @keyframes appear { from { opacity:0; transform:translateY(8px); } to { opacity:1; transform:none; } }
  .pane:not([hidden]) > * { animation:appear 200ms cubic-bezier(0,0,.2,1) both; }
  .chip { padding:4px 10px; border:1px solid var(--lumio-line); border-radius:99px; }
  .chip::before { content:""; display:inline-block; width:8px; height:8px; border-radius:50%; margin-inline-end:6px;
    background:var(--success-color,#3dd6c1); } .chip.offline::before { background:var(--error-color,#ff6b6b); }
  .pages { display:flex; gap:8px; overflow:auto; scrollbar-width:none; margin-bottom:12px; }
  .pages button { flex:none; border-radius:99px; }
  .pages button[aria-selected=true] { background:var(--lumio-grad); color:var(--lumio-on-accent); border-color:transparent; }
  lumio-layout-preview { display:block; border-radius:16px; overflow:hidden; border:1px solid var(--lumio-line); }
  .tlist { display:flex; flex-direction:column; gap:6px; margin-top:12px; }
  .trow { display:grid; grid-template-columns:minmax(0,1fr) auto auto; gap:8px 10px; align-items:center; padding:6px 10px;
    border-radius:16px; background:var(--lumio-field); border:1px solid transparent; }
  .trow.sel { border-color:var(--lumio-accent); }
  .trow b { display:block; } .trow small { color:var(--lumio-text-dim); }
  .trow > button { justify-self:start; border:0; background:none; padding:0; min-height:44px; text-align:start; font-weight:500; }
  .seg { display:inline-flex; gap:2px; padding:3px; border-radius:14px; background:var(--lumio-card); border:1px solid var(--lumio-line); }
  .seg button { border:0; background:none; min-width:44px; min-height:40px; padding:0 8px; border-radius:11px; font-weight:500; }
  .seg button[aria-checked=true] { background:var(--lumio-grad); color:var(--lumio-on-accent); font-weight:600; }
  .trow .actions { min-height:0; gap:6px; } .trow .actions button { min-width:44px; min-height:44px; padding:0; }
  .savebar { position:sticky; bottom:0; display:flex; flex-wrap:wrap; gap:8px 10px; align-items:center; margin-top:12px; padding:10px 12px;
    border-radius:18px; background:var(--lumio-field); border:1px solid var(--lumio-line); }
  .savebar span { flex:1; font-size:14px; color:var(--lumio-text-dim); }
  .savebar .primary { background:var(--lumio-grad); color:var(--lumio-on-accent); border-color:transparent; }
  .saver .sgrid { display:grid; gap:16px; } .saver .sgrid > div { min-width:0; }
  @container (min-width:900px) { .saver .sgrid { grid-template-columns:minmax(0,1fr) minmax(0,1fr); } }
  .spv { position:relative; display:block; aspect-ratio:16/9; overflow:hidden; border-radius:16px; border:1px solid var(--lumio-line);
    container-type:inline-size; background:#05070a; color:#e9edf2; font-family:var(--lumio-font); }
  .spv-bg { position:absolute; inset:0; background:radial-gradient(40% 45% at 72% 30%,#ffb5473a,#0000 70%),
    radial-gradient(120% 60% at 50% 110%,#ffffff14,#0000 60%),linear-gradient(#0b0e13,#030405); background-position:center; background-repeat:no-repeat; }
  .spv[data-type=color] .spv-bg,.spv[data-type=image] .spv-bg,.spv[data-type=album] .spv-bg { background-color:#000; }
  .spv-dim { position:absolute; inset:0; background:#000; }
  .spv-zone { position:absolute; display:flex; flex-direction:column; gap:.6cqw; }
  .spv-zone span { line-height:1.15; text-shadow:0 1px 3px #0009; }
  .spv[data-layout=stack] .main { left:5cqw; bottom:7cqw; } .spv[data-layout=stack] .side { right:5cqw; bottom:7cqw; align-items:flex-end; }
  .spv[data-layout=split] .main { left:6cqw; top:50%; transform:translateY(-50%); }
  .spv[data-layout=split] .side { right:6cqw; top:50%; transform:translateY(-50%); align-items:flex-end; }
  .spv[data-layout=overlay] .bar { left:0; right:0; bottom:0; padding:2cqw 4cqw; flex-direction:row; flex-wrap:wrap; align-items:baseline;
    gap:2.4cqw; background:linear-gradient(#0000,#000b); }
  .spv[data-layout=center] .main { inset:0; justify-content:center; align-items:center; }
  .spv-clock { font-size:17cqw; font-weight:200; letter-spacing:-.02em; font-family:"Segoe UI Light","Roboto Light",var(--lumio-font); }
  .spv[data-layout=overlay] .spv-clock { font-size:7cqw; }
  .spv-date,.spv-lunar,.spv-indoor,.spv-activity,.spv-notices,.spv-sensors { font-size:2.4cqw; color:#c9d0da; }
  .spv-lunar { color:#ffb547; } .spv-weather { font-size:5cqw; font-weight:300; } .spv-aqi { font-size:2.2cqw; color:#ffd08a; }
  .spv.mini { width:100%; border-radius:10px; pointer-events:none; }
  .stabbar { display:flex; width:100%; margin-bottom:12px; } .stabbar button { flex:1 0 auto; white-space:nowrap; padding:0 8px; }
  .stabbar { overflow-x:auto; scrollbar-width:none; }
  .saver .seg { flex-wrap:wrap; max-width:100%; }
  .stabbar button[aria-selected=true] { background:var(--lumio-grad); color:var(--lumio-on-accent); font-weight:600; }
  .sbody { display:flex; flex-direction:column; gap:10px; min-width:0; }
  .sscenes { display:grid; grid-template-columns:repeat(auto-fill,minmax(84px,1fr)); gap:8px; }
  .sclocks { display:grid; grid-template-columns:repeat(auto-fill,minmax(76px,1fr)); gap:8px; }
  .sclocks svg { width:32px; height:32px; margin:6px auto 0; fill:none; stroke:currentColor; stroke-width:2; stroke-linecap:round; stroke-linejoin:round; }
  .stile { display:flex; flex-direction:column; align-items:stretch; gap:4px; padding:4px; min-height:44px; border-radius:14px; font-weight:500; }
  .stile img { display:block; width:100%; aspect-ratio:1; object-fit:cover; border-radius:10px; background:#05070a; }
  .sscenes .stile:not(:has(img))::before { content:""; display:block; aspect-ratio:1; border-radius:10px;
    background:radial-gradient(60% 60% at 50% 45%,#ffffff1f,#0000 70%),#05070a; }
  .stile span { font-size:13px; line-height:1.25; text-align:center; overflow-wrap:anywhere; }
  .stile[aria-checked=true] { background:var(--lumio-field); color:var(--lumio-text); font-weight:700; border-color:var(--lumio-accent);
    box-shadow:inset 0 0 0 2px var(--lumio-accent); }
  .spresets { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; }
  .spreset { display:grid; gap:4px; text-align:start; padding:8px; border-radius:16px; min-height:0; font-weight:500; }
  .spreset[aria-pressed=true] { border-color:var(--lumio-accent); box-shadow:inset 0 0 0 1px var(--lumio-accent); }
  .spreset small { color:var(--lumio-text-dim); font-size:13px; }
  .sblocks { list-style:none; margin:0; padding:0; display:flex; flex-direction:column; gap:4px; }
  .sblock { display:grid; grid-template-columns:auto minmax(9em,1fr) minmax(0,8.5em) auto; gap:4px 8px; align-items:center; padding:4px 8px;
    border-radius:14px; background:var(--lumio-field); border:1px solid transparent; }
  .sblock.drag { border-color:var(--lumio-accent); } .sblock.hidden-zone small::after { content:" · ⚠"; }
  .sblock small { display:block; color:var(--lumio-text-dim); font-size:13px; } .sblock .row { min-height:44px; flex-wrap:nowrap; }
  .sblock b,.sblock small { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .sblock .row > span { position:absolute; width:1px; height:1px; overflow:hidden; clip:rect(0 0 0 0); }
  .handle { border:0; background:none; cursor:grab; color:var(--lumio-text-dim); letter-spacing:-.2em; }
  .a11y-move { display:flex; gap:4px; grid-column:2 / -1; grid-row:2; } .a11y-move button { min-width:44px; min-height:40px; padding:0; }
  .sblock select { min-height:44px; padding:4px 8px; }
  .sblock:not(:has(:focus-visible)) .a11y-move { position:absolute; width:1px; height:1px; overflow:hidden; clip:rect(0 0 0 0); }
  .slib { display:grid; grid-template-columns:repeat(auto-fill,minmax(84px,1fr)); gap:8px; }
  .simg { position:relative; } .simg > button:first-child { width:100%; aspect-ratio:16/9; padding:0; overflow:hidden; border-radius:12px; display:grid; }
  .simg img { width:100%; height:100%; object-fit:cover; grid-area:1/1; } .simg small { grid-area:1/1; align-self:end; font-size:12px; padding:2px 6px; }
  .simg.sel > button:first-child { outline:2px solid var(--lumio-accent); }
  .simg-ph { grid-area:1/1; align-self:start; justify-self:center; padding-top:6px; color:var(--lumio-text-dim); }
  .saver .savebar { position:static; }
  .simg > button:last-child { position:absolute; top:4px; right:4px; min-width:32px; min-height:32px; padding:0; border-radius:99px; }
  .swarn { color:var(--warning-color,#ffb547); }
  dialog.smedia { width:min(720px,92vw); max-height:80vh; padding:16px; border:1px solid var(--lumio-line); border-radius:var(--lumio-radius);
    background:var(--lumio-card); color:var(--lumio-text); overflow:auto; } dialog.smedia::backdrop { background:#0009; }
  .smedia h2 { flex:1; font-size:18px; } .smedia .head { flex-wrap:nowrap; }
  .smedia-list { list-style:none; margin:8px 0 0; padding:0; display:grid; grid-template-columns:repeat(auto-fill,minmax(120px,1fr)); gap:8px; }
  .smedia-list button { width:100%; display:grid; gap:4px; padding:6px; text-align:start; font-weight:500; font-size:13px; }
  .smedia-pic { display:grid; place-items:center; aspect-ratio:16/9; border-radius:10px; background:var(--lumio-field); font-size:28px; overflow:hidden; }
  .smedia-pic img { width:100%; height:100%; object-fit:cover; }
  output { min-width:64px; text-align:center; font-weight:600; }
  @container (max-width:1180px) { .saver .sgrid { grid-template-columns:1fr; } .saver .sgrid > div:first-child { max-width:640px; } }
  @container (max-width:520px) { .sblock { grid-template-columns:auto minmax(0,1fr) auto; }
    .sblock select { grid-column:2; grid-row:2; } .a11y-move { grid-row:3; } }
  @container (max-width:899px) { main { max-width:640px; } }
  @container (min-width:900px) { main { grid-template-columns:220px minmax(0,1fr); padding:16px 24px; }
    nav.sections { flex-direction:column; position:sticky; top:8px; } }
  @container (max-width:560px) { .trow { grid-template-columns:1fr; } }
  @container (max-width:400px) { .fields { grid-template-columns:1fr; } }
  @media (prefers-reduced-motion:reduce) { *,*::after { animation:none!important; transition:none!important; } }
`;

class LumioPanelCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode: "open"});
    this.timers = new Map();
    this.pending = new Set();
  }

  setConfig(config) {
    if (!config.device_id) throw new Error("Lumio requires device_id");
    this.config = config;
    this.layout = null;
    if (this.currentHass) this.hass = this.currentHass;
  }

  // Thumbnails are blob URLs: free them with the draft that holds them.
  dropSaverDraft() {
    for (const url of this.saverDraft?.thumbs.values() || []) URL.revokeObjectURL(url);
    this.saverDraft = null;
  }

  disconnectedCallback() {
    this.dropSaverDraft();
    this.clearTimers();
    this.cancelConfirmation?.();
    this.nativeConfirmation = false;
  }

  clearTimers() {
    for (const timer of this.timers.values()) clearTimeout(timer);
    this.timers.clear();
  }

  set hass(hass) {
    this.currentHass = hass;
    if (!this.config) return;
    const deviceId = this.config.device_id;
    if (this.registry !== hass.entities || this.registryDevice !== deviceId) {
      this.registry = hass.entities;
      this.registryDevice = deviceId;
      this.entries = panelEntities(hass).filter(entry => entry.device_id === deviceId);
    }
    const entries = this.entries.filter(entry => hass.states[entry.entity_id]);
    const previousStates = this.states;
    const previousDevice = this.device;
    this.states = Object.fromEntries(entries.map(entry =>
      [entry.translation_key === "zone_temperature" ? entry.entity_id : entry.translation_key,
        hass.states[entry.entity_id]]));
    this.device = hass.devices?.[deviceId];
    this.admin = hass.user?.is_admin === true;
    this.actions = this.states.screen?.attributes.panel_actions || [];
    this.online = this.states.screen ? known(this.states.screen) :
      Object.values(this.states).some(known);
    const layout = JSON.stringify([deviceId, isVi(hass), this.admin, this.actions, !!this.states.layout_style?.attributes?.pages,
      entries.map(entry => [entry.translation_key, entry.entity_id])]);
    if (layout !== this.layout) {
      this.layout = layout;
      this.build();
    } else if (this.device === previousDevice &&
      Object.keys(this.states).every(key => previousStates[key] === this.states[key])) {
      return;
    }
    this.refresh();
    if (this.diagnostics) this.diagnostics.hass = hass;
  }

  refresh() {
    for (const update of this.bindings) update();
  }

  text(en, vi) { return isVi(this.currentHass) ? vi : en; }

  group(parent, name, collapsible = false) {
    const group = element(parent, collapsible ? "details" : "section");
    group.className = "group";
    element(group, collapsible ? "summary" : "h3", name);
    return group;
  }

  build() {
    this.clearTimers();
    this.cancelConfirmation?.();
    this.pending = new Set();
    this.bindings = [];
    this.diagnostics = null;
    const root = this.shadowRoot;
    root.replaceChildren();
    element(root, "style", styles);
    const main = element(root, "main");
    const t = this.text.bind(this);
    if (!Object.keys(this.states).length) {
      const left = element(main, "div");
      const right = element(main, "div");
      left.className = right.className = "column";
      const status = element(left, "p", t("Connecting…", "Đang kết nối…"));
      status.setAttribute("role", "status");
      for (let i = 0; i < 5; i++) element(i < 2 ? left : right, "div").className = "skeleton";
      return;
    }
    // Sections mirror Settings on the panel; only the selected one is shown.
    const nav = element(main, "nav");
    nav.className = "sections";
    nav.setAttribute("aria-label", t("Panel settings", "Cài đặt panel"));
    const content = element(main, "div");
    content.className = "column";
    const sections = [
      ["status", t("Status", "Trạng thái"), parent => this.status(parent)],
      ["appearance", t("Appearance", "Giao diện"), parent => this.appearance(parent)],
      ["screensaver", t("Screensaver", "Màn chờ"), parent => this.saver(parent)],
      ["layout", t("Layout", "Bố cục"), parent => { this.tileLayout(parent); this.panelLayout(parent); }],
      ["connection", t("Connection", "Kết nối"), parent => this.wifi(parent)],
      ["administration", t("Administration", "Quản trị"), parent => this.administration(parent)],
      ["advanced", t("Advanced", "Nâng cao"), parent => this.advanced(parent)],
      ["feedback", t("Feedback", "Phản hồi"), parent => this.feedback(parent)],
    ];
    const tabs = [];
    const select = key => {
      this.section = key;
      for (const [id, tab, pane] of tabs) {
        pane.hidden = id !== key;
        if (id === key) tab.setAttribute("aria-current", "page");
        else tab.removeAttribute("aria-current");
      }
    };
    for (const [key, name, draw] of sections) {
      const pane = element(content, "div");
      pane.className = "pane";
      draw(pane);
      if (!pane.childElementCount) { pane.remove(); continue; }
      const tab = element(nav, "button", name);
      tab.type = "button";
      tab.dataset.section = key;
      tab.onclick = () => select(key);
      tabs.push([key, tab, pane]);
    }
    select(tabs.some(([id]) => id === this.section) ? this.section : tabs[0]?.[0]);
    this.error = element(content, "p");
    this.error.className = "error";
    this.error.setAttribute("role", "status");
    // PLAN-047: author credit (Apache-2.0 NOTICE). Plain text: the dashboard script
    // carries no external URLs; the device page links to the author's site.
    element(content, "p", "Lumio Panel © 2026 Felix Nguyễn · felixnguyen.tech").className = "hint";
  }

  confirmAction(message, proceed) {
    this.cancelConfirmation?.();
    // Lovelace handles confirmation before emitting ll-custom for fire-dom-event.
    // Cards can also be hosted outside a Lovelace action handler (e.g. a preview).
    const fallback = () => { if (window.confirm(message)) proceed(); };
    if (!window.loadCardHelpers) { fallback(); return; }
    const requestAction = (options, onReply, onUnsupported) => {
      const request = ++nextActionRequest;
      let timeout;
      const reply = event => {
        if (event.detail?.lumio_request !== request) return;
        this.cancelConfirmation();
        onReply();
      };
      this.cancelConfirmation = () => {
        clearTimeout(timeout);
        window.removeEventListener("ll-custom", reply);
        this.cancelConfirmation = null;
      };
      window.addEventListener("ll-custom", reply);
      if (onUnsupported) timeout = setTimeout(() => {
        this.cancelConfirmation();
        onUnsupported();
      }, 250);
      const tap_action = {action: "fire-dom-event", lumio_request: request, ...options};
      this.dispatchEvent(new CustomEvent("hass-action", {
        bubbles: true, composed: true, detail: {action: "tap", config: {tap_action}},
      }));
    };
    const ask = () => requestAction({confirmation: {text: message}}, proceed);
    if (this.nativeConfirmation) ask();
    else requestAction({}, () => { this.nativeConfirmation = true; ask(); }, fallback);
  }

  // All controls use the latest HA state. Coupled settings share one pending action.
  bindControl(control, {action, valid = () => true, admin = false, confirm, group, delay = 0}) {
    const pending = this.pending;
    const key = group || control;
    const allowed = () => this.online && (!admin || this.admin) && valid() && !pending.has(key);
    this.bindings.push(() => { control.disabled = !allowed(); });
    const run = async () => {
      if (!control.isConnected || !allowed()) return;
      pending.add(key);
      this.error.textContent = "";
      this.error.classList.remove("stale");
      this.refresh();
      try {
        await action();
      } catch (err) {
        if (!control.isConnected) return;
        if (["stale_revision", "saver_stale"].includes(err?.translation_key)) this.staleBanner(err.translation_key);
        else this.error.textContent = err?.message || this.text("Action failed", "Thao tác thất bại");
      } finally {
        pending.delete(key);
        if (control.isConnected) this.refresh();
      }
    };
    const invoke = () => {
      if (!confirm) return run();
      if (!allowed()) return;
      const question = () => typeof confirm === "function" ? confirm() : confirm;
      const message = question();
      this.confirmAction(message, () => {
        if (control.isConnected && question() === message) run();
      });
    };
    if (control.tagName === "BUTTON") control.onclick = invoke;
    else control.onchange = () => {
      if (!delay) { invoke(); return; }
      clearTimeout(this.timers.get(control));
      this.timers.set(control, setTimeout(() => { this.timers.delete(control); invoke(); }, delay));
    };
  }

  button(parent, label, options) {
    const button = element(parent, "button", label);
    button.type = "button";
    this.bindControl(button, options);
    return button;
  }

  // The panel changed its layout after this card drew it (C-001 revision): edits must restart from the new one.
  staleBanner(key) {
    this.error.replaceChildren();
    this.error.classList.add("stale");
    element(this.error, "span", key === "saver_stale" ?
      this.text("The screensaver changed on the panel meanwhile. Reload to edit the latest version; unsaved changes here are dropped.",
        "Màn chờ trên panel vừa đổi. Tải lại để sửa trên bản mới nhất; thay đổi chưa lưu ở đây sẽ bị bỏ.") :
      this.text("The panel layout changed meanwhile. Reload to edit the latest version; unsaved changes here are dropped.",
        "Bố cục trên panel vừa đổi. Tải lại để sửa trên bản mới nhất; thay đổi chưa lưu ở đây sẽ bị bỏ."));
    const reload = element(this.error, "button", this.text("Reload", "Tải lại"));
    reload.type = "button";
    reload.onclick = () => { this.tileDraft = null; this.dropSaverDraft(); this.build(); this.refresh(); };
    reload.focus({preventScroll: true});
  }

  panelAction(service, fields) {
    return this.currentHass.callService(domain, service, {device_id: this.config.device_id, ...fields});
  }

  entityAction(key, service, fields = {}) {
    const id = this.states[key].entity_id;
    return this.currentHass.callService(id.split(".")[0], service, {entity_id: id, ...fields});
  }

  status(parent) {
    const t = this.text.bind(this);
    const group = this.group(parent, t("Status", "Trạng thái"));
    const head = element(group, "div");
    head.className = "head";
    const title = element(head, "h2");
    const chip = element(head, "span");
    chip.className = "chip";
    const offline = element(group, "div");
    offline.className = "row error";
    element(offline, "span", t("Panel offline. Controls are paused.", "Không liên lạc được với panel. Điều khiển tạm khóa."));
    const retry = element(offline, "button", t("Retry", "Thử lại"));
    retry.onclick = () => window.location.reload();
    const metrics = element(group, "dl");
    metrics.className = "metrics";
    const metric = (name, value) => {
      const item = element(metrics, "div");
      element(item, "dt", name);
      const dd = element(item, "dd");
      this.bindings.push(() => { dd.textContent = value() ?? "—"; });
    };
    metric(t("App version", "Phiên bản app"), () => this.states.app?.attributes.installed_version || this.device?.sw_version);
    if (this.states.wifi_ssid) metric("WiFi", () => known(this.states.wifi_ssid) && this.states.wifi_ssid.state || "—");
    if (this.states.backlight) metric(t("Brightness", "Độ sáng"), () => this.brightness());
    if (this.states.kiosk_locked) metric("Kiosk", () => binary(this.states.kiosk_locked) ?
      (this.states.kiosk_locked.state === "on" ? t("Locked", "Khóa") : t("Temporary exit", "Thoát tạm")) : "—");
    this.bindings.push(() => {
      title.textContent = panelName(this.device);
      offline.hidden = !!this.online;
      chip.classList.toggle("offline", !this.online);
      const transport = this.states.screen?.attributes.link_transport;
      const connection = this.online ? t("Connected", "Đã kết nối") : t("Offline", "Mất kết nối");
      chip.textContent = [connection, transport === "tls" ? "TLS" :
        transport === "app_encryption" ? t("App-layer encryption", "Mã hóa ứng dụng") : ""].filter(Boolean).join(" · ");
    });
    for (const key of ["app", "core"]) {
      if (!this.states[key]) continue;
      const row = element(group, "div");
      row.className = "row";
      const info = element(row, "span");
      if (this.admin) {
        const label = t("Update", "Cập nhật");
        this.button(row, label, {admin: true, confirm: () => label + " " + key + "?",
          valid: () => this.states[key].state === "on" && !this.states[key].attributes.in_progress,
          action: () => this.entityAction(key, "install")});
      }
      this.bindings.push(() => {
        row.hidden = this.states[key].state !== "on";
        info.textContent = [key === "app" ? "App" : "Core", this.states[key].attributes.latest_version,
          t("available", "có bản mới")].join(" ");
      });
    }
  }

  brightness() {
    const light = this.states.backlight;
    if (!known(light)) return null;
    if (light.state === "off") return "0%";
    return Number.isFinite(light.attributes.brightness) ? Math.round(light.attributes.brightness * 100 / 255) + "%" : null;
  }

  appearance(parent) {
    const t = this.text.bind(this);
    const settings = [
      ["theme", t("Theme", "Chủ đề")], ["layout", t("Layout", "Bố cục")],
      ["backlight", t("Brightness", "Độ sáng")], ["volume", t("Volume", "Âm lượng")],
      ["screensaver", t("Screensaver", "Màn chờ")], ["sfx", t("Sound effects", "Hiệu ứng âm thanh")],
      ["screensaver_theme", t("Screensaver theme", "Chủ đề màn chờ")],
      ["screensaver_delay", t("Idle time", "Thời gian chờ")],
    ].filter(([key]) => this.states[key]);
    if (!settings.length) return;
    const grid = element(this.group(parent, t("Appearance", "Giao diện")), "div");
    grid.className = "fields";
    for (const [key, label] of settings) {
      const field = element(grid, "div");
      field.className = "field";
      const valid = () => known(this.states[key]) &&
        (key !== "screensaver_theme" || this.states.screensaver?.state === "on");
      if (["screensaver", "sfx"].includes(key)) {
        this.toggle(field, label, () => this.states[key].state === "on", {
          valid, action: () => this.entityAction(key, this.states[key].state === "on" ? "turn_off" : "turn_on")
        });
      } else if (["layout", "theme", "screensaver_theme"].includes(key)) {
        this.optionField(field, key, label, valid);
      } else {
        this.slider(field, key, label, valid);
      }
    }
  }

  optionField(parent, key, label, valid) {
    const wrapper = element(parent, "label", label);
    wrapper.className = "field";
    const select = element(wrapper, "select");
    let previous = "";
    this.bindControl(select, {valid, action: () => this.entityAction(key, "select_option", {option: select.value})});
    this.bindings.push(() => {
      const state = this.states[key];
      const options = state.attributes.options || [];
      if (previous !== JSON.stringify(options)) {
        previous = JSON.stringify(options);
        select.replaceChildren(...options.map(value =>
          new Option(this.currentHass.formatEntityState?.(state, value) ?? value, value)));
      }
      if (!this.pending.has(select)) select.value = state.state;
    });
  }

  panelLayout(parent) {
    const t = this.text.bind(this);
    const fields = [["layout_style", t("Style", "Kiểu bố cục")],
      ["layout_density", t("Density", "Mật độ")], ["default_page", t("Default page", "Trang mặc định")]]
      .filter(([key]) => this.states[key]);
    if (!fields.length) return;
    const group = this.group(parent, t("Panel layout", "Bố cục panel"), true);
    const grid = element(group, "div");
    grid.className = "fields";
    for (const [key, label] of fields) this.optionField(grid, key, label, () => known(this.states[key]));
    if (!this.admin || !this.states.layout_style) return;

    const list = element(group, "div");
    const labels = {weather: t("Weather", "Thời tiết"), clock: t("Clock", "Đồng hồ"),
      rooms: t("Rooms", "Phòng"), scenes: t("Scenes", "Ngữ cảnh"), favorites: t("Favorites", "Yêu thích"),
      camera: "Camera", energy: t("Energy", "Năng lượng")};
    const attrs = () => this.states.layout_style.attributes;
    const rows = new Map();
    const edit = (id, offset) => {
      const {revision, blocks} = attrs();
      const ordered = [...blocks].sort((a, b) => a.order - b.order);
      const index = ordered.findIndex(block => block.id === id);
      if (offset) {
        const [block] = ordered.splice(index, 1);
        ordered.splice(index + offset, 0, block);
      } else {
        ordered[index] = {...ordered[index], visible: !ordered[index].visible};
      }
      return this.panelAction("set_layout", {layout: {revision,
        blocks: ordered.map((block, order) => ({...block, order}))}});
    };
    for (const [id, name] of Object.entries(labels)) {
      const row = element(list, "div");
      row.className = "row";
      rows.set(id, row);
      element(row, "span", name);
      const actions = element(row, "div");
      actions.className = "actions";
      const current = () => attrs().blocks?.find(block => block.id === id);
      const enabled = () => known(this.states.layout_style) && Number.isSafeInteger(attrs().revision) && !!current();
      for (const offset of [-1, 1]) {
        const button = this.button(actions, offset < 0 ? "↑" : "↓", {admin: true, group: list,
          valid: () => enabled() && current().order + offset >= 0 && current().order + offset < attrs().blocks.length,
          action: () => edit(id, offset)});
        button.setAttribute("aria-label", offset < 0 ? t("Move " + name + " up", "Đưa " + name + " lên") :
          t("Move " + name + " down", "Đưa " + name + " xuống"));
      }
      const toggle = this.button(actions, "", {admin: true, group: list, valid: enabled, action: () => edit(id, 0)});
      toggle.setAttribute("role", "switch");
      toggle.setAttribute("aria-label", t("Show " + name, "Hiện " + name));
      this.bindings.push(() => {
        const block = current();
        row.hidden = !block;
        toggle.setAttribute("aria-checked", String(block?.visible === true));
        toggle.textContent = block?.visible ? t("Shown", "Hiện") : t("Hidden", "Ẩn");
      });
    }
    this.bindings.push(() => {
      for (const block of [...(attrs().blocks || [])].sort((a, b) => a.order - b.order)) {
        const row = rows.get(block.id);
        const at = list.children[block.order];
        if (row && at !== row) list.insertBefore(row, at || null);
      }
    });
  }

  slider(field, key, label, valid) {
    const wrapper = element(field, "label");
    wrapper.className = "field";
    const caption = element(wrapper, "span");
    const input = element(wrapper, "input");
    input.type = "range";
    input.setAttribute("aria-label", label);
    const unit = key === "screensaver_delay" ? " s" : "%";
    const display = () => { caption.textContent = label + " · " + input.value + unit; };
    let editing = false;
    input.oninput = () => { editing = true; display(); };
    this.bindControl(input, {valid, delay: 250, action: () => {
      const value = Number(input.value);
      editing = false;
      if (key !== "backlight") return this.entityAction(key, "set_value", {value});
      return value ? this.entityAction(key, "turn_on", {brightness_pct: value}) : this.entityAction(key, "turn_off");
    }});
    this.bindings.push(() => {
      const state = this.states[key];
      input.min = state.attributes.min ?? 0;
      input.max = state.attributes.max ?? 100;
      input.step = state.attributes.step ?? 1;
      const value = key === "backlight" ? parseInt(this.brightness(), 10) : Number(state.state);
      if (!editing && !this.pending.has(input)) {
        if (Number.isFinite(value)) input.value = value;
        if (known(state) && Number.isFinite(value)) display();
        else caption.textContent = label + " · —";
      }
      if (!valid()) editing = false;
    });
  }

  toggle(parent, label, checked, options) {
    const row = element(parent, "div");
    row.className = "row";
    element(row, "span", label);
    const control = this.button(row, "", options);
    control.setAttribute("role", "switch");
    control.setAttribute("aria-label", label);
    this.bindings.push(() => {
      const value = checked();
      control.setAttribute("aria-checked", String(value === true));
      control.textContent = value == null ? "—" : value ? this.text("On", "Bật") : this.text("Off", "Tắt");
    });
    return row;
  }

  optionsLink(parent, label, confirmation) {
    const link = element(parent, "a", label);
    link.href = integrationPath;
    link.onclick = event => {
      event.preventDefault();
      if (this.online) this.confirmAction(confirmation, () => {
        if (link.isConnected && this.admin && this.online) window.location.assign(link.href);
      });
    };
    this.bindings.push(() => { link.hidden = !this.online; });
  }

  wifi(parent) {
    const t = this.text.bind(this);
    if (!this.states.wifi_ssid && !this.actions.includes("set_wifi")) return;
    const group = this.group(parent, "WiFi");
    const row = element(group, "div");
    row.className = "row";
    const status = element(row, "span");
    this.bindings.push(() => {
      const ssid = this.states.wifi_ssid;
      const phase = this.states.screen?.attributes.wifi_status;
      status.textContent = [known(ssid) ? ssid.state : "—", phase === "pending" ?
        t("Waiting for confirmation on the panel…", "Đang chờ xác nhận trên panel…") :
        phase === "wifi_reverted" ? t("Reverted to previous WiFi", "Đã quay về WiFi cũ") : ""].filter(Boolean).join(" · ");
    });
    if (this.admin && this.actions.includes("set_wifi")) {
      this.optionsLink(row, t("Change panel WiFi", "Đổi WiFi cho panel"),
        t("The panel will ask for confirmation for 30 seconds. Stay near the panel.",
          "Panel sẽ hiện hộp thoại xác nhận trong 30 giây. Hãy đứng gần panel."));
      element(group, "p", t("Enter the password in integration options. HA does not store it.",
        "Nhập mật khẩu trong tùy chọn tích hợp. HA không lưu mật khẩu.")).className = "hint";
    }
  }

  administration(parent) {
    const t = this.text.bind(this);
    const state = this.states;
    if (!state.settings_visible && !(this.admin && (state.pin_set || state.pin_reset_pending ||
      state.kiosk_locked || this.actions.includes("set_pin")))) return;
    const group = this.group(parent, t("Administration", "Quản trị"));
    if (state.settings_visible) this.settingsLock(group);
    if (!this.admin) return;
    if (state.kiosk_locked) {
      const row = element(group, "div");
      row.className = "row";
      const label = element(row, "label", t("Kiosk exit (minutes) ", "Thoát kiosk (phút) "));
      const minutes = element(label, "input");
      Object.assign(minutes, {type: "number", min: "1", max: "60", value: "10"});
      minutes.style.width = "5em";
      const locked = () => this.states.kiosk_locked.state === "on";
      const title = () => locked() ? t("Exit kiosk temporarily", "Thoát kiosk tạm thời") : t("Lock kiosk now", "Khóa kiosk ngay");
      const button = this.button(row, "", {admin: true, valid: () => binary(this.states.kiosk_locked),
        confirm: () => title() + "?", action: () => {
          if (locked() && (!minutes.reportValidity() || !minutes.value)) return;
          return this.panelAction("set_kiosk", locked() ? {enabled: false, minutes: Number(minutes.value)} : {enabled: true});
        }});
      this.bindings.push(() => { button.textContent = title(); label.hidden = !locked(); minutes.disabled = !this.online; });
    }
    const row = element(group, "div");
    row.className = "actions";
    if (state.pin_set) {
      const chip = element(row, "span");
      this.bindings.push(() => {
        chip.textContent = !binary(this.states.pin_set) ? "PIN · —" :
          this.states.pin_set.state === "on" ? t("PIN set", "Đã đặt PIN") : t("PIN not set", "Chưa đặt PIN");
      });
    }
    if (this.actions.includes("set_pin")) this.optionsLink(row, t("Set PIN", "Đặt PIN"), t("Open PIN settings?", "Mở biểu mẫu đặt PIN?"));
    if (state.pin_reset_pending) {
      this.button(row, t("Reset PIN", "Đặt lại PIN"), {admin: true,
        valid: () => this.states.pin_reset_pending.state === "off",
        confirm: t("Require a new PIN next time Settings opens?", "Yêu cầu đặt PIN mới ở lần mở Cài đặt kế tiếp?"),
        action: () => this.panelAction("reset_pin", {})});
    }
    if (!row.childElementCount) row.remove();
  }

  settingsLock(group) {
    const t = this.text.bind(this);
    const label = t("Lock panel Settings", "Khóa Cài đặt trên panel");
    const block = element(group, "div");
    block.className = "lock";
    const locked = () => binary(this.states.settings_visible) ? this.states.settings_visible.state === "off" : null;
    const escape = () => binary(this.states.settings_escape) ? this.states.settings_escape.state === "on" : null;
    const hasEscape = !!this.states.settings_escape;
    // A hidden/disabled gesture sensor is not evidence of a legacy panel.
    // Omitting escape on a capable panel would reset it to the service default.
    const supportsEscape = () => hasEscape || this.states.screen?.attributes.settings_escape_supported;
    const valid = () => locked() !== null &&
      (escape() !== null || (known(this.states.screen) && !supportsEscape()));
    if (!this.admin) {
      const status = element(block, "p");
      this.bindings.push(() => {
        status.textContent = label + " · " + (locked() === null ? "—" : locked() ? t("Locked", "Đã khóa") : t("Unlocked", "Đã mở khóa"));
      });
      return;
    }
    this.toggle(block, label, locked, {admin: true, valid, group: block,
      confirm: () => locked() ? t("Show Settings on the panel?", "Hiện Cài đặt trên panel?") :
        t("Lock Settings on the panel?", "Khóa Cài đặt trên panel?"),
      action: () => this.panelAction("set_settings_visible", hasEscape ?
        {visible: locked(), escape: escape()} : {visible: locked()})});
    if (hasEscape) {
      this.toggle(block, t("Allow emergency access by holding the logo + PIN", "Cho phép mở khẩn cấp bằng giữ logo + PIN"),
        escape, {admin: true, valid, group: block, confirm: () => escape() ?
          t("Disable emergency access on the panel?", "Tắt mở khẩn cấp trên panel?") :
          t("Allow emergency access on the panel?", "Cho phép mở khẩn cấp trên panel?"),
        action: () => this.panelAction("set_settings_visible", {visible: !locked(), escape: !escape()})});
    }
    const hint = element(block, "p", t("Hold the logo for 5 seconds, then enter the PIN.",
      "Giữ logo 5 giây rồi nhập PIN để mở Cài đặt."));
    hint.className = "hint";
    this.bindings.push(() => { hint.hidden = !locked() || (supportsEscape() && !escape()); });
  }

  advanced(parent) {
    const t = this.text.bind(this);
    const group = this.group(parent, t("Advanced", "Nâng cao"), true);
    const row = element(group, "div");
    row.className = "actions";
    for (const [key, label] of [["restart_app", t("Restart app", "Khởi động lại ứng dụng")],
      ["reboot", t("Reboot device", "Khởi động lại thiết bị")]]) {
      if (this.admin && this.states[key]) this.button(row, label, {
        admin: true, confirm: label + "?", valid: () => this.states[key].state !== "unavailable",
        action: () => this.entityAction(key, "press")}).className = "danger";
    }
    if (this.states.notify || this.actions.includes("speak")) {
      const form = element(group, "div");
      form.className = "actions";
      const input = element(form, "input");
      input.maxLength = 500;
      input.placeholder = t("Test message", "Nội dung thử");
      input.setAttribute("aria-label", input.placeholder);
      input.oninput = () => this.refresh();
      this.bindings.push(() => { input.disabled = !this.online; });
      if (this.states.notify) this.button(form, t("Send notification", "Gửi thông báo thử"), {
        valid: () => this.states.notify.state !== "unavailable" && !!input.value.trim(),
        action: () => this.entityAction("notify", "send_message", {message: input.value})});
      if (this.actions.includes("speak")) this.button(form, t("Speak", "Đọc thử"), {
        valid: () => !!input.value.trim(), action: () => this.panelAction("speak", {message: input.value})});
    }
    const link = element(group, "a", t("Device diagnostics", "Chẩn đoán thiết bị"));
    link.href = "/config/devices/device/" + encodeURIComponent(this.config.device_id);
    const config = this.config.diagnostics;
    if (config && window.loadCardHelpers) {
      group.ontoggle = async () => {
        if (!group.open || this.diagnostics) return;
        try {
          const helpers = await window.loadCardHelpers();
          if (!group.isConnected || this.diagnostics) return;
          this.diagnostics = helpers.createCardElement(config);
          this.diagnostics.hass = this.currentHass;
          group.append(this.diagnostics);
        } catch {
          // The device diagnostics link remains available if native cards fail to load.
        }
      };
    }
  }

  // PLAN-048: the user's own report to the Lumio author (lumio_panel.send_feedback).
  feedback(parent) {
    if (!this.admin) return;
    const t = this.text.bind(this);
    const group = this.group(parent, t("Feedback", "Phản hồi"));
    const hint = element(group, "p", t(
      "Tell the Lumio author what to fix or improve. Only what you write, the app and HA versions and, if ticked, " +
      "logs with IP addresses, Wi-Fi names, tokens, URLs and entity IDs removed are sent. Please leave out personal details.",
      "Gửi tác giả Lumio điều cần sửa hoặc góp ý. Chỉ gửi nội dung bạn viết, phiên bản app và HA, và nếu tick thì log " +
      "đã xóa địa chỉ IP, tên Wi-Fi, token, URL và entity ID. Đừng ghi thông tin cá nhân."));
    hint.className = "hint";
    const row = element(group, "div");
    row.className = "row";
    const kindLabel = element(row, "label", t("Kind ", "Loại "));
    const kind = element(kindLabel, "select");
    for (const [value, en, vi] of [["bug", "Bug", "Lỗi"], ["idea", "Idea", "Ý tưởng"], ["rating", "Rating", "Đánh giá"]]) {
      element(kind, "option", t(en, vi)).value = value;
    }
    const text = element(group, "textarea");
    text.maxLength = 2000;
    text.placeholder = t("What happened, or what would help?", "Chuyện gì đã xảy ra, hoặc điều gì sẽ giúp ích?");
    text.setAttribute("aria-label", t("Feedback", "Nội dung phản hồi"));
    text.oninput = () => this.refresh();
    const logsLabel = element(group, "label");
    logsLabel.className = "row";
    const logs = element(logsLabel, "input");
    logs.type = "checkbox";
    element(logsLabel, "span", t("Attach filtered logs", "Kèm log đã lọc"));
    const actions = element(group, "div");
    actions.className = "actions";
    const status = element(group, "p");
    status.setAttribute("role", "status");
    this.button(actions, t("Send", "Gửi"), {admin: true, valid: () => !!text.value.trim(), action: async () => {
      status.textContent = "";
      const result = await this.currentHass.callService(domain, "send_feedback", {device_id: this.config.device_id,
        text: text.value, kind: kind.value, include_logs: logs.checked}, undefined, true, true);
      text.value = "";
      status.textContent = result?.response?.sent ? t("Sent. Thank you!", "Đã gửi. Cảm ơn bạn!") :
        t("The author's server could not be reached; the report waits in the outbox and is retried later.",
          "Chưa tới được máy chủ của tác giả; báo cáo nằm trong hộp thư đi và sẽ gửi lại sau.");
    }});
    // Channel C: save queued reports to send by hand (email/Zalo) if the relay stays down.
    const download = element(actions, "button", t("Download unsent reports", "Tải báo cáo chưa gửi"));
    download.type = "button";
    download.onclick = async () => {
      const {files} = await this.currentHass.callWS({type: domain + "/feedback_export"});
      if (!files.length) { status.textContent = t("No unsent reports.", "Không có báo cáo chưa gửi."); return; }
      const link = document.createElement("a");
      link.href = URL.createObjectURL(new Blob([JSON.stringify(files, null, 2)], {type: "application/json"}));
      link.download = "lumio-feedback-outbox.json";
      link.click();
      URL.revokeObjectURL(link.href);
    };
  }

  // PLAN-052 S09: "Screensaver" section (C-019). Hidden when the panel lacks the saver_config cap (no preset entity).
  saver(parent) {
    const t = this.text.bind(this);
    const live = () => this.states.screensaver_preset;
    const config = () => {
      const state = live();
      const a = state?.attributes;
      return known(state) && a?.background && Array.isArray(a.blocks) ? {preset: state.state, ...a} : null;
    };
    if (!config()) return;
    const hass = () => this.currentHass;
    const draft = this.saverDraft ||= {base: null, preset: null, edited: false, cfg: null, tab: "preset", thumbs: new Map()};
    const current = () => draft.cfg || config();
    const editable = () => this.admin && this.online;
    const names = {
      clock: t("Clock", "Đồng hồ"), date: t("Date", "Ngày"), lunar: t("Lunar date", "Âm lịch"), weather: t("Weather", "Thời tiết"),
      aqi: t("Air quality (AQI)", "Không khí (AQI)"), indoor: t("Indoor", "Trong nhà"), activity: t("Activity", "Hoạt động"),
      notices: t("Notices", "Thông báo"), sensors: t("Sensors", "Cảm biến"),
    };
    const presetNames = {
      scene: [t("Glass & metal", "Kính & kim loại"), t("3D scene, time on top", "Khối 3D, giờ trên phút")],
      classic: [t("Classic", "Cổ điển"), t("Time left, info right", "Giờ trái, thông tin phải")],
      photo: [t("Photos", "Ảnh"), t("Album, text in the bottom bar", "Album, chữ ở dải dưới")],
      minimal: [t("Minimal", "Tối giản"), t("Only the clock, centred", "Chỉ đồng hồ ở giữa")],
      dashboard: [t("Dashboard", "Bảng tin"), t("Sensors and notices", "Cảm biến và thông báo")],
    };
    const zoneNames = {main: t("Main", "Vùng chính"), side: t("Side", "Cột phải"), bar: t("Bottom bar", "Dải dưới")};
    const nightNames = {clock: t("Amber clock only", "Chỉ đồng hồ hổ phách"), dim: t("Keep layout, darker", "Giữ bố cục, tối hơn")};
    // Every edit goes through here: the draft becomes "custom" like the panel would label it.
    const edit = change => {
      if (!editable()) return;
      if (!draft.cfg) { draft.cfg = clone(config()); draft.base = draft.cfg.revision; }
      change(draft.cfg);
      draft.cfg.blocks = sortBlocks(draft.cfg.blocks);
      draft.edited = true;
      draft.cfg.preset = "custom";
      draw(true);
    };
    const pickPreset = name => {
      if (!editable()) return;
      const base = config();
      draft.cfg = saverPreset(base, name);
      draft.base = base.revision;
      draft.preset = name;
      draft.edited = false;
      draw(true);
    };
    const discard = () => { draft.cfg = null; draft.preset = null; draft.before = null; draft.edited = false; draft.base = null; draw(true); };
    const dirty = () => !!draft.cfg;
    // Pane content is rebuilt on every draw, so its controls do not use this.button (bindings would pile up).
    const act = async fn => {
      this.error.textContent = "";
      this.error.classList.remove("stale");
      try {
        await fn();
      } catch (err) {
        if (["stale_revision", "saver_stale"].includes(err?.translation_key)) this.staleBanner(err.translation_key);
        else this.error.textContent = err?.message || t("Action failed", "Thao tác thất bại");
      }
    };
    const btn = (box, text, aria, enabled, fn) => {
      const button = element(box, "button", text);
      button.type = "button";
      if (aria) button.setAttribute("aria-label", aria);
      button.disabled = !enabled;
      button.onclick = () => act(fn);
      return button;
    };
    const sw = (box, label, value, fn) => {
      const row = element(box, "div");
      row.className = "row";
      element(row, "span", label);
      const button = btn(row, value ? t("On", "Bật") : t("Off", "Tắt"), label, editable(), fn);
      button.setAttribute("role", "switch");
      button.setAttribute("aria-checked", String(!!value));
      return row;
    };

    const group = this.group(parent, t("Screensaver", "Màn chờ"));
    group.classList.add("saver");
    const head = element(group, "div");
    head.className = "head";
    const rev = element(head, "span");
    rev.className = "hint";
    const grid = element(group, "div");
    grid.className = "sgrid";
    const left = element(grid, "div");
    const preview = element(left, "div");
    preview.className = "spv";
    preview.setAttribute("role", "img");
    element(left, "p", t("Preview · approximate, the 3D scene is shown still", "Xem trước · gần đúng, cảnh 3D hiện ảnh tĩnh")).className = "hint";
    const warn = element(left, "p");
    warn.className = "hint swarn";
    warn.setAttribute("role", "status");
    const right = element(grid, "div");
    right.className = "stabs";
    const tabs = element(right, "div");
    tabs.className = "seg stabbar";
    tabs.setAttribute("role", "tablist");
    tabs.setAttribute("aria-label", t("Screensaver settings", "Thiết lập màn chờ"));
    const body = element(right, "div");
    body.className = "sbody";
    body.setAttribute("role", "tabpanel");
    body.id = "saver-tabpanel-" + (saverPanelSeq += 1);  // unique per card, even when ids leave the shadow root
    const bar = element(group, "div");
    bar.className = "savebar";
    const note = element(bar, "span");
    const defaults = this.button(bar, t("Defaults", "Về mặc định"), {admin: true, valid: () => editable(),
      action: async () => pickPreset("scene")});
    const cancel = element(bar, "button", t("Cancel", "Hủy"));
    cancel.type = "button";
    cancel.onclick = discard;
    const save = this.button(bar, t("Save", "Lưu"), {admin: true, valid: () => dirty() && editable(), action: async () => {
      const call = async patch => {
        const result = await hass().callService(domain, "set_screensaver", {device_id: this.config.device_id, config: patch},
          undefined, false, true);
        return result?.response?.revision;
      };
      let before = draft.before || config();
      if (draft.preset) {
        const saved = await call({revision: draft.base, preset: draft.preset});
        before = draft.before = saverPreset(before, draft.preset);
        draft.preset = null;
        // Without a revision in the reply, the retry uses the one the panel reports next.
        draft.base = Number.isSafeInteger(saved) ? saved : null;
      }
      const patch = draft.edited ? saverDiff(before, draft.cfg) : {};
      if (Object.keys(patch).length) {
        const revision = draft.base ?? config().revision;
        if (!Number.isSafeInteger(revision)) throw new Error(t("Preset saved; press Save again for the rest.", "Đã lưu mẫu; bấm Lưu lần nữa cho phần còn lại."));
        await call({revision, ...patch});
      }
      discard();
    }});
    save.className = "primary";

    const tabList = [["preset", t("Presets", "Mẫu")], ["background", t("Background", "Nền")],
      ["blocks", t("Blocks", "Khối")], ["light", t("Light & night", "Sáng và đêm")]];
    const stepper = (box, label, values, value, format, change) => {
      const row = element(box, "div");
      row.className = "row";
      element(row, "span", label);
      const ctl = element(row, "div");
      ctl.className = "actions";
      const index = values.indexOf(value) >= 0 ? values.indexOf(value) : values.findIndex(v => v >= value);
      for (const [sign, text, aria] of [[-1, "−", t("Less", "Giảm")], [1, "+", t("More", "Tăng")]]) {
        const target = values[index + sign];
        const button = element(ctl, "button", text);
        button.type = "button";
        button.setAttribute("aria-label", aria + " · " + label);
        button.disabled = !editable() || target === undefined;
        button.onclick = () => edit(cfg => change(cfg, target));
        if (sign < 0) element(ctl, "output", format(value)).setAttribute("aria-live", "polite");
      }
    };
    // WAI-ARIA radio group of tiles: arrows move and select; the redraw keeps focus by label.
    const radios = (box, cls, label, ids, value, nameOf, decorate, pick) => {
      const group = element(box, "div");
      group.className = cls;
      group.setAttribute("role", "radiogroup");
      group.setAttribute("aria-label", label);
      ids.forEach((id, i) => {
        const tile = element(group, "button");
        tile.type = "button";
        tile.className = "stile";
        tile.setAttribute("role", "radio");
        tile.setAttribute("aria-checked", String(id === value));
        tile.setAttribute("aria-label", nameOf(id));
        tile.tabIndex = id === value || (!ids.includes(value) && !i) ? 0 : -1;
        tile.disabled = !editable();
        decorate(tile, id);
        element(tile, "span", nameOf(id));
        tile.onclick = () => pick(id);
        tile.onkeydown = event => {
          const next = {ArrowRight: i + 1, ArrowDown: i + 1, ArrowLeft: i - 1, ArrowUp: i - 1, Home: 0, End: ids.length - 1}[event.key];
          if (next === undefined) return;
          event.preventDefault();
          pick(ids[(next + ids.length) % ids.length]);
          this.shadowRoot.querySelector(`.${cls} [aria-checked=true]`)?.focus();
        };
      });
    };
    const seg = (box, label, options, value, change) => {
      const wrap = element(box, "div");
      wrap.className = "seg";
      wrap.setAttribute("role", "radiogroup");
      wrap.setAttribute("aria-label", label);
      for (const [key, text, enabled = true] of options) {
        const button = element(wrap, "button", text);
        button.type = "button";
        button.setAttribute("role", "radio");
        button.setAttribute("aria-checked", String(key === value));
        button.disabled = !editable() || !enabled;
        button.onclick = () => change(key);
      }
      return wrap;
    };
    const fmtTime = s => s >= 3600 ? s / 3600 + " h" : s >= 60 ? s / 60 + t(" min", " phút") : s + " s";

    // Photo library: uploads and removals apply at once, so they wait for unsaved edits.
    const panelId = async () => {
      if (draft.panelId) return draft.panelId;
      const entry = await hass().callWS({type: "config/entity_registry/get", entity_id: live().entity_id});
      return draft.panelId = String(entry.unique_id).replace(/_screensaver_preset$/, "");
    };
    const thumb = async (img, id) => {
      if (!SAVER_HA_IMAGE.test(id)) return;
      try {
        let url = draft.thumbs.get(id);
        if (!url) {
          const response = await hass().fetchWithAuth(`/api/${domain}/screensaver/${await panelId()}/${id}`);
          if (!response.ok) return;
          draft.thumbs.set(id, url = URL.createObjectURL(await response.blob()));
        }
        img.src = url;
      } catch { /* keep the placeholder */ }
    };
    const libraryPatch = async background => {
      const cfg = config();
      await hass().callService(domain, "set_screensaver", {device_id: this.config.device_id,
        config: {revision: cfg.revision, background}}, undefined, false, true);
    };
    const upload = async file => {
      if (file.size > SAVER_MAX_UPLOAD) throw new Error(t(...SAVER_UPLOAD_ERRORS.too_large));
      const form = new FormData();
      form.append("file", file, file.name);
      const response = await hass().fetchWithAuth(`/api/${domain}/screensaver/${await panelId()}`, {method: "POST", body: form});
      const reply = await response.json().catch(() => ({}));
      if (!response.ok) {
        // aiohttp answers an oversized body with a bare 413.
        const code = reply?.error?.code || (response.status === 413 ? "too_large" : undefined);
        throw new Error(SAVER_UPLOAD_ERRORS[code] ? t(...SAVER_UPLOAD_ERRORS[code]) : t("Upload failed", "Tải ảnh lên thất bại"));
      }
      const images = config().background.images;
      if (!images.includes(reply.id)) await libraryPatch({images: [...images, reply.id]});
    };

    const panes = {
      preset: box => {
        const list = element(box, "div");
        list.className = "spresets";
        for (const [key, [name, sub]] of Object.entries(presetNames)) {
          const card = element(list, "button");
          card.type = "button";
          card.className = "spreset";
          card.setAttribute("aria-pressed", String(current().preset === key));
          const needsPhoto = key === "photo" && !current().background.images.length;
          card.disabled = !editable() || needsPhoto;
          const mini = element(card, "span");
          mini.className = "spv mini";
          this.saverPreview(mini, saverPreset(current(), key), names, true);
          element(card, "b", name);
          element(card, "small", needsPhoto ? t("Add a photo first", "Thêm ảnh trước") : sub);
          card.onclick = () => pickPreset(key);
        }
        if (current().preset === "custom") element(box, "p", t("Custom: your own changes on top of a preset.",
          "Tùy chỉnh: thay đổi riêng dựa trên một mẫu.")).className = "hint";
      },
      background: box => {
        const cfg = current(), bg = cfg.background;
        const images = bg.images;
        seg(box, t("Background type", "Loại nền"), [
          ["scene", t("Scene", "Cảnh động")], ["image", t("One photo", "Một ảnh"), images.length > 0],
          ["album", t("Album", "Album"), images.length > 0], ["color", t("Color", "Màu trơn")],
        ], bg.type, type => edit(c => {
          c.background.type = type;
          if (type === "image" && !c.background.image) c.background.image = images[0];
          // C-019 §1.2.1: scene iff stack.
          if (type === "scene") c.layout = "stack";
          else if (c.layout === "stack") c.layout = "split";
        }));
        if (bg.type === "scene") {
          const themes = (this.states.screensaver_theme?.attributes.options || ["glass"]).filter(id => id !== "flat");
          if (!themes.includes(bg.scene)) themes.push(bg.scene);
          // The scene is part of the draft like every other field here: it goes out with Save, on the draft's revision.
          radios(box, "sscenes", t("Scene", "Cảnh"), themes, bg.scene, id => SAVER_SCENES[id] ? t(...SAVER_SCENES[id]) : id, (tile, id) => {
            const poster = saverPoster(id);
            if (!poster) return;
            const img = element(tile, "img");
            img.src = poster;
            img.alt = "";
            img.loading = "lazy";
            img.onerror = () => img.remove();
          }, id => edit(c => { c.background.scene = id; }));
        }
        if (bg.type === "color") {
          const label = element(box, "label");
          label.className = "row";
          element(label, "span", t("Color (drawn at most 20 % bright)", "Màu (vẽ tối đa 20 % độ sáng)"));
          const input = element(label, "input");
          input.type = "color";
          input.value = bg.color.toLowerCase();
          input.disabled = !editable();
          input.onchange = () => edit(c => { c.background.color = input.value; });
        }
        if (bg.type === "image" || bg.type === "album") {
          stepper(box, t("Change photo after", "Đổi ảnh sau"), SAVER_INTERVALS, bg.interval_s, fmtTime,
            (c, v) => { c.background.interval_s = v; });
          sw(box, t("Shuffle", "Trộn ngẫu nhiên"), bg.shuffle, () => edit(c => { c.background.shuffle = !c.background.shuffle; }));
          seg(box, t("Fit", "Khung ảnh"), [["cover", t("Fill", "Lấp đầy")], ["contain", t("Whole photo", "Trọn ảnh")]], bg.fit,
            fit => edit(c => { c.background.fit = fit; }));
          stepper(box, t("Overlay darkness", "Độ tối lớp phủ"), SAVER_DIMS, bg.dim, v => v + " %", (c, v) => { c.background.dim = v; });
        }
        element(box, "h3", t("Photos", "Ảnh") + ` · ${images.length}/24`);
        const lib = element(box, "div");
        lib.className = "slib";
        for (const id of images) {
          const item = element(lib, "div");
          item.className = "simg" + (bg.type === "image" && bg.image === id ? " sel" : "");
          const pick = element(item, "button");
          pick.type = "button";
          const onPanel = id.startsWith("d-");
          pick.setAttribute("aria-label", t("Show only this photo", "Chỉ hiện ảnh này") + " · " + (onPanel ?
            t("photo stored on the panel, no preview in Home Assistant", "ảnh lưu trên panel, Home Assistant không có bản xem") +
            ` ${images.slice(0, images.indexOf(id) + 1).filter(i => i.startsWith("d-")).length}` : id));
          pick.disabled = !editable();
          const img = element(pick, "img");
          img.alt = "";
          if (onPanel) {
            // Photos imported on the device stay there; HA has no copy to show.
            const icon = element(pick, "span");
            icon.className = "simg-ph";
            icon.innerHTML = '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path fill="currentColor" d="M4 4h16a2 2 0 0 1 2 2v9h-2V6H4v12h9v2H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zm4 9 2.5 3 3.5-4.5 2.6 3.5H5.5L8 13zm8 4h6v2h-2v3h-2v-3h-2v-2z"/></svg>';
            element(pick, "small", t("On panel", "Trên panel"));
          }
          thumb(img, id);
          pick.onclick = () => edit(c => { c.background.type = "image"; c.background.image = id; if (c.layout === "stack") c.layout = "split"; });
          btn(item, "✕", t("Remove photo", "Xóa ảnh") + " · " + id, editable() && !dirty(), async () => {
            await hass().callService(domain, "remove_screensaver_image", {device_id: this.config.device_id, image_id: id},
              undefined, false, true);
            if (SAVER_HA_IMAGE.test(id)) await hass().fetchWithAuth(`/api/${domain}/screensaver/${await panelId()}/${id}`, {method: "DELETE"});
          });
        }
        const adds = element(box, "div");
        adds.className = "actions";
        const file = element(adds, "input");
        file.type = "file";
        file.accept = "image/jpeg,image/png,image/webp";
        file.hidden = true;
        btn(adds, t("Upload photo", "Tải ảnh lên"), t("Upload photo", "Tải ảnh lên"), editable() && !dirty() && images.length < 24, async () => file.click());
        file.onchange = () => {
          const chosen = file.files?.[0];
          file.value = "";
          if (chosen) act(() => upload(chosen));
        };
        btn(adds, t("Add from Media", "Thêm từ Media"), t("Add from Media", "Thêm từ Media"), editable() && !dirty() && images.length < 24,
          async () => this.mediaPicker(id => act(() => hass().callService(domain, "add_screensaver_image",
            {device_id: this.config.device_id, media_content_id: id}, undefined, false, true))));
        if (dirty()) element(box, "p", t("Save or cancel your changes before changing photos.",
          "Lưu hoặc hủy thay đổi trước khi thêm/xóa ảnh.")).className = "hint";
      },
      blocks: box => {
        const cfg = current();
        const drawn = SAVER_DRAWN[cfg.layout] || [];
        // C-019 1.1: only panels with the saver_clock cap have this select; older panels refuse `clock`.
        const clock = this.states.screensaver_clock;
        if (known(clock)) {
          const live = clock.state;
          const styles = (clock.attributes.options || []).filter(id => Object.hasOwn(SAVER_CLOCKS, id));
          // Like the scene: a draft edit saved with the rest (the preset attributes carry `clock` when the panel sends it).
          const shown = cfg.clock?.style || live;
          radios(box, "sclocks", t("Clock style", "Kiểu đồng hồ"), styles, shown, id => t(...SAVER_CLOCKS[id][0]),
            (tile, id) => tile.insertAdjacentHTML("afterbegin", `<svg viewBox="0 0 32 32" aria-hidden="true">${SAVER_CLOCKS[id][1]}</svg>`),
            id => { if (id !== shown) edit(c => { c.clock = {style: id}; }); });
        }
        seg(box, t("Layout", "Bố cục"), [
          ["stack", t("Scene", "Cảnh"), cfg.background.type === "scene"], ["split", t("Two columns", "Hai cột"), cfg.background.type !== "scene"],
          ["overlay", t("Bottom bar", "Dải dưới"), cfg.background.type !== "scene"], ["center", t("Centred", "Giữa"), cfg.background.type !== "scene"],
        ], cfg.layout, layout => edit(c => { c.layout = layout; }));
        element(box, "p", cfg.background.type === "scene" ?
          t("The animated scene always uses the Scene layout. Pick another background to unlock the others.",
            "Nền cảnh động luôn dùng bố cục Cảnh. Đổi nền khác để chọn bố cục khác.") :
          t("The Scene layout needs the animated scene background.", "Bố cục Cảnh cần nền cảnh động.")).className = "hint";
        element(box, "h3", t("Drag ⋮⋮ to reorder · arrow keys on the handle", "Kéo ⋮⋮ để đổi thứ tự · phím mũi tên trên tay nắm"));
        const list = element(box, "ol");
        list.className = "sblocks";
        const move = (id, delta) => edit(c => {
          const blocks = c.blocks;
          const from = blocks.findIndex(b => b.id === id);
          const to = from + delta;
          if (to < 0 || to >= blocks.length) return;
          const [block] = blocks.splice(from, 1);
          // Crossing a zone edge joins the neighbour's zone.
          block.zone = (delta < 0 ? blocks[to] : blocks[to - 1])?.zone ?? block.zone;
          blocks.splice(to, 0, block);
          c.blocks = renumber(blocks);
          draft.focus = id;
        });
        cfg.blocks.forEach((block, index) => {
          const row = element(list, "li");
          row.className = "sblock" + (block.on && !drawn.includes(block.zone) ? " hidden-zone" : "");
          row.dataset.id = block.id;
          const handle = element(row, "button", "⋮⋮");
          handle.type = "button";
          handle.className = "handle";
          handle.draggable = editable();
          handle.disabled = !editable();
          handle.setAttribute("aria-label", t("Move ", "Di chuyển ") + names[block.id] + t(", use arrow keys", ", dùng phím mũi tên"));
          handle.onkeydown = event => {
            const delta = {ArrowUp: -1, ArrowDown: 1}[event.key];
            if (delta) { event.preventDefault(); move(block.id, delta); }
          };
          handle.ondragstart = event => { event.dataTransfer.setData("text/plain", block.id); row.classList.add("drag"); };
          handle.ondragend = () => row.classList.remove("drag");
          row.ondragover = event => event.preventDefault();
          row.ondrop = event => {
            event.preventDefault();
            const id = event.dataTransfer.getData("text/plain");
            const from = cfg.blocks.findIndex(b => b.id === id);
            if (from >= 0 && id !== block.id) move(id, index - from);
          };
          const label = element(row, "div");
          element(label, "b", names[block.id]);
          element(label, "small", block.on ? t("On", "Đang bật") : t("Off", "Đang tắt"));
          // Up/down buttons for screen readers and keyboard focus only; pointer users drag the handle.
          const arrows = element(row, "div");
          arrows.className = "a11y-move";
          for (const [delta, text, aria] of [[-1, "↑", t("Move up", "Lên")], [1, "↓", t("Move down", "Xuống")]]) {
            const button = element(arrows, "button", text);
            button.type = "button";
            button.setAttribute("aria-label", aria + " · " + names[block.id]);
            button.disabled = !editable() || (delta < 0 ? index === 0 : index === cfg.blocks.length - 1);
            button.onclick = () => move(block.id, delta);
          }
          const zone = element(row, "select");
          zone.setAttribute("aria-label", t("Zone", "Vùng") + " · " + names[block.id]);
          zone.disabled = !editable();
          zone.replaceChildren(...SAVER_ZONES.map(z => new Option(zoneNames[z], z, false, z === block.zone)));
          zone.onchange = () => edit(c => {
            const target = c.blocks.find(b => b.id === block.id);
            target.zone = zone.value;
            target.order = 99;
            c.blocks = renumber(sortBlocks(c.blocks));
          });
          sw(row, names[block.id], block.on, () => edit(c => { const b = c.blocks.find(x => x.id === block.id); b.on = !b.on; }));
        });
        if (draft.focus) {
          list.querySelector(`[data-id="${draft.focus}"] .handle`)?.focus({preventScroll: true});
          draft.focus = null;
        }
        element(box, "h3", t("Sensors (up to 4)", "Cảm biến (tối đa 4)"));
        const sensors = element(box, "div");
        sensors.className = "actions";
        for (const id of cfg.sensors) {
          const chip = element(sensors, "button", (hass().states[id]?.attributes.friendly_name || id) + " ✕");
          chip.type = "button";
          chip.setAttribute("aria-label", t("Remove sensor ", "Bỏ cảm biến ") + id);
          chip.disabled = !editable();
          chip.onclick = () => edit(c => { c.sensors = c.sensors.filter(s => s !== id); });
        }
        const pick = element(sensors, "select");
        pick.setAttribute("aria-label", t("Add a sensor", "Thêm cảm biến"));
        pick.disabled = !editable() || cfg.sensors.length >= 4;
        const options = Object.keys(hass().states).filter(id => /^(sensor|binary_sensor)\.[a-z0-9_]+$/.test(id) &&
          !cfg.sensors.includes(id)).sort();
        pick.replaceChildren(new Option(t("Add a sensor…", "Thêm cảm biến…"), ""),
          ...options.map(id => new Option(hass().states[id].attributes.friendly_name || id, id)));
        pick.onchange = () => pick.value && edit(c => { c.sensors = [...c.sensors, pick.value]; });
      },
      light: box => {
        const cfg = current();
        // shortcut: older HA builds do not expose brightness on the preset entity; the row stays hidden until they do.
        if (Number.isInteger(cfg.brightness)) {
          stepper(box, t("Daytime backlight", "Đèn nền ban ngày"), [5, 8, 10, 12, 15, 20, 25, 30, 40], cfg.brightness, v => v + " %",
            (c, v) => { c.brightness = v; });
        }
        const base = SAVER_PRESETS[cfg.preset]?.night;
        element(box, "p", base ? t("Preset default: ", "Mặc định của mẫu: ") + nightNames[base] :
          t("Custom: choose the night look.", "Tùy chỉnh: chọn kiểu ban đêm.")).className = "hint";
        seg(box, t("At night", "Ban đêm"), Object.entries(nightNames), cfg.night.mode, mode => edit(c => { c.night.mode = mode; }));
        stepper(box, t("Night backlight", "Đèn nền ban đêm"), [1, 2, 3, 4, 5, 6, 7, 8, 9, 10], cfg.night.brightness, v => String(v),
          (c, v) => { c.night.brightness = v; });
        element(box, "p", t("Night hours follow the panel's night setting.", "Giờ đêm theo thiết lập đêm của panel.")).className = "hint";
      },
    };

    let drawn = "";
    const draw = force => {
      const cfg = current();
      if (!cfg) return;
      // Scene and clock tiles also follow their own selects.
      const key = JSON.stringify([live()?.attributes, live()?.state, draft.cfg, draft.tab, editable(), isVi(hass()),
        ...["screensaver_theme", "screensaver_clock"].map(k => [this.states[k]?.state, this.states[k]?.attributes.options])]);
      if (!force && key === drawn) return;
      drawn = key;
      const focus = this.shadowRoot.activeElement?.getAttribute("aria-label");
      rev.textContent = "rev #" + config().revision + (cfg.preset ? " · " + (presetNames[cfg.preset]?.[0] || t("Custom", "Tùy chỉnh")) : "");
      this.saverPreview(preview, cfg, names, false);
      preview.setAttribute("aria-label", t("Screensaver preview", "Xem trước màn chờ"));
      const lost = cfg.blocks.filter(b => b.on && !(SAVER_DRAWN[cfg.layout] || []).includes(b.zone)).map(b => names[b.id]);
      warn.textContent = lost.length ? t("Not shown with this layout: ", "Không hiện với bố cục này: ") + lost.join(", ") : "";
      tabs.replaceChildren(...tabList.map(([id, label]) => {
        const tab = document.createElement("button");
        tab.type = "button";
        tab.textContent = label;
        tab.setAttribute("role", "tab");
        tab.setAttribute("aria-selected", String(id === draft.tab));
        tab.setAttribute("aria-controls", body.id);
        tab.tabIndex = id === draft.tab ? 0 : -1;
        tab.onclick = () => { draft.tab = id; draw(true); };
        // WAI-ARIA tabs: arrows, Home and End move between tabs.
        tab.onkeydown = event => {
          const at = tabList.findIndex(([key]) => key === id);
          const next = {ArrowRight: at + 1, ArrowLeft: at - 1, Home: 0, End: tabList.length - 1}[event.key];
          if (next === undefined) return;
          event.preventDefault();
          draft.tab = tabList[(next + tabList.length) % tabList.length][0];
          draw(true);
          tabs.querySelector('[aria-selected="true"]')?.focus();
        };
        return tab;
      }));
      body.replaceChildren();
      panes[draft.tab](body);
      note.textContent = dirty() ? t("Unsaved changes", "Có thay đổi chưa lưu") : t("In sync with the panel", "Đã đồng bộ với panel");
      cancel.hidden = !dirty();
      bar.hidden = !this.admin;
      defaults.hidden = cfg.preset === "scene" && !dirty();
      if (focus && !draft.focus) [...group.querySelectorAll("[aria-label]")].find(el => el.getAttribute("aria-label") === focus)?.focus({preventScroll: true});
      this.refresh();
    };
    this.bindings.push(() => draw(false));
    this.saverDraw = draw;
  }

  // Folder browser over HA's local media (media_source/browse_media). Only local images can be added (C-019 S05).
  mediaPicker(onPick) {
    const t = this.text.bind(this);
    const hass = this.currentHass;
    const local = id => typeof id === "string" && id.startsWith("media-source://media_source");
    const isImage = item => item.media_class === "image" || String(item.media_content_type || "").startsWith("image/");
    const dialog = element(this.shadowRoot, "dialog");
    dialog.className = "smedia";
    dialog.setAttribute("aria-labelledby", "smedia-title");
    const top = element(dialog, "div");
    top.className = "head";
    const back = element(top, "button", "‹");
    back.type = "button";
    back.setAttribute("aria-label", t("Parent folder", "Thư mục cha"));
    const title = element(top, "h2");
    title.id = "smedia-title";
    const close = element(top, "button", "✕");
    close.type = "button";
    close.setAttribute("aria-label", t("Close", "Đóng"));
    const status = element(dialog, "p");
    status.className = "hint";
    status.setAttribute("role", "status");
    const list = element(dialog, "ul");
    list.className = "smedia-list";
    const trail = [];
    const done = () => { dialog.close(); dialog.remove(); };
    dialog.addEventListener("close", () => dialog.remove());
    close.onclick = done;
    let load = 0;
    const open = async id => {
      const run = ++load;
      list.replaceChildren();
      status.textContent = t("Loading…", "Đang tải…");
      back.disabled = trail.length < 2;
      try {
        const node = await hass.callWS(id ? {type: "media_source/browse_media", media_content_id: id} : {type: "media_source/browse_media"});
        if (run !== load) return;
        title.textContent = node.title || t("Media", "Media");
        const items = (node.children || []).filter(item => local(item.media_content_id) && (item.can_expand || isImage(item)));
        let chain = Promise.resolve();
        status.textContent = items.length ? "" : t("No photos or folders here.", "Không có ảnh hoặc thư mục ở đây.");
        for (const item of items) {
          const li = element(list, "li");
          const button = element(li, "button");
          button.type = "button";
          const pic = element(button, "span");
          pic.className = "smedia-pic";
          element(button, "span", item.title);
          if (item.can_expand) {
            pic.innerHTML = '<svg viewBox="0 0 24 24" width="32" height="32" aria-hidden="true"><path fill="currentColor" d="M10 4H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-8l-2-2z"/></svg>';
            button.setAttribute("aria-label", t("Open folder ", "Mở thư mục ") + item.title);
            button.onclick = () => { trail.push(item.media_content_id); open(item.media_content_id); };
          } else {
            button.setAttribute("aria-label", t("Add photo ", "Thêm ảnh ") + item.title);
            button.onclick = () => { done(); onPick(item.media_content_id); };
            // Signed URL from HA; thumbnails load one by one so a big folder does not flood the server.
            const img = element(pic, "img");
            img.alt = "";
            img.loading = "lazy";
            chain = chain.then(() => run === load && hass.callWS({type: "media_source/resolve_media", media_content_id: item.media_content_id})
              .then(r => { if (r?.url) img.src = hass.hassUrl ? hass.hassUrl(r.url) : r.url; }).catch(() => {}));
          }
        }
        list.querySelector("button")?.focus();
      } catch (err) {
        if (run !== load) return;
        title.textContent = t("Media", "Media");
        status.textContent = t("Could not open Media: ", "Không mở được Media: ") + (err?.message || err?.code || "");
      }
    };
    back.onclick = () => { trail.pop(); open(trail[trail.length - 1]); };
    trail.push(undefined);
    dialog.showModal();  // modal: focus stays inside, Esc closes
    open(undefined);
    return dialog;
  }

  // Scaled copy of the 1280×720 screensaver (mockup S03): background, overlay and blocks by zone.
  saverPreview(box, cfg, names, mini) {
    if (!this.saverLunar && assetBase) {
      // Same lunar calendar as the room card; redraw once it loads.
      this.saverLunar = () => "";
      import(new URL("lumio-room-core.js?v=3", assetBase).href).then(core => {
        this.saverLunar = d => {
          const l = core.lunar(d.getDate(), d.getMonth() + 1, d.getFullYear());
          return `${l.day}/${l.month} ${this.text("lunar", "âm lịch")} · ${core.lunarYearName(l.year)}`;
        };
        this.saverDraw?.(true);
      }).catch(() => {});
    }
    const bg = cfg.background;
    const hass = this.currentHass;
    const now = new Date();
    const time = now.toLocaleTimeString(hass.locale?.language || "vi", {hour: "2-digit", minute: "2-digit", hour12: false});
    const weather = Object.values(hass.states || {}).find(s => s.entity_id.startsWith("weather."));
    const text = {
      clock: time,
      date: now.toLocaleDateString(hass.locale?.language || "vi", {weekday: "long", day: "numeric", month: "long", year: "numeric"}),
      lunar: this.saverLunar?.(now) || this.text("Lunar calendar", "Âm lịch"),
      weather: weather ? `${weather.attributes.temperature ?? "–"}°` : "29°",
      aqi: "AQI 42",
      indoor: "26° · 60 %",
      activity: this.text("No activity", "Không có hoạt động"),
      notices: this.text("2 notices", "2 thông báo"),
      sensors: cfg.sensors.map(id => hass.states?.[id]?.state ?? "–").join(" · ") || "–",
    };
    box.replaceChildren();
    box.dataset.layout = cfg.layout;
    box.dataset.type = bg.type;
    const back = element(box, "div");
    back.className = "spv-bg";
    if (bg.type === "color") {
      // C-019: the panel caps the colour at 20 % brightness.
      const rgb = [1, 3, 5].map(i => parseInt(bg.color.slice(i, i + 2), 16));
      const max = Math.max(...rgb);
      const capped = max > 51 ? rgb.map(c => Math.floor(c * 51 / max)) : rgb;
      back.style.background = `rgb(${capped.join(",")})`;
    } else if (bg.type === "scene" && saverPoster(bg.scene)) {
      // The panel draws the scene block on the left half; the poster is its still frame.
      back.style.background = `url("${saverPoster(bg.scene)}") 12% 50% / auto 86% no-repeat, #05070a`;
    } else if (bg.type === "image" || bg.type === "album") {
      const id = bg.type === "image" ? bg.image : bg.images[0];
      const url = id && this.saverDraft?.thumbs.get(id);
      if (url) back.style.backgroundImage = `url("${url}")`;
      back.style.backgroundSize = bg.fit === "contain" ? "contain" : "cover";
      element(box, "div").className = "spv-dim";
      box.lastChild.style.opacity = String(bg.dim / 100);
    }
    const drawn = SAVER_DRAWN[cfg.layout] || [];
    for (const zone of drawn) {
      const area = element(box, "div");
      area.className = "spv-zone " + zone;
      for (const block of cfg.blocks.filter(b => b.zone === zone && b.on)) {
        const item = element(area, "span", text[block.id]);
        item.className = "spv-" + block.id;
      }
    }
  }

  // PLAN-034 H4: tile layout v2 (C-001 `pages`, `rail`). Edits stay local until "Save to panel".
  tileLayout(parent) {
    const t = this.text.bind(this);
    const style = () => this.states.layout_style;
    if (!style()?.attributes?.pages) return;
    const hass = () => this.currentHass;
    const group = this.group(parent, t("Tile layout", "Bố cục thẻ"));
    const pages = element(group, "div");
    pages.className = "pages";
    pages.setAttribute("role", "tablist");
    pages.setAttribute("aria-label", t("Page", "Trang"));
    const preview = element(group, "lumio-layout-preview");
    const scroll = element(group, "div");
    scroll.className = "row";
    element(scroll, "span", t("Live preview of the 1280×720 panel · 3 rows, scrolls right",
      "Xem trước đúng màn panel 1280×720 · 3 hàng, tràn sang phải")).className = "hint";
    const arrows = element(scroll, "div");
    arrows.className = "actions";
    for (const [sign, text] of [[-1, t("Scroll left", "Cuộn trái")], [1, t("Scroll right", "Cuộn phải")]]) {
      const arrow = element(arrows, "button", sign < 0 ? "‹" : "›");
      arrow.type = "button";
      arrow.setAttribute("aria-label", text);
      arrow.onclick = () => preview.scrollByColumns(sign * 2);
    }
    const hint = element(group, "p", t("Only Home Assistant administrators can change the layout.",
      "Chỉ quản trị viên Home Assistant mới sửa được bố cục."));
    hint.className = "hint";
    hint.hidden = this.admin;
    const list = element(group, "div");
    list.className = "tlist";
    const addRow = element(group, "div");
    addRow.className = "row";
    const addSelect = element(addRow, "select");
    addSelect.setAttribute("aria-label", t("Add a tile", "Thêm thẻ"));
    const bar = element(group, "div");
    bar.className = "savebar";
    const note = element(bar, "span");
    const draft = this.tileDraft ||= {pages: {}, undo: []};
    const nameOf = id => id === "clock" ? t("Clock", "Đồng hồ") : id === "weather" ? t("Weather", "Thời tiết") :
      hass().states[id]?.attributes.friendly_name || id;
    const boards = () => {
      const all = style().attributes.pages || {};
      const rail = Array.isArray(style().attributes.rail?.boards) ? style().attributes.rail.boards : [];
      const ids = rail.filter(b => b && b.show !== false && typeof b.id === "string").map(b => b.id);
      for (const id of ["home", ...Object.keys(all)]) if (!ids.includes(id)) ids.push(id);
      const label = id => rail.find(b => b.id === id)?.name || hass().areas?.[id]?.name ||
        ({home: t("Home", "Trang chủ"), scenes: t("Scenes", "Ngữ cảnh"), security: t("Security", "An ninh"),
          energy: t("Energy", "Năng lượng")})[id] || id;
      return ids.map(id => [id, label(id)]);
    };
    const current = () => draft.pages[this.tilePage] ?? style().attributes.pages?.[this.tilePage] ?? [];
    const editable = () => this.admin && this.online && known(style());
    const edit = change => {
      if (!editable()) return;
      // Optimistic concurrency: save against the revision the draft was made from.
      if (!Object.keys(draft.pages).length) draft.revision = style().attributes.revision;
      draft.undo.push(JSON.stringify(draft.pages));
      draft.pages[this.tilePage] = change(current().map(item => ({...item})));
      draw(true);
      this.refresh();
    };
    const candidates = () => {
      const present = new Set(current().map(item => item.id));
      const entities = Object.entries(hass().entities || {}).filter(([id, entry]) => {
        if (present.has(id) || entry.hidden || entry.hidden_by || entry.disabled_by || entry.entity_category) return false;
        if (!/^(light|cover|climate|fan|media_player|lock|switch|sensor|binary_sensor|weather|scene|camera|vacuum|alarm_control_panel)\./.test(id)) return false;
        const area = entry.area_id ?? hass().devices?.[entry.device_id]?.area_id;
        return this.tilePage === "home" || !hass().areas?.[this.tilePage] || area === this.tilePage;
      }).map(([id]) => id);
      return ["clock", "weather"].filter(id => !present.has(id)).concat(entities)
        .map(id => [id, nameOf(id)]).sort((a, b) => a[1].localeCompare(b[1]));
    };
    let drawn = "";
    const draw = force => {
      const key = JSON.stringify([style().attributes.revision, style().attributes.pages, style().attributes.rail,
        draft.pages, this.tilePage, this.tileSelected, editable(), isVi(hass())]);
      if (!force && key === drawn) return;
      drawn = key;
      const focus = this.shadowRoot.activeElement?.getAttribute("aria-label");
      const tabs = boards();
      if (!tabs.some(([id]) => id === this.tilePage)) this.tilePage = tabs[0]?.[0];
      pages.replaceChildren(...tabs.map(([id, label]) => {
        const tab = document.createElement("button");
        tab.type = "button";
        tab.textContent = label;
        tab.setAttribute("role", "tab");
        tab.setAttribute("aria-label", label);
        tab.setAttribute("aria-selected", String(id === this.tilePage));
        tab.onclick = () => { this.tilePage = id; this.tileSelected = null; draw(true); };
        return tab;
      }));
      const items = current();
      preview.update({hass: hass(), items, selected: this.tileSelected, base: assetBase,
        title: tabs.find(([id]) => id === this.tilePage)?.[1] || "", onSelect: id => { this.tileSelected = id; draw(true); }});
      list.replaceChildren(...items.map((item, index) => {
        const row = document.createElement("div");
        row.className = "trow" + (item.id === this.tileSelected ? " sel" : "");
        const pick = element(row, "button");
        pick.type = "button";
        pick.setAttribute("aria-label", t("Select ", "Chọn ") + nameOf(item.id));
        element(pick, "b", nameOf(item.id));
        element(pick, "small", item.w + "×" + item.h);
        pick.onclick = () => { this.tileSelected = item.id; draw(true); };
        const seg = element(row, "div");
        seg.className = "seg";
        seg.setAttribute("role", "radiogroup");
        seg.setAttribute("aria-label", t("Tile size", "Cỡ thẻ") + " · " + nameOf(item.id));
        for (const [w, h] of SIZES) {
          const size = element(seg, "button", w + "×" + h);
          size.type = "button";
          size.setAttribute("role", "radio");
          size.setAttribute("aria-checked", String(item.w === w && Math.min(item.h, 2) === h));
          size.setAttribute("aria-label", w + "×" + h + " · " + nameOf(item.id));
          size.disabled = !editable();
          size.onclick = () => { this.tileSelected = item.id; edit(list => { list[index] = {...list[index], w, h}; return list; }); };
        }
        const actions = element(row, "div");
        actions.className = "actions";
        for (const [text, label, enabled, change] of [
          ["←", t("Move earlier", "Lên trước"), index > 0, list => { list.splice(index - 1, 0, list.splice(index, 1)[0]); return list; }],
          ["→", t("Move later", "Ra sau"), index < items.length - 1, list => { list.splice(index + 1, 0, list.splice(index, 1)[0]); return list; }],
          ["✕", t("Remove from page", "Bỏ khỏi trang"), true, list => { list.splice(index, 1); return list; }],
        ]) {
          const button = element(actions, "button", text);
          button.type = "button";
          button.setAttribute("aria-label", label + " · " + nameOf(item.id));
          button.disabled = !editable() || !enabled;
          button.onclick = () => { this.tileSelected = item.id; edit(change); };
        }
        return row;
      }));
      addSelect.replaceChildren(new Option(t("Add a tile…", "Thêm thẻ…"), ""),
        ...candidates().map(([id, label]) => new Option(label, id)));
      addSelect.disabled = !editable();
      addRow.hidden = !this.admin;
      const dirty = Object.keys(draft.pages).length > 0;
      const stale = dirty && draft.revision !== style().attributes.revision;
      note.textContent = stale ? t("The panel layout changed meanwhile. Discard to edit the new one.",
        "Bố cục trên panel vừa đổi. Bỏ thay đổi để sửa bản mới.") : dirty ? t("Unsaved changes", "Có thay đổi chưa lưu") :
        t("In sync with the panel", "Đã đồng bộ với panel") + " · rev " + style().attributes.revision;
      undo.disabled = !editable() || !draft.undo.length;
      discard.hidden = !dirty;
      bar.hidden = !this.admin;
      if (focus) [...group.querySelectorAll("[aria-label]")].find(el => el.getAttribute("aria-label") === focus)?.focus({preventScroll: true});
    };
    addSelect.onchange = () => {
      const id = addSelect.value;
      if (id) edit(list => [...list, {id, w: id.startsWith("light.") || id === "weather" ? 2 : 1, h: 1}]);
    };
    const undo = element(bar, "button", t("Undo", "Hoàn tác"));
    undo.type = "button";
    undo.onclick = () => {
      if (!draft.undo.length) return;
      draft.pages = JSON.parse(draft.undo.pop());
      draw(true);
      this.refresh();
    };
    const discard = element(bar, "button", t("Discard", "Bỏ thay đổi"));
    discard.type = "button";
    discard.onclick = () => { draft.pages = {}; draft.undo = []; draw(true); this.refresh(); };
    this.button(bar, t("Save to panel", "Lưu lên panel"), {admin: true,
      valid: () => known(style()) && Number.isSafeInteger(style().attributes.revision) && Object.keys(draft.pages).length > 0,
      action: async () => {
        const pagesNow = {...(style().attributes.pages || {}), ...draft.pages};
        await this.panelAction("set_layout", {layout: {version: 2, revision: draft.revision ?? style().attributes.revision, pages: pagesNow}});
        draft.pages = {};
        draft.undo = [];
        draw(true);
      }}).className = "primary";
    this.bindings.push(() => draw(false));
  }

  getCardSize() { return 10; }
}

// Scaled copy of the 1280×720 panel page: rail + 3 fixed rows that overflow to the right (PLAN-033 §3d).
// Tiles come from the room card renderer; without it (e.g. file:// previews) plain named boxes are shown.
let tileModule;
class LumioLayoutPreview extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode: "open"});
    this.offset = 0;
  }
  connectedCallback() {
    if (!this.observer && window.ResizeObserver) {
      this.observer = new ResizeObserver(() => this.fit());
      this.observer.observe(this);
    }
    this.fit();
  }
  disconnectedCallback() {
    this.observer?.disconnect();
    this.observer = null;
  }
  update(data) {
    this.data = data;
    if (!this.stage) {
      const root = this.shadowRoot;
      const css = document.createElement("link");
      css.rel = "stylesheet";
      css.href = new URL("lumio-room.css?v=6", data.base).href;
      const local = document.createElement("style");
      local.textContent = `:host{display:block;position:relative;aspect-ratio:16/9;overflow:hidden;background:#0e1014}
        .pv{position:absolute;left:0;top:0;width:819.2px;height:460.8px;transform-origin:0 0;overflow:hidden;
          background:radial-gradient(55% 60% at 8% 105%,#ff843854,#0000 70%),radial-gradient(45% 50% at 95% -10%,#ffb54733,#0000 70%),linear-gradient(#11141a,#0e1014)}
        .rail{position:absolute;left:0;top:0;bottom:0;width:88px;background:#ffffff0d;border-right:1px solid #ffffff0f}
        .rail i{display:block;width:64px;height:64px;margin:18px auto 0;border-radius:18px;background:linear-gradient(135deg,#ffb547,#ff8438)}
        .title{position:absolute;left:106px;top:16px;font:300 26px/1.2 system-ui,sans-serif;color:#f2f4f7}
        .vp{position:absolute;left:106px;right:22px;top:84px;bottom:18px;overflow:hidden}
        .pg{position:absolute;left:0;top:0;height:100%;display:grid;grid-template-rows:repeat(3,1fr);grid-auto-columns:163.8px;
          grid-auto-flow:column dense;gap:12px;transition:transform .32s cubic-bezier(0,0,.2,1)}
        .pg .tile{cursor:pointer;animation:none} .pg .tile *{pointer-events:none}
        .pg .tile.sel{box-shadow:inset 0 0 0 2px #ffb547}
        .pg .tile.sel::after{content:"";position:absolute;right:4px;top:50%;width:8px;height:40px;margin-top:-20px;border-radius:4px;background:#ffb547;z-index:3}
        .box{display:flex;align-items:flex-end;font:600 13px system-ui;color:#f2f4f7}`;
      this.stage = document.createElement("div");
      this.stage.className = "pv";
      this.stage.innerHTML = '<div class="rail"><i></i></div><div class="title"></div><div class="vp"><div class="pg"></div></div>';
      // Tiles are pictures here; selection happens with the list buttons (keyboard) or a click.
      this.stage.querySelector(".pg").inert = true;
      this.stage.querySelector(".vp").addEventListener("click", event => {
        const hit = [...this.stage.querySelectorAll(".pg .tile")].find(tile => {
          const r = tile.getBoundingClientRect();
          return event.clientX >= r.left && event.clientX <= r.right && event.clientY >= r.top && event.clientY <= r.bottom;
        });
        if (hit) this.data.onSelect?.(hit.dataset.id);
      });
      root.append(css, local, this.stage);
      if (!tileModule) {
        tileModule = import(new URL("lumio-room-tiles.js?v=2", data.base).href).catch(() => null);
      }
      tileModule.then(module => { this.module = module; if (this.data) this.draw(); });
    }
    this.draw();
  }
  draw() {
    const {hass, items, selected, title} = this.data;
    this.stage.querySelector(".title").textContent = title;
    const grid = this.stage.querySelector(".pg");
    const language = (hass.locale?.language || "").startsWith("vi") ? 0 : 1;
    grid.replaceChildren(...items.map(item => {
      const tile = document.createElement("div");
      tile.dataset.id = item.id;
      tile.style.setProperty("--w", item.w);
      tile.style.setProperty("--h", item.h);
      const state = hass.states?.[item.id] ||
        (item.id === "weather" ? hass.states?.[Object.keys(hass.states || {}).sort().find(id => id.startsWith("weather."))] : undefined);
      const out = this.module?.renderTile({id: item.id, state, lang: language, hass, w: item.w, h: item.h,
        editing: true, timeZone: hass.config?.time_zone});
      tile.className = "tile " + (out ? `${out.kind} ${out.size}${out.on ? " on" : ""}` : "box") + (item.id === selected ? " sel" : "");
      if (out) {
        tile.style.setProperty("--acc", `var(--lumio-${out.accent})`);
        tile.innerHTML = out.html;
      } else tile.textContent = state?.attributes?.friendly_name || item.id;
      return tile;
    }));
    this.fit();
  }
  scrollByColumns(columns) {
    const grid = this.stage?.querySelector(".pg");
    if (!grid) return;
    const max = Math.max(0, grid.scrollWidth - grid.parentElement.clientWidth);
    this.offset = Math.min(max, Math.max(0, this.offset + columns * 175.8));
    grid.style.transform = `translateX(${-this.offset}px)`;
  }
  fit() {
    if (this.stage && this.clientWidth) this.stage.style.transform = `scale(${this.clientWidth / 819.2})`;
    this.scrollByColumns(0);
  }
}

class LumioDashboard extends HTMLElement {
  static async generate(config, hass) {
    const entries = panelEntities(hass).filter(entry => hass.states[entry.entity_id]);
    const ids = new Set(entries.map(entry => entry.device_id));
    for (const device of Object.values(hass.devices || {})) {
      if (hass.user?.is_admin && device.identifiers?.some(([platform]) => platform === domain)) ids.add(device.id);
    }
    const views = Array.from(ids, id => {
      const diagnostics = entries.filter(entry => entry.device_id === id && entry.entity_category === "diagnostic")
        .map(entry => entry.entity_id);
      const card = {type: "custom:lumio-panel-card", device_id: id};
      if (diagnostics.length) card.diagnostics = {type: "entities", entities: diagnostics, show_header_toggle: false};
      const view = {type: "panel", title: panelName(hass.devices?.[id]), path: id, cards: [card]};
      if (hass.themes?.themes?.Lumio) view.theme = "Lumio";
      return view;
    });
    if (!views.length) {
      const cards = [{type: "markdown", content: isVi(hass) ?
        "Chưa có panel Lumio. Bật ghép nối trên panel rồi thêm tích hợp." :
        "No Lumio panel yet. Enable pairing on the panel, then add the integration."}];
      if (hass.user?.is_admin) cards.push({type: "button", name: isVi(hass) ? "Thêm tích hợp" : "Add integration",
        icon: "mdi:plus", tap_action: {action: "navigate", navigation_path: "/config/integrations/dashboard/add?domain=lumio_panel"}});
      views.push({title: "Lumio", cards});
    }
    const cards = Object.entries(hass.areas || {})
      .sort(([a, left], [b, right]) => (left.name || a).localeCompare(right.name || b) || a.localeCompare(b))
      .map(([area]) => ({type: "custom:lumio-room-card", area}));
    // HA can supply areas after generating the view. The unpinned card follows those updates.
    if (!cards.length) cards.push({type: "custom:lumio-room-card"});
    const spaces = {title: isVi(hass) ? "Không gian" : "Spaces", path: "spaces",
      icon: "mdi:floor-plan", type: "panel", cards: [{type: "vertical-stack", cards}]};
    if (hass.themes?.themes?.Lumio) spaces.theme = "Lumio";
    views.push(spaces);
    return {views};
  }
}

if (!customElements.get("lumio-panel-card")) customElements.define("lumio-panel-card", LumioPanelCard);
if (!customElements.get("lumio-layout-preview")) customElements.define("lumio-layout-preview", LumioLayoutPreview);
if (!customElements.get("ll-strategy-dashboard-lumio")) customElements.define("ll-strategy-dashboard-lumio", LumioDashboard);
window.customStrategies ||= [];
if (Array.isArray(window.customStrategies) && !window.customStrategies.some(strategy => strategy.type === "lumio")) {
  window.customStrategies.push({type: "lumio", name: "Lumio"});
}
window.customCards ||= [];
if (!window.customCards.some(card => card.type === "lumio-panel-card")) {
  window.customCards.push({type: "lumio-panel-card", name: "Lumio Panel"});
}
