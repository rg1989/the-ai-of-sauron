// The painted cards are plants; every other piece a zone or the trim puts down stands as a 3D model
// (web/js/board/diorama/solids.js). SPEC section 8: "painted plant cards (scenery only)".
import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";

import { FORMS, isPlant, lacking, piecesNamed, splitCards } from "../../web/js/board/diorama/solids.js";

const pieces = {
  "tree-oak": { tall: 3, tags: ["tree"] },
  "bush-rose": { tall: 0.8, tags: ["bush"] },
  "mushroom-glow": { tall: 0.5, tags: ["mushroom", "light", "cave"] },
  "gate-garden": { tall: 0.8, tags: ["dressing", "gate"] },
  "cart-hand": { tall: 0.8, tags: ["dressing", "lean"] },
  "crystal-teal": { tall: 1.3, tags: ["crystal", "light"] },
  "chest-iron": { tall: 0.6, tags: ["chest"] },
  "trough-water": { tall: 0.6, tags: ["dressing", "yard"] },
  "planter-box": { tall: 0.45, tags: ["dressing", "planter"] },
};
const forms = {
  "gate-garden": { model: "kenney-nature-kit/fence_gate.glb", scale: 0.8, face: "line" },
  "trough-water": { model: "props/FarmCrate_Empty.gltf", scale: 1, face: "open" },
  "planter-box": {
    model: "props/FarmCrate_Empty.gltf",
    scale: 1,
    out: 0.1,
    plant: { piece: "bush-rose", up: 0.2, tall: 0.4 },
  },
  "cart-hand": { model: "quaternius-lowpoly-village/Cart.glb", scale: 1, turn: 90, out: 0.3 },
  "crystal-teal": { set: "crystal-teal", scale: 0.6 },
};
// A lane of dirt runs down column 2; the gate stands across it on row 1, railings beside it.
const map = {
  width: 4,
  height: 3,
  legend: { "#": "wall", ".": "grass", "|": "railing", ",": "dirt", "T": "tree" },
  rows: ["T|,T", "T|,T", "T|,T"],
};

test("a plant is a piece with a plant tag; a gate, a cart, a crystal or a chest is not", () => {
  assert.ok(isPlant(pieces["tree-oak"]));
  assert.ok(isPlant(pieces["bush-rose"]));
  assert.ok(isPlant(pieces["mushroom-glow"]));
  for (const id of ["gate-garden", "cart-hand", "crystal-teal", "chest-iron"])
    assert.ok(!isPlant(pieces[id]), id);
});

test("the pieces a block names are the ones it scatters, places, sprinkles and trims, and the signs", () => {
  const props = {
    props: { tree: ["tree-oak"] },
    at: { B2: "gate-garden", C3: "none" },
    items: [{ piece: "chest-iron", at: [1, 1] }],
    areas: [{ box: [0, 0, 2, 2], props: { bush: ["bush-rose"] } }],
    sprinkle: [{ tile: "cave-wall", pieces: ["crystal-teal", "mushroom-glow"] }],
    trim: { lean: ["cart-hand"] },
  };
  assert.deepEqual(piecesNamed(props, ["sign-loaf"]), [
    "bush-rose",
    "cart-hand",
    "chest-iron",
    "crystal-teal",
    "gate-garden",
    "mushroom-glow",
    "sign-loaf",
    "tree-oak",
  ]);
});

test("a piece that is neither a plant nor has a 3D form is lacking; plants and formed pieces are not", () => {
  const ids = ["tree-oak", "gate-garden", "chest-iron", "crystal-teal", "chest-iron"];
  assert.deepEqual(lacking(ids, pieces, forms), ["chest-iron"]);
});

