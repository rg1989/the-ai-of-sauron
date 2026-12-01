// The sunk rock of a cave reads as cut rock lying low in front of the room, not as a flat dark slab
// (web/js/board/diorama/rock-top.js reliefOf, rock-sunk-look.js sunkTone): low ledges and lumps rise on its top as
// it sinks, a lit lip runs along the rim, and it falls off into the dark away from the room.
import assert from "node:assert/strict";
import test from "node:test";

import { RELIEF, RELIEF_STEP, reliefOf } from "../../web/js/board/diorama/rock-top.js";
import { sunkTone } from "../../web/js/board/diorama/rock-sunk-look.js";

const rimDistance = ([x, z]) => Math.min(x, z, 40 - x, 40 - z); // a square top 40 across

function grid(from, to, step) {
  const points = [];
  for (let x = from; x <= to; x += step) {
    for (let z = from; z <= to; z += step) points.push([x, z]);
  }
  return points;
}

test("the sunk rock's relief: none at the rim nor under a thing on the top, never below the top", () => {
  const keep = [[20, 20]];
  const relief = reliefOf(
    [
      [0, 9],
      [20, 20],
      [20.2, 20],
      [9, 0],
      [40, 31],
    ],
    rimDistance,
    keep,
  );
  assert.equal(relief[0], 0);
  assert.equal(relief[1], 0);
  assert.ok(relief[2] < 0.02);
  assert.equal(relief[3], 0);
  assert.equal(relief[4], 0);
  const inside = reliefOf(grid(4, 36, 0.37), rimDistance, keep);
  assert.ok(inside.every((h) => h >= 0 && h <= RELIEF + 1e-9));
  assert.ok(
    inside.some((h) => h > RELIEF * 0.5),
    "some ledges stand well up",
  );
});

test("the relief lies in ledges (strata), not one smooth swell", () => {
  const inside = reliefOf(grid(4, 36, 0.37), rimDistance, []);
  const onLedge = inside.filter((h) => {
    const k = Math.round(h / RELIEF_STEP);
    return Math.abs(h - k * RELIEF_STEP) < 0.02;
  });
  assert.ok(onLedge.length >= inside.length * 0.6, `${onLedge.length} of ${inside.length} on a ledge`);
  const levels = new Set(onLedge.map((h) => Math.round(h / RELIEF_STEP)));
  assert.ok(levels.size >= 3, "at least three ledges");
});

test("the sunk top: a lit lip at the rim, darker further in, falling off into the dark", () => {
  assert.equal(sunkTone(0.1, 0), 1); // the standing rock keeps its look
  assert.equal(sunkTone(5, 0), 1);
  const lip = sunkTone(0.08, 1);
  assert.ok(lip > 1.3, `the lip is lit: ${lip}`);
  assert.ok(lip > sunkTone(0.6, 1));
  let last = sunkTone(0.6, 1);
  for (let rim = 1; rim <= 7; rim += 0.5) {
    const tone = sunkTone(rim, 1);
    assert.ok(tone <= last + 1e-9, "never lighter away from the room");
    last = tone;
  }
  assert.ok(sunkTone(7, 1) < 0.5 * sunkTone(0.6, 1), "far from the room it is near the dark");
  const half = sunkTone(0.08, 0.5);
  assert.ok(half > 1 && half < lip, "the lip comes on as the rock sinks");
});

test("the top's distance from its rim reaches as far as the fall into the dark, so the far sunk rock is dark", async () => {
  const { lidShape } = await import("../../web/js/board/diorama/rock-lid.js");
  const { FALL_TO, FAR } = await import("../../web/js/board/diorama/rock-sunk-look.js");
  const { densify } = await import("../../web/js/board/diorama/rock-top.js");
  const { areaOf } = await import("../../web/js/board/diorama/outline.js");
  let loop = [
    [0, 0],
    [24, 0],
    [24, 24],
    [0, 24],
  ];
  if (areaOf(loop) > 0) loop = loop.reverse(); // the outer loop of a mass turns the negative way
  const shape = lidShape(densify([loop], 0.5), 2.2, []);
  const rims = Array.from(shape.getAttribute("rim").array);
  assert.ok(Math.max(...rims) >= FALL_TO, `the rim reaches ${Math.max(...rims)}`);
  assert.ok(Math.abs(sunkTone(FALL_TO, 1) - FAR) < 1e-9);
  shape.dispose();
});

test("the ledges stand tall enough to catch the room's light, and none rises by the rim", () => {
  const points = grid(4, 36, 0.37);
  const inside = reliefOf(points, rimDistance, []);
  const levels = [...new Set(inside.filter((h) => h > 0.01).map((h) => Math.round(h / RELIEF_STEP)))];
  assert.ok(RELIEF_STEP >= 0.14, `a ledge rises ${RELIEF_STEP}`);
  assert.ok(levels.length >= 3, "three ledges or more");
  const byRim = reliefOf(
    points.filter((p) => rimDistance(p) < 0.5),
    rimDistance,
    [],
  );
  assert.ok(
    byRim.every((h) => h < 0.01),
    "the rim stays low: it hides no more of the room than the stub",
  );
});
