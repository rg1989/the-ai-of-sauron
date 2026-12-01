// Which 3D model stands on which square: the things a map's tiles stand for (a barrel, a crate, a bookcase, a long
// table). Pure: no three.js, no DOM. A map's "diorama.tiles3d" says what each tile shows:
//
//   "tiles3d": {
//     "barrel": [{"model": "props/Barrel.gltf"}, {"model": "props/Barrel_Apples.gltf"}],
//     "bookshelf": [{"model": "props/Bookcase_2.gltf", "scale": 0.55, "face": "open"}],
//     "table": {"run": {"model": "props/Table_Large.gltf", "long": 2.85, "deep": 0.7, "max": 4, "height": 0.81,
//                       "top": [{"model": "props/Mug.gltf"}, {"model": "props/Table_Plate.gltf"}]}}
//   }
//
// A list: each square of the tile gets one of its models. In place of "model" a choice may name a "set"
// (web/kit/sets/<id>.json): a bookcase with its books.
//   scale   the model's size (default 1)
//   bright  how much lighter it is than the model (default 1: as it is)
//   tint    "#rrggbb": multiplies the model's own colours (a choice, a run or a thing on a run); the plan carries it
//           as `dye` (set-melt.js), on that piece's own material
//   spin    how far it may be turned either way, in degrees (default: any way)
//   face    "open": it stands against what is behind it and faces the open squares beside it (a bookcase
//           against a wall faces the room); "wall": as "open", then set flush with the nearest wall run's inner
//           face (against.js, plan.js)
// A "run": squares of the tile in a row share one long model (a table of 4 squares, a bench), laid along the row.
//   long    the model's length in metres; deep: its size across (default 1); max: the most squares one model spans
//   lies    "z" when the model's length runs along its z (a bed); default: along its x (a table, a bench)
//   height  the height of its top in metres, as the model is (before deep); top: small models, one of them on the
//           table over each square, standing on its top
//
//   tileModels(map, tiles3d, skip, metre) -> [{model | set, at: [x, z], turn, scale, stretch, up, cell: [x, y]}]
//   setsNamed(tiles3d) -> the ids of the sets the choices name
//   towardOpen(map, x, y) -> the way from a square to the open squares round it, in degrees (0: south, 90: east),
//     or null when none is open
//     skip: a Set of "x,y" where nothing may stand; metre: squares to a metre of a model (set-pieces.js METRE)
//     stretch: the model's size along its own length (1: as it is); up: how high it stands, in squares
// The random numbers are seeded by the square, so a scene is the same on every load.

import { tileAt } from "./tiles.js";
import { seeded } from "./scatter.js";

const JITTER = 0.12; // how far a model may stand from the middle of its square
const TOP_ALONG = 0.22; // how far a thing on a table may stand from the middle of its square, along the table
const TOP_ACROSS = 0.05; // and across it: never past the table's edge
const OPEN = /^(floor|carpet|grass|dirt|door|stairs|bridge)/; // tiles a figure can stand on

function randomAt(x, y, salt) {
  const random = seeded(x * 15485863 + y * 32452843 + salt);
  random(); // the first number of a seed is close to the seed: skip it
  return random;
}

// The way from a square to the open squares round it, in degrees (0: south, 90: east), or null: none is open.
export function towardOpen(map, x, y) {
  let dx = 0;
  let dz = 0;
  for (const [ox, oz] of [
    [0, 1],
    [1, 0],
    [0, -1],
    [-1, 0],
    [1, 1],
    [1, -1],
    [-1, 1],
    [-1, -1],
  ]) {
    const tile = tileAt(map, x + ox, y + oz);
    if (!tile || !OPEN.test(tile)) continue;
    const weight = ox && oz ? 0.5 : 1; // a square at a corner counts half
    dx += ox * weight;
    dz += oz * weight;
  }
  if (!dx && !dz) return null;
  return (Math.atan2(dx, dz) * 180) / Math.PI;
}

function onSquare(map, choices, x, y) {
  const random = randomAt(x, y, 11);
  const choice = choices[Math.floor(random() * choices.length)];
  const facing = choice.face === "open" || choice.face === "wall" ? towardOpen(map, x, y) : null;
  const still = facing !== null;
  const spin = choice.spin ?? 180;
  return {
    model: choice.model,
    set: choice.set,
    at: [
      x + 0.5 + (still ? 0 : (random() * 2 - 1) * JITTER),
      y + 0.5 + (still ? 0 : (random() * 2 - 1) * JITTER),
    ],
    turn: still ? facing : (random() * 2 - 1) * spin,
    scale: choice.scale ?? 1,
    bright: choice.bright ?? 1,
    stretch: 1,
    up: 0,
    cell: [x, y],
    ...(choice.face === "wall" ? { face: "wall" } : {}),
    ...dyeOf(choice),
  };
}

