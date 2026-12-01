// The set pieces of a diorama (web/js/board/diorama/set-files.js, set-pieces.js), cases ported from the old
// set-pieces.test.mjs. A set the kit does not have is an error that names it; a model that still does not come after
// its tries leaves its one decorative piece out (logged and listed), so one lost prop never blanks the board.
// No WebGL is needed: the modules only build three.js groups. The files are served from memory, and the soft disc
// of the lamps is drawn on a canvas that draws nothing.
import assert from "node:assert/strict";
import test from "node:test";

import * as THREE from "../../web/vendor/three/three.module.js";
import { cellsUnder } from "../../web/js/board/diorama/footprint.js";
import { METRE, footprintOf, loadBlockSets, loadSets } from "../../web/js/board/diorama/set-files.js";
import { lampsOf } from "../../web/js/board/diorama/set-melt.js";
import { makeSetPieces } from "../../web/js/board/diorama/set-pieces.js";

const SETS = {
  "stall": {
    id: "stall",
    size: [3.2, 1.5],
    parts: [
      { model: "props/Stall.gltf", at: [0, 0, 0] },
      { model: "props/Shelf.gltf", at: [0.5, 0.85, 0] },
    ],
    glows: [{ at: [0, 1, 0] }],
  },
  "bookcase": { id: "bookcase", size: [1, 0.5], parts: [{ model: "props/Shelf.gltf", at: [0, 0, 0] }] },
  "no-size": { id: "no-size", parts: [{ model: "props/Shelf.gltf", at: [0, 0, 0] }] },
  "broken": { id: "broken", size: [1, 1], parts: [{ model: "props/Gone.gltf", at: [0, 0, 0] }] },
};
const MODELS = new Set(["props/Stall.gltf", "props/Shelf.gltf", "props/Barrel.gltf"]);
const BOX_MODEL = JSON.stringify({
  asset: { version: "2.0" },
  scene: 0,
  scenes: [{ nodes: [0] }],
  nodes: [{ name: "part", mesh: 0 }],
  meshes: [{ primitives: [{ attributes: { POSITION: 0 } }] }],
  accessors: [{ bufferView: 0, componentType: 5126, count: 3, type: "VEC3", min: [0, 0, 0], max: [1, 1, 0] }],
  bufferViews: [{ buffer: 0, byteLength: 36 }],
  buffers: [
    {
      byteLength: 36,
      uri: `data:application/octet-stream;base64,${Buffer.from(new Float32Array([0, 0, 0, 1, 0, 0, 0, 1, 0]).buffer).toString("base64")}`,
    },
  ],
});

const fetched = [];
function serve(url) {
  const set = url.match(/^\/content\/kit\/sets\/(.+)\.json$/);
  if (set && SETS[set[1]]) return new Response(JSON.stringify(SETS[set[1]]));
  const model = url.match(/^\/art\/kit\/models\/(.+)$/);
  if (model && MODELS.has(model[1])) return new Response(BOX_MODEL);
  if (url.startsWith("data:")) return new Response(Buffer.from(url.split(",")[1], "base64"));
  return new Response("not found", { status: 404 });
}

// The page's own globals, as far as the modules use them: fetch, Request and ProgressEvent (three's file loader)
// and a canvas (the lamps' soft disc).
globalThis.Request = class {
  constructor(url) {
    this.url = url;
  }
};
globalThis.ProgressEvent ??= class extends Event {};
globalThis.fetch = async (input) => {
  const url = typeof input === "string" ? input : input.url;
  fetched.push(url);
  return serve(url);
};
const brush = { createRadialGradient: () => ({ addColorStop() {} }), fillRect() {} };
globalThis.document = { createElement: () => ({ getContext: () => brush }) };

test("the sets a list names load once each, from /content/kit/sets/", async () => {
  fetched.length = 0;
  const sets = await loadSets(["stall", "bookcase", "stall"]);
  assert.deepEqual([...sets.keys()], ["stall", "bookcase"]);
  assert.ok(fetched.includes("/content/kit/sets/stall.json"));
});

test("a set the kit does not have is an error that names it", async () => {
  await assert.rejects(loadSets(["stall", "gone-set"]), /gone-set/);
});

test("a set with no size is an error: its footprint cannot be worked out", async () => {
  await assert.rejects(loadSets(["no-size"]), /no-size.*size/);
});

