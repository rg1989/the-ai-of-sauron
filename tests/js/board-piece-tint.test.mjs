// Every piece of a building and a room can be tinted from data (docs/notes/last-look.md piece 1): a recipe's
// "doorTint", "windowTint" and roof "gableTint"; a zone's tiles3d choice, run or top "tint"; a zone's models entry
// "tint". A tint is "#rrggbb" and multiplies the piece's own colours, on that piece's own material, never on a shared
// one. Without a tint a piece is exactly as before. Built in node as board-houses.test.mjs does.
import assert from "node:assert/strict";
import test from "node:test";

import * as THREE from "../../web/vendor/three/three.module.js";
import { buildingsOf } from "../../web/js/board/diorama/buildings.js";
import { makeHouses } from "../../web/js/board/diorama/houses.js";
import { melted, partOf } from "../../web/js/board/diorama/set-melt.js";
import { makeAll } from "../../web/js/board/diorama/set-stand.js";
import { tileModels } from "../../web/js/board/diorama/tile-models.js";
import { wallPlans } from "../../web/js/board/diorama/wall-plan.js";

const pen = { createRadialGradient: () => ({ addColorStop() {} }), fillRect() {} };
globalThis.document ??= { createElement: () => ({ getContext: () => pen }) };

const legend = {
  ".": "grass",
  "#": "wall",
  "+": "door",
  "w": "window",
  "_": "floor-wood",
  "t": "table",
  "o": "barrel",
};
const house = {
  width: 7,
  height: 5,
  legend,
  rows: [".......", ".##w##.", ".#_t_#.", ".##+##.", "......."],
};
const BASE = {
  walls: { piece: "wall", tall: 2 },
  roof: { kind: "gable", piece: "roof", gable: "gable", pitch: 35, overhang: 0.2, tile: 2, max: 3 },
  door: "door",
  window: "window",
  dress: false,
};
const textures = new Map();
const kit = {
  texture: (id) => (textures.has(id) ? textures.get(id) : textures.set(id, new THREE.Texture()).get(id)),
  px: () => [200, 100],
  piece: () => ({ px: [100, 200], wide: 0.9 }),
  has: (id) => id === "gable",
  bricks: null,
};
const hex = (material) => material.color.getHexString();

function built(recipe) {
  const houses = makeHouses(new THREE.Scene(), {});
  const plans = buildingsOf(house).map((building) => ({ building, recipe }));
  const graphs = wallPlans(house, plans);
  for (const plan of plans) plan.graph = graphs.get(plan.building.id);
  houses.build(plans, kit);
  return houses.list()[0];
}

const gableOf = (one) => one.roofMaterials.find((m) => m.map === kit.texture("gable") && m.alphaTest === 0.5);

test("without a tint a door, a window and a gable keep their paintings' own colours", () => {
  const one = built(BASE);
  assert.equal(hex(one.doorMaterial), "ffffff");
  assert.equal(hex(one.doors[0].lit.room), "ffffff");
  assert.equal(hex(one.frameMaterial), "ffffff");
  assert.equal(hex(one.windowMaterial), "ffffff");
  assert.equal(hex(gableOf(one)), "ffffff");
});

test("a recipe's door, window and gable tints multiply their paintings, the glass of the window left lit as it was", () => {
  const one = built({
    ...BASE,
    doorTint: "#605850",
    windowTint: "#707478",
    roof: { ...BASE.roof, gableTint: "#5a5a5a" },
  });
  assert.equal(hex(one.doorMaterial), "605850");
  assert.equal(hex(one.doors[0].lit.room), "605850"); // the leaf's face into the room is the same painting
  assert.equal(hex(one.frameMaterial), "707478"); // the shutters and the frame
  assert.equal(hex(one.windowMaterial), "ffffff"); // the pane's lamp light stays warm
  assert.equal(hex(gableOf(one)), "5a5a5a");
});

test("a tint is the house's own: another house of another recipe keeps its colours", () => {
  const dark = built({ ...BASE, doorTint: "#404040" });
  const plain = built(BASE);
  assert.notEqual(dark.doorMaterial, plain.doorMaterial);
  assert.equal(hex(plain.doorMaterial), "ffffff");
  assert.equal(kit.texture("door").userData?.tint, undefined); // the shared painting is never touched
});

