// The kit (web/js/board/diorama/kit.js): recipes and pieces of a zone's diorama block. Ported from the old
// kit.test.mjs; the stand-ins are gone: what the kit lacks is listed, and the board refuses the zone.
import assert from "node:assert/strict";
import test from "node:test";

import {
  has,
  kitError,
  massRecipe,
  missing,
  piecesOf,
  propsOf,
  recipeIds,
  recipeOf,
  recipePieces,
  urlOf,
} from "../../web/js/board/diorama/kit.js";

const index = {
  pieces: {
    "wall-timber": { type: "wall", file: "pieces/wall-timber.jpg" },
    "roof-slate": { type: "roof", file: "pieces/roof-slate.jpg" },
    "door-round": { type: "door", file: "pieces/door-round.png" },
    "tree-oak": { type: "cutout", file: "pieces/tree-oak.png" },
  },
};
const cottage = {
  id: "cottage",
  walls: { piece: "wall-timber", tall: 1.6 },
  roof: { kind: "gable", piece: "roof-slate", gable: "gable-timber" },
  door: "door-round",
  window: null,
};
const plain = {
  id: "plain",
  walls: { piece: "wall-timber", tall: 1.6 },
  roof: { kind: "hip", piece: "roof-slate" },
};
const tower = {
  id: "tower",
  walls: { piece: "wall-stone", tall: 2.6 },
  roof: { kind: "hip", piece: "roof-slate" },
};
const block = {
  recipe: "plain",
  buildings: [{ id: "a", recipe: "tower" }, { id: "b" }],
  props: { tree: ["tree-oak", "tree-apple"], bush: ["bush-flower"] },
  at: { C3: "maypole", D4: "tree-oak", E5: "none" },
  items: [
    { piece: "lamp-post", at: [1, 1] },
    { piece: "tree-oak", at: [2, 2] },
  ],
};

test("a piece of the index has a URL under /art/kit/, and a missing one is an error that names it", () => {
  assert.equal(has(index, "tree-oak"), true);
  assert.equal(has(index, "maypole"), false);
  assert.equal(urlOf(index, "tree-oak"), "/art/kit/pieces/tree-oak.png");
  assert.throws(() => urlOf(index, "maypole"), /maypole/);
});

test("a recipe names its pieces, gable and sign included", () => {
  assert.deepEqual(recipePieces(cottage).sort(), ["door-round", "gable-timber", "roof-slate", "wall-timber"]);
  assert.deepEqual(recipePieces({ ...plain, sign: "sign-bakery" }).sort(), [
    "roof-slate",
    "sign-bakery",
    "wall-timber",
  ]);
});

test("a block names its usual recipe first, then its buildings', its rock's and its drop's, each once", () => {
  const cave = { ...block, rock: { recipe: "cave" }, drop: { recipe: "chasm" } };
  assert.deepEqual(recipeIds(cave), ["plain", "tower", "cave", "chasm"]);
  assert.deepEqual(recipeIds({}), ["cottage"]);
});

test("a building wears its own recipe, else the block's usual one; an unknown recipe is an error", () => {
  const recipes = { plain, tower };
  assert.equal(recipeOf({ id: "a", recipe: "tower" }, block, recipes), tower);
  assert.equal(recipeOf({ id: "b" }, block, recipes), plain);
  assert.throws(() => recipeOf({ id: "c", recipe: "castle" }, block, recipes), /castle/);
});

test("the recipe of a rock or a drop must have walls", () => {
  const cave = { id: "cave", walls: { piece: "wall-rock", tall: 0.8 }, roof: null };
  assert.equal(massRecipe({ tiles: ["cave-wall"], recipe: "cave" }, { cave }), cave);
  assert.equal(massRecipe(undefined, { cave }), null);
  assert.throws(() => massRecipe({ recipe: "landmark" }, { landmark: { walls: null } }), /landmark/);
});

test("missing lists every recipe and piece the kit lacks, once, sorted", () => {
  assert.deepEqual(missing(block, { plain, tower }, index), [
    "bush-flower",
    "lamp-post",
    "maypole",
    "tree-apple",
    "wall-stone",
  ]);
  assert.deepEqual(missing({ recipe: "cottage" }, {}, index), ["recipe cottage"]);
  assert.deepEqual(missing({ recipe: "cottage" }, { cottage }, index), ["gable-timber"]);
});

test("missing reads areas, sprinkles and trim too, and leaves out stars and none", () => {
  const more = {
    recipe: "plain",
    areas: [{ box: [0, 0, 2, 2], props: { tree: ["mushroom-giant"] } }],
    sprinkle: [{ tile: "grass", one_in: 9, pieces: ["flowers-wild", "none"] }],
    trim: { lean: ["cart-*", "woodpile"] },
  };
  assert.deepEqual(missing(more, { plain }, index), ["flowers-wild", "mushroom-giant", "woodpile"]);
});

test("kitError names the zone and what it lacks", () => {
  assert.match(
    kitError("thimblewick", ["maypole", "recipe tent"]).message,
    /thimblewick.*maypole, recipe tent/,
  );
});

const more = {
  pieces: {
    ...index.pieces,
    "tree-pine": { type: "cutout", file: "pieces/tree-pine.png" },
    "treehouse": { type: "cutout", file: "pieces/treehouse.png" },
    "tree-bark": { type: "wall", file: "pieces/tree-bark.jpg" },
    "cart-hand": { type: "cutout", file: "pieces/cart-hand.png" },
  },
};

test("a kind with a star stands for every cut-out of the kit whose name starts with that kind", () => {
  assert.deepEqual(piecesOf(["tree-*"], more), ["tree-oak", "tree-pine"]); // not treehouse, not a wall
  assert.deepEqual(piecesOf(["tree-*", "tree-pine"], more), ["tree-oak", "tree-pine", "tree-pine"]); // a weight
  assert.deepEqual(piecesOf(["bush-*", "none"], more), ["none"]);
});

test("props spell out the stars of props, areas, sprinkles and trim, and keep at and items as they are", () => {
  const props = propsOf(
    {
      props: { tree: ["tree-*"], bush: ["bush-*"] },
      areas: [{ box: [0, 0, 2, 2], props: { tree: ["tree-pine"] } }],
      sprinkle: [
        { tile: "grass", one_in: 9, pieces: ["bush-*"] },
        { tile: "swamp", one_in: 5, pieces: ["tree-*"] },
      ],
      trim: { lean: ["cart-*"] },
      at: { A1: "none" },
    },
    more,
  );
  assert.deepEqual(props.props, { tree: ["tree-oak", "tree-pine"] });
  assert.deepEqual(props.areas, [{ box: [0, 0, 2, 2], props: { tree: ["tree-pine"] } }]);
  assert.deepEqual(props.sprinkle, [
    { tile: "swamp", one_in: 5, pieces: ["tree-oak", "tree-pine"], salt: 1 },
  ]);
  assert.deepEqual(props.trim, { lean: ["cart-hand"] });
  assert.deepEqual(props.at, { A1: "none" });
  assert.deepEqual(props.items, []);
});
