// The walls of a building as slabs on the line of its wall squares. Pure: no three.js, no DOM.
//
// One rule for every wall of every building, yard and room: a wall square (a wall, door or window tile) holds the
// middle of a slab THICK squares thick. Two wall squares side by side are joined by a slab from middle to middle; two
// that touch only by a corner are joined slantwise when neither square beside both is a wall square (a stepped
// ring of squares becomes a round, many-sided wall, as a tower's). A wall that ends against a wall square of the
// building next door runs on into it when this building draws that join (`foreign`: the lower one does), so a yard
// wall meets the house it reaches. Four wall squares in a block of 2 by 2 are a pier (a chimney breast).
// Slabs that go on in one line are one run. A run goes on through a square that has exactly the two slabs of its
// line; it stops at a corner, a crossing, an end. Where a run stops a post stands (THICK across, square or
// eight-sided where a slant meets it), and the run stops short of the post's middle by half THICK, so nothing
// shows through twice.
//
//   THICK                                          squares across a wall
//   wallGraph(map, building, foreign) -> {nodes, runs, piers}
//     foreign: Map "x,y" -> {draws}: the wall squares of other buildings; draws: this building draws the slab to it
//     nodes: Map "x,y" -> {x, y, kind, links: [[dx, dy]], post, slant, foreign}
//     runs: [{cells: [[x, y]], dx, dy, step, length, from, to, inside: {left, right}}]
//       cells: the wall squares along it, first to last; dx, dy: the way it runs (one square each); step: 1 or
//       sqrt 2, the length of one link; length: the run's length from the middle of its first square to that of its
//       last; from, to: where its slab starts and ends along it (0..length, short of the posts); inside.left /
//       inside.right: the square on that hand of the run (looking along it) is a room square of the building
//     piers: [[x, y]] the north-west square of each block of 2 by 2 wall squares
//   openingsOf(map, run, nodes) -> [{kind, cells, at, wide}]   the doors and windows on a run: at, the middle of
//                                                               the opening along the run; wide, in squares

import { tileAt } from "./tiles.js";
import { isShell, key } from "./wall-runs.js";

export const THICK = 0.34;
const STRAIGHT = [
  [1, 0],
  [0, 1],
  [-1, 0],
  [0, -1],
];
const SLANT = [
  [1, 1],
  [1, -1],
  [-1, 1],
  [-1, -1],
];
const same = (a, b) => a[0] === b[0] && a[1] === b[1];

// The links of a wall square: to the wall squares beside it, and slantwise to one that touches it by a corner only.
function linksOf(map, x, y, joins) {
  const links = STRAIGHT.filter(([dx, dy]) => joins(x + dx, y + dy));
  for (const [dx, dy] of SLANT) {
    if (!joins(x + dx, y + dy)) continue;
    if (isShell(map, x + dx, y) || isShell(map, x, y + dy)) continue; // the corner is closed by a square between
    links.push([dx, dy]);
  }
  return links;
}

// A wall that ends (one link) against a wall square of the building next door, in its own line, runs on into it.
function onward(links, x, y, foreign) {
  if (links.length !== 1) return links;
  const [dx, dy] = links[0];
  return foreign.get(key(x - dx, y - dy))?.draws ? [...links, [-dx, -dy]] : links;
}

function nodesOf(map, building, foreign) {
  const own = new Set(building.shell.map(([x, y]) => key(x, y)));
  const joins = (x, y) => own.has(key(x, y));
  const nodes = new Map();
  for (const [x, y] of building.shell) {
    const links = onward(linksOf(map, x, y, joins), x, y, foreign);
    nodes.set(key(x, y), { x, y, kind: tileAt(map, x, y), links, foreign: false });
  }
  for (const node of [...nodes.values()]) {
    for (const [dx, dy] of node.links) {
      const k = key(node.x + dx, node.y + dy);
      if (!nodes.has(k))
        nodes.set(k, { x: node.x + dx, y: node.y + dy, kind: "wall", links: [], foreign: true });
    }
  }
  return nodes;
}

// A square a run goes on through: just the two links of one line.
const through = (node) =>
  !node.foreign && node.links.length === 2 && same(node.links[0], [-node.links[1][0], -node.links[1][1]]);

function markPosts(nodes) {
  for (const node of nodes.values()) {
    node.post = !node.foreign && !through(node);
    node.slant = node.links.some(([dx, dy]) => dx !== 0 && dy !== 0);
  }
}

