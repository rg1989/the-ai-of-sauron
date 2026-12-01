// The painted cards of the board are plants (SPEC section 8: "painted plant cards, scenery only"): trees, bushes,
// flowers, ferns, grass, hedges, reeds and mushrooms. Every other piece a zone puts on a square, sprinkles or trims a
// house with (a fence, a gate, a trough, a ladder, a cart, a sign, a crystal, a heap of rubble) stands as its 3D form
// (forms.js). A piece that is neither a plant nor has a form is an error that names it: nothing is drawn flat in its
// place. Pure: no three.js, no DOM.
//
//   isPlant(info) -> bool                              info: the kit index's piece; a plant has a PLANT tag
//   piecesNamed(props, signs) -> [id]                  the pieces of kit.js propsOf(...) and the recipes' signs
//   lacking(ids, pieces, forms = FORMS) -> [id]        those neither plants nor formed, sorted
//   splitCards(cards, pieces, map, forms = FORMS) -> {cards, solids}
//     cards: as scatter.js and trim.js make them (trim's have `face`, the way out of their wall in degrees:
//     0 south, 90 east). -> cards: the plants, and the plants on top of a form (a planter's flowers); solids: as
//     tile-models.js makes them {model | set, at, turn, scale, squash, bright, stretch, up, cell}

import { FORMS } from "./forms.js";
import { NONE } from "./kit.js";
import { seeded } from "./scatter.js";
import { towardOpen } from "./tile-models.js";
import { tileAt } from "./tiles.js";

export { FORMS };

const PLANT = new Set(["tree", "bush", "flower", "flowers", "fern", "grass", "hedge", "bog", "mushroom"]);
const QUARTER = 90;

export function isPlant(info) {
  return (info?.tags || []).some((tag) => PLANT.has(tag));
}

export function piecesNamed(props, signs = []) {
  const lists = [
    ...Object.values(props.props || {}),
    ...(props.areas || []).flatMap((area) => Object.values(area.props || {})),
    ...(props.sprinkle || []).map((rule) => rule.pieces),
    ...Object.values(props.trim || {}),
    Object.values(props.at || {}),
    (props.items || []).map((item) => item.piece),
    signs,
  ];
  return [...new Set(lists.flat())].filter((id) => id && id !== NONE).sort();
}

export function lacking(ids, pieces, forms = FORMS) {
  const unformed = ids.filter((id) => !isPlant(pieces[id]) && !forms[id]);
  return [...new Set(unformed)].sort();
}

// A square of a row or a column of like squares (a run of railings) lies along it: 0 along a row, 90 down a column,
// null when it stands alone or at a corner.
function alongLine(map, [x, y]) {
  const tile = tileAt(map, x, y);
  const like = (dx, dy) => tileAt(map, x + dx, y + dy) === tile;
  const row = like(1, 0) || like(-1, 0);
  const column = like(0, 1) || like(0, -1);
  if (row === column) return null;
  return row ? 0 : QUARTER;
}

// Turned square to its lane: toward the open squares beside it, in the nearest quarter turn.
function squareToLane(map, [x, y]) {
  const toward = towardOpen(map, x, y) ?? 0;
  return Math.round(toward / QUARTER) * QUARTER;
}

// The way a model faces, in degrees (0: south, 90: east).
function turnOf(card, form, map) {
  const extra = form.turn || 0;
  if (card.face !== undefined) return card.face + extra;
  if (form.face === "line") return (alongLine(map, card.cell) ?? squareToLane(map, card.cell)) + extra;
  if (form.face === "open") return squareToLane(map, card.cell) + extra;
  const random = seeded(card.cell[0] * 7349 + card.cell[1] * 9161 + 5);
  random(); // the first number of a seed is close to the seed: skip it
  return Math.round(random() * 360);
}

// A shift in the model's own frame, turned with it (three.js: a turn about the up axis).
function turned([sx, sz], turn) {
  const angle = (turn * Math.PI) / 180;
  return [sx * Math.cos(angle) + sz * Math.sin(angle), -sx * Math.sin(angle) + sz * Math.cos(angle)];
}

function placeOf(card, form, turn) {
  if (card.face !== undefined) {
    const angle = (card.face * Math.PI) / 180;
    const out = form.out || 0;
    return [card.x + Math.sin(angle) * out, card.z + Math.cos(angle) * out];
  }
  if (!form.face) return [card.x, card.z];
  const [sx, sz] = turned(form.shift || [0, 0], turn);
  return [card.cell[0] + 0.5 + sx, card.cell[1] + 0.5 + sz];
}

function solidOf(card, info, form, map) {
  const turn = turnOf(card, form, map);
  const solid = {
    at: placeOf(card, form, turn),
    turn,
    scale: (form.scale * card.tall) / info.tall,
    bright: 1,
    stretch: 1,
    up: card.up || 0,
    cell: card.cell,
  };
  if (form.set) solid.set = form.set;
  else solid.model = form.model;
  if (form.squash) solid.squash = form.squash;
  if (form.tint) solid.tint = form.tint;
  if (card.trim) solid.trim = true; // it hangs on a wall: it hides with it (against.js tagOnWall)
  return solid;
}

// The plant card on top of a form, as tall against the plant as the form is against its piece.
function plantOn(card, info, solid, plant) {
  const size = card.tall / info.tall;
  return {
    piece: plant.piece,
    x: solid.at[0],
    z: solid.at[1],
    up: solid.up + plant.up * size,
    tall: plant.tall * size,
    mirror: !!card.mirror,
    hue: card.hue,
    cell: card.cell,
    ...(card.trim ? { trim: true } : {}),
  };
}

export function splitCards(cards, pieces, map, forms = FORMS) {
  const plants = [];
  const solids = [];
  for (const card of cards) {
    const info = pieces[card.piece];
    const form = forms[card.piece];
    if (isPlant(info)) {
      plants.push(card);
      continue;
    }
    if (!form) throw new Error(`the piece ${card.piece} is not a plant and has no 3D form (forms.js)`);
    const solid = solidOf(card, info, form, map);
    solids.push(solid);
    if (form.plant) plants.push(plantOn(card, info, solid, form.plant));
  }
  return { cards: plants, solids };
}
