import assert from "node:assert/strict";
import test from "node:test";

import * as THREE from "../../web/vendor/three/three.module.js";
import { withVariants } from "../../web/js/board/figures/variants.js";
import { loadTemplate } from "../../web/js/board/figures/models.js";
import { makeBody, paintMesh } from "../../web/js/board/figures/model-body.js";

const KOBOLD = { file: "k.glb", front: 270, size: "small", tall: 1, clips: ["idle"], looks: "a red kobold" };

test("a variant takes its model from the entry it names, with its own size, height, tint and looks", () => {
  const figures = { kobold: KOBOLD, pale: { of: "kobold", tall: 0.9, tint: "#c8d2dc", looks: "a pale one" } };
  const out = withVariants(figures);
  assert.deepEqual(out.pale, { ...KOBOLD, tall: 0.9, tint: "#c8d2dc", looks: "a pale one", of: "kobold" });
  assert.equal(out.kobold, KOBOLD);
  assert.equal(figures.pale.file, undefined); // the catalogue it was given is not changed
});

test("a variant of a variant, or of nothing, carries the fault its model load throws", () => {
  const out = withVariants({
    kobold: KOBOLD,
    b: { of: "kobold", looks: "b" },
    c: { of: "b" },
    d: { of: "x" },
  });
  assert.match(out.c.fault, /variant of b, which is itself a variant/);
  assert.match(out.d.fault, /variant of x, which is not in the catalogue/);
  assert.equal(out.c.file, undefined);
});

test("a variant and its model load the file once, each with its own entry", async () => {
  const loads = [];
  const file = async (key, entry) => {
    loads.push(entry.file);
    return { key, entry, root: new THREE.Group(), h: 2 };
  };
  const figures = withVariants({ kobold: KOBOLD, pale: { of: "kobold", tall: 0.9, looks: "a pale one" } });
  const pale = await loadTemplate("test/pale", { ...figures.pale, of: "test/kobold" }, file);
  const kobold = await loadTemplate("test/kobold", { ...figures.kobold }, file);
  assert.deepEqual(loads, ["k.glb"]);
  assert.equal(pale.root, kobold.root);
  assert.equal(pale.entry.tall, 0.9);
  assert.equal(kobold.entry.tall, 1);
  assert.equal(kobold.key, "test/kobold");
});

test("a variant's fault is the error of its model load", async () => {
  const out = withVariants({ c: { of: "x", looks: "c" } });
  await assert.rejects(
    loadTemplate("test/c", out.c, async () => ({})),
    /variant of x/,
  );
});

function templateOf(entry) {
  const mesh = new THREE.Mesh(
    new THREE.BoxGeometry(1, 2, 1),
    new THREE.MeshStandardMaterial({ color: 0xffffff }),
  );
  const root = new THREE.Group();
  root.add(mesh);
  return { key: "k", entry, root, rig: null, grips: {}, h: 2, w: 1, scene: root };
}

const hex = (mesh) => mesh.material.color.getHexString();

test("two figures of one model keep two tints, and the model's own material is not tinted", () => {
  const model = templateOf(KOBOLD);
  const pale = makeBody({ ...model, entry: { ...KOBOLD, tint: "#8899aa" } }, new THREE.Scene(), "foe");
  const brown = makeBody({ ...model, entry: { ...KOBOLD, tint: "#664422" } }, new THREE.Scene(), "foe");
  const plain = makeBody(model, new THREE.Scene(), "foe");
  assert.equal(hex(pale.copy.meshes[0]), "8899aa");
  assert.equal(hex(brown.copy.meshes[0]), "664422");
  assert.equal(hex(plain.copy.meshes[0]), "ffffff");
  model.root.traverse((part) => part.isMesh && assert.equal(hex(part), "ffffff"));
});

test("the tint comes back after the red flash, holds through a fade and under the hover light", () => {
  const body = makeBody(
    { ...templateOf(KOBOLD), entry: { ...KOBOLD, tint: "#8899aa" } },
    new THREE.Scene(),
    "foe",
  );
  const mesh = body.copy.meshes[0];
  paintMesh(mesh, 1, 1, false);
  assert.notEqual(hex(mesh), "8899aa");
  paintMesh(mesh, 0, 1, false);
  assert.equal(hex(mesh), "8899aa");
  paintMesh(mesh, 0, 0.4, true);
  assert.equal(hex(mesh), "8899aa");
  assert.equal(mesh.material.opacity, 0.4);
  paintMesh(mesh, 0, 1, false, 1);
  const lit = mesh.material.color;
  assert.ok(lit.b > lit.r); // brighter, still the cold tint
  paintMesh(mesh, 0, 1, false, 0);
  assert.equal(hex(mesh), "8899aa");
});
