import assert from "node:assert/strict";
import test from "node:test";

import { hpDuring } from "../../web/js/board/figures/cue-life.js";
import { RISE_AT, bandLight, healAt } from "../../web/js/board/figures/heal-looks.js";
import { numberAt, numberFont, numberSide, numberText } from "../../web/js/board/figures/numbers.js";

test("the heal's light rises from the base ring to over the head, then fades", () => {
  assert.ok(healAt(0).band <= 0 && healAt(0).glow === 0);
  assert.ok(healAt(0.5).band > 0.5 && healAt(0.5).glow === 1);
  assert.ok(healAt(0.85).band > 1 && healAt(1).glow < 1e-9);
  for (let p = 0; p < 0.65; p += 0.1) assert.ok(healAt(p + 0.1).band > healAt(p).band);
});

test("the light is bright at its band, faint in its trail below, dark above it", () => {
  const band = 0.5;
  assert.ok(bandLight(0.5, band, 1) > 0.95);
  assert.ok(bandLight(0.2, band, 1) > 0.05 && bandLight(0.2, band, 1) < 0.5);
  assert.ok(bandLight(0.95, band, 1) < 0.01);
  assert.equal(bandLight(0.5, band, 0), 0);
});

test("the health arc fills as the light passes, and a downed figure gets up as the light reaches it", () => {
  assert.equal(hpDuring(2, 9, 0), 2);
  assert.ok(hpDuring(2, 9, 0.4) > 2 && hpDuring(2, 9, 0.4) < 9);
  assert.equal(hpDuring(2, 9, 1), 9);
  assert.ok(RISE_AT > 0 && RISE_AT < 0.3 && healAt(RISE_AT).band < 0.35); // the light at the lying body
});

test("damage and healing read the same way: -N and +N", () => {
  assert.equal(numberText("heal", 7), "+7");
  assert.equal(numberText("hit", 4), "-4");
  assert.equal(numberText("hit", 0), "");
  assert.equal(numberText("heal", null), "");
});

test("a number floats up and fades, and stays readable far off", () => {
  assert.ok(numberAt(0).opacity === 0 && numberAt(0.3).opacity === 1);
  assert.ok(numberAt(0.9).rise > numberAt(0.3).rise && numberAt(1).opacity === 0);
  assert.ok(numberFont(10) >= 15 && numberFont(200) <= 24);
});

// join review: Nina's "+5" rose straight up onto the plate of Roman, who stood behind her (heal-day-host.png). The
// number rises beside its figure's head, off the column of plates over it.
test("a number rises beside the head, off the column of name plates", () => {
  assert.ok(numberSide(10) >= 14 && numberSide(45) > numberSide(10) && numberSide(400) <= 34);
});
