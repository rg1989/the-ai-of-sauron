import assert from "node:assert/strict";
import test from "node:test";

import {
  TURN,
  faceToward,
  makeMotion,
  placeAt,
  startHit,
  startLunge,
  stepMotion,
  walkAlong,
  walking,
} from "../../web/js/board/figures/figure-move.js";
import { HOVER, LUNGE, LUNGE_MAX, walkTime } from "../../web/js/board/figures/motion.js";

const close = (a, b, eps = 1e-6) => assert.ok(Math.abs(a - b) < eps, `${a} is not ${b}`);

test("a figure stands in the middle of its square, facing its facing", () => {
  const m = makeMotion({ cell: [10, 22], facing: 180 });
  const pose = stepMotion(m, 0);
  assert.deepEqual([pose.gx, pose.gz], [10.5, 22.5]);
  close(pose.yaw, 0);
  assert.equal(pose.y, 0);
  assert.equal(pose.walking, false);
});

test("a walk follows the path, ends on its goal, and takes the time its length needs", () => {
  const m = makeMotion({ cell: [0, 0] });
  const path = [
    [1, 0],
    [2, 0],
    [2, 1],
    [2, 2],
  ];
  const ms = walkAlong(m, path, 1000);
  assert.equal(ms, walkTime(4));
  assert.ok(walking(m, 1000 + ms / 2));
  const middle = stepMotion(m, 1000 + ms / 2);
  close(middle.gx, 2.5); // half of 4 squares: the corner
  close(middle.gz, 0.5);
  const end = stepMotion(m, 1000 + ms + 1);
  assert.deepEqual([end.gx, end.gz], [2.5, 2.5]);
  assert.equal(walking(m, 1000 + ms + 1), false);
});

test("a walk turns the figure to face each stretch of its way", () => {
  const m = makeMotion({ cell: [0, 0], facing: 0 });
  const ms = walkAlong(
    m,
    [
      [1, 0],
      [2, 0],
      [2, 1],
      [2, 2],
    ],
    0,
  );
  close(stepMotion(m, TURN + 1).yaw, Math.PI / 2); // east
  const late = stepMotion(m, ms * 0.9);
  close(stepMotion(m, ms * 0.9 + TURN + 1).yaw, 0); // south, after the corner
  assert.ok(late.gz > 0.5);
});

test("a new walk in the middle of another starts where the figure is now", () => {
  const m = makeMotion({ cell: [0, 0] });
  const ms = walkAlong(m, [[4, 0]], 0);
  const now = stepMotion(m, ms / 2);
  walkAlong(m, [[now.gx < 2 ? 0 : 4, 3]], ms / 2);
  const first = stepMotion(m, ms / 2);
  close(first.gx, now.gx);
  close(first.gz, now.gz);
});

test("a walk with a pace above 1 is quicker", () => {
  const m = makeMotion({ cell: [0, 0] });
  assert.ok(walkAlong(m, [[8, 0]], 0, 1.5) < walkTime(8));
});

test("a figurine hops while it walks; a rigged one with a walk clip does not", () => {
  const hopper = makeMotion({ cell: [0, 0], figurine: true });
  const walker = makeMotion({ cell: [0, 0], figurine: false });
  walkAlong(hopper, [[5, 0]], 0);
  walkAlong(walker, [[5, 0]], 0);
  assert.ok(stepMotion(hopper, 130).y > 0.05);
  assert.equal(stepMotion(walker, 130).y, 0);
});

test("a lunge steps toward the target and back, never far", () => {
  const m = makeMotion({ cell: [0, 0] });
  startLunge(m, [5.5, 0.5], 1000);
  const out = stepMotion(m, 1000 + LUNGE * 0.45);
  assert.ok(out.x > 0.5 && out.x <= 0.5 + LUNGE_MAX + 1e-9);
  close(out.gx, 0.5); // its square stays where it was
  close(stepMotion(m, 1000 + LUNGE + 1).x, 0.5);
  close(stepMotion(m, 1000 + TURN + 1).yaw, Math.PI / 2);
});

test("turning to face goes the short way, in TURN ms", () => {
  const m = makeMotion({ cell: [0, 0], facing: 180 });
  faceToward(m, -1, 0, 0);
  close(stepMotion(m, TURN).yaw, -Math.PI / 2);
});

test("a hit starts the figure's flinch away from the blow", () => {
  const m = makeMotion({ cell: [5, 5] });
  startHit(m, [3.5, 5.5], 2000);
  assert.equal(m.hitStart, 2000);
  assert.deepEqual(m.hitFrom, [1, 0]);
});

test("placing a figure moves it at once and ends its walk", () => {
  const m = makeMotion({ cell: [0, 0] });
  walkAlong(m, [[5, 0]], 0);
  placeAt(m, [3, 3]);
  const pose = stepMotion(m, 10);
  assert.deepEqual([pose.gx, pose.gz], [3.5, 3.5]);
  assert.equal(pose.walking, false);
});

test("a flier hovers over its square", () => {
  const m = makeMotion({ cell: [0, 0], flies: true });
  close(stepMotion(m, 0, true).y, HOVER);
});

// That its name plate and tie then hold still is tested on the points themselves (figures-screen.test.mjs).
test("a flier's bob is told apart from its hover; a walker has none", () => {
  const m = makeMotion({ cell: [0, 0], flies: true });
  const poses = [0, 300, 600, 900].map((t) => stepMotion(m, t));
  assert.ok(
    poses.some((pose) => Math.abs(pose.bob) > 0.01),
    "it bobs",
  );
  for (const pose of poses) close(pose.y - pose.bob, HOVER);
  assert.equal(stepMotion(makeMotion({ cell: [0, 0] }), 300).bob, 0);
});

test("the motion knows the square it stands on or walks to", () => {
  const m = makeMotion({ cell: [2, 3] });
  assert.deepEqual(m.cell, [2, 3]);
  walkAlong(
    m,
    [
      [3, 3],
      [4, 3],
    ],
    0,
  );
  assert.deepEqual(m.cell, [4, 3]);
  placeAt(m, [7, 7]);
  assert.deepEqual(m.cell, [7, 7]);
});

test("a walk to where the figure already stands is no walk", () => {
  const m = makeMotion({ cell: [2, 3] });
  assert.equal(walkAlong(m, [[2, 3]], 0), 0);
  assert.equal(walking(m, 10), false);
  assert.equal(stepMotion(m, 10).walking, false);
});

test("a dodge steps aside without turning to face where it steps", () => {
  const m = makeMotion({ cell: [0, 0], facing: 180 });
  startLunge(m, [5.5, 0.5], 0, 0, false);
  assert.ok(stepMotion(m, LUNGE * 0.45).x > 0.5);
  close(stepMotion(m, TURN + 1).yaw, 0);
});
