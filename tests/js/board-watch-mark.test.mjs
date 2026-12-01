// A figure's watch on the ground (docs/sight-and-sneak.md section 5; the owner, 2026-11-17: "a more muted red and
// not checkered ... the cone of the vision ... should be like another color"): the walk a flat muted see-through
// red, the vision pale gold; red only for the walk, gold only for the vision, no orange; it eases in and fades out.
import { test } from "node:test";
import assert from "node:assert/strict";
import { WATCH_LOOKS, WATCH_IN_MS, WATCH_OUT_MS, easeWatch } from "../../web/js/board/watch-mark.js";

function hsl(hex) {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const most = Math.max(r, g, b);
  const least = Math.min(r, g, b);
  const d = most - least;
  let h = 0;
  if (d && most === r) h = ((g - b) / d) % 6;
  else if (d && most === g) h = (b - r) / d + 2;
  else if (d) h = (r - g) / d + 4;
  return {
    hue: (h * 60 + 360) % 360,
    light: (most + least) / 2,
    sat: d / (1 - Math.abs(most + least - 1) || 1),
  };
}

test("the walk: a muted red, a flat see-through fill, a thin soft edge, no stripes and no glow", () => {
  const walks = WATCH_LOOKS.walks;
  const { hue, light } = hsl(walks.colour);
  assert.ok(hue < 12 || hue > 350, `red (${hue})`);
  assert.ok(light < 0.45, "muted, not a bright red");
  assert.ok(walks.fill <= 0.35);
  assert.ok(walks.edge <= 0.5 && walks.edgeWidth <= 4);
  assert.equal(walks.glow, 0);
  assert.equal(walks.hatch, undefined);
});

test("the vision: pale gold, clearly not red and not orange; the sneaking cone stronger; the ring faint", () => {
  const vision = WATCH_LOOKS.vision;
  const { hue, light } = hsl(vision.colour);
  assert.ok(hue >= 40 && hue <= 55, `gold (${hue})`);
  assert.ok(light > 0.7, "pale");
  assert.ok(vision.coneEdge > vision.cone, "the outline is brighter than the fill");
  assert.ok(
    vision.ring < vision.cone && vision.ringEdge < vision.coneEdge,
    "the ring is fainter than the cone",
  );
  assert.ok(vision.sneak > 0.15, "the sneaking cone adds to the cone under it");
});

test("it eases in and fades out, never past 0 or 1", () => {
  assert.equal(easeWatch(0, 1, WATCH_IN_MS), 1);
  assert.equal(easeWatch(1, 0, WATCH_OUT_MS), 0);
  const half = easeWatch(0, 1, WATCH_IN_MS / 2);
  assert.ok(half > 0.4 && half < 0.6);
  assert.equal(easeWatch(0.9, 1, 10000), 1);
  assert.equal(easeWatch(0.1, 0, 10000), 0);
  assert.equal(easeWatch(0.5, 0.5, 16), 0.5);
});
