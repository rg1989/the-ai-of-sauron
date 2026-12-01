import assert from "node:assert/strict";
import test from "node:test";

import * as THREE from "../../web/vendor/three/three.module.js";
import { designOf } from "../../web/js/board/figures/designs.js";
import { keyOf, normalised } from "../../web/js/board/figures/props.js";

// A model lying along +X: a long thin handle with a heavy head (a ball) at its +X end.
function lyingHammer() {
  const group = new THREE.Group();
  const handle = new THREE.Mesh(new THREE.BoxGeometry(2, 0.1, 0.1).translate(1, 0, 0));
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.2, 6, 4).translate(2, 0, 0));
  head.name = "head";
  group.add(handle, head);
  return group;
}

function stood(skin) {
  const out = normalised(
    lyingHammer(),
    designOf({ model: "made/x.glb", length: 0.5, rest: "forward", ...skin }),
  );
  out.updateMatrixWorld(true);
  return out;
}

const boxOf = (root) => new THREE.Box3().setFromObject(root);
const headAt = (root) => boxOf(root.getObjectByName("head")).getCenter(new THREE.Vector3());

test("a long model is stood on its long axis, 1 high, its bottom at 0", () => {
  const box = boxOf(stood({ turn: [0, 0, 90] }));
  assert.ok(Math.abs(box.max.y - box.min.y - 1) < 1e-6);
  assert.ok(Math.abs(box.min.y) < 1e-6);
  assert.ok(box.max.x - box.min.x < 0.3); // stood up, not lying
});

test("the skin's turn decides which end is up: the handle at the bottom", () => {
  assert.ok(headAt(stood({ turn: [0, 0, 90] })).y > 0.8); // +X turned to +Y: the head at the top
  assert.ok(headAt(stood({ turn: [0, 0, -90] })).y < 0.2); // tip down
});

test("the turn goes about the fixed x first, then y, then z", () => {
  assert.ok(headAt(stood({ turn: [90, 0, 90] })).y > 0.8); // x leaves +X alone, then z lifts it to +Y
});

test("the lean still turns about x after the turn", () => {
  // Turned up (+Y), then leaned 90 degrees about x: the long axis lies along z, so it is short in y.
  const box = boxOf(stood({ turn: [0, 0, 90], lean: 90 }));
  assert.ok(box.max.z - box.min.z > box.max.y - box.min.y);
});

// A bow seen from the front: its handle (many points) a little off the line of its tips, a thin string on the line.
function bowLike() {
  const group = new THREE.Group();
  const handle = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.6, 12, 30).translate(0.5, 0.5, 0));
  handle.name = "handle";
  const low = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.1, 0.1).translate(0.25, 0.05, 0));
  const high = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.1, 0.1).translate(0.25, 0.95, 0));
  const string = new THREE.Mesh(new THREE.BoxGeometry(0.01, 1, 0.01, 1, 4, 1).translate(0, 0.5, 0));
  group.add(handle, low, high, string);
  return group;
}

test("the hand's line runs through the middle of the model at its grip: a bow is held by its handle", () => {
  const bow = normalised(bowLike(), designOf({ model: "made/x.glb", length: 0.8, grip: 0.5, rest: "up" }));
  bow.updateMatrixWorld(true);
  const handle = boxOf(bow.getObjectByName("handle")).getCenter(new THREE.Vector3());
  assert.ok(Math.abs(handle.x) < 0.05, `the handle is ${handle.x} off the hand's line`);
  assert.ok(Math.abs(handle.z) < 0.05);
});

test("a model with no points at its grip's height is held on the line through its bottom end", () => {
  const plain = new THREE.Mesh(new THREE.BoxGeometry(0.2, 1, 0.2).translate(0.3, 0.5, 0)); // points only at its ends
  const stood = normalised(plain, designOf({ build: "staff", length: 1, grip: 0.5, rest: "up" }));
  stood.updateMatrixWorld(true);
  assert.ok(Math.abs(boxOf(stood).getCenter(new THREE.Vector3()).x) < 1e-6);
});

test("two skins of one model with another turn are two designs", () => {
  const a = designOf({ model: "made/x.glb", length: 0.5, rest: "up", turn: [0, 0, 90] });
  const b = designOf({ model: "made/x.glb", length: 0.5, rest: "up", turn: [0, 0, -90] });
  assert.notEqual(keyOf(a), keyOf(b));
  assert.equal(keyOf(a), keyOf({ ...a }));
});
