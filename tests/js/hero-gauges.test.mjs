// The round hero card's gauges (web/js/ui/hero-gauges.js; owner, 2026-11-22: "a ring of health, like a gauge, and a
// gauge of movement" round the portrait, open at the bottom where the details sit).
import { test } from "node:test";
import assert from "node:assert/strict";
import { SWEEP, dashOf } from "../../web/js/ui/hero-gauges.js";

test("a gauge's dash is its share of the open sweep, on a path of length 100", () => {
  assert.equal(dashOf(1), `${SWEEP} 100`);
  assert.equal(dashOf(0.5), `${SWEEP / 2} 100`);
  assert.equal(dashOf(-1), "0 100");
  assert.equal(dashOf(3), `${SWEEP} 100`);
});
