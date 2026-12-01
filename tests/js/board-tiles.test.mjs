import assert from "node:assert/strict";
import test from "node:test";

import { cellXY, cellsOfNames, tileAt, waterBytes } from "../../web/js/board/diorama/tiles.js";

const map = {
  width: 3,
  height: 2,
  rows: ["g~F", "g≈g"],
  legend: { "g": "grass", "~": "water-shallow", "≈": "water-deep", "F": "hearth" },
};

test("tileAt reads the legend, and gives null outside the map", () => {
  assert.equal(tileAt(map, 1, 0), "water-shallow");
  assert.equal(tileAt(map, 5, 5), null);
});

test("water squares are marked in the first byte", () => {
  const bytes = waterBytes(map);
  assert.deepEqual([bytes[0], bytes[4], bytes[8]], [0, 255, 0]);
  assert.deepEqual([bytes[12], bytes[16], bytes[20]], [0, 255, 0]);
});

test("a cell name is the column letters then the row number", () => {
  assert.deepEqual(cellXY("A1"), [0, 0]);
  assert.deepEqual(cellXY("Z1"), [25, 0]);
  assert.deepEqual(cellXY("AA1"), [26, 0]);
  assert.deepEqual(cellXY("AB1"), [27, 0]);
  assert.deepEqual(cellXY("J26"), [9, 25]);
  assert.deepEqual(cellXY("D10"), [3, 9]);
  assert.equal(cellXY("a1"), null);
  assert.equal(cellXY("A0"), null);
  assert.equal(cellXY("12"), null);
});

test("the cells of a zone's doors or exits are read from their names", () => {
  assert.deepEqual(cellsOfNames({ I15: {}, J26: {} }), [
    [8, 14],
    [9, 25],
  ]);
  assert.deepEqual(cellsOfNames(undefined), []);
});
