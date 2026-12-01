// Whether a click on a square of the ground walks there, pure (ui/cursors.js picks the footsteps or the barred
// circle by it). The server decides every walk; this only reads what the screen already knows: the shown zone
// file's tiles (a tile a figure cannot stand on, as game/content/model.py BLOCKING), the snapshot's blocked squares
// (under sets) and its fog (a hero walks only to a square the party has seen: docs/SPEC.md section 8a).
//
//   walkableAt(zone, state, [x, y]) -> boolean
//   knownAt(fog, W, [x, y]) -> boolean    the snapshot's map.fog.known has that square (no fog: every square)
//   knownThing(thing, zone, state) -> boolean   a door, way out or object the party has seen: one on never-seen
//                                          ground is not hovered (play-1: a hall door lit up in the black)
//   walkSquare(found, zone) -> [x, y] | null   where the walk square is drawn for what is under the pointer: only
//                                          plain ground a hero can walk to, never a figure, a thing, a door, a way
//                                          out or a named object, nor the ground of their own squares (play-3)

import { nameOfCell } from "./cells.js";

const BLOCKING = new Set(
  (
    "wall cave-wall door-closed water-deep tree rock pillar pit cliff-edge statue table bar-counter barrel crate " +
    "chest altar coffin bed fire hearth railing window bookshelf"
  ).split(" "),
);

export function knownAt(fog, W, [x, y]) {
  if (!fog || typeof fog.known !== "string") return true;
  const i = y * W + x;
  const byte = parseInt(fog.known.substr((i >> 3) * 2, 2), 16);
  return !Number.isNaN(byte) && ((byte >> (7 - (i & 7))) & 1) === 1;
}

// A thing's own square may never be "seen" (a door in a wall, a way out under the well's stones): the thing is
// known when its square or one beside it is.
export function knownThing(thing, zone, state) {
  if (!thing || !Array.isArray(thing.cell) || !zone) return Boolean(thing);
  const fog = state && state.map && state.map.fog;
  const [x, y] = thing.cell;
  for (let dy = -1; dy <= 1; dy += 1) {
    for (let dx = -1; dx <= 1; dx += 1) {
      const cell = [x + dx, y + dy];
      if (onMap(zone, cell) && knownAt(fog, zone.width, cell)) return true;
    }
  }
  return false;
}

function onMap(zone, [x, y]) {
  return x >= 0 && y >= 0 && x < zone.width && y < zone.height;
}

function standable(zone, [x, y]) {
  const tile = (zone.legend || {})[(zone.rows[y] || "")[x]] || "floor-stone";
  return tile === "door" || !BLOCKING.has(tile);
}

function underSet(state, [x, y]) {
  const blocked = (state.map && state.map.blocked) || [];
  return blocked.some(([bx, by]) => bx === x && by === y);
}

export function walkableAt(zone, state, cell) {
  if (!zone || !state || !Array.isArray(cell) || !onMap(zone, cell)) return false;
  if (!standable(zone, cell) || underSet(state, cell)) return false;
  return knownAt(state.map && state.map.fog, zone.width, cell);
}

export function walkSquare(found, zone) {
  if (!found || found.kind !== "ground" || !found.walkable || !Array.isArray(found.cell)) return null;
  const name = nameOfCell(found.cell);
  const owned = [zone?.doors, zone?.exits, zone?.objects].some((things) => things && things[name]);
  return owned ? null : found.cell;
}
