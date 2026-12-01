// A sneaking hero walks slower on the board (docs/sight-and-sneak.md section 2): its walk cue carries
// `"sneak": true` (or a move of a walk with several figures does), and the walk plays at SNEAK_PACE.
import assert from "node:assert/strict";
import test from "node:test";

import { SNEAK_PACE, paceOf } from "../../web/js/board/figures/cue-rules.js";
import { makeMotion, walkAlong } from "../../web/js/board/figures/figure-move.js";

const path = [
  [1, 0],
  [2, 0],
  [3, 0],
  [4, 0],
  [5, 0],
  [6, 0],
];

test("a sneaking walk is slower; a plain one keeps its pace", () => {
  assert.ok(SNEAK_PACE < 0.75 && SNEAK_PACE > 0.4);
  assert.equal(paceOf({ cue: "walk", who: "roman", path, sneak: true }, { who: "roman", path }), SNEAK_PACE);
  assert.equal(paceOf({ cue: "walk", who: "roman", path }, { who: "roman", path }), 1);
  assert.equal(paceOf({ cue: "walk", sneak: false }, { who: "roman", path }), 1);
});

test("in a walk of several figures, a move's own `sneak` decides for that figure", () => {
  const beat = { cue: "walk", moves: [] };
  assert.equal(paceOf(beat, { who: "roman", path, sneak: true }), SNEAK_PACE);
  assert.equal(paceOf(beat, { who: "nib", path }), 1);
  assert.equal(paceOf({ ...beat, sneak: true }, { who: "nib", path, sneak: false }), 1);
});

test("the slower pace makes the walk take longer on the board", () => {
  const plain = walkAlong(makeMotion({ cell: [0, 0] }), path, 0);
  const sneaking = walkAlong(makeMotion({ cell: [0, 0] }), path, 0, SNEAK_PACE);
  assert.ok(Math.abs(sneaking - plain / SNEAK_PACE) < 1);
});
