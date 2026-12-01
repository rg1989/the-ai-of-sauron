// The walls of every building of a zone (wall-graph.js), with their doors and windows. Pure: no three.js, no DOM.
//
// A wall that ends against the wall of the building next door runs on into it when it is the lower of the two (a
// yard wall into a house), or the first of two as high. A recipe that dresses its blank walls gets a window on each
// blank outer wall of 3 squares or more, where buildings.js dress() puts them (the trim's planters stand under
// those), as long as the run there is straight and has room for it.
//
//   wallPlans(map, plans) -> Map building id -> {nodes, runs, piers}
//     plans: [{building, recipe}]; each run gets `openings`: [{kind, cells, at, wide}] (wall-graph.js openingsOf)

import { dress } from "./buildings.js";
import { openingsOf, wallGraph } from "./wall-graph.js";

const key = (x, y) => `${x},${y}`;
const ROOM = 0.6; // squares a dressed window keeps from the end of its run and from another opening

// The wall squares of the other walled buildings, and whether this one draws the join to each.
function foreignOf(plans, i) {
  const own = plans[i];
  const foreign = new Map();
  plans.forEach((other, j) => {
    if (j === i || !other.recipe?.walls) return;
    const lower = own.recipe.walls.tall < other.recipe.walls.tall;
    const draws = lower || (own.recipe.walls.tall === other.recipe.walls.tall && i < j);
    for (const [x, y] of other.building.shell) foreign.set(key(x, y), { draws });
  });
  return foreign;
}

// Where on the line of its squares the middle of a dressed window of an outer wall stands, [x, z].
function windowSpot(wall, opening) {
  const along = opening.at + opening.wide / 2;
  if (wall.side === "north" || wall.side === "south") return [wall.x + along, wall.y + 0.5];
  return [wall.x + 0.5, wall.y + along];
}

// The run whose straight line goes through a point, and how far along it the point is.
function runThrough(runs, [px, pz]) {
  for (const run of runs) {
    if (run.dx !== 0 && run.dy !== 0) continue;
    const [x0, y0] = run.cells[0];
    const s = (px - x0 - 0.5) * run.dx + (pz - y0 - 0.5) * run.dy;
    const off = (px - x0 - 0.5) * run.dy - (pz - y0 - 0.5) * run.dx;
    if (Math.abs(off) < 1e-6 && s >= run.from && s <= run.to) return { run, s };
  }
  return null;
}

function addDress(building, runs) {
  for (const wall of building.walls) {
    for (const opening of dress(wall)) {
      const found = runThrough(runs, windowSpot(wall, opening));
      if (!found) continue;
      const { run, s } = found;
      const roomy = s - ROOM - 0.5 >= run.from && s + ROOM + 0.5 <= run.to;
      const clear = run.openings.every((o) => Math.abs(o.at - s) >= (o.wide + 1) / 2 + ROOM);
      if (roomy && clear) run.openings.push({ kind: "window", cells: [], at: s, wide: 1 });
    }
  }
}

export function wallPlans(map, plans) {
  const out = new Map();
  plans.forEach(({ building, recipe }, i) => {
    if (!recipe?.walls) return;
    const graph = wallGraph(map, building, foreignOf(plans, i));
    for (const run of graph.runs) run.openings = openingsOf(map, run, graph.nodes);
    if (recipe.dress && recipe.window) addDress(building, graph.runs);
    out.set(building.id, graph);
  });
  return out;
}
