// Things that stand against a wall: a bookcase stands flush with the inner face of the wall run nearest its square
// and faces into the room, so the bookcases of a round tower follow its eight sides and never stand fanned out in
// heaps. Pure: no three.js, no DOM.
//
//   againstWalls(singles, plans, sizes) -> singles
//     singles: tile-models.js tileModels' list; only those with face "wall" in a building with walls move
//     plans: [{building: {has: Set "x,y"}, graph: {runs}}] (plan.js, wall-graph.js)
//     sizes: {set id: {wide, deep}} in squares at scale 1 (along the wall, and out of it)
//   A thing that would overlap one already set against the same run is left out: one row of bookcases, never a heap;
//   so is one too far from any wall to stand against it (never a bookcase free on the floor). Nothing is set against
//   a short run inside a pier (graph.piers): the wall line it stands in goes on.
//   Each thing set against a wall carries against: {building, run} (the run's place in its graph's runs).
//   tagAgainst(entries, plans) -> entries   a zone's set entries marked "against": true get their wall the same way
//   tagOnWall(items, plans) -> items   trim (trim: true, on its wall square `cell`: a leaning ladder, a planter, a
//                                      sign) learns the run of that square, so it hides while that wall is sunk

import { THICK } from "./wall-graph.js";

const keyOf = (x, y) => `${x},${y}`;
const REACH = 1.6; // squares from a run's line a thing may stand and still be set against it
const CORNER = 0.75; // a part of a thing's depth kept clear at each end of a run
const APART = 0.8; // two things on two runs nearer than this part of their width overlap at a corner

// Where a run's line is and which way its room lies: a = the middle of its first square, u = along it (unit),
// n = into the room (unit), or null when no room is on either hand.
function lineOf(run, [px, pz]) {
  const [ax, az] = [run.cells[0][0] + 0.5, run.cells[0][1] + 0.5];
  const u = [run.dx / run.step, run.dy / run.step];
  const left = [u[1], -u[0]];
  const toward = (px - ax) * left[0] + (pz - az) * left[1];
  const { left: onLeft, right: onRight } = run.inside;
  if (!onLeft && !onRight) return null;
  const leftward = onLeft && (!onRight || toward >= 0);
  const n = leftward ? left : [-left[0], -left[1]];
  return { a: [ax, az], u, n };
}

// Where a point stands against each run on its room's side: {run, line, t (along it), d (out from its line), off
// (past its ends)}.
function placesOf(runs, point) {
  const out = [];
  for (const run of runs) {
    const line = lineOf(run, point);
    if (!line) continue;
    const rel = [point[0] - line.a[0], point[1] - line.a[1]];
    const t = rel[0] * line.u[0] + rel[1] * line.u[1];
    const d = rel[0] * line.n[0] + rel[1] * line.n[1];
    if (d > 0) out.push({ run, line, t, d, off: Math.max(0, run.from - 0.5 - t, t - run.to - 0.5) });
  }
  return out;
}

// A short run inside a pier (a block of 2 by 2 wall squares): nothing stands against it, the wall line goes on.
function inPier(run, piers) {
  const within = ([px, py]) => run.cells.every(([x, y]) => x >= px && x <= px + 1 && y >= py && y <= py + 1);
  return piers.some(within);
}

// The run nearest a point on its room's side, near enough to stand against, or null. far: at any distance (a thing
// that only goes with the wall, not set against it).
function nearestRun(runs, point, far = false, piers = []) {
  const places = placesOf(
    runs.filter((run) => !inPier(run, piers)),
    point,
  ).filter((one) => far || (one.d <= REACH && one.off === 0));
  const how = (one) => (far ? Math.hypot(one.d, one.off) : one.d);
  return places.reduce((best, one) => (!best || how(one) < how(best) ? one : best), null);
}

