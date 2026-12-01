// Where each name plate goes when figures stand close, pure (play-1 finding 11, fix-3 low 13). Every figure on
// the screen keeps a readable plate. Its places (plate-spots.js) are tried by cost: just under its base is best,
// just over its head next, then a step sideways, then beside its body or a row further out. A place under a page
// part kept clear, over a plate already placed, or wholly off the canvas is never taken; a place over another
// figure's body is taken only when no free place is left. A plate that had to move away from its figure is tied
// to it by a short line: to the part of its figure still seen (its own point, else its head, its middle or its
// base front); a long tie, a tie over another figure, under a plate or across another tie costs more. When no
// part is seen (the figure is wholly behind a nearer one) the tie is dashed and stops at the edge of that one.
// Calm: a plate keeps the place it had (`before`) until that place is really covered; a body that only brushes
// its edge does not move it.
// The speaking plate is placed first, over the head when it can be (else beside or under the figure), then the
// current fighter's, then the nearer figures.
//
//   crowdPlates(items, {before, held, bounds, blocked}) -> Map(id -> spot)
//     items: [{id, foot: {x, y, ppu, depth}, top: {x, y} | null, head: {x, y} | null, slim, width, height,
//             speaking, turn}]   depth: from the camera (stage.project), which figure stands in front
//     before: Map(id -> key) last frame's places; held: Set(id) plates that moved a moment ago (they keep
//     their place unless it is covered); bounds: {w, h} the canvas; blocked: [{l, t, r, b}]
//     spot: {key, where: "below" | "above" | "beside" | "hidden", box: {l, t, r, b}, anchor: {x, y}, tied,
//            covered, byHead}   covered: no part of the figure is seen where its tie would end (a dashed tie);
//            byHead: its head is seen and no other figure touches it (else its "-3" rises by its plate, numbers.js)
//   spotBox(item, key) -> {l, t, r, b}     the box of a place (plate-spots.js)

import { PAD, bodyBox, placesOf, screenBoxes, spotBox } from "./plate-spots.js";
import { crosses, enters, insideOf, stopAt, tieOf } from "./plate-lines.js";
import { depthIn, grow, inside, overlaps } from "./plate-boxes.js";

export { spotBox };

const COST = {
  above: 6, // under the base reads best; over the head next
  beside: 14,
  row: 30,
  shift: 0.4, // a px sideways
  tied: 12,
  long: 0.5, // a px of tie: a tie is short
  body: 400, // a plate over another figure's body
  hidden: 150, // no part of the figure is seen where the tie would end (at most; less at a body's edge)
  hiddenPx: 6, // ...a px deeper behind a body's edge than SEEN
  dashed: 120, // a dashed tie (to a point behind another figure) rather than one to a part of the figure seen
  moved: 8, // the tie ends on another part of the figure than its own point (that one is hidden)
  edge: 600, // a plate partly off the canvas (cut, it does not read): worse than over a body
  cross: 150, // a tie under a plate, or a plate over a tie
  tangle: 300, // a tie across another tie: the plates no longer read as whose
  over: 60, // at most, a tie over a figure in front of its own (it reads as that figure's)...
  overPx: 2, // ...a px of it there
  overFar: 20, // at most, a tie over a figure behind its own (it runs from the head over what stands behind)
  lowered: 500, // the speaking plate anywhere but over its head: only when no place there may be taken
  stay: 4, // the place a plate had last frame
  keep: 0.25, // ...and this part of its cost
  hold: 60, // the place a plate moved to a moment ago (labels.js HOLD_MS): it moves again only when covered
};

const GAP = 2; // px between two plates (a plate's drawn size can differ from its measure by a px)
const SEEN = 4; // px: a point no deeper than this behind a nearer figure's edge is seen
const DEEP = 999; // px: a point off the canvas

// "off" wholly off the canvas, "part" partly, "" on it
function edgeOf(box, bounds) {
  if (!bounds) return "";
  if (box.r <= 0 || box.b <= 0 || box.l >= bounds.w || box.t >= bounds.h) return "off";
  if (box.l < 0 || box.t < 0 || box.r > bounds.w || box.b > bounds.h) return "part";
  return "";
}

// How deep a point lies behind the nearer figures, in px (0: seen; off the canvas counts as deep).
function depthOf(p, ctx) {
  const b = ctx.bounds;
  if (b && (p.x < 0 || p.y < 0 || p.x > b.w || p.y > b.h)) return DEEP;
  let depth = 0;
  for (const body of ctx.nearer) depth = Math.max(depth, depthIn(p, body));
  return depth;
}

