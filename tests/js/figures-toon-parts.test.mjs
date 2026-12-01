import assert from "node:assert/strict";
import test from "node:test";

import * as THREE from "../../web/vendor/three/three.module.js";

// A canvas that draws nothing: the strips are drawn in the browser; here only their parts are played.
const pen = new Proxy(
  {},
  { get: (_, name) => (name === "createLinearGradient" ? () => ({ addColorStop() {} }) : () => {}) },
);
globalThis.document ??= { createElement: () => ({ getContext: () => pen }) };

const { drops, strip } = await import("../../web/js/board/figures/toon-parts.js");
const { launch, takeFlight } = await import("../../web/js/board/figures/shot-flight.js");
const { takeLanded } = await import("../../web/js/board/figures/thing-rest.js");
const { arrowThing } = await import("../../web/js/board/figures/flying-things.js");
const { headingOf, pastPoint, pointOf, turnedWay, wayOf } = await import(
  "../../web/js/board/figures/flight-path.js"
);

function fakeVfx() {
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera();
  const parts = [];
  return {
    scene,
    camera,
    parts,
    add: (part) => parts.push(part) && part,
    lamp: () => new THREE.PointLight(),
  };
}

// Step every part on a 16 ms frame until none is left (or `most` ms); returns the ms it took.
function run(vfx, from = 0, most = 20000) {
  let t = from;
  while (vfx.parts.length && t < from + most) {
    t += 16;
    for (let i = vfx.parts.length - 1; i >= 0; i--) {
      if (vfx.parts[i].step(t, 0.016)) continue;
      vfx.parts[i].end();
      vfx.parts.splice(i, 1);
    }
  }
  return t;
}

const meshesIn = (scene) => {
  let n = 0;
  scene.traverse((o) => o.isMesh && n++);
  return n;
};

test("a strip and its drops play, end, and leave the scene with nothing behind", () => {
  const vfx = fakeVfx();
  vfx.add(strip(vfx.scene, vfx.camera, [1, 0.6, 1], { name: "pow", size: 0.5 }));
  vfx.add(strip(vfx.scene, vfx.camera, [1, 0.6, 1], { name: "splat", size: 0.3, life: 560, delay: 40 }));
  vfx.add(drops(vfx.scene, vfx.camera, [1, 0.6, 1], [1, 0, 0], { count: 6 }));
  assert.ok(meshesIn(vfx.scene) > 0);
  const took = run(vfx);
  assert.equal(vfx.parts.length, 0);
  assert.ok(took < 1500, `over in ${took} ms`);
  assert.equal(meshesIn(vfx.scene), 0);
});

test("a flight's way starts in the hand, meets the target and a miss lands behind it, off to its side", () => {
  const way = wayOf([0, 1, 0], [4, 1, 0], 0.2);
  assert.deepEqual(pointOf(way, 0), [0, 1, 0]);
  assert.deepEqual(pointOf(way, 1), [4, 1, 0]);
  assert.ok(Math.abs(pointOf(way, 0.5)[1] - 1.2) < 1e-9, "it rises its lift at the middle");
  const past = pastPoint([0, 1, 0], [4, 0, 0], 1);
  assert.ok(past[0] > 4 && Math.abs(past[2]) > 0.2 && past[1] < 0.1);
  const on = turnedWay([3, 1, 0], headingOf(way, 0.8), past);
  assert.deepEqual(pointOf(on, 1), past);
});

test("an arrow nearly at its target ends the attack cue; a hit meets the target, stays and is gone", async () => {
  const vfx = fakeVfx();
  const stand = new THREE.Group();
  const root = new THREE.Group();
  const hips = Object.assign(new THREE.Bone(), { name: "Hips" });
  const chest = Object.assign(new THREE.Bone(), { name: "Spine02" });
  const hand = Object.assign(new THREE.Bone(), { name: "R_Hand" });
  hips.position.set(4, 0.4, 0);
  chest.position.set(0, 0.25, 0); // the chest, where the arrow strikes
  hand.position.set(-0.1, 0, 0); // nearer, but not of the trunk
  hips.add(chest);
  chest.add(hand);
  root.add(hips);
  stand.add(root);
  vfx.scene.add(stand);
  const body = { stand, copy: { root } };
  const near = launch(vfx, {
    thing: arrowThing(1),
    kind: "arrow",
    spin: "point",
    from: [0, 0.7, 0],
    to: [3.8, 0.6, 0],
    past: pastPoint([0, 0.7, 0], [4, 0, 0], 1),
    speed: 17,
    target: "nina",
    by: "roman",
  });
  let t = 0;
  let told = false;
  near.then(() => (told = true));
  while (!told && t < 2000) {
    t += 16;
    vfx.parts.forEach((p) => p.step(t, 0.016));
    await Promise.resolve();
  }
  assert.ok(told, "the attack cue was told");
  const shot = takeFlight(vfx, "nina");
  assert.ok(shot);
  assert.equal(takeFlight(vfx, "nina"), null, "a flight is taken once");
  const landed = shot.land("hit", body);
  run(vfx, t, 400);
  const end = await landed;
  assert.equal(end.outcome, "hit");
  assert.equal(chest.children.length, 2, "the arrow stays in the target's chest, and folds with it");
  run(vfx, t + 400);
  assert.equal(chest.children.length, 1, "and is gone after its second");
  assert.equal(meshesIn(vfx.scene), 0);
});

test("a thrown weapon that missed flies on past into the ground and waits there for its drop cue", async () => {
  const vfx = fakeVfx();
  const thing = new THREE.Group();
  thing.add(new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.1, 0.3), new THREE.MeshBasicMaterial()));
  const past = pastPoint([0, 0.7, 0], [4, 0, 0], 1);
  launch(vfx, { thing, kind: "copy", spin: "tumble", from: [0, 0.7, 0], to: [3.8, 0.6, 0], past, speed: 12 });
  vfx.parts.forEach((p) => p.step(16, 0.016));
  const landed = takeFlight(vfx, undefined).land("miss");
  run(vfx, 16, 1500);
  const end = await landed;
  assert.equal(end.outcome, "miss");
  assert.ok(Math.abs(end.at[0] - past[0]) < 1e-6 && Math.abs(end.at[2] - past[2]) < 1e-6);
  assert.equal(takeLanded(vfx, undefined), thing, "the drop cue finds it lying there");
  assert.equal(takeLanded(vfx, undefined), null);
});

test("with no word in time a flight flies on past, and every part still ends", () => {
  const vfx = fakeVfx();
  const past = pastPoint([0, 0.7, 0], [4, 0, 0], 1);
  launch(vfx, {
    thing: arrowThing(1),
    kind: "arrow",
    spin: "point",
    from: [0, 0.7, 0],
    to: [3.8, 0.6, 0],
    past,
    speed: 17,
    target: "x",
  });
  run(vfx);
  assert.equal(vfx.parts.length, 0);
  assert.equal(meshesIn(vfx.scene), 0);
});
