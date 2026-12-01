// The compass on the board (web/js/ui/compass.js): its needle points north on screen, whatever the camera's yaw.
import { test } from "node:test";
import assert from "node:assert/strict";
import { needleTurn } from "../../web/js/ui/compass.js";

test("the needle turns with the view: up at yaw 0, top-right at 45, right at 90", () => {
  assert.equal(needleTurn(0), 0);
  assert.equal(needleTurn(Math.PI / 4), 45);
  assert.equal(needleTurn(Math.PI / 2), 90);
});
