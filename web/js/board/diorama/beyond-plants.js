// The plants past a map's edge, so the world does not stop there. Pure: no three.js, no DOM.
// The squares past the edge are the map's own squares mirrored (as the ground's painting is, ground.js), run through
// the zone's own scatter (scatter.js): the wood goes on as the wood, the road stays open. Further out the open grass
// grows into wood, so the land past the edge reads as more of the world; the ground and the cards fade into the haze
// there (fog.js). The wood on the camera's side of the board steps out of its way (cutouts.js, awayFrom); the ground
// there melts into the haze sooner (fog.js edgeEye).
//
//   REACH                                     squares past each edge that get plants
//   mirrorOf(i, n) -> the square on the map that square i past the edge shows (as MirroredRepeatWrapping)
//   plantsBeyond(map, props, pieces) -> [{piece, x, z, up, tall, mirror, hue, cell, beyond: true, out: [dx, dy]}]
//                                       as scatter.js cutoutsOf, only past the edge, only plants; out: the edge it
//                                       stands past (-1, 0 or 1 each way: both at a corner)
//   awayFrom(out, yaw) -> 0 to 1        how much of a plant past that edge stands: 0 where the edge faces the camera
//                                       (it would hide the board), 1 where the camera looks toward it or along it;
//                                       yaw: the camera's (cutouts.js face: the camera stands toward sin, cos of it)

import { cutoutsOf } from "./scatter.js";
import { isPlant } from "./solids.js";
import { tileAt } from "./tiles.js";

export const REACH = 10;
const WAYS = new Set([
  "dirt",
  "water-shallow",
  "water-deep",
  "bridge",
  "floor-stone",
  "cave-wall",
  "cave-floor",
]);
const WOOD = "tree";
const TENDED = /^hedge-/; // a clipped hedge is a garden's, not the wild wood's
const THICK = 3; // squares past the edge over which open ground grows into wood
const FACING = [0.25, 0.55]; // how squarely an edge faces the camera, from where its wood starts to step aside to gone

export function mirrorOf(i, n) {
  if (i < 0) return Math.min(n - 1, -1 - i);
  if (i >= n) return Math.max(0, 2 * n - 1 - i);
  return i;
}

// A number from 0 up to 1 for a square, the same on every load.
function hashOf(x, y) {
  const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453;
  return s - Math.floor(s);
}

// The tile a square past the edge shows: a way (road, water, rock) as the mirrored square; anything else wood,
// more often the further out, else the mirrored plant tile, else bare grass.
function tileBeyond(map, plantTiles, x, y) {
  const tile = tileAt(map, mirrorOf(x, map.width), mirrorOf(y, map.height));
  if (WAYS.has(tile)) return tile;
  const past = Math.max(-x, -y, x - map.width + 1, y - map.height + 1);
  if (plantTiles.has(WOOD) && hashOf(x, y) < (past - 1) / THICK) return WOOD;
  return plantTiles.has(tile) ? tile : "grass";
}

// The map grown by REACH on every side, its legend one character a tile name.
function grown(map, plantTiles) {
  const names = [];
  const rows = [];
  for (let y = -REACH; y < map.height + REACH; y++) {
    let row = "";
    for (let x = -REACH; x < map.width + REACH; x++) {
      const tile = tileBeyond(map, plantTiles, x, y);
      if (!names.includes(tile)) names.push(tile);
      row += String.fromCharCode(48 + names.indexOf(tile));
    }
    rows.push(row);
  }
  const legend = Object.fromEntries(names.map((name, i) => [String.fromCharCode(48 + i), name]));
  return { width: map.width + 2 * REACH, height: map.height + 2 * REACH, rows, legend };
}

const sideOf = (v, n) => (v < 0 ? -1 : v >= n ? 1 : 0);

export function awayFrom([dx, dy], yaw) {
  const length = Math.hypot(dx, dy);
  if (!length) return 1;
  const facing = (dx * Math.sin(yaw) + dy * Math.cos(yaw)) / length;
  const [low, high] = FACING;
  const k = Math.min(1, Math.max(0, (facing - low) / (high - low)));
  return 1 - k * k * (3 - 2 * k);
}

export function plantsBeyond(map, props, pieces) {
  const plantTiles = new Set(Object.keys(props.props || {}));
  const big = grown(map, plantTiles);
  const only = { props: props.props, at: {}, items: [], areas: [], sprinkle: [], clear: [] };
  const inside = ([x, y]) => x >= 0 && y >= 0 && x < map.width && y < map.height;
  return cutoutsOf(big, only, pieces)
    .map((item) => ({
      ...item,
      x: item.x - REACH,
      z: item.z - REACH,
      cell: [item.cell[0] - REACH, item.cell[1] - REACH],
      beyond: true, // scenery only: the pointer goes through it (cutouts.js)
      out: [sideOf(item.cell[0] - REACH, map.width), sideOf(item.cell[1] - REACH, map.height)],
    }))
    .filter((item) => !inside(item.cell) && isPlant(pieces[item.piece]) && !TENDED.test(item.piece));
}
