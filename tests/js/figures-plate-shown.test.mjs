// A plate hides only when its figure is off the canvas or too small to read: a figure whose base front is off
// the bottom of the canvas but whose body is on it keeps its plate (the front figure of a column seen low).
import { test } from "node:test";
import assert from "node:assert/strict";
import { plateShown } from "../../web/js/board/figures/labels.js";

const SIZE = { w: 1200, h: 800 };
const at = (foot, top, more = {}) => ({ foot, top, opacity: 1, ...more });

test("a figure on the canvas shows its plate", () => {
  assert.equal(plateShown(at({ x: 300, y: 500, ppu: 60 }, { x: 300, y: 400 }), SIZE), true);
});

test("a figure whose base front is under the canvas but whose head is on it keeps its plate", () => {
  assert.equal(plateShown(at({ x: 300, y: 830, ppu: 200 }, { x: 300, y: 360 }), SIZE), true);
});

test("a figure wholly off the canvas hides its plate", () => {
  assert.equal(plateShown(at({ x: 1500, y: 500, ppu: 60 }, { x: 1500, y: 400 }), SIZE), false);
});

test("a figure too small to read hides its plate, unless it speaks", () => {
  const far = at({ x: 300, y: 500, ppu: 8 }, { x: 300, y: 490 });
  assert.equal(plateShown(far, SIZE), false);
  assert.equal(plateShown({ ...far, speaking: true }, SIZE), true);
});

test("a figure faded out hides its plate", () => {
  assert.equal(plateShown(at({ x: 300, y: 500, ppu: 60 }, { x: 300, y: 400 }, { opacity: 0 }), SIZE), false);
});

test("a figure whose base and head project off the canvas but whose body is on it keeps its plate", () => {
  // Seen from high and close, the front figure's head projects under the bottom edge; its back is on the canvas.
  const front = at({ x: 600, y: 900, ppu: 200 }, { x: 600, y: 860 }, { outline: [{ x: 600, y: 760 }] });
  assert.equal(plateShown(front, SIZE), true);
  const gone = at({ x: 600, y: 900, ppu: 200 }, { x: 600, y: 860 }, { outline: [{ x: 600, y: 840 }] });
  assert.equal(plateShown(gone, SIZE), false);
});