const dyeOf = (spec) => (spec.tint ? { dye: spec.tint } : {});

// The squares of a tile, row by row, cut into runs of up to `max` squares. A run lies the way its whole line of
// squares lies (a fence down a column stays upright to its last post), so the line is measured on every square of
// the tile, and the run is cut from the squares still free.
function runsOf(map, tile, skip, max) {
  const all = new Set();
  for (let y = 0; y < map.height; y++) {
    for (let x = 0; x < map.width; x++) {
      if (tileAt(map, x, y) === tile && !skip.has(`${x},${y}`)) all.add(`${x},${y}`);
    }
  }
  const free = new Set(all);
  const reach = (cells, x, y, dx, dy) => {
    let n = 1;
    while (cells.has(`${x + n * dx},${y + n * dy}`)) n++;
    return n;
  };
  const line = (x, y, dx, dy) => reach(all, x, y, dx, dy) + reach(all, x, y, -dx, -dy) - 1;
  const runs = [];
  for (let y = 0; y < map.height; y++) {
    for (let x = 0; x < map.width; x++) {
      if (!free.has(`${x},${y}`)) continue;
      const across = line(x, y, 1, 0) >= line(x, y, 0, 1);
      const n = Math.min(max, across ? reach(free, x, y, 1, 0) : reach(free, x, y, 0, 1));
      const cells = Array.from({ length: n }, (_, i) => (across ? [x + i, y] : [x, y + i]));
      cells.forEach(([cx, cy]) => free.delete(`${cx},${cy}`));
      runs.push({ cells, across });
    }
  }
  return runs;
}

function onRun(run, spec, metre) {
  const { cells, across } = run;
  const [x0, y0] = cells[0];
  const [x1, y1] = cells[cells.length - 1];
  const out = [
    {
      model: spec.model,
      at: [(x0 + x1 + 1) / 2, (y0 + y1 + 1) / 2],
      turn: across === (spec.lies !== "z") ? 0 : 90, // a model that lies along z is turned the other way
      lies: spec.lies,
      scale: spec.deep ?? 1,
      stretch: cells.length / (spec.long * metre * (spec.deep ?? 1)),
      up: 0,
      cell: cells[0],
      ...dyeOf(spec),
    },
  ];
  if (!spec.top?.length) return out;
  const top = spec.height * (spec.deep ?? 1) * metre; // the table is made `deep` times its size, its top too
  for (const [x, y] of cells) {
    const random = randomAt(x, y, 29);
    const choice = spec.top[Math.floor(random() * spec.top.length)];
    const along = (random() * 2 - 1) * TOP_ALONG;
    const side = (random() * 2 - 1) * TOP_ACROSS;
    out.push({
      model: choice.model,
      at: across ? [x + 0.5 + along, y + 0.5 + side] : [x + 0.5 + side, y + 0.5 + along],
      turn: random() * 360,
      scale: choice.scale ?? 1,
      stretch: 1,
      up: top,
      cell: [x, y],
      ...dyeOf(choice),
    });
  }
  return out;
}

export function setsNamed(tiles3d) {
  const lists = Object.values(tiles3d).filter(Array.isArray);
  return [...new Set(lists.flatMap((choices) => choices.map((choice) => choice.set).filter(Boolean)))];
}

export function tileModels(map, tiles3d, skip = new Set(), metre = 1) {
  const out = [];
  const lists = Object.entries(tiles3d).filter(([, spec]) => Array.isArray(spec) && spec.length);
  const byTile = new Map(lists);
  for (let y = 0; y < map.height; y++) {
    for (let x = 0; x < map.width; x++) {
      const choices = byTile.get(tileAt(map, x, y));
      if (choices && !skip.has(`${x},${y}`)) out.push(onSquare(map, choices, x, y));
    }
  }
  for (const [tile, spec] of Object.entries(tiles3d)) {
    if (!spec.run) continue;
    for (const run of runsOf(map, tile, skip, spec.run.max ?? 4)) out.push(...onRun(run, spec.run, metre));
  }
  return out;
}
