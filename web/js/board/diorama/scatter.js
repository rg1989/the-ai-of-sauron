// The cut-outs of a map: which kit piece stands on which square, where in it, how tall, mirrored or not. Pure.
// The random numbers are seeded by the square, so a scene is the same on every load and a new tree elsewhere moves
// nothing.
//
//   cutoutsOf(map, props, pieces, upAt) -> [{piece, x, z, up, tall, mirror, hue, cell: [x, y]}]
//     hue: [r, g, b], a slight tint of a scattered cut-out (a little darker or lighter, warmer or cooler), so two
//     of one piece do not look copied; a hand-placed item has none
//     props:  kit.js propsOf(block, index): {props: {tile: [piece ids]}, at: {cell: piece id}, items: [{piece, at}],
//             areas: [{box: [x, y, width, height], props}], sprinkle: [{tile, pieces, one_in, touching, box, salt}],
//             clear: [[x, y]] (optional: the squares under a 3D set piece, where nothing is scattered)}
//             An area's props win over the map's inside its box (giant mushrooms at the rim of a wood).
//             A sprinkle rule gives one square in `one_in` of a tile kind a piece of its own, where nothing else
//             stands (a crystal on the rim of the rock, a toadstool in the grass); touching: only on squares with
//             one of these tile kinds beside them; box: only inside it.
//             In "at", the id "none" shows nothing on that square.
//     pieces: the index's pieces: {id: {tall, vary, jitter, covers}}
//       covers: [wide, deep] in squares, for a piece bigger than one square (a market stall). Squares side by
//       side that hold it share one: it is drawn once for the block and stands in the middle of it. An item
//       the map places by hand clears the squares under its footprint: nothing is scattered there.
//     upAt(x, y): how high the ground of a square is (the top of rock), for what stands on it; default 0
//   cellName(x, y) -> "C4", "AB12" (as battle/cells.js cellName)
//   seeded(seed)   -> a function that gives the next number from 0 up to 1
//   hueOf(random)  -> a slight tint [r, g, b] from a seeded random function

import { tileAt } from "./tiles.js";

const VARY = 0.1; // a piece that does not say: from 90% to 110% of its height
const JITTER = 0.15; // a piece that does not say: this far from the middle of its square
const DARK = 0.9; // the tint of a scattered cut-out: from this bright ...
const LIGHT = 1.02; // ... to this bright
const WARM = 0.04; // ... and this much warmer or cooler

export function cellName(x, y) {
  let n = x + 1;
  let letters = "";
  while (n > 0) {
    const rest = (n - 1) % 26;
    letters = String.fromCharCode(65 + rest) + letters;
    n = Math.floor((n - 1) / 26);
  }
  return `${letters}${y + 1}`;
}