test("a tile's choice, its run and the things on a run carry their tint as a dye; none, no dye", () => {
  const map = { width: 3, height: 2, legend, rows: ["ttt", "o.."] };
  const tiles3d = {
    barrel: [{ model: "props/Barrel.gltf", tint: "#5c5048" }],
    table: {
      run: {
        model: "props/Table.gltf",
        long: 2,
        height: 0.8,
        tint: "#4a4038",
        top: [{ model: "props/Mug.gltf", tint: "#707070" }],
      },
    },
  };
  const out = tileModels(map, tiles3d, new Set(), 1);
  const by = (model) => out.filter((one) => one.model === model);
  assert.equal(by("props/Barrel.gltf")[0].dye, "#5c5048");
  assert.equal(by("props/Table.gltf")[0].dye, "#4a4038");
  assert.ok(by("props/Mug.gltf").every((one) => one.dye === "#707070"));
  const plain = tileModels(map, { barrel: [{ model: "props/Barrel.gltf" }] }, new Set(), 1);
  assert.equal(plain[0].dye, undefined);
});

test("a dye multiplies a part's own colour on its own melted material, never the model's shared one", () => {
  const shared = new THREE.MeshStandardMaterial({ color: 0x808080 });
  const model = new THREE.Group().add(new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), shared));
  const dyed = partOf(model, { at: [0, 0, 0], dye: "#808080" }, null);
  const plain = partOf(model, { at: [2, 0, 0] }, null);
  const out = melted([dyed, plain], null);
  const colours = out.children.map((mesh) => mesh.material.color.getHex()).sort();
  assert.equal(out.children.length, 2);
  assert.ok(colours.includes(0x808080));
  const darker = new THREE.Color(0x808080).multiply(new THREE.Color("#808080")).getHex();
  assert.ok(colours.includes(darker), colours.map((c) => c.toString(16)).join());
  assert.equal(shared.color.getHex(), 0x808080);
});

test("a set's own part tint still sets the colour, and the zone's tint for the placed set multiplies on top", () => {
  const shared = new THREE.MeshStandardMaterial({ color: 0xffffff });
  const model = new THREE.Group().add(new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), shared));
  const both = melted([partOf(model, { at: [0, 0, 0], tint: "#c0a080", dye: "#808080" }, null)], null);
  const want = new THREE.Color("#c0a080").multiply(new THREE.Color("#808080")).getHex();
  assert.equal(both.children[0].material.color.getHex(), want);
});

test("a zone's models entry tint dyes every part of the set it places", async () => {
  const set = { id: "hearth", size: [1, 1], parts: [{ shape: "box", size: [1, 1, 1], at: [0, 0, 0] }] };
  const loaded = new Map([["hearth", set]]);
  const { made } = await makeAll([{ set: "hearth", at: [1, 1], tint: "#6a6a6a" }], loaded, console);
  const meshes = [];
  made[0].traverse((mesh) => mesh.isMesh && meshes.push(mesh));
  assert.ok(meshes.length && meshes.every((mesh) => mesh.userData.dye === "#6a6a6a"));
  const { made: plain } = await makeAll([{ set: "hearth", at: [1, 1] }], loaded, console);
  plain[0].traverse((mesh) => mesh.isMesh && assert.equal(mesh.userData.dye, ""));
});

// A part's "lampLight" (0 to 1): how much of the lamps' light out of doors it takes. A lamp post's iron by its own
// lantern took the lantern's full core and glowed as brass; left out, the part takes it all, as before.
function compiled(material) {
  const shader = {
    uniforms: {},
    vertexShader: "#include <project_vertex>",
    fragmentShader: "#include <opaque_fragment>",
  };
  material.onBeforeCompile(shader);
  return shader.fragmentShader;
}

test("a part's lampLight scales the street lamps' light on it, and only that", () => {
  const model = new THREE.Group().add(
    new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial()),
  );
  const term = "* lampSoft(lampLight(vRoomAt, normalize(vRoomNormal), 0.0))";
  const dim = melted([partOf(model, { at: [0, 0, 0], lampLight: 0.1 }, null)], {}).children[0].material;
  const plain = melted([partOf(model, { at: [0, 0, 0] }, null)], {}).children[0].material;
  assert.ok(compiled(dim).includes(`* 0.100 ${term}`));
  assert.ok(compiled(plain).includes(term) && !compiled(plain).includes("0.100"));
  assert.notEqual(dim.customProgramCacheKey(), plain.customProgramCacheKey());
});

test("a flame's model is never dyed: a hearth's fire and a candle keep their own colours", () => {
  const model = new THREE.Group().add(
    new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial()),
  );
  for (const name of ["quaternius-lowpoly-village/Bonfire_Lit.glb", "props/CandleStick_Triple.gltf"]) {
    const part = partOf(model, { model: name, at: [0, 0, 0], dye: "#7a8494" }, null);
    part.traverse((mesh) => mesh.isMesh && assert.equal(mesh.userData.dye, "", name));
  }
  const stone = partOf(model, { model: "props/Cauldron.gltf", at: [0, 0, 0], dye: "#7a8494" }, null);
  stone.traverse((mesh) => mesh.isMesh && assert.equal(mesh.userData.dye, "#7a8494"));
});
