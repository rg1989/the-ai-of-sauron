import assert from "node:assert/strict";
import test from "node:test";

import {
  HOVER,
  WALK,
  arcAt,
  breathAt,
  diveAt,
  dropAt,
  eased,
  fadeAt,
  flinchAt,
  flyAt,
  growInAt,
  hopAt,
  lungeAt,
  popAt,
  pulseAt,
  shakeAt,
  tipAt,
  walkTime,
} from "../../web/js/board/figures/motion.js";

test("a walk starts at its start and ends at its goal", () => {
  assert.equal(eased(0), 0);
  assert.equal(eased(1), 1);
  assert.equal(eased(-3), 0);
  assert.equal(eased(Infinity), 1);
  assert.ok(eased(0.5) > 0.49 && eased(0.5) < 0.51);
});

test("a long walk is paced by its length and never takes forever", () => {
  assert.equal(walkTime(1), WALK);
  assert.ok(walkTime(40) > 5 * WALK);
  assert.ok(walkTime(500) <= 9000);
});

test("a hop starts and ends on the ground, and is off the ground in between", () => {
  assert.equal(hopAt(0), 0);
  assert.equal(hopAt(WALK), 0);
  assert.equal(hopAt(Infinity), 0);
  assert.ok(hopAt(WALK / 8) > 0.05);
});

test("a lunge goes out and comes back", () => {
  assert.equal(lungeAt(0), 0);
  assert.equal(lungeAt(1), 0);
  assert.ok(Math.abs(lungeAt(0.45) - 1) < 1e-9);
});

test("a shake is over when its time is over, a fall ends flat", () => {
  assert.equal(shakeAt(1), 0);
  assert.equal(shakeAt(Infinity), 0);
  assert.equal(tipAt(0), 0);
  assert.equal(tipAt(Infinity), 1);
});

test("a breath is small and never negative", () => {
  for (let ms = 0; ms < 4000; ms += 250) {
    const b = breathAt(ms, 0);
    assert.ok(b >= 0 && b <= 0.02 + 1e-9);
  }
});

test("a flinch snaps back, staggers past its stance, and settles", () => {
  assert.equal(flinchAt(0.2), 1);
  assert.ok(flinchAt(0.75) < 0);
  assert.equal(flinchAt(1), 0);
  assert.equal(flinchAt(-1), 0);
});

test("a flier hovers, arcs on a glide, dips in a swoop and drops when down", () => {
  const calm = { t: 0, phase: 0, walked: 1, out: 0, hitPart: Infinity, down: false, dropPart: 0 };
  assert.equal(flyAt({ ...calm, risePart: Infinity, still: true }), HOVER);
  assert.ok(flyAt({ ...calm, risePart: Infinity, still: true, walked: 0.5 }) > HOVER + 0.15);
  assert.ok(flyAt({ ...calm, risePart: Infinity, still: true, out: 1 }) < HOVER * 0.3);
  assert.equal(flyAt({ ...calm, risePart: Infinity, still: true, down: true, dropPart: 1 }), 0);
});

test("a fade goes from seen to gone", () => {
  assert.equal(fadeAt(0), 1);
  assert.equal(fadeAt(1), 0);
  assert.equal(fadeAt(Infinity), 0);
  assert.equal(fadeAt(-1), 1);
});

test("a dive hops up, then sinks out of sight, small and gone", () => {
  const start = diveAt(0);
  assert.deepEqual(start, { up: 0, scale: 1, opacity: 1 });
  assert.ok(diveAt(0.25).up > 0.2);
  const end = diveAt(1);
  assert.ok(end.up < 0);
  assert.ok(end.scale < 0.3);
  assert.equal(end.opacity, 0);
});

test("a pop swells a little, then shrinks to nothing", () => {
  assert.equal(popAt(0), 1);
  assert.ok(popAt(0.3) > 1.1);
  assert.equal(popAt(1), 0);
});

test("a figure that arrives grows in and settles at full size", () => {
  assert.equal(growInAt(0), 0);
  assert.ok(growInAt(0.7) > 1);
  assert.equal(growInAt(1), 1);
  assert.equal(growInAt(Infinity), 1);
});

test("a dropped thing falls all the way and bounces once", () => {
  assert.equal(dropAt(0), 0);
  assert.equal(dropAt(1), 1);
  assert.ok(dropAt(0.7) >= 0.99);
  const bounce = Math.min(...Array.from({ length: 20 }, (_, i) => dropAt(0.7 + i * 0.015)));
  assert.ok(bounce < 1 && bounce > 0.85);
});

test("a thrown thing rises at its middle and lands", () => {
  assert.equal(arcAt(0, 1), 0);
  assert.ok(Math.abs(arcAt(0.5, 1) - 1) < 1e-9);
  assert.ok(Math.abs(arcAt(1, 1)) < 1e-9);
});

test("a ring pulses between 0 and 1", () => {
  assert.equal(pulseAt(0, 1000), 1);
  assert.ok(Math.abs(pulseAt(500, 1000)) < 1e-9);
  for (let t = 0; t < 3000; t += 77) assert.ok(pulseAt(t, 900) >= 0 && pulseAt(t, 900) <= 1);
});
