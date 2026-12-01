// The shell squares of a zone's buildings and how their sides join into walls: the parts buildings.js and
// wall-graph.js share. Pure: no three.js, no DOM.
//
//   SIDES, key(x, y), isShell(zone, x, y), byRow(a, b)
//   addToLine(lines, side, x, y)   files a square under the line of its side ("north:3": row 3's north sides)
//   runsOf(zone, lines) -> [wall]  the squares of each line joined into runs side by side: one wall each
//   wall: {side, x, y, length, openings: [{kind, at, wide, cells}]}

import { tileAt } from "./tiles.js";

const SHELL = new Set(["wall", "door", "window"]);
export const SIDES = [
  { side: "north", dx: 0, dy: -1 },
  { side: "south", dx: 0, dy: 1 },
  { side: "west", dx: -1, dy: 0 },
  { side: "east", dx: 1, dy: 0 },
];
export const key = (x, y) => `${x},${y}`;
export const isShell = (map, x, y) => SHELL.has(tileAt(map, x, y));

export function byRow(a, b) {
  return a[1] - b[1] || a[0] - b[0];
}

function openingsOf(map, squares) {
  const openings = [];
  squares.forEach(([x, y], at) => {
    const kind = tileAt(map, x, y);
    if (kind === "wall") return;
    const last = openings[openings.length - 1];
    if (kind === "door" && last?.kind === "door" && last.at + last.wide === at) {
      last.wide += 1;
      last.cells.push([x, y]);
      return;
    }
    openings.push({ kind, at, wide: 1, cells: [[x, y]] });
  });
  return openings;
}

// Squares by the side they give onto, one list per line: "north:3" holds the squares of row 3 whose north side counts.
export function addToLine(lines, side, x, y) {
  const line = side === "north" || side === "south" ? `${side}:${y}` : `${side}:${x}`;
  if (!lines.has(line)) lines.set(line, []);
  lines.get(line).push([x, y]);
}

export function runsOf(map, lines) {
  const walls = [];
  for (const [line, squares] of lines) {
    const side = line.split(":")[0];
    const along = side === "north" || side === "south" ? 0 : 1;
    squares.sort((a, b) => a[along] - b[along]);
    let run = [];
    const close = () => {
      if (!run.length) return;
      walls.push({ side, x: run[0][0], y: run[0][1], length: run.length, openings: openingsOf(map, run) });
      run = [];
    };
    for (const square of squares) {
      const before = run[run.length - 1];
      if (before && square[along] !== before[along] + 1) close();
      run.push(square);
    }
    close();
  }
  return walls;
}
