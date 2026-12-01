// The tinted squares of a spell's area on the ground (web/js/board/area-mark.js): the box they fill, the edge drawn
// only round the outside of the set, and the flash that holds then fades.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  areaBox,
  areaEdges,
  flashOpacity,
  FLASH_HOLD_MS,
  FLASH_FADE_MS,
} from "../../web/js/board/area-mark.js";

const cone = [
  [1, 0],
  [2, -1],
  [2, 0],
  [2, 1],
];

test("the box of a set of squares holds them all", () => {
  assert.deepEqual(areaBox(cone), { x: 1, y: -1, w: 2, h: 3 });
  assert.deepEqual(areaBox([[5, 7]]), { x: 5, y: 7, w: 1, h: 1 });
});

test("one square has four edges; two side by side share none of theirs", () => {
  assert.equal(areaEdges([[0, 0]]).length, 4);
  const pair = areaEdges([
    [0, 0],
    [1, 0],
  ]);
  assert.equal(pair.length, 6);
  assert.ok(!pair.some(([a, b]) => a[0] === 1 && b[0] === 1 && a[1] === 0 && b[1] === 1));
});

test("the edge of a cone runs only round its outside", () => {
  // the 4 squares' 16 sides less the 3 shared sides counted twice: 10
  assert.equal(areaEdges(cone).length, 10);
});

test("a flash holds, then fades to nothing", () => {
  assert.equal(flashOpacity(0), 1);
  assert.equal(flashOpacity(FLASH_HOLD_MS), 1);
  const half = flashOpacity(FLASH_HOLD_MS + FLASH_FADE_MS / 2);
  assert.ok(half > 0 && half < 1);
  assert.equal(flashOpacity(FLASH_HOLD_MS + FLASH_FADE_MS), 0);
  assert.equal(flashOpacity(FLASH_HOLD_MS + FLASH_FADE_MS + 500), 0);
  assert.equal(flashOpacity(-10), 0);
});
