// The masses of a map that are not buildings: rock that rises from the ground (cave walls, a cliff) and ground
// that falls away (open sky round a peak, a chasm). Pure: no three.js, no DOM.
//
//   cellsOf(map, tiles)    -> [[x, y]]: the squares of these tile kinds, row by row
//   edgesOf(map, tiles, {rim}) -> [{x, y, side, to: [x, y]}]: every side of such a square that looks at a square
//                             of another kind inside the map; to: that other square. rim: also every side at the
//                             edge of the map, with to: the square itself (so rock there is not a lid in the air)
//   maskBytes(map, tiles)  -> 4 bytes per square, row by row from the north; byte 0 is 255 on such a square
//   panels(edges, {from, to, period, inward}) -> {positions, uvs, normals, index}: one upright quad per edge, 4
//                             corners each (2 at height `from`, then 2 at height `to`). It faces out of its square,
//                             or into it with `inward` (the side of a drop). Its painting repeats every `period`
//                             squares and runs on from one quad to the next.
//   lids(cells, tall, W, H) -> {positions, uvs, index}: a flat top over each square at height `tall`; its uv is
//                             its place on the ground painting of a map of W by H squares

import { tileAt } from "./tiles.js";

const SIDES = [
  { side: "north", dx: 0, dy: -1 },
  { side: "south", dx: 0, dy: 1 },
  { side: "west", dx: -1, dy: 0 },
  { side: "east", dx: 1, dy: 0 },
];

export function cellsOf(map, tiles) {
  const cells = [];
  for (let y = 0; y < map.height; y++) {
    for (let x = 0; x < map.width; x++) {
      if (tiles.includes(tileAt(map, x, y))) cells.push([x, y]);
    }
  }
  return cells;
}

export function edgesOf(map, tiles, { rim = false } = {}) {
  const edges = [];
  for (const [x, y] of cellsOf(map, tiles)) {
    for (const { side, dx, dy } of SIDES) {
      const other = tileAt(map, x + dx, y + dy);
      if (other === null && rim) edges.push({ x, y, side, to: [x, y] });
      if (other === null || tiles.includes(other)) continue; // the edge of the map, or more of the same
      edges.push({ x, y, side, to: [x + dx, y + dy] });
    }
  }
  return edges;
}

export function maskBytes(map, tiles) {
  const bytes = new Uint8Array(map.width * map.height * 4);
  for (const [x, y] of cellsOf(map, tiles)) bytes[(y * map.width + x) * 4] = 255;
  for (let i = 3; i < bytes.length; i += 4) bytes[i] = 255;
  return bytes;
}

// The two ends of an edge on the ground as someone before its outside sees them: [left, right], [x, z] each, the
// outward direction [x, z], and how far along the painting the left end is.
function ends({ x, y, side }) {
  if (side === "south") return { left: [x, y + 1], right: [x + 1, y + 1], out: [0, 1], along: x };
  if (side === "north") return { left: [x + 1, y], right: [x, y], out: [0, -1], along: -(x + 1) };
  if (side === "east") return { left: [x + 1, y + 1], right: [x + 1, y], out: [1, 0], along: -(y + 1) };
  return { left: [x, y], right: [x, y + 1], out: [-1, 0], along: y };
}

export function panels(edges, { from, to, period, inward = false }) {
  const positions = [];
  const uvs = [];
  const normals = [];
  const index = [];
  edges.forEach((edge, i) => {
    const e = ends(edge);
    const left = inward ? e.right : e.left;
    const right = inward ? e.left : e.right;
    const face = inward ? -1 : 1;
    const u = (inward ? -e.along - 1 : e.along) / period;
    positions.push(left[0], from, left[1], right[0], from, right[1]);
    positions.push(right[0], to, right[1], left[0], to, left[1]);
    uvs.push(u, 0, u + 1 / period, 0, u + 1 / period, 1, u, 1);
    const out = [e.out[0] * face || 0, e.out[1] * face || 0]; // || 0: never -0
    for (let corner = 0; corner < 4; corner++) normals.push(out[0], 0, out[1]);
    index.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3);
  });
  return { positions, uvs, normals, index };
}

export function lids(cells, tall, W, H) {
  const positions = [];
  const uvs = [];
  const index = [];
  cells.forEach(([x, y], i) => {
    positions.push(x, tall, y, x, tall, y + 1, x + 1, tall, y + 1, x + 1, tall, y);
    uvs.push(x / W, y / H, x / W, (y + 1) / H, (x + 1) / W, (y + 1) / H, (x + 1) / W, y / H);
    index.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3);
  });
  return { positions, uvs, index };
}
