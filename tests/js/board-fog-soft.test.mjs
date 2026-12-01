// The soft edge of the fog of war (web/js/board/diorama/fog-soft.js): the per-square goals made finer and blurred,
// so the edge of sight follows a smooth curve over one to two squares and no square steps show.
import assert from "node:assert/strict";
import test from "node:test";

import { SCALE, softGoals } from "../../web/js/board/diorama/fog-soft.js";

// Goals as fog-bits.js goalsOf makes them: byte 0 seen, byte 1 known, byte 3 255.
function goalsWhere(W, H, seen) {
  const bytes = new Uint8Array(W * H * 4);
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const i = (y * W + x) * 4;
      bytes[i] = seen(x, y) ? 255 : 0;
      bytes[i + 1] = bytes[i];
      bytes[i + 3] = 255;
    }
  }
  return bytes;
}

// The soft field at a point in squares (the texel there).
function at(soft, W, x, y) {
  const w = W * SCALE;
  return soft[(Math.floor(y * SCALE) * w + Math.floor(x * SCALE)) * 4];
}

test("the soft field has SCALE texels a square each way, and an all-seen field stays all seen to its edges", () => {
  const soft = softGoals(
    goalsWhere(6, 4, () => true),
    6,
    4,
  );
  assert.equal(soft.length, 6 * SCALE * 4 * SCALE * 4);
  for (let i = 0; i < soft.length; i += 4) {
    assert.equal(soft[i], 255);
    assert.equal(soft[i + 1], 255);
    assert.equal(soft[i + 3], 255);
  }
});

test("a straight edge fades over one to two squares", () => {
  const W = 20;
  const soft = softGoals(
    goalsWhere(W, 6, (x) => x < 10),
    W,
    6,
  );
  assert.ok(at(soft, W, 2, 3) === 255);
  assert.ok(at(soft, W, 18, 3) === 0);
  assert.ok(Math.abs(at(soft, W, 10, 3) - 128) < 30, `${at(soft, W, 10, 3)}`);
  assert.ok(at(soft, W, 9.5, 3) < 220, `${at(soft, W, 9.5, 3)}`); // already fading inside the last square
  assert.ok(at(soft, W, 8, 3) > 235, `${at(soft, W, 8, 3)}`);
  assert.ok(at(soft, W, 12, 3) < 20, `${at(soft, W, 12, 3)}`);
});

test("a stepped edge (a staircase of squares) is smoothed: along it the light barely changes", () => {
  const W = 24;
  const soft = softGoals(
    goalsWhere(W, W, (x, y) => x + y < 24),
    W,
    W,
  );
  const along = [];
  for (let k = 6; k <= 18; k += 0.25) along.push(at(soft, W, k, 24 - k)); // on the line x + y = 24
  const spread = Math.max(...along) - Math.min(...along);
  assert.ok(spread < 50, `the edge steps by ${spread}`);
});

test("known is softened as seen is, each on its own", () => {
  const W = 12;
  const goals = goalsWhere(W, 4, (x) => x < 6);
  for (let i = 0; i < W * 4; i++) goals[i * 4 + 1] = 255; // all known
  const soft = softGoals(goals, W, 4);
  assert.equal(soft[1], 255);
  assert.equal(at(soft, W, 11, 2), 0);
  assert.equal(soft[(4 * SCALE * W * SCALE - 1) * 4 + 1], 255);
});