// From a square where a run starts, along one of its links, to the square where it stops.
function walk(nodes, start, [dx, dy]) {
  const cells = [[start.x, start.y]];
  let at = nodes.get(key(start.x + dx, start.y + dy));
  while (at) {
    cells.push([at.x, at.y]);
    if (at.foreign || !through(at)) break;
    at = nodes.get(key(at.x + dx, at.y + dy));
  }
  return cells;
}

// Is the square on each hand of a run (at its middle) a room square of the building?
function sidesOf(building, cells, dx, dy) {
  const [ax, ay] = cells[0];
  const [bx, by] = cells[cells.length - 1];
  const mx = (ax + bx) / 2 + 0.5;
  const my = (ay + by) / 2 + 0.5;
  const norm = Math.hypot(dx, dy);
  const [lx, ly] = [dy / norm, -dx / norm]; // the left hand, looking along the run (x east, y south)
  const room = (px, py) => building.rooms.has(key(Math.floor(px), Math.floor(py)));
  const reach = dx !== 0 && dy !== 0 ? 0.36 : 0.55; // a slant's middle is a corner: step into the square beside it
  return { left: room(mx + lx * reach, my + ly * reach), right: room(mx - lx * reach, my - ly * reach) };
}

// How far from a post's middle a run stops: half THICK at a square post; at an eight-sided one less, so the slab's
// corners stay inside the post's eight flats and no sliver of its end shows past them as a pale seam.
const postReach = (node) => (node.slant ? (THICK / 2) * Math.tan(Math.PI / 8) : THICK / 2);

// A run goes east, or south when it goes neither east nor west: it is the same run from either end.
function runOf(building, nodes, walked, [wx, wy]) {
  const back = wx < 0 || (wx === 0 && wy < 0);
  const cells = back ? [...walked].reverse() : walked;
  const [dx, dy] = back ? [-wx, -wy] : [wx, wy];
  const step = Math.hypot(dx, dy);
  const length = (cells.length - 1) * step;
  const first = nodes.get(key(...cells[0]));
  const last = nodes.get(key(...cells[cells.length - 1]));
  return {
    cells,
    dx,
    dy,
    step,
    length,
    from: first.post ? postReach(first) : 0,
    to: last.post ? length - postReach(last) : length,
    inside: sidesOf(building, cells, dx, dy),
  };
}

// Each run once: it starts at a square that is not one a run goes on through, along a link toward east or south
// first (a run between two such squares is found from its west or north end only).
function runsOf(building, nodes) {
  const runs = [];
  const seen = new Set();
  for (const node of nodes.values()) {
    if (node.foreign || through(node)) continue;
    for (const link of node.links) {
      const cells = walk(nodes, node, link);
      const ends = [key(...cells[0]), key(...cells[cells.length - 1])].sort().join("|");
      const id = `${ends}|${Math.abs(link[0])},${Math.abs(link[1])}`;
      if (seen.has(id)) continue;
      seen.add(id);
      runs.push(runOf(building, nodes, cells, link));
    }
  }
  return runs;
}

// A building of wall squares only along lines that close on themselves (a ring with no corner: impossible on a
// grid) has no square to start from; every other building has one.
function piersOf(building) {
  const own = new Set(building.shell.map(([x, y]) => key(x, y)));
  const block = ([x, y]) => [key(x + 1, y), key(x, y + 1), key(x + 1, y + 1)].every((k) => own.has(k));
  return building.shell.filter(block);
}

export function wallGraph(map, building, foreign = new Map()) {
  const nodes = nodesOf(map, building, foreign);
  markPosts(nodes);
  return { nodes, runs: runsOf(building, nodes), piers: piersOf(building) };
}

export function openingsOf(map, run, nodes) {
  const openings = [];
  run.cells.forEach(([x, y], i) => {
    const node = nodes.get(key(x, y));
    if (node.foreign || node.post) return; // a door or window at a corner or an end would cut the post
    const kind = tileAt(map, x, y);
    if (kind !== "door" && kind !== "window") return;
    const last = openings[openings.length - 1];
    if (kind === "door" && last?.kind === "door" && same(last.next, [i, 0])) {
      last.cells.push([x, y]);
      last.wide += 1;
      last.at += run.step / 2;
      last.next = [i + 1, 0];
      return;
    }
    openings.push({ kind, cells: [[x, y]], at: i * run.step, wide: 1, next: [i + 1, 0] });
  });
  return openings.map(({ kind, cells, at, wide }) => ({ kind, cells, at, wide }));
}
