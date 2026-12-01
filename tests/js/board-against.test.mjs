// Things that stand against a wall (web/js/board/diorama/against.js): a bookcase flush with the inner face of the
// wall run nearest it, facing into the room, never two overlapping.
import assert from "node:assert/strict";
import test from "node:test";

import { againstWalls, tagAgainst, tagOnWall } from "../../web/js/board/diorama/against.js";
import { THICK } from "../../web/js/board/diorama/wall-graph.js";

// A room with one wall along its north side: the run's squares are y 0, the room is south of it.
const north = {
  building: { id: "room", has: new Set(["1,1", "2,1", "3,1", "4,1"]) },
  graph: {
    runs: [
      {
        cells: [
          [0, 0],
          [6, 0],
        ],
        dx: 1,
        dy: 0,
        step: 1,
        length: 6,
        from: 0,
        to: 6,
        inside: { left: false, right: true },
      },
    ],
  },
};
const shelf = (x, y) => ({ set: "bookcase", at: [x + 0.5, y + 0.5], turn: 77, cell: [x, y], face: "wall" });
const sizes = { bookcase: { wide: 1, deep: 0.3 } };

test("a bookcase stands flush with the wall's inner face and faces the room", () => {
  const [one] = againstWalls([shelf(2, 1)], [north], sizes);
  assert.ok(Math.abs(one.at[1] - (0.5 + THICK / 2 + 0.15)) < 1e-6, `z ${one.at[1]}`);
  assert.equal(one.at[0], 2.5);
  assert.equal(one.turn, 0); // faces south, into the room
});

test("bookcases side by side along a wall never overlap: the ones that would are left out", () => {
  const out = againstWalls([shelf(1, 1), shelf(2, 1), { ...shelf(2, 1), at: [2.9, 1.5] }], [north], sizes);
  assert.equal(out.length, 2);
  assert.ok(Math.abs(out[1].at[0] - out[0].at[0]) >= 1 - 1e-6);
});

test("things that do not stand against walls, and squares in no building, stay as they were", () => {
  const barrel = { model: "Barrel", at: [2.4, 1.4], turn: 12, cell: [2, 1] };
  const outside = shelf(9, 9);
  assert.deepEqual(againstWalls([barrel, outside], [north], sizes), [barrel, outside]);
});

test("a thing set against a wall knows that wall (its building and run), so it sinks with it", () => {
  const [one] = againstWalls([shelf(2, 1)], [north], sizes);
  assert.deepEqual(one.against, { building: "room", run: 0 });
});

test("a set the zone marks as standing against a wall (a hearth) knows its wall too, and does not move", () => {
  const hearth = { set: "hearth", at: [3.0, 1.4], against: true };
  const [one] = tagAgainst([hearth], [north]);
  assert.deepEqual(one.against, { building: "room", run: 0 });
  assert.deepEqual(one.at, [3.0, 1.4]);
  const free = { set: "barrel", at: [3.0, 1.4] };
  assert.deepEqual(tagAgainst([free], [north]), [free]);
});

test("a wall bookcase too far from any wall to stand against one is left out: never a bookcase free on the floor", () => {
  const far = shelf(2, 3); // two squares out from the north wall's line: too far to be set against it
  const deep = { ...north, building: { id: "room", has: new Set([...north.building.has, "2,3"]) } };
  assert.deepEqual(againstWalls([far], [deep], sizes), []);
});

test("nothing goes with a short run inside a pier (a chimney breast): a hearth before it goes with the wall line", () => {
  // the north wall y 0 from x 0 to 6, with a pier at x 2-3, y 0-1: its short run along y 1 faces the room
  const stub = {
    cells: [
      [2, 1],
      [3, 1],
    ],
    dx: 1,
    dy: 0,
    step: 1,
    length: 1,
    from: 0,
    to: 1,
    inside: { left: false, right: true },
  };
  const building = { id: "room", has: new Set([...north.building.has, "3,2"]) };
  const withPier = { building, graph: { runs: [...north.graph.runs, stub], piers: [[2, 0]] } };
  const [one] = tagAgainst([{ set: "hearth", at: [3.0, 2.4], against: true }], [withPier]);
  assert.deepEqual(one.against, { building: "room", run: 0 });
});

test("trim hung on a wall (a leaning ladder, a planter) knows the wall square's run, so it hides with that wall", () => {
  const ladder = { model: "ladder", at: [2.5, -0.2], cell: [2, 0], trim: true };
  const barrel = { model: "barrel", at: [2.5, 1.5], cell: [2, 1] };
  const building = { id: "room", has: new Set([...north.building.has, "2,0"]) };
  const [one, two] = tagOnWall([ladder, barrel], [{ ...north, building }]);
  assert.deepEqual(one.against, { building: "room", run: 0 });
  assert.equal(two, barrel);
});
