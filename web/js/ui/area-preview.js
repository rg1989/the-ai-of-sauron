// Cones and cubes on the page, pure (docs/heroes.md section 8). A shape spell's entry carries its `shape` and, for
// every foe it can be aimed at now, the squares it would cover (`areas`); the page never computes a shape. While
// such a spell is chosen and the pointer is on one of those foes, its squares are lit (warm for a cone, cold for a
// cube); a foe not among them is out of reach. A cast's `attack` cue (use "spell") carries the `area` it covered,
// and every screen flashes it.
//
//   AREA_COLOURS                          {cone, cube, flash}
//   previewArea(found, attack) -> {cells, colour} | null   found: the hover's thing; attack: the chosen item
//   outOfReach(attack, id) -> true when the chosen shape spell cannot be aimed at that foe
//   shapeWords(shape) -> "15-ft cone" | "15-ft cube"
//   flashOf(beat) -> {cells, colour} | null

export const AREA_COLOURS = { cone: "#ff8a3d", cube: "#7cc6ff", flash: "#ffe08a" };

const FEET_PER_SQUARE = 5;

function shaped(attack) {
  return Boolean(attack && attack.shape && attack.areas && !attack.spent);
}

export function previewArea(found, attack) {
  if (!shaped(attack) || !found || found.kind !== "figure") return null;
  const cells = attack.areas[found.id];
  if (!Array.isArray(cells) || !cells.length) return null;
  return { cells, colour: AREA_COLOURS[attack.shape.kind] || AREA_COLOURS.flash };
}

export function outOfReach(attack, id) {
  return shaped(attack) && !Array.isArray(attack.areas[id]);
}

export function shapeWords(shape) {
  return `${shape.size * FEET_PER_SQUARE}-ft ${shape.kind}`;
}

export function flashOf(beat) {
  if (!beat || beat.cue !== "attack" || beat.use !== "spell") return null;
  if (!Array.isArray(beat.area) || !beat.area.length) return null;
  const kind = beat.shape && beat.shape.kind;
  return { cells: beat.area, colour: AREA_COLOURS[kind] || AREA_COLOURS.flash };
}
