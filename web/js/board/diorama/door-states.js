// How each door of a zone stands. Pure: no three.js, no DOM.
//
// A door the zone names ("doors": {"I15": {name, lock?, hidden?}}) is its first square and every door square joined
// to it on a side, as the server joins them (game/content/zones.py door_cells): a double door two squares wide and
// two deep is one door. It stands open when one of its squares is among the open cells (the snapshot's
// map.doors_open); a door with a lock, or a hidden one, shows so while it is shut.
// A door square no name reaches stands open: the server lets a figure walk through it (Zone.walkable) and never
// lists it as open, so a door shown shut there would be walked through. The content should name it.
//
//   doorStates(zone, openCells) -> [{cells: [[x, y]], open, locked, hidden, named}]
//     the named doors in the zone's order, then the doors no name reaches, row by row

import { cellXY, tileAt } from "./tiles.js";

const key = (x, y) => `${x},${y}`;
const SIDES = [
  [1, 0],
  [-1, 0],
  [0, 1],
  [0, -1],
];

// The door squares joined to `first` on their sides, row by row (first is one of them even when its tile is not a
// door).
function joined(zone, first) {
  const found = new Map([[key(...first), first]]);
  const todo = [first];
  while (todo.length) {
    const [x, y] = todo.pop();
    for (const [dx, dy] of SIDES) {
      const step = [x + dx, y + dy];
      if (found.has(key(...step)) || tileAt(zone, ...step) !== "door") continue;
      found.set(key(...step), step);
      todo.push(step);
    }
  }
  return [...found.values()].sort((a, b) => a[1] - b[1] || a[0] - b[0]);
}

function doorSquares(zone) {
  const squares = [];
  for (let y = 0; y < zone.height; y++) {
    for (let x = 0; x < zone.width; x++) {
      if (tileAt(zone, x, y) === "door") squares.push([x, y]);
    }
  }
  return squares;
}

function namedStates(zone, open) {
  return Object.entries(zone.doors || {}).map(([name, door]) => {
    const cells = joined(zone, cellXY(name));
    const isOpen = cells.some(([x, y]) => open.has(key(x, y)));
    return {
      cells,
      open: isOpen,
      locked: !!door.lock && !isOpen,
      hidden: !!door.hidden && !isOpen,
      named: true,
    };
  });
}

export function doorStates(zone, openCells) {
  const open = new Set(openCells.map(([x, y]) => key(x, y)));
  const states = namedStates(zone, open);
  const reached = new Set(states.flatMap((state) => state.cells.map(([x, y]) => key(x, y))));
  for (const square of doorSquares(zone)) {
    if (reached.has(key(...square))) continue;
    const cells = joined(zone, square);
    cells.forEach(([x, y]) => reached.add(key(x, y)));
    states.push({ cells, open: true, locked: false, hidden: false, named: false });
  }
  return states;
}
