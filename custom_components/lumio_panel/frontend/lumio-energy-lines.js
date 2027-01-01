// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// C-069, C-072: the power lines of the solar tile and what runs along them, as the panel has them (vn.lumio.panel.core.FlowLine and
// vn.lumio.panel.energy.PowerLines). FlowLine has the same cases as the one of the app, in ha/tests/fixtures/energy_parts.json.
// Everything in the units of the panel's drawing; only Runner knows the DOM.
const STEP = 2, APART = 56;       // from one point of a line to the next; about so far from one light to the next
const CREEP = 26, RUSH = 64, FULL = 5000, SPEEDS = [28, 54, 92];  // units a second: with next to no power, what 5 kW add to it; then the chosen ones
const DASH = 22, BITS = 3;        // a dash and the hole behind it; a dash is drawn in so many straight bits
const gapOf = (a, b) => Math.hypot(b[0] - a[0], b[1] - a[1]), part = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];

/** A way as points the same distance apart, its corners rounded, and where the lights on it are. */
export class FlowLine {
  #under = 0;
  #box = 0;
  constructor(way) {
    const far = [0];
    for (let i = 1; i < way.length; i++) far.push(far[i - 1] + gapOf(way[i - 1], way[i]));
    this.length = far.at(-1);
    const pieces = Math.max(1, Math.round(this.length / STEP));
    this.step = this.length / pieces;
    this.at = [];
    for (let i = 0, from = 0; i <= pieces; i++) {
      const d = i === pieces ? this.length : i * this.step;
      while (from < way.length - 2 && far[from + 1] < d) from++;
      const piece = far[from + 1] - far[from];
      this.at.push(part(way[from], way[from + 1], piece ? (d - far[from]) / piece : 0));
    }
    this.lights = Math.max(1, Math.round(this.length / APART));
    this.gap = this.length / this.lights;
  }
  /** Through these points: a bend closer than near to the one before it or to an end is left out, the others are rounded by up to round. */
  static of(way, near, round) {
    const end = way.at(-1), kept = [way[0]], out = [way[0]];
    for (const point of way.slice(1, -1)) if (gapOf(point, kept.at(-1)) >= near && gapOf(point, end) >= near) kept.push(point);
    kept.push(end);
    for (let i = 1; i < kept.length - 1; i++) {
      const at = kept[i], before = gapOf(at, kept[i - 1]), after = gapOf(at, kept[i + 1]), r = Math.min(round, Math.min(before, after) / 2), a = part(at, kept[i - 1], r / before), b = part(at, kept[i + 1], r / after);
      for (let k = 0; k <= 8; k++) { const t = k / 8; out.push([0, 1].map(n => (1 - t) ** 2 * a[n] + 2 * t * (1 - t) * at[n] + t * t * b[n])); }
    }
    return new FlowLine([...out, end]);
  }
  /** A curve with two points that pull at it. */
  static curve(from, pull1, pull2, to) {
    return new FlowLine(Array.from({length: 25}, (_, k) => { const t = k / 24, u = 1 - t; return [0, 1].map(n => u ** 3 * from[n] + 3 * u * u * t * pull1[n] + 3 * u * t * t * pull2[n] + t ** 3 * to[n]); }));
  }
  /** At the start and at the end no light is seen for so long: an icon or the box where the lines meet is there. */
  cover(under, box) { this.#under = under; this.#box = box; }
  /** The point so far from the start, or from the end when back; null: not on the line, or covered. */
  #put(far, back) {
    const on = back ? this.length - far : far;
    if (!this.length || on < this.#under || on > this.length - this.#box) return null;
    const d = on / this.step, i = Math.min(Math.floor(d), this.at.length - 2);
    return part(this.at[i], this.at[i + 1], d - i);
  }
  /** The points behind units after each light. */
  spots(phase, behind, back) {
    return Array.from({length: this.lights + 1}, (_, i) => this.#put(phase % this.gap + i * this.gap - behind, back)).filter(Boolean);  // the last one has left, not its tail
  }
  #head(tip, size, back) {
    const from = this.#put(tip - size, back), to = this.#put(tip, back);
    if (!from || !to) return [];
    const dx = to[0] - from[0], dy = to[1] - from[1];
    return [[[from[0] - dy, from[1] + dx], to, [from[0] + dy, from[1] - dx]]];
  }
  /** Open arrow heads in place of the lights: [side, tip, side]. */
  arrows(phase, size, back) { return Array.from({length: this.lights}, (_, i) => this.#head(phase % this.gap + i * this.gap + size / 2, size, back)).flat(); }
  /** One so far along the way. */
  arrow(far, size, back) { return this.#head(Math.max(size, Math.min(this.length, far + size / 2)), size, back); }
  /** Running dashes, half of the line: [from, to]. */
  dashes(phase, back) {
    const count = Math.max(1, Math.round(this.length / DASH)), both = this.length / count, bit = both / 2 / BITS, first = phase % both, out = [];
    for (let i = -1; i < count; i++) for (let k = 0; k < BITS; k++) {
      const from = Math.max(back ? this.#box : this.#under, first + i * both + k * bit), to = Math.min(this.length - (back ? this.#under : this.#box), first + i * both + (k + 1) * bit);
      const a = to > from && this.#put(from, back), b = a && this.#put(to, back);
      if (b) out.push([a, b]);
    }
    return out;
  }
  /** seconds later. */
  on(phase, seconds, speed) { return this.length ? (phase + seconds * speed) % this.length : 0; }
}
/** choice: of the speed (C-069). Twice the power is not twice as fast. */
export const speedOf = (choice, watts) => choice ? SPEEDS[Math.min(choice, SPEEDS.length) - 1] : CREEP + RUSH * Math.sqrt(Math.min(1, Math.abs(watts) / FULL));

/** As the code of the look has them: what runs, and how the line is drawn. */
const LIGHTS = 0, DOTS = 1, ARROWS = 2, DASHES = 3, STILL = 4, GLOW = 0, FLAT = 1, DASHED = 2;
const NEAR = 10, ROUND = 15, THIN = 3.4, MORE = 3.2, THICK = [2.6, 4.6, 7.4], MUCH = 2000, BADGE = 12.5, LEAST = 36, TAIL = 12, NEXT = .4;
const DARK = "#0e1218", RIM = "#0b0d11", RESTS = "#c9cfd88c", BACK = "#161b23f0", WHITE = "#ffffff";
const number = n => String(Math.round(n * 10) / 10), through = points => "M" + points.map(point => point.map(number).join(" ")).join("L"), dots = points => points.map(([x, y]) => `M${number(x)} ${number(y)}h.01`).join("");
const mixed = (a, b, t) => "#" + [1, 3, 5].map(at => { const [from, to] = [a, b].map(color => parseInt(color.slice(at, at + 2), 16)); return Math.trunc(from + (to - from) * t).toString(16).padStart(2, "0"); }).join("");
const pen = (d, color, width, more) => ["path", {d, fill: "none", stroke: color, "stroke-width": width, "stroke-linecap": "round", "stroke-linejoin": "round", ...more}];

/** What is drawn of a running line, in order: [color, width, opacity]; waysOf() has the way of each of them. */
function pensOf({flow, own, width}) {
  switch (flow) {
    case DOTS: return [[DARK, width * 1.9], [mixed(own, WHITE, .55), width * 1.35]];
    case ARROWS: return [[DARK, width * .5 + 3], [mixed(own, WHITE, .6), width * .5 + .6]];
    case DASHES: return [[mixed(own, WHITE, .3), width * .8]];
    default: return [[own, width * 3.4, .14], [own, width * 2.3, .3], ...Array.from({length: TAIL}, (_, n) => { const t = (TAIL - 1 - n) / TAIL; return [mixed(WHITE, own, Math.min(1, t * 1.5)), width * (1.15 - .7 * t), 1 - .85 * t]; })];
  }
}
function waysOf({flow, way, width, back, phase}) {
  if (flow === ARROWS || flow === DASHES) {
    const d = (flow === ARROWS ? way.arrows(phase, width * .8 + 2, back) : way.dashes(phase, back)).map(through).join("");
    return flow === ARROWS ? [d, d] : [d];
  }
  const first = dots(way.spots(phase, 0, back));
  return flow === DOTS ? [first, first] : [first, first, ...Array.from({length: TAIL}, (_, n) => n === TAIL - 1 ? first : dots(way.spots(phase, (TAIL - 1 - n) * width * NEXT, back)))];
}
/** A running line as it is now; its paths are in the order of pensOf(). */
const runningTree = line => { const ways = waysOf(line); return ["g", {}, ...pensOf(line).map(([color, width, opacity], i) => pen(ways[i], color, width, opacity && {"stroke-opacity": opacity}))]; };

/**
 * The lines of one drawing. look: a HouseLook; colors: {solar, grid, battery, home}; powers: {watts, power, dir} of every line it may get, for how thick they are
 * beside each other; icon(name, x, y, size, color): a node.
 */
export class PowerLines {
  #wires = [];
  constructor(look, colors, powers, icon) {
    Object.assign(this, {look, colors, icon});
    this.most = Math.max(MUCH, ...powers.filter(({power}) => power).map(({watts}) => Math.abs(watts)));
  }
  /** Points of a picture, from a device to the fuse box. part: of the power, for one of two arrays. */
  house(name, source, now, way, part) {
    const [x, y] = way.at(-1), dx = way[0][0] - x, dy = way[0][1] - y, far = Math.hypot(dx, dy);
    if (!this.look.get("icons") && far > 0 && far < LEAST) way = [[x + dx * LEAST / far, y + dy * LEAST / far], ...way.slice(1)];  // a battery beside the box: its icon would cover the line
    this.#add(name, source, now, FlowLine.of(way, NEAR, ROUND), now.dir < 0, now.dir !== 0, true, part);
  }
  /** From a figure to the middle of the flow. runs: also the home, which has no direction of its own. */
  curve(source, now, way, back, runs) { this.#add(source, source, now, way, back, runs, false, 1); }
  #add(name, source, now, way, back, runs, badge, part) {
    const chosen = this.look.get("thick");
    runs &&= !!now.power;
    this.#wires.push({name, source, now, way, back, runs, badge, d: through(way.at), own: runs ? this.colors[source] : RESTS,
      width: !runs ? THIN : chosen ? THICK[chosen - 1] : THIN + MORE * Math.sqrt(Math.abs(now.watts) * part / this.most)});
  }
  /** → {nodes, running: what Runner moves}. They meet at x, y. */
  drawn(x, y, hub) {
    const {look} = this, wires = this.#wires, icons = !look.get("icons"), stroke = look.get("stroke"), flow = look.get("flow"), nodes = [], running = [];
    for (const wire of wires) wire.way.cover(wire.badge && icons ? BADGE : 0, hub);
    for (const {d, width} of wires) nodes.push(pen(d, RIM + "8c", width + 4));  // all the edges first: where two lines meet, none cuts the other
    for (const {name, now, way, back, runs, width, own, d} of wires) {
      if (!now.power) { nodes.push(pen(d, WHITE, 4.4, {"stroke-dasharray": "0 11"})); continue; }
      // what runs along it is the bright part; a line on which nothing runs has to be bright itself
      const still = !runs || flow === STILL, glows = stroke === GLOW && runs;
      if (glows) nodes.push(pen(d, own, width + 9, {"stroke-opacity": .2}));
      nodes.push(pen(d, still || stroke === FLAT ? own : mixed(own, DARK, .5), width, stroke === DASHED && runs && {"stroke-dasharray": `${number(width * 1.5)} ${number(width * 2.1)}`}));
      if (glows) nodes.push(pen(d, mixed(own, WHITE, .35), width * .3, {"stroke-opacity": still ? .8 : .55}));
      if (!runs) continue;
      if (flow === STILL) {
        const tip = way.arrow(way.length * .55, 5 + width * .6, back).map(through).join("");
        nodes.push(pen(tip, RIM, 6.5), pen(tip, mixed(own, WHITE, .75), 2.6));
      } else running.push({name, way, back, flow, own, width, speed: speedOf(look.get("speed"), now.watts), phase: way.gap * .6});  // where nothing may move, a light in the middle says which way
    }
    nodes.push(["circle", {cx: x, cy: y, r: hub + 3, fill: RIM + "8c"}], ["circle", {cx: x, cy: y, r: hub, fill: this.colors.home}]);
    for (const {source, way, width, own, badge} of wires) if (badge) {  // at the device: its icon, or a plug
      const [cx, cy] = way.at[0], r = icons ? BADGE : width * .5 + 1;
      nodes.push(["circle", {cx, cy, r, fill: icons ? BACK : WHITE, stroke: own, "stroke-width": icons ? 1.6 : 2}]);
      if (icons) nodes.push(this.icon(source, cx - BADGE * .66, cy - BADGE * .66, BADGE * 1.32, own));
    }
    return {nodes, running};
  }
}
/** What runs, over the drawing of this size: a picture of its own, so that the house under it is not painted again for it. */
export const overTile = (running, w, h) => ["svg", {viewBox: `0 0 ${w} ${h}`, "aria-hidden": "true", class: "runs"}, ...running.map(runningTree)];

/** Moves the lights of the drawing on the screen, and only there; whoever wants less motion sees them stand. */
export class Runner {
  #lines = [];
  #frame = 0;
  #last = 0;
  /** find(): the svg of overTile() that is on the page now, with the lines of the last take(). */
  constructor(find) { this.find = find; }
  /** lines: of a drawing that is about to be shown. Each goes on where the one of its name was. */
  take(lines) {
    for (const line of lines) { const before = this.#lines.find(({name}) => name === line.name); if (before) line.phase = before.phase % line.way.length || 0; }
    this.#lines = lines;
    if (this.#frame || !lines.length || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    this.#last = performance.now();
    this.#frame = requestAnimationFrame(this.#tick);
  }
  #tick = now => {
    this.#frame = 0;
    const svg = this.find();
    if (!svg?.isConnected || !this.#lines.length) return;
    const seconds = Math.min(.1, Math.max(0, now - this.#last) / 1000);  // a window that was away does not jump
    this.#last = now;
    this.#lines.forEach((line, i) => {
      line.phase = line.way.on(line.phase, seconds, line.speed);
      waysOf(line).forEach((d, k) => svg.children[i]?.children[k]?.setAttribute("d", d));
    });
    this.#frame = requestAnimationFrame(this.#tick);
  };
}
