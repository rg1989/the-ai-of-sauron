// The pale light of the `rested` cue sits in depth like any other effect (web/js/board/figures/rest-looks.js): its
// glow is depth-tested, so a figure standing in front of the creature hides it, and it stands on the near side of
// the creature's body (its radius toward the camera, as the heal's sleeve does), so the creature's own body does not.
import assert from "node:assert/strict";
import test from "node:test";
import { GLOW_DEPTH, glowAt } from "../../web/js/board/figures/rest-looks.js";

const near = (a, b) => Math.abs(a - b) < 1e-6;

test("the glow is depth-tested and writes no depth", () => {
  assert.equal(GLOW_DEPTH.depthTest, true);
  assert.equal(GLOW_DEPTH.depthWrite, false);
});

test("the glow stands its radius from the body's axis toward the camera, at the light's height", () => {
  const camera = { position: { x: 0, y: 1.2, z: 10 } };
  const at = glowAt({ x: 0, z: 0, r: 0.4 }, 1.2, camera);
  assert.ok(near(at.x, 0) && near(at.y, 1.2) && near(at.z, 0.4));
  const side = glowAt({ x: 2, z: 3, r: 0.5 }, 0.8, { position: { x: 5, y: 0.8, z: 7 } });
  assert.ok(near(Math.hypot(side.x - 2, side.y - 0.8, side.z - 3), 0.5));
  assert.ok(side.x > 2 && side.z > 3); // toward the camera
});

test("a figure without a radius gets the default one; a camera on the axis leaves the glow there", () => {
  const at = glowAt({ x: 1, z: 1 }, 1, { position: { x: 1, y: 6, z: 1.0000001 } });
  assert.ok(Math.hypot(at.x - 1, at.y - 1, at.z - 1) <= 0.42 + 1e-6);
  const still = glowAt({ x: 1, z: 1 }, 1, { position: { x: 1, y: 1, z: 1 } });
  assert.deepEqual(still, { x: 1, y: 1, z: 1 });
});
