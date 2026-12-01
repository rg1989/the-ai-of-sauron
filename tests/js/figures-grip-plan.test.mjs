import assert from "node:assert/strict";
import test from "node:test";

import { bowYaw, slideBack } from "../../web/js/board/figures/grip-plan.js";

const close = (a, b, eps = 1e-6) => Math.abs(a - b) < eps;

test("a thrust that stops short of the target's front slides nothing", () => {
  const o = { tip: [0, 1, 0.5], grip: [0, 1, 0], target: [0, 1, 1], toward: [0, 0, -1], r: 0.2 };
  assert.equal(slideBack(o), 0);
});

test("a spear that would run through the target slides back in the hand to its front", () => {
  const o = { tip: [0, 1, 1.6], grip: [0, 1, 0.3], target: [0, 1, 1], toward: [0, 0, -1], r: 0.2 };
  const s = slideBack(o);
  assert.ok(close(s, 0.8), `slides ${s}`); // the tip from 1.6 back to 0.8
});

test("a weapon at a slant slides further along itself to come back the same way", () => {
  const level = { tip: [0, 1, 1.4], grip: [0, 1, 0.4], target: [0, 1, 1], toward: [0, 0, -1], r: 0.2 };
  const slant = { ...level, grip: [0, 1.5, 0.4], tip: [0, 0.5, 1.4] };
  assert.ok(slideBack(slant) > slideBack(level));
  assert.ok(Number.isFinite(slideBack({ ...level, grip: [0, 2, 1.4] })), "never divides by nothing");
});

test("a drawn bow turns its string toward the archer: the depth from the grip to the tips points back", () => {
  const turn = (depth, yaw) => [
    depth[0] * Math.cos(yaw) + depth[2] * Math.sin(yaw),
    depth[1],
    -depth[0] * Math.sin(yaw) + depth[2] * Math.cos(yaw),
  ];
  for (const depth of [
    [1, 0, 0],
    [-1, 0, 0],
    [0, 0, 1],
    [0.3, 0.1, -0.2],
  ]) {
    const [x, , z] = turn(depth, bowYaw(depth));
    assert.ok(z < 0 && Math.abs(x) < 1e-9, `${depth} turns to ${x}, ${z}`);
  }
  assert.equal(bowYaw([0, 1, 0]), 0, "no depth: no turn");
});
