// The kit: the library of paintings and recipes a diorama is built from. Pure: no three.js, no DOM.
// The index (content/kit/index.json) lists the pieces; a recipe (content/kit/recipes/<id>.json) says how a kind of
// building is put together; a zone's "diorama" block says which recipe each building wears and which piece each tile
// shows. Every piece a zone names must be in the kit: there are no stand-ins. A missing piece or recipe is an error
// that names it (missing() lists them all, kitError() makes the error).
//
//   has(index, id), urlOf(index, id)             urlOf throws for a piece the kit does not have
//   recipePieces(recipe)                         -> the ids of the pieces a recipe names
//   recipeIds(block)                             -> every recipe id a block names (its usual one first)
//   recipeOf(building, block, recipes)           -> the recipe a building wears: its own, else the block's usual one
//   massRecipe(part, recipes)                    -> the recipe of a block's "rock" or "drop", or null
//   piecesOf(ids, index)                         -> the ids; "tree-*" stands for every cut-out whose name starts with
//                                                   "tree-"; a piece named twice is picked twice as often
//   propsOf(block, index)                        -> {props, at, items, areas, sprinkle, trim} with the stars spelled out
//   missing(block, recipes, index)               -> every recipe and piece the block names that the kit lacks, sorted
//   kitError(zoneId, names)                      -> an Error naming them

export const KIT_ROOT = "/art/kit/";
export const NONE = "none"; // in a block's "at" or a list: this square shows no piece
const USUAL = "cottage";

export function has(index, id) {
  return !!index?.pieces?.[id]?.file;
}

export function urlOf(index, id) {
  if (!has(index, id)) throw new Error(`the kit has no piece "${id}"`);
  return KIT_ROOT + index.pieces[id].file;
}

export function recipePieces(recipe) {
  if (!recipe) return [];
  const { walls, roof, under } = recipe;
  const ids = [walls?.piece, walls?.inside, roof?.piece, roof?.gable, recipe.door, recipe.window];
  ids.push(under?.piece, recipe.sign);
  return [...new Set(ids.filter(Boolean))];
}

export function recipeIds(block) {
  const ids = [block.recipe || USUAL, ...(block.buildings || []).map((b) => b.recipe)];
  ids.push(block.rock?.recipe, block.drop?.recipe);
  return [...new Set(ids.filter(Boolean))];
}

export function recipeOf(building, block, recipes) {
  const id = building.recipe || block.recipe || USUAL;
  if (!recipes[id]) throw new Error(`the kit has no recipe "${id}" (building ${building.id})`);
  return recipes[id];
}

export function massRecipe(part, recipes) {
  if (!part) return null;
  if (!recipes[part.recipe]?.walls) throw new Error(`the kit has no rock or drop recipe "${part.recipe}"`);
  return recipes[part.recipe];
}

const isKind = (id) => id.endsWith("-*");

function ofKind(kind, index) {
  const start = kind.slice(0, -1); // "tree-"
  return Object.keys(index?.pieces || {})
    .filter((id) => id.startsWith(start) && index.pieces[id].type === "cutout" && has(index, id))
    .sort();
}

// A kind with a star is every cut-out of that kind; "none" leaves a share of the squares bare.
export function piecesOf(ids, index) {
  return ids.flatMap((id) => (isKind(id) ? ofKind(id, index) : [id]));
}

function spelled(byTile, index) {
  const out = {};
  for (const [tile, ids] of Object.entries(byTile || {})) {
    const there = piecesOf(ids, index);
    if (there.length) out[tile] = there;
  }
  return out;
}

export function propsOf(block, index) {
  const sprinkle = (block.sprinkle || []).map((rule, salt) => ({
    ...rule,
    pieces: piecesOf(rule.pieces, index),
    salt, // its place in the block: the seed of its squares
  }));
  const trim = {};
  for (const [kind, ids] of Object.entries(block.trim || {})) trim[kind] = piecesOf(ids, index);
  return {
    props: spelled(block.props, index),
    at: { ...(block.at || {}) },
    items: [...(block.items || [])],
    areas: (block.areas || []).map((area) => ({ box: area.box, props: spelled(area.props, index) })),
    sprinkle: sprinkle.filter((rule) => rule.pieces.length),
    trim,
  };
}

// Every piece id a block names, stars and "none" left out.
function namedPieces(block, recipes) {
  const named = new Set();
  for (const id of recipeIds(block)) recipePieces(recipes[id]).forEach((piece) => named.add(piece));
  const lists = [
    ...Object.values(block.props || {}),
    ...(block.areas || []).flatMap((area) => Object.values(area.props || {})),
    ...(block.sprinkle || []).map((rule) => rule.pieces),
    ...Object.values(block.trim || {}),
    Object.values(block.at || {}),
    (block.items || []).map((item) => item.piece),
  ];
  lists.flat().forEach((id) => named.add(id));
  return [...named].filter((id) => id !== NONE && !isKind(id));
}

export function missing(block, recipes, index) {
  const recipesLacking = recipeIds(block)
    .filter((id) => !recipes[id])
    .map((id) => `recipe ${id}`);
  const pieces = namedPieces(block, recipes).filter((id) => !has(index, id));
  return [...recipesLacking, ...pieces].sort();
}

export function kitError(zoneId, names) {
  return new Error(`the zone ${zoneId} names what the kit does not have: ${names.join(", ")}`);
}
