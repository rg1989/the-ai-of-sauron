// The level-up on the board (docs/heroes.md section 6): the pillar of light comes in, holds and fades over its
// time, its light climbing the column; the figure grows to SWELL and settles back to its own size.
import { test } from "node:test";
import assert from "node:assert/strict";
import { SWELL, pillarAt, swellAt } from "../../web/js/board/figures/level-looks.js";

test("the pillar's light comes in, holds and is gone at its end", () => {
  assert.equal(pillarAt(0).glow, 0);
  assert.equal(pillarAt(0.4).glow, 1);
  assert.ok(pillarAt(0.9).glow < 0.5);
  assert.equal(pillarAt(1).glow, 0);
  assert.ok(pillarAt(0.1).rise < pillarAt(0.3).rise);
  assert.equal(pillarAt(0.5).rise, 1);
});

test("the figure swells to SWELL at the middle of its moment and is its own size before and after", () => {
  assert.equal(swellAt(-0.1), 1);
  assert.equal(swellAt(0), 1);
  assert.ok(Math.abs(swellAt(0.5) - SWELL) < 1e-9);
  assert.equal(swellAt(1), 1);
  assert.equal(swellAt(2), 1);
});

test("a feature's name floats up as words, not as a number", async () => {
  const { numberText } = await import("../../web/js/board/figures/numbers.js");
  assert.equal(numberText("word", "Bardic Inspiration"), "Bardic Inspiration");
  assert.equal(numberText("word", ""), "");
  assert.equal(numberText("heal", 4), "+4");
});
