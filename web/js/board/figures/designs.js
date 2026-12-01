// What a held or worn item looks like on a figure, read from the catalogue (pure: no three.js and no DOM). An
// owned item is {item, skin?} (docs/contracts.md section 1.6); its skin is a kit model or a shape built in
// code (props.js), with its tint, lean, length, grip and rest. Generalised from the old
// board3d/gear/designs.js: any figure, any slot, and every look is data in content/catalog/skins.json. A
// missing item or skin is an error.
//
//   skinOf(held, catalog) -> {id, ...skin entry}    catalog: {items, skins}
//   designOf(skin) -> {model | build, tint, turn, lean, length, grip, rest, crystal}
//       model    a kit model under art/kit/models/ ("props/Shield_Wooden.gltf"); build: a shape of props.js
//       tint     a colour number that multiplies the model's own colours, or null
//       turn     [x, y, z] radians (the skin gives degrees) it turns first, about the fixed x, then y, then z: a
//                generated model that came lying or tip down stands handle-down, long axis +Y, flat side +Z
//       lean     radians it turns about its x axis after the turn, before it is stood up (a shield laid flat)
//       length   its length as a part of the figure's height
//       grip     where the hand holds it, from its bottom end
//       rest     how it sits in the hand: "up" (staff), "forward" (blade), "side" (shield), "flat" (pie)
//       crystal  a built staff's crystal (false: a plain spear)
//       build "none": the figure's own model shows it (armour); nothing is drawn
//   SLOTS, boneFor(slot, bones) -> the bone of the slot (figures.json "bones"), null for a static model
//   OFFSETS, offsetFor(slot, entry) -> [x, y, z] in figure heights: where a static model carries it
//   heldList(holds, wears) -> [{slot, held}] in slot order (the body, worn armour, is the model's own look)
//   lyingTurn(rest) -> [x, y, z] radians: how it lies on the ground; GROUND: its length there, in squares

export const SLOTS = ["right", "left", "head", "back", "belt"];
export const RESTS = ["up", "forward", "side", "flat"];
export const BUILDS = ["staff", "bow", "dagger", "pie", "none"];
export const GROUND = 1.2; // squares: an item on the ground is its length times this long

// The model faces +Z: its right hand is on -X, its left on +X.
export const OFFSETS = {
  right: [-0.22, 0.42, 0.2],
  left: [0.22, 0.42, 0.2],
  head: [0, 1.0, 0],
  back: [0, 0.6, -0.2],
  belt: [0.2, 0.45, 0.1],
};

export function skinOf(held, catalog) {
  const item = catalog.items[held.item];
  if (!item) throw new Error(`no item "${held.item}" in the catalogue`);
  const id = held.skin || item.skin;
  const skin = catalog.skins[id];
  if (!skin) throw new Error(`no skin "${id}" for the item "${held.item}"`);
  return { id, ...skin };
}

function colourOf(tint) {
  if (tint === undefined || tint === null) return null;
  return parseInt(String(tint).replace("#", ""), 16);
}

// "none": the figure's own model shows it (armour); nothing is drawn.
const NOTHING = {
  model: null,
  build: "none",
  tint: null,
  turn: [0, 0, 0],
  lean: 0,
  length: 0,
  grip: 0,
  rest: "flat",
  crystal: false,
};

const radians = (degrees) => (degrees * Math.PI) / 180;

function turnOf(turn) {
  if (turn === undefined) return [0, 0, 0];
  const three = Array.isArray(turn) && turn.length === 3 && turn.every(Number.isFinite);
  if (!three) throw new Error(`a skin's turn is three numbers of degrees, not ${JSON.stringify(turn)}`);
  return turn.map(radians);
}

export function designOf(skin) {
  if (skin.build === "none") return { ...NOTHING };
  if (!skin.model && !skin.build) throw new Error("a skin needs a model or build");
  if (skin.build && !BUILDS.includes(skin.build)) throw new Error(`no build "${skin.build}"`);
  if (!(skin.length > 0)) throw new Error("a skin needs a length");
  if (!RESTS.includes(skin.rest)) throw new Error(`a skin needs a rest of ${RESTS.join(", ")}`);
  return {
    model: skin.model || null,
    build: skin.build || null,
    tint: colourOf(skin.tint),
    turn: turnOf(skin.turn),
    lean: radians(skin.lean || 0),
    length: skin.length,
    grip: skin.grip ?? 0.5,
    rest: skin.rest,
    crystal: skin.crystal !== false,
  };
}

function knownSlot(slot) {
  if (!SLOTS.includes(slot)) throw new Error(`no slot "${slot}" on a figure`);
}

export function boneFor(slot, bones) {
  knownSlot(slot);
  return bones?.[slot] || null;
}

export function offsetFor(slot, entry) {
  knownSlot(slot);
  return entry?.offsets?.[slot] || OFFSETS[slot];
}

// The body (worn armour, docs/heroes.md) is the figure's own model: nothing rides on a bone for it.
const ON_MODEL = ["body"];

export function heldList(holds, wears) {
  const all = { ...(wears || {}), ...(holds || {}) };
  ON_MODEL.forEach((slot) => delete all[slot]);
  Object.keys(all).forEach(knownSlot);
  return SLOTS.filter((slot) => all[slot]).map((slot) => ({ slot, held: all[slot] }));
}

export function lyingTurn(rest) {
  if (rest === "flat") return [0, 0, 0];
  if (rest === "side") return [-Math.PI / 2, 0, 0];
  return [0, 0, Math.PI / 2];
}
