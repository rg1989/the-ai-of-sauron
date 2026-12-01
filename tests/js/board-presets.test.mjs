import assert from "node:assert/strict";
import test from "node:test";

import { PRESETS, hasSun, mixPresets, presetFor, sunYaw } from "../../web/js/board/diorama/presets.js";

test("the 5 presets have the same fields", () => {
  assert.deepEqual(Object.keys(PRESETS), ["day", "dusk", "night", "overcast", "torch"]);
  const fields = Object.keys(PRESETS.day).sort();
  for (const preset of Object.values(PRESETS)) assert.deepEqual(Object.keys(preset).sort(), fields);
});

test("a map's own lighting wins; the sky follows the day's tint, then the mood", () => {
  assert.equal(presetFor({ lighting: "torch", tint: "noon", mood: "calm" }), "torch");
  assert.equal(presetFor({ lighting: "sky", tint: "morning", mood: "festive" }), "day");
  assert.equal(presetFor({ lighting: "sky", tint: "golden", mood: "festive" }), "dusk");
  assert.equal(presetFor({ lighting: "sky", tint: "dusk", mood: "dread" }), "dusk");
  assert.equal(presetFor({ lighting: "sky", tint: "noon", mood: "dread" }), "overcast");
  assert.equal(presetFor({ lighting: "nonsense", tint: null, mood: null }), "day");
  assert.equal(presetFor({}), "day");
});

test("overcast and torch have no sun", () => {
  assert.equal(hasSun(PRESETS.day), true);
  assert.equal(hasSun(PRESETS.overcast), false);
  assert.equal(hasSun(PRESETS.torch), false);
});

test("a glide between two presets starts at the first and ends at the second", () => {
  assert.deepEqual(mixPresets(PRESETS.day, PRESETS.night, 0), PRESETS.day);
  assert.deepEqual(mixPresets(PRESETS.day, PRESETS.night, 1), PRESETS.night);
  const half = mixPresets(PRESETS.day, PRESETS.night, 0.5);
  const between = (PRESETS.day.sun.strength + PRESETS.night.sun.strength) / 2;
  assert.ok(Math.abs(half.sun.strength - between) < 1e-9);
  assert.equal(
    mixPresets({ ...PRESETS.day, haze: 0x000000 }, { ...PRESETS.day, haze: 0xffffff }, 0.5).haze,
    0x808080,
  );
  assert.ok(Math.abs(Math.hypot(...half.sun.from) - 1) < 1e-9);
});

test("the sun's turn is the one the board's shadows already use", () => {
  assert.ok(Math.abs(sunYaw([-10, 26, -10]) - (-3 * Math.PI) / 4) < 1e-9);
});

// The owner: "underborrow a slightly too dark". Where the party sees, a cave by torch shows its floor at about two
// thirds of Thimblewick's by day: the cave's painting (luminance 84) is darker than the town's (137), so it is shown
// near its full value. In its own colours: never redder than the painting (the lamps and the grade warm it), so green
// and blue are held at least as high as red. Its lights still read as pools against it.
test("a cave by torch shows the painting at about two thirds of the day, not reddened", () => {
  const torch = PRESETS.torch;
  const shown = torch.ground.map((k, i) => k * torch.seen[i]);
  for (const k of shown) assert.ok(k > 0.84 && k < 1.0, `ground ${k}`);
  assert.ok(shown[1] >= shown[0] && shown[2] >= shown[0], `no red cast ${shown}`);
  assert.ok(Math.max(...shown) - Math.min(...shown) < 0.1, `cast ${shown}`);
  const red = (torch.sky.top >> 16) & 255;
  const blue = torch.sky.top & 255;
  assert.ok(red - blue < 40, "the fill light is near white, not brown");
  assert.ok(torch.sky.strength >= 1.6 && torch.sky.strength <= 2.2);
  assert.ok(torch.lamps === 1);
});
