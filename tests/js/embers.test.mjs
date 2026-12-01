// The embers over the menu backdrop (web/js/ui/embers.js, docs/SPEC.md 5b), as the old game had them: about 70
// small glowing sparks that rise and sway; one that leaves the top comes back at the bottom. They stop (no frame
// is asked for) while the game is played or the tab is hidden.
import { test } from "node:test";
import assert from "node:assert/strict";

import { EMBERS, makeEmbers } from "../../web/js/ui/embers.js";
import { el } from "./fake-dom.mjs";

function fakeCanvas() {
  const canvas = el("canvas");
  const drawn = [];
  const ctx = {
    clearRect: () => drawn.push("clear"),
    beginPath() {},
    arc: () => drawn.push("arc"),
    fill() {},
  };
  canvas.getContext = () => ctx;
  return { canvas, drawn };
}

// requestAnimationFrame by hand: tick() runs the frame asked for, if any.
function fakeFrames() {
  let waiting = null;
  let now = 0;
  return {
    frame: (fn) => {
      waiting = fn;
      return 1;
    },
    cancel: () => (waiting = null),
    tick() {
      const fn = waiting;
      waiting = null;
      now += 16;
      if (fn) fn(now);
      return Boolean(fn);
    },
    asked: () => waiting !== null,
  };
}

function embers() {
  const { canvas, drawn } = fakeCanvas();
  const frames = fakeFrames();
  let seed = 0.37;
  const random = () => {
    seed = (seed * 9301 + 0.49297) % 1;
    return seed;
  };
  const made = makeEmbers(canvas, { ...frames, random, size: () => [800, 600], ratio: 1 });
  return { canvas, drawn, frames, embers: made };
}

test("about 70 sparks, spread over the screen, the canvas the screen's size", () => {
  const { canvas, embers: e } = embers();
  assert.equal(EMBERS, 70);
  assert.equal(e.sparks().length, 70);
  assert.equal(canvas.width, 800);
  assert.equal(canvas.height, 600);
  for (const spark of e.sparks()) {
    assert.ok(spark.x >= 0 && spark.x <= 800);
    assert.ok(spark.y >= 0 && spark.y <= 600);
  }
});

test("running, every frame draws them and they rise", () => {
  const { drawn, frames, embers: e } = embers();
  const before = e.sparks().map((s) => s.y);
  e.run(true);
  assert.ok(frames.tick());
  const after = e.sparks().map((s) => s.y);
  assert.ok(
    after.every((y, i) => y < before[i]),
    "every spark rose",
  );
  assert.equal(drawn.filter((d) => d === "arc").length, 70);
  assert.ok(frames.asked(), "the next frame is asked for");
});

test("a spark that leaves the top comes back at the bottom", () => {
  const { frames, embers: e } = embers();
  e.sparks()[0].y = -11;
  e.run(true);
  frames.tick();
  assert.ok(e.sparks()[0].y > 600);
});

test("stopped (in play, or the tab hidden), no frame is asked for and nothing is drawn", () => {
  const { drawn, frames, embers: e } = embers();
  e.run(true);
  frames.tick();
  e.run(false);
  assert.equal(frames.asked(), false);
  assert.equal(e.running(), false);
  const count = drawn.length;
  frames.tick();
  assert.equal(drawn.length, count);
  e.run(true);
  e.run(true);
  assert.ok(frames.asked());
});
