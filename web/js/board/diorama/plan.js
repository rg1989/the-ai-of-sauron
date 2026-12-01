// The plan of a zone's scenery: what stands where, worked out from the zone, the kit and the sets before any mesh
// is made. Pure: no three.js meshes, no DOM, so Node can check a whole zone. A recipe or a piece the kit does not
// have is an error that names them all (kit.js).
//
//   scenePlan(zone, {index, recipes, sets, placed}) -> {buildings, plans, parts, cards, placed, singles, pieces}
//     plans: [{building, recipe, graph}] (buildings.js, kit.js, wall-plan.js); parts: {rock, drop}: null or {tiles, recipe}
//     cards: the painted cards, plants only (scatter.js, trim.js, solids.js); placed: the zone's set entries, each
//     with the square the pointer means (the named object under its footprint) and its brightness; singles: the
//     models of the tiles (tile-models.js) and the 3D forms of the pieces that are not plants (solids.js), which may
//     name sets the block does not; pieces: every piece id whose painting the scene needs
// A piece the zone puts down that is neither a plant nor has a 3D form is an error that names them all.

import { againstWalls, tagAgainst, tagOnWall } from "./against.js";
import { buildingsOf } from "./buildings.js";
import { cellsUnder } from "./footprint.js";
import { kitError, massRecipe, missing, propsOf, recipeOf, recipePieces } from "./kit.js";
import { cellsOf } from "./mass.js";
import { plantsBeyond } from "./beyond-plants.js";
import { cellName, cutoutsOf } from "./scatter.js";
import { METRE, footprintOf } from "./set-files.js";
import { lacking, piecesNamed, splitCards } from "./solids.js";
import { tileModels } from "./tile-models.js";
import { trimOf } from "./trim.js";
import { wallPlans } from "./wall-plan.js";

const keyOf = (x, y) => `${x},${y}`;

// A mass of the map: its tiles, and squares it takes besides them ("cells": [[x, y], ...], the squares under a
// plank bridge over a chasm: the chasm runs on under the bridge, so the 3D deck spans a real drop).
function partsOf(block, recipes) {
  const part = (spec) =>
    spec ? { tiles: spec.tiles, cells: spec.cells || [], recipe: massRecipe(spec, recipes) } : null;
  return { rock: part(block.rock), drop: part(block.drop) };
}

// The levels of a zone's ground: upAt(x, y), the top of the rock on a rock square and 0 elsewhere; holes, the
// squares of the drop ("x,y").
function levelsOf(zone, parts) {
  const cellsIn = (part) => [...cellsOf(zone, part.tiles), ...part.cells];
  const keys = (part) => new Set(part ? cellsIn(part).map(([x, y]) => keyOf(x, y)) : []);
  const rock = keys(parts.rock);
  const tall = parts.rock ? parts.rock.recipe.walls.tall : 0;
  return { upAt: (x, y) => (rock.has(keyOf(x, y)) ? tall : 0), holes: keys(parts.drop) };
}

// Every piece put down could be drawn: a plant as a card, anything else as its 3D form.
function checkForms(zone, plans, props, pieces) {
  const signs = plans.filter(({ recipe }) => recipe?.dress && recipe.sign).map(({ recipe }) => recipe.sign);
  const unformed = lacking(piecesNamed(props, signs), pieces);
  if (!unformed.length) return;
  const names = unformed.join(", ");
  throw new Error(
    `the zone ${zone.id} puts down what is neither a plant nor a 3D form (solids.js): ${names}`,
  );
}

// Every piece of a zone on its levels: the pieces of its squares, its items and the trim of its houses; the plants
// as cards, the rest as 3D models. Nothing is scattered on the clear squares (those under a set piece). A card over a
// drop floats: it gets no shadow.
function cardsOf(zone, plans, index, levels, clear) {
  const props = propsOf(zone.diorama, index);
  checkForms(zone, plans, props, index.pieces);
  const trim = trimOf(zone, plans, props.trim, index.pieces);
  const squares = cutoutsOf(zone, { ...props, clear }, index.pieces, levels.upAt);
  squares.push(...plantsBeyond(zone, props, index.pieces)); // the wood goes on past the edge
  for (const item of trim) item.up ??= levels.upAt(item.cell[0], item.cell[1]);
  const split = splitCards([...squares, ...trim], index.pieces, zone);
  for (const card of split.cards) card.floats = levels.holes.has(keyOf(card.cell[0], card.cell[1]));
  return split;
}

// The squares no tile model may stand on: those under a set piece and those the zone gives a piece of its own.
function bareSquares(zone, clear) {
  const bare = new Set(clear.map(([x, y]) => keyOf(x, y)));
  const own = zone.diorama.at || {};
  for (let y = 0; y < zone.height; y++) {
    for (let x = 0; x < zone.width; x++) {
      if (own[cellName(x, y)]) bare.add(keyOf(x, y));
    }
  }
  return bare;
}

// The square the pointer means over a set piece: the named thing under its footprint when there is one (the old
// well's middle stands a little off its own square), else the square its middle stands on.
function pointedAt(zone, sets) {
  return (entry) => {
    const named = cellsUnder(footprintOf(entry, sets)).filter(([x, y]) => zone.objects?.[cellName(x, y)]);
    return named.length === 1 ? { ...entry, cell: named[0] } : entry;
  };
}

function piecesOf(plans, parts, cards) {
  const recipes = [...plans.map((plan) => plan.recipe), parts.rock?.recipe, parts.drop?.recipe];
  // a recipe's sign stands as a 3D model (solids.js): its painting is not needed
  const ids = recipes.flatMap((recipe) => recipePieces(recipe).filter((id) => id !== recipe?.sign));
  return [...new Set([...ids, ...cards.map((card) => card.piece)])];
}

// The size of each set in squares at scale 1: along a wall (its width) and out of it (its depth).
function sizesOf(sets) {
  const sizes = {};
  for (const [id, set] of sets || []) sizes[id] = { wide: set.size[0] * METRE, deep: set.size[1] * METRE };
  return sizes;
}

export function scenePlan(zone, { index, recipes, sets, placed }) {
  const block = zone.diorama;
  if (!block) throw new Error(`the zone ${zone.id} has no diorama block`);
  const lacking = missing(block, recipes, index);
  if (lacking.length) throw kitError(zone.id, lacking);
  const buildings = buildingsOf(zone);
  const plans = buildings.map((building) => ({ building, recipe: recipeOf(building, block, recipes) }));
  const graphs = wallPlans(zone, plans);
  for (const plan of plans) plan.graph = graphs.get(plan.building.id) || null;
  const parts = partsOf(block, recipes);
  const clear = placed.flatMap((entry) => cellsUnder(footprintOf(entry, sets)));
  const { cards, solids } = cardsOf(zone, plans, index, levelsOf(zone, parts), clear);
  // "bright" in a block makes all its 3D models lighter: a cave lit by torches has little light to give.
  const lighter = (item) => ({ ...item, bright: (item.bright || 1) * (block.bright || 1) });
  const models = tileModels(zone, block.tiles3d || {}, bareSquares(zone, clear), METRE);
  const tiles = againstWalls(models, plans, sizesOf(sets)); // a bookcase flush with the wall nearest it
  const singles = [...tiles, ...tagOnWall(solids, plans)].map(lighter); // trim hides with its wall
  return {
    buildings,
    plans,
    parts,
    cards: tagOnWall(cards, plans),
    placed: tagAgainst(placed.map(lighter).map(pointedAt(zone, sets)), plans), // a hearth sinks with its wall
    singles,
    pieces: piecesOf(plans, parts, cards),
  };
}
