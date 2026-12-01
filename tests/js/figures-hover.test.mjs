// The hover light of a figure or a ground item (web/js/board/figures/hover.js): it eases in and out, lifts the
// model's own colours and adds a soft warm light, and leaves an unlit model as it is.
import assert from "node:assert/strict";
import test from "node:test";

import { GLOW_MS, LIFT, WARM, easeGlow, litColour, litEmissive } from "../../web/js/board/figures/hover.js";

test("the glow eases toward its target and arrives", () => {
  const half = easeGlow(0, 1, GLOW_MS / 2);
  assert.ok(half > 0.4 && half < 0.6);
  assert.equal(easeGlow(0, 1, GLOW_MS), 1);
  assert.equal(easeGlow(1, 0, GLOW_MS * 3), 0);
  assert.equal(easeGlow(0.5, 0.5, 16), 0.5);
});

test("unlit, a mesh keeps its own colour and has no light of its own", () => {
  assert.deepEqual(litColour({ r: 0.5, g: 0.4, b: 0.3 }, 0, 0), { r: 0.5, g: 0.4, b: 0.3 });
  assert.deepEqual(litEmissive(0, 0), [0, 0, 0]);
});

test("fully lit, its colours are brighter and it has a soft warm light", () => {
  const lit = litColour({ r: 0.5, g: 0.5, b: 0.5 }, 1, 0);
  assert.ok(Math.abs(lit.r - 0.5 * (1 + LIFT)) < 1e-9 && lit.g === lit.r);
  assert.deepEqual(litEmissive(1, 0), WARM);
});

test("the red flash of a hit still shows on a lit figure", () => {
  const lit = litColour({ r: 1, g: 1, b: 1 }, 1, 1);
  assert.ok(lit.r > lit.g && lit.g > lit.b);
  assert.ok(litEmissive(1, 1)[0] > WARM[0]);
});