export function seeded(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

const SIDES = [
  [0, -1],
  [0, 1],
  [-1, 0],
  [1, 0],
];

function inBox([bx, by, bw, bh], x, y) {
  return x >= bx && y >= by && x < bx + bw && y < by + bh;
}

// A number from 0 up to 1 for a square and a salt. Unlike seeded(), squares side by side get unlike numbers.
export function hashed(x, y, salt) {
  let h = (x * 374761393 + y * 668265263 + salt * 2246822519) >>> 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h = (h ^ (h >>> 16)) >>> 0;
  return h / 4294967296;
}

function standing(id, info, x, y) {
  const random = seeded(x * 7919 + y * 104729 + 17);
  random(); // the first number of a seed is close to the seed: skip it
  const vary = info.vary ?? VARY;
  const jitter = info.jitter ?? JITTER;
  return {
    piece: id,
    x: x + 0.5 + (random() * 2 - 1) * jitter,
    z: y + 0.5 + (random() * 2 - 1) * jitter,
    tall: info.tall * (1 - vary + 2 * vary * random()),
    mirror: jitter > 0 && random() < 0.5,
    hue: hueOf(random),
    cell: [x, y],
  };
}

// A slight tint: [r, g, b] near 1, drawn after the place, the height and the flip so those stay as they were.
export function hueOf(random) {
  const bright = DARK + (LIGHT - DARK) * random();
  const warm = (random() * 2 - 1) * WARM;
  return [bright * (1 + warm), bright, bright * (1 - warm)];
}

function pieceFor(map, props, x, y) {
  const own = props.at[cellName(x, y)];
  if (own) return own;
  const tile = tileAt(map, x, y);
  const area = (props.areas || []).find((a) => a.props[tile] && inBox(a.box, x, y));
  const choices = area ? area.props[tile] : props.props[tile];
  if (!choices) return sprinkled(map, props, tile, x, y);
  return choices[Math.floor(hashed(x, y, 0) * choices.length)]; // hashed: no rows of oak, oak, apple
}

function sprinkled(map, props, tile, x, y) {
  for (const rule of props.sprinkle || []) {
    if (rule.tile !== tile) continue;
    if (rule.box && !inBox(rule.box, x, y)) continue;
    const beside = (kinds) => SIDES.some(([dx, dy]) => kinds.includes(tileAt(map, x + dx, y + dy)));
    if (rule.touching && !beside(rule.touching)) continue;
    if (hashed(x, y, rule.salt * 2 + 1) * rule.one_in >= 1) continue;
    return rule.pieces[Math.floor(hashed(x, y, rule.salt * 2 + 2) * rule.pieces.length)];
  }
  return null;
}

// The squares one piece that "covers" more than one stands on: from this square, as many to the right as hold
// the same piece and are free, and as many rows down as hold it all the way across. -> [wide, deep]
function blockAt(map, props, id, covers, x, y, taken) {
  const holds = (cx, cy) =>
    cx < map.width && cy < map.height && !taken.has(`${cx},${cy}`) && pieceFor(map, props, cx, cy) === id;
  let wide = 1;
  while (wide < covers[0] && holds(x + wide, y)) wide++;
  const across = (cy) => Array.from({ length: wide }, (_, i) => x + i).every((cx) => holds(cx, cy));
  let deep = 1;
  while (deep < covers[1] && across(y + deep)) deep++;
  return [wide, deep];
}

function take(taken, x, y, wide, deep) {
  for (let cy = y; cy < y + deep; cy++) {
    for (let cx = x; cx < x + wide; cx++) taken.add(`${cx},${cy}`);
  }
}

// The squares under an item the map places by hand: those a third or more under its footprint ("covers", round
// the point where it stands). Nothing is scattered on them: a stall stands alone on its platform.
const UNDER = 1 / 3;

function takeUnder(taken, item, covers) {
  const shared = (low, high, cell) => Math.min(high, cell + 1) - Math.max(low, cell);
  const [x0, x1] = [item.at[0] - covers[0] / 2, item.at[0] + covers[0] / 2];
  const [z0, z1] = [item.at[1] - covers[1] / 2, item.at[1] + covers[1] / 2];
  for (let cy = Math.floor(z0); cy < z1; cy++) {
    for (let cx = Math.floor(x0); cx < x1; cx++) {
      if (shared(x0, x1, cx) >= UNDER && shared(z0, z1, cy) >= UNDER) taken.add(`${cx},${cy}`);
    }
  }
}

// A hand-placed item as a cut-out: where the block says, at its own height, never mirrored.
function placedItem(item, info, upAt) {
  const cell = [Math.floor(item.at[0]), Math.floor(item.at[1])];
  return {
    piece: item.piece,
    x: item.at[0],
    z: item.at[1],
    up: item.up ?? upAt(cell[0], cell[1]),
    tall: item.tall ?? info.tall,
    mirror: false,
    cell,
  };
}

// The cut-out a square shows, or null: none, a piece the kit does not know, or a square taken already.
function scattered(map, props, pieces, upAt, taken, x, y) {
  const id = pieceFor(map, props, x, y);
  if (!id || !pieces[id] || taken.has(`${x},${y}`)) return null;
  const item = { ...standing(id, pieces[id], x, y), up: upAt(x, y) };
  if (pieces[id].covers) {
    const [wide, deep] = blockAt(map, props, id, pieces[id].covers, x, y, taken);
    take(taken, x, y, wide, deep);
    item.x += (wide - 1) / 2;
    item.z += (deep - 1) / 2;
  }
  return item;
}

// The squares no scattered piece may take: those under the hand-placed items and under the 3D set pieces.
function takenFirst(props, pieces) {
  const taken = new Set();
  for (const item of props.items) {
    const covers = item.covers || pieces[item.piece]?.covers;
    if (covers) takeUnder(taken, item, covers);
  }
  for (const [x, y] of props.clear || []) taken.add(`${x},${y}`);
  return taken;
}

export function cutoutsOf(map, props, pieces, upAt = () => 0) {
  const taken = takenFirst(props, pieces); // and then the squares under a piece already drawn
  const out = [];
  for (let y = 0; y < map.height; y++) {
    for (let x = 0; x < map.width; x++) {
      const item = scattered(map, props, pieces, upAt, taken, x, y);
      if (item) out.push(item);
    }
  }
  for (const item of props.items) {
    if (pieces[item.piece]) out.push(placedItem(item, pieces[item.piece], upAt));
  }
  return out;
}