// A point behind a nearer figure costs more the deeper it lies, so a head that bobs at a body's edge does not
// flip the plate from one place to another.
const hiddenCost = (depth) => Math.min(COST.hidden, Math.max(0, depth - SEEN) * COST.hiddenPx);

// A dashed tie to a point behind nearer figures: it stops where the line toward that point meets the first one.
function coveredEnd(place, own, depth, ctx) {
  const from = tieOf(place.box, own);
  if (!from) return { point: own, covered: true, moved: false, depth };
  const start = { x: from.x2, y: from.y2 };
  const fronts = ctx.nearer.filter((body) => inside(own, body));
  const stops = fronts.map((body) => stopAt(start, own, body));
  const near = (p) => Math.hypot(p.x - start.x, p.y - start.y);
  const point = stops.reduce((a, b) => (near(b) < near(a) ? b : a), own);
  return { point, covered: true, moved: false, depth };
}

// The ends a tie may have: each of its figure's points still seen (its own first), and its own point dashed when
// that lies behind a nearer figure. tieCost takes the cheapest, so a part that comes into sight for a moment
// does not swing a tie across the crowd.
function endChoices(place, ctx) {
  const out = [];
  place.ends.forEach((point, i) => {
    if (depthOf(point, ctx) <= SEEN) out.push({ point, covered: false, moved: i > 0, depth: 0 });
  });
  const depth = depthOf(place.ends[0], ctx);
  if (depth > SEEN) out.push(coveredEnd(place, place.ends[0], depth, ctx));
  return out;
}

// What a tie costs among the plates and ties already placed and the other figures (its clash with them).
function lineCost(line, ctx) {
  if (!line) return { cost: 0, clash: 0 };
  let clash = 0;
  for (const p of ctx.placed) if (enters(line, p) !== null) clash += COST.cross;
  for (const t of ctx.ties) if (crosses(line, t)) clash += COST.tangle;
  for (const body of ctx.nearer) clash += Math.min(COST.over, insideOf(line, body) * COST.overPx);
  for (const body of ctx.farther) clash += Math.min(COST.overFar, insideOf(line, body) * COST.overPx);
  return { cost: Math.hypot(line.x2 - line.x1, line.y2 - line.y1) * COST.long + clash, clash };
}

// Every place of a plate with what it costs before the others are looked at, cheapest first.
function pricedPlaces(item) {
  const places = placesOf(item);
  for (const place of places) {
    const { where, row, across } = place;
    place.base = (COST[where] || 0) + row * COST.row + across * COST.shift;
    if (place.tied) place.base += COST.tied;
    if (item.speaking && where !== "above") place.base += COST.lowered;
  }
  return places.sort((a, b) => a.base - b.base);
}

// What the plate's box costs where it lies, or Infinity when it may never lie there (wholly off the canvas).
function boxCost(place, ctx) {
  const kept = ctx.before === place.key;
  let cost = place.base;
  const edge = edgeOf(place.box, ctx.bounds);
  if (edge === "off") return Infinity;
  if (edge === "part") cost += COST.edge;
  for (const body of kept ? ctx.inner : ctx.outer) {
    if (overlaps(place.box, body)) place.clash += COST.body;
  }
  return cost + place.clash;
}

// What its tie costs, with its cheapest end; a tied place keeps that end in `place.end` and its line in
// `place.line`.
function tieCost(place, ctx) {
  if (!place.tied) return hiddenCost(depthOf(place.point, ctx));
  let best = null;
  for (const end of endChoices(place, ctx)) {
    const line = tieOf(place.box, end.point);
    const priced = lineCost(line, ctx);
    let cost = priced.cost;
    if (end.covered) cost += COST.dashed + hiddenCost(end.depth);
    else if (end.moved) cost += COST.moved;
    if (!best || cost < best.cost) best = { end, line, cost, clash: priced.clash };
  }
  place.end = best.end;
  place.line = best.line;
  place.clash += best.clash;
  return best.cost;
}

