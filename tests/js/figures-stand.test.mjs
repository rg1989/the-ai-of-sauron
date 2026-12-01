import assert from "node:assert/strict";
import test from "node:test";

import {
  HEIGHT,
  facing,
  heightOf,
  middleOf,
  modelScale,
  spanOf,
  turnAt,
  turnBetween,
  yawOfFacing,
} from "../../web/js/board/figures/stand.js";

const deg = (d) => (d * Math.PI) / 180;
const close = (a, b, eps = 1e-9) => assert.ok(Math.abs(a - b) < eps, `${a} is not ${b}`);

test("the heights by size", () => {
  const sizes = ["tiny", "small", "medium", "large", "huge"];
  assert.deepEqual(
    sizes.map((s) => heightOf(s)),
    [0.7, 1.1, 1.5, 2.1, 2.7],
  );
  close(heightOf("medium", 0.6), 0.9);
});

test("an unknown size is an error, not a medium figure", () => {
  assert.throws(() => heightOf("gargantuan-ish"), /size/);
  assert.throws(() => heightOf(undefined), /size/);
  assert.equal(HEIGHT.medium, 1.5);
});

test("a model is the height of its size, unless it is then too wide for its squares", () => {
  close(modelScale("medium", 1, { h: 0.5, w: 0.3 }), 3);
  close(modelScale("large", 2, { h: 1, w: 1 }), 2.1);
  close(modelScale("medium", 1, { h: 0.5, w: 1 }), 1.1);
  close(modelScale("medium", 1, { h: 0.5, w: 0.3 }, 0.6), 1.8);
});

test("the squares a figure covers, and its middle", () => {
  assert.equal(spanOf("small"), 1);
  assert.equal(spanOf("medium"), 1);
  assert.equal(spanOf("large"), 2);
  assert.equal(spanOf("huge"), 3);
  assert.deepEqual(middleOf([10, 22]), [10.5, 22.5]);
  assert.deepEqual(middleOf([4, 4], 2), [5, 5]);
});

test("the snapshot's facing in degrees (0 north, 180 south) as a yaw (0 faces south, +Z)", () => {
  close(yawOfFacing(180), 0);
  close(yawOfFacing(90), deg(90));
  close(Math.abs(yawOfFacing(0)), deg(180));
  close(yawOfFacing(270), deg(-90));
});

test("the facing of a move east, south, west and north", () => {
  close(facing(1, 0), deg(90));
  close(facing(0, 1), 0);
  assert.ok(facing(-1, 0) < 0);
  close(Math.abs(facing(0, -1)), deg(180));
  assert.equal(facing(0, 0), null);
});

test("a turn goes the short way round", () => {
  close(turnBetween(deg(350), deg(10)), deg(20));
  close(turnBetween(deg(10), deg(350)), deg(-20));
  close(turnBetween(0, deg(180)), deg(180));
  close(turnAt(deg(350), deg(10), 0.5), deg(360));
  close(turnAt(deg(350), deg(10), 5), deg(370));
});

// play-3 hand: a click at the downed Roman's figure point (half way from his feet to his top) walked instead of
// healing him: his top was still where his head is when he stands.
test("a down figure's top is low, near the body lying there", async () => {
  const { topHeight, DOWN_TOP } = await import("../../web/js/board/figures/stand.js");
  assert.equal(topHeight(1.5, 1, false), 1.5);
  assert.equal(topHeight(1.5, 1, true), 1.5 * DOWN_TOP);
  assert.ok(DOWN_TOP < 0.5);
});