test("plants stay cards; every other piece becomes a 3D model on the same square at the same level", () => {
  const cards = [
    { piece: "tree-oak", x: 0.5, z: 0.5, up: 0, tall: 3, cell: [0, 0] },
    { piece: "crystal-teal", x: 3.4, z: 2.6, up: 1.2, tall: 1.3 * 1.1, cell: [3, 2] },
  ];
  const split = splitCards(cards, pieces, map, forms);
  assert.deepEqual(
    split.cards.map((card) => card.piece),
    ["tree-oak"],
  );
  const [crystal] = split.solids;
  assert.equal(crystal.set, "crystal-teal");
  assert.deepEqual([crystal.at, crystal.up, crystal.cell], [[3.4, 2.6], 1.2, [3, 2]]);
  assert.ok(Math.abs(crystal.scale - 0.66) < 1e-9, "a card drawn 10% taller is a model 10% bigger");
  assert.deepEqual(splitCards(cards, pieces, map, forms), split, "the same on every load");
});

test("a gate on a square of its own stands in its middle, along its column of railings", () => {
  const card = { piece: "gate-garden", x: 1.45, z: 1.55, up: 0, tall: 0.8, cell: [1, 1] };
  const [gate] = splitCards([card], pieces, map, forms).solids;
  assert.equal(gate.model, "kenney-nature-kit/fence_gate.glb");
  assert.deepEqual(gate.at, [1.5, 1.5]);
  assert.equal(gate.turn, 90); // its length (the model's x) runs down the column
  const row = { ...map, rows: ["TTTT", "T||T", "T,,T"] };
  assert.equal(splitCards([card], pieces, row, forms).solids[0].turn, 0, "along a row of railings");
});

test("a trough on a square of its own faces the open squares beside it, in a quarter turn", () => {
  // the lane is east of it and, past a corner, south-east: it still turns square to the lane
  const yard = { ...map, rows: ["TTTT", "Tx,T", "TT,T"], legend: { ...map.legend, x: "crate" } };
  const card = { piece: "trough-water", x: 1.5, z: 1.5, up: 0, tall: 0.6, cell: [1, 1] };
  const [trough] = splitCards([card], pieces, yard, forms).solids;
  assert.equal(trough.turn, 90);
});

test("a planter is a 3D box with its flowers on top of it as a plant card", () => {
  const card = {
    piece: "planter-box",
    x: 2.5,
    z: 1.14,
    up: 0,
    tall: 0.45,
    cell: [2, 0],
    face: 0,
    hue: [1, 1, 1],
  };
  const split = splitCards([card], pieces, map, forms);
  assert.equal(split.solids[0].model, "props/FarmCrate_Empty.gltf");
  const [flowers] = split.cards;
  assert.equal(flowers.piece, "bush-rose");
  assert.deepEqual(flowers.cell, [2, 0]);
  assert.deepEqual([flowers.x, flowers.z], split.solids[0].at);
  assert.deepEqual([flowers.up, flowers.tall], [0.2, 0.4]);
});

test("a thing leant on a wall faces out from it, standing out by its own depth", () => {
  // trim.js: a cart just outside a south wall faces south (0 degrees)
  const card = { piece: "cart-hand", x: 2.5, z: 1.14, up: 0, tall: 0.8, cell: [2, 0], face: 0 };
  const [cart] = splitCards([card], pieces, map, forms).solids;
  assert.equal(cart.turn, 90, "turned to stand along its wall");
  assert.deepEqual(
    cart.at.map((v) => Math.round(v * 100) / 100),
    [2.5, 1.44],
  );
});

test("every 3D form names a model or a set and a size; the flowers on one are a plant of the kit", () => {
  const kit = JSON.parse(fs.readFileSync(new URL("../../content/kit/index.json", import.meta.url))).pieces;
  for (const [id, form] of Object.entries(FORMS)) {
    assert.ok(!!form.model !== !!form.set, `${id}: a model or a set`);
    assert.ok(form.scale > 0, `${id}: a scale`);
    assert.ok(!form.face || ["open", "line"].includes(form.face), `${id}: ${form.face}`);
    if (form.plant) assert.ok(isPlant(kit[form.plant.piece]), `${id}: ${form.plant.piece}`);
  }
});