// The cost of a place among the others, or Infinity when it may never be taken or costs `limit` or more (the
// cheap checks come first, so most places are dropped early).
function costOf(place, ctx, limit) {
  const { box } = place;
  place.clash = 0; // what it costs for lying over or across the others
  let cost = boxCost(place, ctx);
  if (cost >= limit) return Infinity;
  if (ctx.placed.some((p) => overlaps(box, grow(p, GAP)))) return Infinity;
  if (ctx.blocked.some((r) => overlaps(box, r))) return Infinity;
  const under = ctx.ties.filter((t) => enters(t, box) !== null).length * COST.cross;
  place.clash += under;
  return cost + under + tieCost(place, ctx);
}

// The place a plate had costs less: a fixed amount and a part of its own cost, so it is left only for a place
// clearly better (calm); a plate that moved a moment ago holds its new place. What it costs for lying over or
// across the others is never let off: a plate whose place got covered moves.
function keptCost(place, cost, ctx) {
  if (cost === Infinity) return Infinity;
  const stay = ctx.held && !place.clash ? COST.hold : COST.stay;
  return cost - stay - (cost - place.clash) * COST.keep;
}

// Less than 0 when a stands nearer the camera than b: by depth when the board gives it (a flier's base point is
// up in the air), else the lower base on the screen.
function nearness(a, b) {
  if (a.foot.depth !== undefined && b.foot.depth !== undefined) return a.foot.depth - b.foot.depth;
  return b.foot.y - a.foot.y;
}

function rank(item) {
  if (item.speaking) return 0;
  if (item.turn) return 1;
  return 2;
}

// The cheapest place. The place the plate had is looked at first; the others come cheapest first and only add
// costs, so the search stops at the first whose own cost is already too much.
function bestPlace(item, ctx) {
  const places = pricedPlaces(item);
  const kept = places.find((place) => place.key === ctx.before);
  let best = null;
  let bestCost = Infinity;
  for (const place of kept ? [kept, ...places.filter((p) => p !== kept)] : places) {
    if (place !== kept && place.base >= bestCost) break;
    const raw = costOf(place, ctx, bestCost);
    const cost = place === kept ? keptCost(place, raw, ctx) : raw;
    if (cost < bestCost) {
      best = place;
      bestCost = cost;
    }
  }
  return best;
}

// Whether a number may rise over the figure's head: its head is seen and no other figure's body touches its own
// (in a knot a "-3" over a head reads as a neighbour's; it rises by the name plate instead, numbers.js).
function byHead(item, body, ctx) {
  if (ctx.outer.some((other) => overlaps(body, other))) return false;
  return depthOf(item.head || item.top || item.foot, ctx) <= SEEN;
}

const HIDDEN = {
  key: "hidden",
  where: "hidden",
  box: null,
  anchor: null,
  tied: false,
  covered: false,
  byHead: false,
};

function spotOf(best, byHead) {
  const { key, where, box, point, tied, end } = best;
  if (!tied) return { key, where, box, anchor: point, tied, covered: false, byHead };
  return { key, where, box, anchor: end.point, tied, covered: end.covered, byHead };
}

export function crowdPlates(
  items,
  { before = new Map(), held = new Set(), bounds = null, blocked = [] } = {},
) {
  const order = [...items].sort((a, b) => rank(a) - rank(b) || nearness(a, b));
  const bodies = new Map(items.map((item) => [item.id, bodyBox(item)]));
  const outer = new Map([...bodies].map(([id, box]) => [id, grow(box, PAD)]));
  const inner = new Map([...bodies].map(([id, box]) => [id, grow(box, -PAD)]));
  const hides = new Map(items.map((item) => [item.id, screenBoxes(item)]));
  const placed = [];
  const ties = [];
  const out = new Map();
  for (const item of order) {
    const others = items.filter((o) => o !== item);
    const ctx = {
      placed,
      ties,
      blocked,
      bounds,
      outer: others.map((o) => outer.get(o.id)), // a body with air round it, for a new place
      inner: others.map((o) => inner.get(o.id)), // a body less its edge, for the place a plate keeps
      farther: others.filter((o) => nearness(o, item) > 0).map((o) => inner.get(o.id)),
      nearer: others.filter((o) => nearness(o, item) < 0).flatMap((o) => hides.get(o.id)),
      before: before.get(item.id),
      held: held.has(item.id),
    };
    const best = bestPlace(item, ctx);
    if (!best) {
      out.set(item.id, HIDDEN);
      continue;
    }
    placed.push(best.box);
    if (best.tied && best.line) ties.push(best.line);
    out.set(item.id, spotOf(best, byHead(item, bodies.get(item.id), ctx)));
  }
  return out;
}
