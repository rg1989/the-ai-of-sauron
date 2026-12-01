// The ground past a map's edge (docs/notes/crypt-fixes.md piece 6): by default the painting runs on mirrored (the
// first campaign's zones); a zone whose diorama says "beyond": "plain" gets plain ground there instead, the
// painting's own border colour darkened, with no mirrored picture (the churchyard's mausoleum floor showed again
// past its walls from the north and the east).
import assert from "node:assert/strict";
import test from "node:test";

import { beyondOf, borderColour, DARKER, plainBeyond } from "../../web/js/board/ground-beyond.js";

// a 4 x 3 picture, RGBA, row by row: a red rim round a white middle
function picture() {
  const w = 4;
  const h = 3;
  const data = new Uint8ClampedArray(w * h * 4);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const i = (y * w + x) * 4;
      const rim = x === 0 || y === 0 || x === w - 1 || y === h - 1;
      data.set(rim ? [200, 0, 0, 255] : [255, 255, 255, 255], i);
    }
  }
  return { data, width: w, height: h };
}

test("the border colour is the mean of the picture's outer ring, 0 to 1", () => {
  const { data, width, height } = picture();
  const [r, g, b] = borderColour(data, width, height);
  assert.ok(Math.abs(r - 200 / 255) < 1e-9 && g === 0 && b === 0);
});

test("only a zone that asks for plain ground gets it", () => {
  assert.equal(beyondOf({ diorama: { beyond: "plain" } }), "plain");
  assert.equal(beyondOf({ diorama: { lighting: "day" } }), null);
  assert.equal(beyondOf({}), null);
});

test("the plain ground is the border colour darkened, and off when not asked", () => {
  const { data, width, height } = picture();
  const on = plainBeyond({ diorama: { beyond: "plain" } }, { data, width, height });
  assert.equal(on.length, 4);
  assert.ok(Math.abs(on[0] - (200 / 255) * DARKER) < 1e-9 && on[3] === 1);
  assert.deepEqual(plainBeyond({ diorama: {} }, { data, width, height }), [0, 0, 0, 0]);
});
