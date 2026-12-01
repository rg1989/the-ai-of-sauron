// What is under a pixel of the board: the nearest of the scenery (a door's leaf, a closed building's wall or roof,
// rock, a set piece, a painted card), anything a later module adds (the figures), or the ground. Ported from the old
// board3d/pick.js and the old diorama cellAt: one ray of the pixel against pointer boxes (diorama/ray.js), the
// nearest wins. Depths are along the camera's forward axis, so a ray's t, a card's depth and stage.project's depth
// compare.
//
//   makePick({stage, zone, diorama}) -> {objectAt(px, py), cellAt(px, py), add(fn) -> off, zone()}
//     zone() -> the zone shown; px, py: CSS pixels of the canvas
//     objectAt -> {kind, cell: [x, y], depth, name?, id?, set?, piece?} | null
//       kind: "door" | "building" | "rock" | "set" | "card" | "ground", or what an added picker says ("figure")
//     add(fn): fn(px, py) -> {kind, cell, depth, ...} | null, asked on every pick
//   nearestHit(hits) -> the hit with the smallest depth, or null
//   overWayOut(zone, groundHit, setBoxes) -> the set standing over a way out on that square, as a set hit, or the hit
//   nameAt(zone, cell, squares) -> the zone's name for what stands there: a named object, an exit, or the door on
//     one of the squares (a door's own squares, or the cell)

import { cellOf, rayOf, unproject } from "./camera.js";
import { nearest } from "./diorama/ray.js";
import { cellName } from "./diorama/scatter.js";

export function nearestHit(hits) {
  let best = null;
  for (const hit of hits) if (hit && (!best || hit.depth < best.depth)) best = hit;
  return best;
}

// A door may be two squares wide and two deep while the zone names one of its squares: each of them counts.
export function nameAt(zone, [x, y], squares = [[x, y]]) {
  const here = cellName(x, y);
  const named = zone.objects?.[here]?.name || zone.exits?.[here]?.to;
  if (named) return named;
  const door = squares.map(([sx, sy]) => zone.doors?.[cellName(sx, sy)]).find(Boolean);
  return door ? door.name : null;
}

// The nearest pointer box of a list that the ray enters, as a hit of that kind.
function boxHit(ray, boxes, kind) {
  const found = nearest(ray, boxes);
  if (!found) return null;
  const { box, t } = found;
  const hit = {
    kind,
    cell: box.cell,
    depth: t,
    id: box.id ?? null,
    set: box.set ?? null,
    model: box.model ?? null,
  };
  if (box.squares) hit.squares = box.squares;
  return hit;
}

const COVERS = 0.3; // a set over a way out takes the squares it covers this much of each way

// A ground square under a set that stands over a way out (the old well over its shaft) is that set: the pointer
// on its rim, at its foot or down its open shaft finds the same thing, named and lit as one.
export function overWayOut(zone, hit, sets) {
  const [x, y] = hit.cell;
  const over = (a0, a1, at) => Math.min(a1, at + 1) - Math.max(a0, at); // how much of the square's side it covers
  const covers = (box) => over(box.x0, box.x1, x) >= COVERS && over(box.z0, box.z1, y) >= COVERS;
  const isExit = (box) => box.cell && zone.exits?.[cellName(...box.cell)];
  const box = sets.find((one) => isExit(one) && covers(one));
  return box
    ? { kind: "set", cell: box.cell, depth: hit.depth, id: null, set: box.set ?? null, model: null }
    : hit;
}

export function makePick({ stage, zone, diorama }) {
  const pickers = [];

  function sceneryHit(view, size, px, py) {
    if (!diorama.active()) return null;
    const ray = rayOf(view, size, px, py);
    const boxes = diorama.pickables();
    const card = diorama.card(view, size, px, py);
    return nearestHit([
      boxHit(ray, boxes.doors, "door"),
      boxHit(ray, boxes.buildings, "building"),
      boxHit(ray, boxes.rock, "rock"),
      boxHit(ray, boxes.sets, "set"),
      card && { kind: "card", cell: [card.x, card.y], depth: card.depth, piece: card.piece },
    ]);
  }

  function groundHit(view, size, px, py) {
    const shown = zone();
    const ground = unproject(view, size, px, py);
    const cell = shown && cellOf(ground, shown.width, shown.height);
    if (!cell) return null;
    const ray = rayOf(view, size, px, py);
    return { kind: "ground", cell, depth: -ray.from[1] / ray.dir[1] };
  }

  function objectAt(px, py) {
    const shown = zone();
    if (!shown) return null;
    const view = stage.view();
    const size = stage.size();
    const added = pickers.map((fn) => fn(px, py));
    let hit = nearestHit([sceneryHit(view, size, px, py), ...added]) || groundHit(view, size, px, py);
    if (hit?.kind === "ground" && diorama.active()) hit = overWayOut(shown, hit, diorama.pickables().sets);
    if (!hit) return null;
    return { ...hit, name: hit.name ?? nameAt(shown, hit.cell, hit.squares) };
  }

  function add(fn) {
    pickers.push(fn);
    return () => {
      const i = pickers.indexOf(fn);
      if (i >= 0) pickers.splice(i, 1);
    };
  }

  function groundCellAt(px, py) {
    const shown = zone();
    if (!shown) return null;
    const hit = groundHit(stage.view(), stage.size(), px, py);
    return hit ? hit.cell : null;
  }

  return { objectAt, cellAt: (px, py) => objectAt(px, py)?.cell ?? null, groundCellAt, add, zone };
}
