// A zone's own light over a preset (docs/notes/last-look.md piece 2, web/js/board/diorama/lighting.js): a zone's
// "diorama.lighting" is a preset's name, as before, or {"preset": <name>, <a preset's fields>...}: the fields it gives
// replace the preset's (sun, sky and post field by field), colours written "#rrggbb", the sun's `from` made a unit.
import assert from "node:assert/strict";
import test from "node:test";

import { FIELDS, lightingOf } from "../../web/js/board/diorama/lighting.js";
import { PRESETS, mixPresets } from "../../web/js/board/diorama/presets.js";

test("a preset's name, or none, is the preset itself, as before", () => {
  assert.equal(lightingOf({ lighting: "torch", tint: "dusk" }), PRESETS.torch);
  assert.equal(lightingOf({ lighting: "sky", tint: "dusk" }), PRESETS.dusk);
  assert.equal(lightingOf({ lighting: "sky", tint: "noon" }), PRESETS.day);
  assert.equal(lightingOf({}), PRESETS.day);
});

test("the fields are a preset's fields, and the preset it starts from", () => {
  assert.deepEqual([...FIELDS].sort(), ["preset", ...Object.keys(PRESETS.day)].sort());
});

test("a zone's own values replace the preset's; the rest is the preset's; the preset is not changed", () => {
  const before = JSON.stringify(PRESETS.dusk);
  const own = {
    preset: "dusk",
    sun: { colour: "#c9b8a2", strength: 1.4, from: [-3, 1, 1] },
    sky: { top: "#5c6676" },
    haze: "#2a2e36",
    ground: [0.7, 0.72, 0.78],
    lamps: 1,
    post: { vignette: 0.6 },
  };
  const made = lightingOf({ lighting: own, tint: "noon" });
  assert.equal(made.sun.colour, 0xc9b8a2);
  assert.equal(made.sun.strength, 1.4);
  assert.ok(Math.abs(Math.hypot(...made.sun.from) - 1) < 1e-9);
  assert.ok(made.sun.from[0] < -0.9 && made.sun.from[1] > 0.29 && made.sun.from[1] < 0.31);
  assert.equal(made.sky.top, 0x5c6676);
  assert.equal(made.sky.bottom, PRESETS.dusk.sky.bottom);
  assert.equal(made.sky.strength, PRESETS.dusk.sky.strength);
  assert.equal(made.haze, 0x2a2e36);
  assert.deepEqual(made.ground, [0.7, 0.72, 0.78]);
  assert.equal(made.lamps, 1);
  assert.equal(made.post.vignette, 0.6);
  assert.equal(made.post.blur, PRESETS.dusk.post.blur);
  assert.deepEqual(made.indoor, PRESETS.dusk.indoor);
  assert.equal(JSON.stringify(PRESETS.dusk), before);
});

test("without a preset named, the zone's own values go over the one its hour gives", () => {
  assert.equal(lightingOf({ lighting: { shadow: 0.5 }, tint: "dusk" }).sky.top, PRESETS.dusk.sky.top);
  assert.equal(lightingOf({ lighting: { shadow: 0.5 }, tint: "noon" }).shadow, 0.5);
});

test("a zone's own light mixes as a preset does", () => {
  const made = lightingOf({ lighting: { preset: "torch", haze: "#000000" } });
  const half = mixPresets(made, PRESETS.night, 0.5);
  assert.deepEqual(Object.keys(half).sort(), Object.keys(PRESETS.day).sort());
});
