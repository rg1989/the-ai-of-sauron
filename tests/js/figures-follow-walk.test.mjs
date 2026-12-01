// A follower's walk (docs/contracts.md section 3: "follows"): it starts a beat after its hero, each follower a
// little later than the one before, and it keeps a sneaking hero's pace.
import assert from "node:assert/strict";
import test from "node:test";

import { FOLLOW_GAP, FOLLOW_LATE, SNEAK_PACE, lateOf, paceOf } from "../../web/js/board/figures/cue-rules.js";

const path = [
  [0, 0],
  [1, 0],
];
const hero = { who: "roman", path };
const folio = { who: "folio", path, follows: "roman" };
const maple = { who: "maple", path, follows: "roman" };
const beat = { kind: "cue", cue: "walk", moves: [hero, folio, maple] };

test("the hero starts at once and each follower a little later than the last", () => {
  assert.equal(lateOf(beat, hero), 0);
  assert.equal(lateOf(beat, folio), FOLLOW_LATE);
  assert.equal(lateOf(beat, maple), FOLLOW_LATE + FOLLOW_GAP);
  assert.ok(FOLLOW_LATE >= 200 && FOLLOW_GAP > 0);
});

test("a walk of one figure, or of figures that follow nobody, has no late start", () => {
  assert.equal(lateOf({ kind: "cue", cue: "walk", who: "nib", path }, { who: "nib", path }), 0);
  const scene = { kind: "cue", cue: "walk", moves: [hero, { who: "nib", path }] };
  assert.equal(lateOf(scene, scene.moves[1]), 0);
});

test("a follower keeps the pace of the hero it follows", () => {
  const sneaking = { kind: "cue", cue: "walk", moves: [{ ...hero, sneak: true }, folio] };
  assert.equal(paceOf(sneaking, folio), SNEAK_PACE);
  assert.equal(paceOf(beat, folio), 1);
});
