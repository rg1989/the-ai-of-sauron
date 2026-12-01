// A flier bobs as it hovers; its name plate (topPoint, topHeight) and the tie's end on its head (headPoint) hold
// still while it bobs (screen.js leaves out pose.bob). The poses come from figure-move.js as a frame makes them.
import { test } from "node:test";
import assert from "node:assert/strict";
import { makeMotion, stepMotion } from "../../web/js/board/figures/figure-move.js";
import { headPoint, topHeight } from "../../web/js/board/figures/screen.js";
import { topHeight as standTop } from "../../web/js/board/figures/stand.js";

const H = 1.1;
const TIMES = [0, 300, 600, 900, 1500];
const close = (a, b, what) => assert.ok(Math.abs(a - b) < 1e-9, `${what}: ${a} is not ${b}`);

// The pose of a hovering flier at t, as figure.js frameFigure gives it (its top rides the bob).
function poseAt(m, t) {
  const pose = stepMotion(m, t);
  pose.top = pose.y + standTop(H);
  return pose;
}

const stage = { project: (x, y, h) => ({ x, y, h }) };

// A figure with no head bone (a book), standing where its pose is.
function bookAt(pose) {
  return { h: H, template: {}, body: { stand: { position: { x: pose.x, z: pose.z } } } };
}

// A rigged figure whose head bone rides its body up and down as it bobs.
function riggedAt(pose) {
  const bone = { getWorldPosition: (v) => Object.assign(v, { x: pose.x, y: pose.y + 0.8, z: pose.z }) };
  const root = { getObjectByName: (name) => (name === "Head" ? bone : null) };
  return { h: H, template: { grips: { head: { name: "Head" } } }, body: { copy: { root } } };
}

test("a flier bobs as it hovers", () => {
  const m = makeMotion({ cell: [0, 0], flies: true });
  const ys = TIMES.map((t) => poseAt(m, t).y);
  assert.ok(Math.max(...ys) - Math.min(...ys) > 0.02, `it bobs: ${ys}`);
});

test("a flier's plate point holds still while it bobs", () => {
  const m = makeMotion({ cell: [0, 0], flies: true });
  const still = topHeight(poseAt(m, 0));
  for (const t of TIMES) close(topHeight(poseAt(m, t)), still, `t ${t}`);
});

test("the tie's end on a flier's head holds still while it bobs, with a head bone or without", () => {
  for (const figureAt of [bookAt, riggedAt]) {
    const m = makeMotion({ cell: [0, 0], flies: true });
    const still = headPoint(stage, figureAt(poseAt(m, 0)), poseAt(m, 0)).h;
    for (const t of TIMES) {
      const pose = poseAt(m, t);
      close(headPoint(stage, figureAt(pose), pose).h, still, `${figureAt.name} t ${t}`);
    }
  }
});

test("a walker's plate point is its top, a little over its head", () => {
  const pose = poseAt(makeMotion({ cell: [0, 0] }), 300);
  close(topHeight(pose), H + 0.12, "its plate point");
});
