// The trim of a diorama: the small things of house and street that make a village look lived in. Pure: no three.js,
// no DOM. Only a house whose recipe is dressed ("dress": true) gets trim, and nothing stands where a figure may
// stand or before a door. The numbers are seeded by the square, so the trim is the same on every load.
//
// Against a house's walls (each piece belongs to a wall or window square and stands just outside its wall):
//   a sign beside the first door of a house whose recipe names one ("sign"), out past the eaves;
//   a planter under a window, where the ground outside is open;
//   a thing leant on a blank wall (a wood pile, a cart, a ladder), with a free square between two of them.
// A fence, a gate or a yard piece (a trough, a haystack) is not trim: it stands on a square of its own, which the
// map gives it in "at", on a tile that blocks the way but not the eye (a railing, a crate). Trim once put them on tree
// squares, which the rules take for trees, so a hero could not see over a garden fence.
// Each piece says the way out of its wall (face): what is not a plant stands there as a 3D model with its back to the
// wall (solids.js).
//
//   trimOf(map, plans, lists, pieces, odds = ODDS) -> [cut-outs as scatter.js, with face: degrees, 0 south, 90 east]
//     plans:  [{building, recipe}]  building: buildings.js; recipe: kit.js recipeOf
//     lists:  kit.js propsOf(block, index).trim: {planter, lean}, the piece ids the kit has
//     pieces: the index's pieces: {id: {tall, vary}}
//     odds:   how likely each kind is where it may stand: {planter, lean}

import { tileAt } from "./tiles.js";
import { dress } from "./buildings.js";
import { hueOf, seeded } from "./scatter.js";
import { THICK } from "./wall-graph.js";

export const ODDS = { planter: 0.55, lean: 0.16 };
const OPEN = new Set(["grass", "dirt", "floor-stone", "floor-wood", "sand"]); // ground a figure walks on outside
const OUT = 0.14; // squares a piece stands out from its wall's outer face
const OUT_SIGN = 0.45; // a sign stands out past the eaves
const FACE_IN = 0.5 - THICK / 2; // a wall stands on the middle of its squares: its face is this far in from their edge
const STEP = {
  north: [0, -1],
  south: [0, 1],
  west: [-1, 0],
  east: [1, 0],
};
const FACE = { south: 0, east: 90, north: 180, west: -90 }; // the way out of a wall, in degrees
const key = (x, y) => `${x},${y}`;

function pick(list, random) {
  return list[Math.floor(random() * list.length)];
}

// The square `at` squares along a wall, and the point `along` squares along it, `out` squares outside it.
function squareOf(wall, at) {
  const across = wall.side === "north" || wall.side === "south";
  return across ? [wall.x + at, wall.y] : [wall.x, wall.y + at];
}

function pointOf(wall, along, fromFace) {
  const out = fromFace - FACE_IN;
  if (wall.side === "north") return [wall.x + along, wall.y - out];
  if (wall.side === "south") return [wall.x + along, wall.y + 1 + out];
  if (wall.side === "west") return [wall.x - out, wall.y + along];
  return [wall.x + 1 + out, wall.y + along];
}

function standing(id, info, point, cell, random) {
  const vary = info.vary ?? 0;
  return {
    piece: id,
    x: point[0],
    z: point[1],
    tall: info.tall * (1 - vary + 2 * vary * random()),
    mirror: random() < 0.5,
    hue: hueOf(random),
    cell,
  };
}

// What the trim of one house shares: the items so far, the squares they hold, and the tests of a square.
function trimmer(map, pieces, owned) {
  const items = [];
  const used = new Set(); // the squares that hold trim
  const crowded = ([x, y]) =>
    [key(x, y), key(x - 1, y), key(x + 1, y), key(x, y - 1), key(x, y + 1)].some((k) => used.has(k));
  const openOutside = (wall, at) => {
    const [x, y] = squareOf(wall, at);
    const [dx, dy] = STEP[wall.side];
    const outside = [x + dx, y + dy];
    return OPEN.has(tileAt(map, ...outside)) && !owned.has(key(...outside));
  };
  const plainWall = (wall, at) => tileAt(map, ...squareOf(wall, at)) === "wall";
  const put = (id, wall, along, out, random) => {
    const at = Math.min(wall.length - 1, Math.max(0, Math.floor(along)));
    const cell = squareOf(wall, at);
    used.add(key(...cell));
    items.push({
      ...standing(id, pieces[id], pointOf(wall, along, out), cell, random),
      face: FACE[wall.side],
      trim: true, // on its wall square: it hides while that wall is sunk (against.js tagOnWall)
    });
  };
  return { items, used, crowded, openOutside, plainWall, put };
}

const randomFor = ([x, y], salt) => seeded(x * 3571 + y * 6007 + salt);

// The sign: beside the first door that has a plain wall square with open ground before it.
function signTrim(t, building, sign) {
  for (const wall of building.walls) {
    for (const door of wall.openings.filter((o) => o.kind === "door")) {
      const fits = (at) => at >= 0 && at < wall.length && t.plainWall(wall, at) && t.openOutside(wall, at);
      const beside = [door.at + door.wide, door.at - 1].find(fits);
      if (beside === undefined) continue;
      t.put(sign, wall, beside + 0.5, OUT_SIGN, randomFor(squareOf(wall, beside), 1));
      return;
    }
  }
}

// A planter under a window, where the ground outside is open.
function planterTrim(t, building, planters, odds) {
  for (const wall of building.walls) {
    const windows = [...wall.openings, ...dress(wall)].filter((o) => o.kind === "window");
    for (const window of windows) {
      const along = window.at + window.wide / 2;
      const at = Math.floor(along);
      const random = randomFor(squareOf(wall, at), 2);
      random();
      if (!t.openOutside(wall, at) || t.crowded(squareOf(wall, at))) continue;
      if (random() < odds.planter) t.put(pick(planters, random), wall, along, OUT, random);
    }
  }
}

// A thing leant on a blank wall, never beside a door.
function leanTrim(t, building, leans, odds) {
  for (const wall of building.walls) {
    const doors = wall.openings.filter((o) => o.kind === "door");
    const byDoor = (at) => doors.some((door) => at >= door.at - 1 && at <= door.at + door.wide);
    for (let at = 0; at < wall.length; at++) {
      const square = squareOf(wall, at);
      if (!t.plainWall(wall, at) || !t.openOutside(wall, at) || t.crowded(square) || byDoor(at)) continue;
      const random = randomFor(square, 3);
      random();
      if (random() < odds.lean) t.put(pick(leans, random), wall, at + 0.5, OUT, random);
    }
  }
}

// The trim of one house against its walls.
function wallTrim(map, building, recipe, lists, pieces, odds, owned) {
  const t = trimmer(map, pieces, owned);
  if (recipe.sign && pieces[recipe.sign]) signTrim(t, building, recipe.sign);
  const planters = (lists.planter || []).filter((id) => pieces[id]);
  const leans = (lists.lean || []).filter((id) => pieces[id]);
  if (planters.length) planterTrim(t, building, planters, odds);
  if (leans.length) leanTrim(t, building, leans, odds);
  return t.items;
}

export function trimOf(map, plans, lists, pieces, odds = ODDS) {
  const owned = new Set();
  for (const { building } of plans) building.has.forEach((k) => owned.add(k));
  const items = [];
  for (const { building, recipe } of plans) {
    if (!recipe?.walls || !recipe.dress) continue;
    items.push(...wallTrim(map, building, recipe, lists, pieces, odds, owned));
  }
  return items;
}
