// The health arc in a base ring: the party only, in a colour that is no side's (play-1 finding 10).
import { test } from "node:test";
import assert from "node:assert/strict";
import { ARC_COLOUR, healthArc } from "../../web/js/board/figures/health-arc.js";

test("a foe and a neutral show no health arc", () => {
  assert.equal(healthArc({ side: "foe", hp: 5, max_hp: 5 }), null);
  assert.equal(healthArc({ side: "neutral", hp: 2, max_hp: 7 }), null);
});

test("a hurt hero's arc is the share left, in the one arc colour", () => {
  assert.deepEqual(healthArc({ side: "hero", hp: 2, max_hp: 8 }), { fraction: 0.25, colour: ARC_COLOUR });
  assert.deepEqual(healthArc({ side: "friend", hp: 4, max_hp: 4 }), { fraction: 1, colour: ARC_COLOUR });
});

test("a downed hero or one with no numbers shows none", () => {
  assert.equal(healthArc({ side: "hero", hp: 0, max_hp: 8, down: true }), null);
  assert.equal(healthArc({ side: "hero" }), null);
});

test("the arc colour is none of the side colours", () => {
  for (const side of ["#5fd47a", "#f0483a", "#f2cf45"]) assert.notEqual(ARC_COLOUR, side);
});