test("a placed model that names no set is an error that shows the entry", async () => {
  await assert.rejects(loadBlockSets({ models: [{ sett: "stall", at: [8.5, 8.5] }] }), /sett/);
  await assert.rejects(loadBlockSets({ models: [{ set: "", at: [1, 1] }] }), /names no set/);
});

test("a zone's models and tiles3d sets load; the squares under a set are its footprint", async () => {
  const block = {
    models: [{ set: "stall", at: [4.5, 4.5] }],
    tiles3d: { bookshelf: [{ set: "bookcase" }], barrel: [{ model: "props/Barrel.gltf" }] },
  };
  const { sets, placed } = await loadBlockSets(block);
  assert.deepEqual([...sets.keys()].sort(), ["bookcase", "stall"]);
  assert.deepEqual(placed, block.models);
  const clear = placed.flatMap((entry) => cellsUnder(footprintOf(entry, sets)));
  assert.ok(clear.length > 0 && clear.every(([x, y]) => x < 8 && y < 8));
});

test("the pieces stand where the zone says: one pointer box each, with its set or its model", async () => {
  const sets = await loadSets(["stall", "bookcase"]);
  const singles = [
    { model: "props/Barrel.gltf", at: [1.5, 1.5], cell: [1, 1] },
    { set: "bookcase", at: [1.5, 6.5], cell: [1, 6] },
  ];
  const pieces = makeSetPieces(new THREE.Scene(), {});
  await pieces.build([{ set: "stall", at: [4.5, 4.5] }], sets, singles);
  const boxes = pieces.columns();
  assert.deepEqual(
    boxes.map((box) => box.cell),
    [
      [1, 1],
      [1, 6],
      [4, 4],
    ],
  );
  assert.deepEqual(
    boxes.map((box) => box.set || box.model),
    ["props/Barrel.gltf", "bookcase", "stall"],
  );
});

test("a set that stands on the top of the rock stands up there, its glow with it, as small as the set", async () => {
  const sets = await loadSets(["bookcase", "stall"]);
  const pieces = makeSetPieces(new THREE.Scene(), {});
  await pieces.build([], sets, [{ set: "bookcase", at: [1.5, 1.5], up: 0.8, cell: [1, 1] }]);
  const [box] = pieces.columns();
  assert.ok(Math.abs(box.top - (0.8 + METRE)) < 1e-6, `${box.top}`); // the box model is 1 m tall
  const [glow] = lampsOf({ at: [4.5, 4.5], up: 0.8, scale: 0.5 }, SETS.stall);
  assert.ok(Math.abs(glow.y - (0.8 + METRE * 0.5)) < 1e-9);
  assert.equal(glow.size, 0.75);
});

test("a model that does not load leaves its piece out, logged and listed: the board still stands", async () => {
  const sets = await loadSets(["broken", "bookcase"]);
  const logged = [];
  const pieces = makeSetPieces(new THREE.Scene(), {}, { error: (text) => logged.push(String(text)) });
  await pieces.build([{ set: "broken", at: [2.5, 2.5] }], sets, [
    { set: "bookcase", at: [1.5, 1.5], cell: [1, 1] },
  ]);
  assert.deepEqual(
    pieces.columns().map((box) => box.set),
    ["bookcase"],
  );
  assert.deepEqual(pieces.missing(), ["broken"]);
  assert.ok(logged.some((text) => /props\/Gone\.gltf/.test(text)));
  await pieces.build([], sets, [{ model: "props/Lost.gltf", at: [1, 1] }]);
  assert.deepEqual(pieces.missing(), ["props/Lost.gltf"]);
});

test("a piece that hangs outside a building hides while that building is open, and takes no pointer", async () => {
  const sets = await loadSets(["bookcase"]);
  const scene = new THREE.Scene();
  const pieces = makeSetPieces(scene, {});
  await pieces.build([{ set: "bookcase", at: [3.5, 3.5], outside: "mill" }], sets);
  assert.deepEqual(pieces.columns(), []);
  const batch = () => scene.children[0].children.find((group) => group.userData.outside === "mill");
  assert.equal(batch().visible, true);
  pieces.setOpen(new Set(["mill"]));
  assert.equal(batch().visible, false);
});
