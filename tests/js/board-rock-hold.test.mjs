// The sunk rock round a shaft's collar and by the look point (web/js/board/diorama/rock-sink.js sunkness): the rock
// held round a collar never stands up out of the sunk rock in front of it as a stump, and the rock's near rim beside
// the look point sinks all the way, so it does not hide what the camera looks at.
import assert from "node:assert/strict";
import test from "node:test";

import { SIDE_FROM, SIDE_TO, sunkness } from "../../web/js/board/diorama/rock-sink.js";

const view = { level: 1, focus: [8, 8], toward: [0, 1] }; // the eye is to the south (+z)
const HOLD = 0.8;

test("the rock's near rim half a square toward the eye sinks all the way; the rim behind the look point stands", () => {
  assert.equal(sunkness(view, 8, 8.5), 1);
  assert.equal(sunkness(view, 8, 7.8), 0);
  assert.ok(SIDE_TO <= 0.5 && SIDE_FROM >= -0.25);
});

test("the rock held round a collar sinks as its side nearest the eye: it never stands up as a stump", () => {
  const held = { ...view, hold: [8, 7.2, HOLD] }; // a collar a little past the look point
  const collar = sunkness(held, 8, 7.2);
  assert.ok(collar > 0.1, `the collar sinks part way: ${collar}`);
  assert.equal(collar, sunkness(view, 8, 7.2 + HOLD)); // as deep as its front edge
  for (const [dx, dz] of [
    [0, 0.5],
    [0.5, 0],
    [-0.5, -0.3],
    [0.3, -0.7],
  ]) {
    assert.equal(sunkness(held, 8 + dx, 7.2 + dz), collar, "the hold sinks as one");
  }
  // in front of the collar (toward the eye) the rock only goes down: no wall of held rock faces the camera
  for (const side of [-0.6, -0.3, 0, 0.3, 0.6]) {
    let last = collar;
    for (let d = 0; d <= 4; d += 0.1) {
      const sunk = sunkness(held, 8 + side, 7.2 + d);
      assert.ok(sunk >= last - 1e-9, `rises at ${side}, ${d}`);
      last = sunk;
    }
    assert.equal(last, 1);
  }
  assert.equal(sunkness(held, 8, 3), 0, "far from the collar the rock past the look point stands");
});

test("a hold on the far side of the look point stands with the rock there", () => {
  const held = { ...view, hold: [8, 5, HOLD] };
  assert.equal(sunkness(held, 8, 5), 0);
  assert.equal(sunkness({ ...view, hold: null }, 8, 9), 1);
});