function setAgainst(single, found, size, plan) {
  const { run, line } = found;
  const wide = size.wide * (single.scale || 1);
  const deep = size.deep * (single.scale || 1);
  const corner = deep * CORNER; // at a corner the next wall's things stand out into this one's end
  const low = run.from + wide / 2 + corner;
  const high = run.to - wide / 2 - corner;
  const t = low > high ? (run.from + run.to) / 2 : Math.min(high, Math.max(low, found.t));
  const out = THICK / 2 + deep / 2;
  const at = [line.a[0] + line.u[0] * t + line.n[0] * out, line.a[1] + line.u[1] * t + line.n[1] * out];
  const turn = (Math.atan2(line.n[0], line.n[1]) * 180) / Math.PI;
  const clean = (v) => Math.round(v * 1e6) / 1e6;
  const against = { building: plan.building.id, run: plan.graph.runs.indexOf(run) };
  return { single: { ...single, at: at.map(clean), turn: clean(turn) + 0, against }, run, t, wide };
}

// Of the things set against walls, those that overlap none kept before them: along one run, side by side; across
// two runs, not crossing at the corner between them.
function keptOf(placed) {
  const kept = new Set();
  const near = (a, b) =>
    Math.hypot(a.single.at[0] - b.single.at[0], a.single.at[1] - b.single.at[1]) <
    APART * Math.max(a.wide, b.wide);
  for (const run of new Set(placed.map((one) => one.run))) {
    const along = placed.filter((one) => one.run === run).sort((a, b) => a.t - b.t);
    let end = -Infinity;
    for (const one of along) {
      if (one.t - one.wide / 2 < end - 1e-6) continue;
      if ([...kept].some((other) => other.run !== run && near(one, other))) continue;
      kept.add(one);
      end = one.t + one.wide / 2;
    }
  }
  return kept;
}

export function againstWalls(singles, plans, sizes) {
  const placed = [];
  const out = singles.map((single) => {
    if (single.face !== "wall") return single;
    const plan = plans.find((one) => one.graph && one.building.has.has(keyOf(...single.cell)));
    const found =
      plan &&
      nearestRun(plan.graph.runs, [single.cell[0] + 0.5, single.cell[1] + 0.5], false, plan.graph.piers);
    const size = sizes[single.set || single.model] || { wide: 1, deep: 0.3 };
    if (!found) return plan ? null : single; // too far from any wall: left out, never free on the floor
    const set = setAgainst(single, found, size, plan);
    placed.push(set);
    return set;
  });
  const kept = keptOf(placed);
  return out.filter((one) => one && (!one.run || kept.has(one))).map((one) => (one.run ? one.single : one));
}

// Sets the zone marks "against": true (a hearth on its chimney breast) stay where they are and learn the wall they
// stand against, as a thing set against a wall does, so they sink with it.
export function tagAgainst(entries, plans) {
  return entries.map((entry) => {
    if (entry.against !== true) return entry;
    const cell = [Math.floor(entry.at[0]), Math.floor(entry.at[1])];
    const plan = plans.find((one) => one.graph && one.building.has.has(keyOf(...cell)));
    return { ...entry, against: goesWith(plan, cell) };
  });
}

// The wall a thing on that square goes with: the nearest run of its building on the room's side, or null.
function goesWith(plan, cell) {
  const found = plan && nearestRun(plan.graph.runs, [cell[0] + 0.5, cell[1] + 0.5], true, plan.graph.piers);
  return found ? { building: plan.building.id, run: plan.graph.runs.indexOf(found.run) } : null;
}

// Trim stands on the outside of a wall square: it goes with the run through that square.
export function tagOnWall(items, plans) {
  return items.map((item) => {
    if (!item.trim || !item.cell) return item;
    const [x, y] = item.cell;
    const plan = plans.find((one) => one.graph && one.building.has.has(keyOf(x, y)));
    const run = plan ? plan.graph.runs.findIndex((one) => onRun(one, x, y)) : -1;
    return run < 0 ? item : { ...item, against: { building: plan.building.id, run } };
  });
}

// A square lies on a run: on its line from its first square to its last.
function onRun(run, x, y) {
  const [ax, ay] = run.cells[0];
  const [bx, by] = run.cells[run.cells.length - 1];
  const k = run.dx ? (x - ax) / run.dx : (y - ay) / run.dy;
  const last = run.dx ? (bx - ax) / run.dx : (by - ay) / run.dy;
  return Number.isInteger(k) && k >= 0 && k <= last && ax + k * run.dx === x && ay + k * run.dy === y;
}
