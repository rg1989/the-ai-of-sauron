// Where a critter kind may be (docs/decisions.md section 7): the squares of its `on` tiles, never inside a building
// box (diorama.buildings[].box) or on a square a set piece blocks (the snapshot's map.blocked). It rests only on
// squares beside one of its `near` tiles when it names them (a rat by a wall, a frog by the water); it may cross
// any square of its `on` tiles on the way. The same rule as game/content/critters.py ground_of. Pure.
//
//   groundOf(zone, entry, blocked = []) -> ground
//     zone: the zone file ({width, height, rows, legend, diorama: {buildings}}); entry: the catalogue's kind
//     ground.homes: [[x, y]]        the squares it may rest on, row by row
//     ground.rests(x, y) -> bool    a square it may rest on
//     ground.crosses(x, y) -> bool  a square it may run or hop over
//     ground.clear(from, to) -> bool   every square along the straight line between two points ([x, z] in
//                                   squares) may be crossed

const AROUND = [
  [-1, -1],
  [0, -1],
  [1, -1],
  [-1, 0],
  [1, 0],
  [-1, 1],
  [0, 1],
  [1, 1],
];
const STEP = 0.05; // squares between the points a line is tried at (no corner of a wall cut)

function tileOf(zone, x, y) {
  if (x < 0 || y < 0 || x >= zone.width || y >= zone.height) return null;
  return zone.legend[zone.rows[y][x]] ?? null;
}

function boxesOf(zone) {
  return (zone.diorama?.buildings || []).filter((b) => b.box).map((b) => b.box);
}

function inBox(boxes, x, y) {
  return boxes.some(([bx, by, bw, bh]) => x >= bx && y >= by && x < bx + bw && y < by + bh);
}

function beside(zone, x, y, near) {
  return AROUND.some(([dx, dy]) => near.has(tileOf(zone, x + dx, y + dy)));
}

export function groundOf(zone, entry, blocked = []) {
  const on = new Set(entry.on || []);
  const near = new Set(entry.near || []);
  const boxes = boxesOf(zone);
  const shut = new Set(blocked.map(([x, y]) => `${x},${y}`));
  const crosses = (x, y) => on.has(tileOf(zone, x, y)) && !inBox(boxes, x, y) && !shut.has(`${x},${y}`);
  const rests = (x, y) => crosses(x, y) && (near.size === 0 || beside(zone, x, y, near));
  const homes = [];
  for (let y = 0; y < zone.height; y++) {
    for (let x = 0; x < zone.width; x++) if (rests(x, y)) homes.push([x, y]);
  }
  return { homes, rests, crosses, clear: (from, to) => clearLine(crosses, from, to) };
}

function clearLine(crosses, [x0, z0], [x1, z1]) {
  const steps = Math.max(1, Math.ceil(Math.hypot(x1 - x0, z1 - z0) / STEP));
  for (let i = 0; i <= steps; i++) {
    const x = x0 + ((x1 - x0) * i) / steps;
    const z = z0 + ((z1 - z0) * i) / steps;
    if (!crosses(Math.floor(x), Math.floor(z))) return false;
  }
  return true;
}
