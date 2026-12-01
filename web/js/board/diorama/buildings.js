// The buildings of a map, read from its squares. Pure: no three.js, no DOM.
//
// A shell square is a wall, door or window tile. A building the map names ("diorama.buildings": [{id, recipe,
// box: [x, y, width, height], room: [[x, y, width, height]]}]) takes the shell squares inside its box. Every other
// patch of shell squares that touch (also by a corner) is a building of its own. A building's room is the squares
// it encloses plus the squares of its named room. Its footprint is its shell and its room.
// A wall stands on every outer side of a shell square; sides in one line are one wall. A side between a room
// square and the outside is open (the front of a tent).
// These outer walls place the trim (trim.js) and the dressed windows; the walls the board shows stand on the
// middles of the shell squares (wall-graph.js).
//
//   buildingsOf(map) -> [{id, recipe, box: {x0, y0, x1, y1}, cells, has, shell, room, rooms, rect, walls}]
//   wall: {side, x, y, length, openings: [{kind, at, wide, cells}]}   side: where its outside faces
//   wallSquares(wall) -> the shell squares a wall stands on: [[x, y]]
//   dress(wall) -> the windows a blank wall of 3 squares or more may wear: [{kind: "window", at, wide: 1, cells: []}]

import { SIDES, addToLine, byRow, isShell, key, runsOf } from "./wall-runs.js";

// From the ring of squares round a box, every square a walk reaches (4 ways, never through a shell square).
function reachedFromOutside(map, [x0, y0, x1, y1]) {
  const reached = new Set();
  const todo = [];
  const start = (x, y) => {
    if (isShell(map, x, y) || reached.has(key(x, y))) return;
    reached.add(key(x, y));
    todo.push([x, y]);
  };
  for (let x = x0; x <= x1; x++) [y0, y1].forEach((y) => start(x, y));
  for (let y = y0; y <= y1; y++) [x0, x1].forEach((x) => start(x, y));
  const inRing = (x, y) => x >= x0 && x <= x1 && y >= y0 && y <= y1;
  while (todo.length) {
    const [x, y] = todo.pop();
    for (const { dx, dy } of SIDES) {
      if (inRing(x + dx, y + dy)) start(x + dx, y + dy);
    }
  }
  return reached;
}

// The squares of a box that no walk from outside reaches.
function enclosed(map, [bx, by, bw, bh]) {
  const reached = reachedFromOutside(map, [bx - 1, by - 1, bx + bw, by + bh]);
  const inside = [];
  for (let y = by; y < by + bh; y++) {
    for (let x = bx; x < bx + bw; x++) {
      if (!isShell(map, x, y) && !reached.has(key(x, y))) inside.push([x, y]);
    }
  }
  return inside;
}

// The shell squares that touch (8 ways) from one square on, each taken once.
function patch(map, x, y, taken) {
  const cells = [];
  const todo = [[x, y]];
  taken.add(key(x, y));
  while (todo.length) {
    const [cx, cy] = todo.pop();
    cells.push([cx, cy]);
    for (let dy = -1; dy <= 1; dy++) {
      for (let dx = -1; dx <= 1; dx++) {
        const nx = cx + dx;
        const ny = cy + dy;
        if (!isShell(map, nx, ny) || taken.has(key(nx, ny))) continue;
        taken.add(key(nx, ny));
        todo.push([nx, ny]);
      }
    }
  }
  return cells;
}

function boundsOf(cells) {
  const xs = cells.map((c) => c[0]);
  const ys = cells.map((c) => c[1]);
  return { x0: Math.min(...xs), y0: Math.min(...ys), x1: Math.max(...xs) + 1, y1: Math.max(...ys) + 1 };
}

function assemble(id, recipe, shell, room) {
  const cells = [...shell, ...room].sort(byRow);
  const box = boundsOf(cells);
  return {
    id,
    recipe,
    box,
    cells,
    has: new Set(cells.map(([x, y]) => key(x, y))),
    shell,
    room: [...room].sort(byRow),
    rooms: new Set(room.map(([x, y]) => key(x, y))),
    rect: cells.length === (box.x1 - box.x0) * (box.y1 - box.y0),
    walls: [],
  };
}

function named(map, entry, taken) {
  const [bx, by, bw, bh] = entry.box;
  const shell = [];
  for (let y = by; y < by + bh; y++) {
    for (let x = bx; x < bx + bw; x++) {
      if (!isShell(map, x, y) || taken.has(key(x, y))) continue;
      taken.add(key(x, y));
      shell.push([x, y]);
    }
  }
  const room = new Map(enclosed(map, entry.box).map((c) => [key(c[0], c[1]), c]));
  for (const rect of entry.room || []) {
    for (let y = rect[1]; y < rect[1] + rect[3]; y++) {
      for (let x = rect[0]; x < rect[0] + rect[2]; x++) {
        if (!isShell(map, x, y)) room.set(key(x, y), [x, y]);
      }
    }
  }
  return assemble(entry.id, entry.recipe, shell, [...room.values()]);
}

// The outer sides of a building's shell squares, joined into walls.
function wallsOf(map, building, owned) {
  const lines = new Map(); // side and line -> the squares with that side open, in order
  for (const [x, y] of building.shell) {
    for (const { side, dx, dy } of SIDES) {
      if (!owned.has(key(x + dx, y + dy))) addToLine(lines, side, x, y);
    }
  }
  return runsOf(map, lines);
}

export function buildingsOf(map) {
  const taken = new Set();
  const found = [];
  for (const entry of map.diorama?.buildings || []) {
    const building = named(map, entry, taken);
    if (building.cells.length) found.push(building);
  }
  for (let y = 0; y < map.height; y++) {
    for (let x = 0; x < map.width; x++) {
      if (!isShell(map, x, y) || taken.has(key(x, y))) continue;
      const shell = patch(map, x, y, taken);
      const box = boundsOf(shell);
      const room = enclosed(map, [box.x0, box.y0, box.x1 - box.x0, box.y1 - box.y0]);
      found.push(assemble(`auto-${box.x0}-${box.y0}`, undefined, shell, room));
    }
  }
  const owned = new Set();
  for (const building of found) building.has.forEach((k) => owned.add(k));
  for (const building of found) {
    building.walls = wallsOf(map, building, owned);
  }
  return found;
}

export function wallSquares(wall) {
  const across = wall.side === "north" || wall.side === "south";
  const squares = [];
  for (let i = 0; i < wall.length; i++) {
    squares.push(across ? [wall.x + i, wall.y] : [wall.x, wall.y + i]);
  }
  return squares;
}

export function dress(wall) {
  if (wall.length < 3 || wall.openings.length) return [];
  const count = Math.floor(wall.length / 3);
  const windows = [];
  for (let i = 0; i < count; i++) {
    windows.push({ kind: "window", at: (wall.length / (count + 1)) * (i + 1) - 0.5, wide: 1, cells: [] });
  }
  return windows;
}
