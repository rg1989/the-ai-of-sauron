// The fog of war as bits. Pure: no three.js, no DOM.
//
// The snapshot's map.fog is {seen, known}: hex strings, one bit a square, row by row from the top-left, the first
// square in the highest bit of the first byte (docs/contracts.md section 2). seen: in the party's sight now; known:
// seen at some time.
//
//   bitsOf(hex, W, H) -> Uint8Array(W * H) of 0 and 1, or null for no hex; missing bits are 0 (dark)
//   hexOf(bits) -> the hex string of a list of 0 and 1
//   buildingSquares(zone) -> [[square numbers]]   each building of the zone's diorama
//   goalsOf(fog, W, H, buildings?) -> Uint8Array(W * H * 4): byte 0 is 255 where seen, byte 1 where known (a seen square is
//                         known) and fading over the BAND squares past sight, byte 3 is 255; null for no fog. The
//                         fog texture fades toward these (fog.js).
//   sightOf(zone, [x, y], r, openCells = []) -> bits: the squares within r of [x, y] that a straight line reaches;
//                         walls, cave rock, trees, shut doors and windows block the line, as on the server
//                         (game/rules/grid.py line_of_sight), and a square that blocks is itself seen
//   fogOf(zone, [x, y], r, {known, open}) -> {seen, known}: the dev page's fog; known: true, the whole zone is known

import { tileAt } from "./tiles.js";

const BLOCKS = new Set(
  "wall cave-wall tree pillar statue bookshelf door-closed window".split(" "), // game/content/model.py
);

export function bitsOf(hex, W, H) {
  if (hex === null || hex === undefined) return null;
  const bits = new Uint8Array(W * H);
  const text = String(hex);
  for (let i = 0; i < bits.length; i++) {
    const byte = parseInt(text.substr((i >> 3) * 2, 2), 16);
    if (Number.isNaN(byte)) break;
    bits[i] = (byte >> (7 - (i & 7))) & 1;
  }
  return bits;
}

export function hexOf(bits) {
  let out = "";
  for (let i = 0; i < bits.length; i += 8) {
    let byte = 0;
    for (let k = 0; k < 8; k++) byte |= (bits[i + k] ? 1 : 0) << (7 - k);
    out += byte.toString(16).padStart(2, "0");
  }
  return out;
}

// The band past sight (owner, 2026-11-22): the ground and the scenery within BAND squares of a seen square show as
// dim as known ground, fading out with the distance, so the edge of sight is a soft fringe, not a cliff into the
// dark. Figures there stay hidden: the server sends only those in sight.
export const BAND = 4;

function band(seen, W, H) {
  const out = new Uint8Array(W * H);
  for (let i = 0; i < W * H; i++) {
    if (!seen[i]) continue;
    const x0 = i % W;
    const y0 = Math.floor(i / W);
    for (let y = Math.max(0, y0 - BAND); y <= Math.min(H - 1, y0 + BAND); y++) {
      for (let x = Math.max(0, x0 - BAND); x <= Math.min(W - 1, x0 + BAND); x++) {
        const d = Math.hypot(x - x0, y - y0);
        const level = d <= 1.5 ? 255 : Math.round(255 * Math.max(0, (BAND + 0.5 - d) / (BAND - 1)));
        out[y * W + x] = Math.max(out[y * W + x], level);
      }
    }
  }
  return out;
}

// The squares of each building of a zone (its diorama's boxes, [x, y, wide, deep]), as square numbers.
export function buildingSquares(zone) {
  const out = [];
  for (const building of (zone && zone.diorama && zone.diorama.buildings) || []) {
    const [x0, y0, wide, deep] = building.box || [];
    if (![x0, y0, wide, deep].every(Number.isFinite)) continue;
    const squares = [];
    for (let y = y0; y < y0 + deep; y++)
      for (let x = x0; x < x0 + wide; x++) squares.push(y * zone.width + x);
    out.push(squares);
  }
  return out;
}

// A building with any square in sight is seen whole: its roof and walls (owner, 2026-11-22: a house beside the hero
// stood black). Who is inside stays hidden: the server sends no figure there (game/rules/sight.py shut_cells).
function wholeBuildings(seen, buildings) {
  const out = Uint8Array.from(seen);
  for (const squares of buildings) {
    if (squares.some((i) => seen[i])) for (const i of squares) if (i >= 0 && i < out.length) out[i] = 1;
  }
  return out;
}

export function goalsOf(fog, W, H, buildings = []) {
  if (!fog) return null;
  const seen = wholeBuildings(bitsOf(fog.seen, W, H) || new Uint8Array(W * H), buildings);
  const known = bitsOf(fog.known, W, H) || new Uint8Array(W * H);
  const near = band(seen, W, H);
  const bytes = new Uint8Array(W * H * 4);
  for (let i = 0; i < W * H; i++) {
    bytes[i * 4] = seen[i] ? 255 : 0;
    bytes[i * 4 + 1] = seen[i] || known[i] ? 255 : near[i];
    bytes[i * 4 + 3] = 255;
  }
  return bytes;
}

// The squares on the straight line from a to b, both ends included (Bresenham, as game/rules/grid.py line).
function line([x, y], [x1, y1]) {
  const dx = Math.abs(x1 - x);
  const dy = -Math.abs(y1 - y);
  const sx = x < x1 ? 1 : -1;
  const sy = y < y1 ? 1 : -1;
  let err = dx + dy;
  const out = [[x, y]];
  while (x !== x1 || y !== y1) {
    const e2 = 2 * err;
    if (e2 >= dy) {
      err += dy;
      x += sx;
    }
    if (e2 <= dx) {
      err += dx;
      y += sy;
    }
    out.push([x, y]);
  }
  return out;
}

function blockerOf(zone, openCells) {
  const open = new Set(openCells.map(([x, y]) => `${x},${y}`));
  return ([x, y]) => {
    const tile = tileAt(zone, x, y);
    if (tile === "door") return !open.has(`${x},${y}`);
    return BLOCKS.has(tile);
  };
}

export function sightOf(zone, eye, r, openCells = []) {
  const W = zone.width;
  const H = zone.height;
  const blocks = blockerOf(zone, openCells);
  const bits = new Uint8Array(W * H);
  const reach = Math.ceil(r);
  for (let y = Math.max(0, eye[1] - reach); y <= Math.min(H - 1, eye[1] + reach); y++) {
    for (let x = Math.max(0, eye[0] - reach); x <= Math.min(W - 1, eye[0] + reach); x++) {
      if (Math.hypot(x - eye[0], y - eye[1]) > r + 0.01) continue;
      const between = line(eye, [x, y]).slice(1, -1);
      if (!between.some(blocks)) bits[y * W + x] = 1;
    }
  }
  return bits;
}

export function fogOf(zone, eye, r, { known = false, open = [] } = {}) {
  const seen = hexOf(sightOf(zone, eye, r, open));
  if (!known) return { seen, known: seen };
  return { seen, known: hexOf(new Uint8Array(zone.width * zone.height).fill(1)) };
}
