import assert from "node:assert/strict";
import test from "node:test";

import { trailLength } from "../../web/js/board/figures/flight-path.js";

test("the speed lines grow from the hand: never longer than the way flown so far", () => {
  assert.equal(trailLength(12, 0, 1), 0);
  assert.ok(Math.abs(trailLength(12, 0.3, 1) - 0.3) < 1e-9);
  assert.ok(trailLength(12, 5, 1) <= 1.3);
  assert.ok(trailLength(17, 5, 1) > trailLength(8, 5, 1) - 1e-9, "a faster thing has longer lines");
});

test("speed lines of a shot flying at the camera or away from it shrink and then go", () => {
  const side = trailLength(17, 5, 1);
  assert.ok(Math.abs(trailLength(17, 5, 0.5) - side * 0.5) < 1e-9);
  assert.equal(trailLength(17, 5, 0.4), 0, "seen nearly end on: no lines standing up over the shooter");
});
