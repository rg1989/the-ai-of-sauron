// A name plate that must move glides there with a short ease, never a jump; a thin line ties a plate that had to
// move away from its figure.
import { test } from "node:test";
import assert from "node:assert/strict";
import { blendBox, easeMs, makeEase, PLATE_EASE_MS, tieLine } from "../../web/js/board/figures/plate-ease.js";

// Each place's box this frame: below at y 300, above at y 100, beside at x 400 (a figure that stands still).
const BOXES = {
  "below:0:0": { l: 70, r: 130, t: 300, b: 320 },
  "above:0:0": { l: 70, r: 130, t: 100, b: 120 },
  "beside:0:4": { l: 400, r: 460, t: 200, b: 220 },
};
const boxOf = (key) => BOXES[key];

test("a plate seen for the first time is at its place at once", () => {
  const ease = makeEase();
  assert.deepEqual(ease.boxAt("nib", "below:0:0", 1000, boxOf), BOXES["below:0:0"]);
});

test("a plate that keeps its place does not ease", () => {
  const ease = makeEase();
  ease.boxAt("nib", "below:0:0", 1000, boxOf);
  assert.deepEqual(ease.boxAt("nib", "below:0:0", 1016, boxOf), BOXES["below:0:0"]);
});

test("a plate that changes place eases from the old place to the new one", () => {
  const ease = makeEase();
  ease.boxAt("nib", "below:0:0", 1000, boxOf);
  assert.deepEqual(ease.boxAt("nib", "above:0:0", 2000, boxOf), BOXES["below:0:0"]);
  const ms = easeMs(200);
  const half = ease.boxAt("nib", "above:0:0", 2000 + ms / 2, boxOf);
  assert.ok(half.t < 250 && half.t > 150, `half way: ${half.t}`);
  assert.deepEqual(ease.boxAt("nib", "above:0:0", 2000 + ms, boxOf), BOXES["above:0:0"]);
});

test("a long move starts and ends gently: no frame moves the plate far", () => {
  const ease = makeEase();
  ease.boxAt("nib", "below:0:0", 1000, boxOf);
  let last = ease.boxAt("nib", "above:0:0", 2000, boxOf);
  for (let t = 2016; t < 2000 + easeMs(200) + 32; t += 16) {
    const box = ease.boxAt("nib", "above:0:0", t, boxOf);
    assert.ok(Math.abs(box.t - last.t) < 40, `${Math.abs(box.t - last.t).toFixed(0)} px in a frame at ${t}`);
    last = box;
  }
});

test("a plate whose place changes again as it glides goes on from where it is, never jumps", () => {
  const ease = makeEase();
  ease.boxAt("nib", "below:0:0", 1000, boxOf);
  ease.boxAt("nib", "above:0:0", 2000, boxOf);
  const mid = ease.boxAt("nib", "above:0:0", 2000 + easeMs(200) / 3, boxOf);
  const next = ease.boxAt("nib", "beside:0:4", 2000 + easeMs(200) / 3 + 16, boxOf);
  assert.ok(Math.hypot(next.l - mid.l, next.t - mid.t) < 20, `jumped from ${mid.t} to ${next.t}`);
});

test("with reduced motion a plate is at its new place at once", () => {
  const ease = makeEase();
  ease.boxAt("nib", "below:0:0", 1000, boxOf);
  assert.deepEqual(ease.boxAt("nib", "above:0:0", 2000, boxOf, true), BOXES["above:0:0"]);
});

test("the ease is short, a little longer for a longer way", () => {
  assert.ok(PLATE_EASE_MS >= 100 && PLATE_EASE_MS <= 250);
  assert.equal(easeMs(0), PLATE_EASE_MS);
  assert.ok(easeMs(300) > easeMs(50) && easeMs(2000) <= 360);
});

test("a plate that was hidden shows at its place at once", () => {
  const ease = makeEase();
  ease.boxAt("nib", "below:0:0", 1000, boxOf);
  assert.equal(ease.boxAt("nib", "hidden", 1100, boxOf), null);
  assert.deepEqual(ease.boxAt("nib", "above:0:0", 1200, boxOf), BOXES["above:0:0"]);
});

test("forget drops a figure's place", () => {
  const ease = makeEase();
  ease.boxAt("nib", "below:0:0", 1000, boxOf);
  ease.forget("nib");
  assert.deepEqual(ease.boxAt("nib", "above:0:0", 1100, boxOf), BOXES["above:0:0"]);
});

test("blendBox goes from one box to the other", () => {
  const a = { l: 0, r: 10, t: 0, b: 10 };
  const b = { l: 100, r: 110, t: 50, b: 60 };
  assert.deepEqual(blendBox(a, b, 0), a);
  assert.deepEqual(blendBox(a, b, 1), b);
  assert.deepEqual(blendBox(a, b, 0.5), { l: 50, r: 60, t: 25, b: 35 });
});

test("a tie runs from the figure's point to the nearest edge of its plate", () => {
  const box = { l: 140, r: 200, t: 300, b: 320 };
  assert.deepEqual(tieLine(box, { x: 100, y: 290 }), { x1: 100, y1: 290, x2: 140, y2: 300 });
  const over = { l: 80, r: 140, t: 200, b: 220 };
  assert.deepEqual(tieLine(over, { x: 100, y: 240 }), { x1: 100, y1: 240, x2: 100, y2: 220 });
});

test("a plate at its figure's point has no tie", () => {
  assert.equal(tieLine({ l: 70, r: 130, t: 303, b: 323 }, { x: 100, y: 300 }), null);
});
