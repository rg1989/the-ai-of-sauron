import assert from "node:assert/strict";
import test from "node:test";

import { cellsUnder, toLocal } from "../../web/js/board/diorama/footprint.js";

test("a set piece covers the squares whose middle lies under it", () => {
  assert.deepEqual(cellsUnder({ at: [2, 1], size: [2, 2] }), [
    [1, 0],
    [2, 0],
    [1, 1],
    [2, 1],
  ]);
});

test("a turned piece covers the squares along its turned side, and its front is where it is turned to", () => {
  const cells = cellsUnder({ at: [2.5, 2.5], size: [3, 1], turn: 90 });
  assert.deepEqual(cells, [
    [2, 1],
    [2, 2],
    [2, 3],
  ]);
  const [across, deep] = toLocal({ at: [0, 0], turn: 90 }, 1, 0); // one square east of a piece that faces east
  assert.ok(Math.abs(across) < 1e-9 && Math.abs(deep - 1) < 1e-9);
});
