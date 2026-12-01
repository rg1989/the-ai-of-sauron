// A feature's uses on the sheet: a few uses as pips with "2 of 2"; a pool of hit points (Lay on Hands) as words
// only, "20 of 20 hit points", never a row of twenty pips.
import { test } from "node:test";
import assert from "node:assert/strict";
import { usesLine } from "../../web/js/ui/heroes/parts.js";

test("a feature with a few uses shows its pips and how many are left", () => {
  assert.deepEqual(usesLine("second-wind", { left: 1, max: 2, back: "short" }), {
    pips: true,
    text: "1 of 2 · back after a short rest",
  });
});

test("Lay on Hands is a pool of hit points: words, no pips", () => {
  assert.deepEqual(usesLine("lay-on-hands", { left: 15, max: 20, back: "long" }), {
    pips: false,
    text: "15 of 20 hit points · back after a long rest",
  });
});

test("a feature that gets one use back on a short rest says so (Second Wind, Channel Divinity)", () => {
  assert.equal(
    usesLine("second-wind", { left: 0, max: 2, back: "short", short: 1 }).text,
    "0 of 2 · 1 back after a short rest, all after a long rest",
  );
});
