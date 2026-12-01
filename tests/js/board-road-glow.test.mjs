// The light of a road off the map (web/js/board/diorama/road-glow.js): ways out side by side on one edge are one
// passage with one door of light; a way out inside the map or under a shaft (the old well) has none.
import assert from "node:assert/strict";
import test from "node:test";

import { roadsOf } from "../../web/js/board/diorama/road-glow.js";

const zone = { width: 56, height: 42 };

test("two ways out side by side on the north edge are one passage, leading north", () => {
  assert.deepEqual(
    roadsOf(
      [
        [27, 0],
        [28, 0],
      ],
      [],
      zone,
    ),
    [
      {
        cells: [
          [27, 0],
          [28, 0],
        ],
        out: [0, -1],
        from: 27,
        to: 28,
      },
    ],
  );
});

test("a way out inside the map or under a shaft is no passage", () => {
  const well = { cell: [9, 25], shaft: { down: true } };
  assert.deepEqual(
    roadsOf(
      [
        [9, 25],
        [20, 20],
      ],
      [well],
      zone,
    ),
    [],
  );
  assert.deepEqual(roadsOf([[0, 10]], [{ cell: [0, 10], shaft: {} }], zone), []);
});

test("ways out on two edges, or apart on one, are passages of their own", () => {
  const passages = roadsOf(
    [
      [0, 10],
      [55, 3],
      [55, 4],
      [55, 9],
    ],
    [],
    zone,
  );
  assert.deepEqual(
    passages.map(({ out, from, to }) => [out, from, to]),
    [
      [[-1, 0], 10, 10],
      [[1, 0], 3, 4],
      [[1, 0], 9, 9],
    ],
  );
});
