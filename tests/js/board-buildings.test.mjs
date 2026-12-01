import assert from "node:assert/strict";
import test from "node:test";

import { buildingsOf, dress, wallSquares } from "../../web/js/board/diorama/buildings.js";

const legend = { ".": "grass", "#": "wall", "+": "door", "w": "window" };
const village = {
  width: 8,
  height: 6,
  legend,
  rows: ["........", ".####...", ".#..#.##", ".#..+.w#", ".####...", "........"],
};
const byId = (list, id) => list.find((b) => b.id === id);
const wallsOn = (building, side) => building.walls.filter((w) => w.side === side);

test("patches of wall, door and window squares are buildings; what they enclose is their room", () => {
  const found = buildingsOf(village);
  assert.deepEqual(found.map((b) => b.id).sort(), ["auto-1-1", "auto-6-2"]);
  const hut = byId(found, "auto-1-1");
  assert.deepEqual(hut.box, { x0: 1, y0: 1, x1: 5, y1: 5 });
  assert.equal(hut.cells.length, 16);
  assert.equal(hut.room.length, 4);
  assert.equal(hut.rooms.has("2,2"), true);
  assert.equal(hut.rect, true);
  const shed = byId(found, "auto-6-2");
  assert.equal(shed.room.length, 0);
  assert.equal(shed.rect, true);
});

test("a wall stands on each outer side, with the doors and windows on it as openings", () => {
  const hut = byId(buildingsOf(village), "auto-1-1");
  assert.equal(hut.walls.length, 4);
  const east = wallsOn(hut, "east")[0];
  assert.deepEqual([east.x, east.y, east.length], [4, 1, 4]);
  assert.deepEqual(east.openings, [{ kind: "door", at: 2, wide: 1, cells: [[4, 3]] }]);
  const north = wallsOn(hut, "north")[0];
  assert.deepEqual([north.x, north.y, north.length, north.openings.length], [1, 1, 4, 0]);
  const shed = byId(buildingsOf(village), "auto-6-2");
  assert.deepEqual(wallsOn(shed, "west")[0].openings, [{ kind: "window", at: 1, wide: 1, cells: [[6, 3]] }]);
});

test("a building the map names takes the squares of its box and its recipe", () => {
  const map = { ...village, diorama: { buildings: [{ id: "shed", recipe: "yard", box: [6, 2, 2, 2] }] } };
  const found = buildingsOf(map);
  assert.deepEqual(found.map((b) => b.id).sort(), ["auto-1-1", "shed"]);
  assert.equal(byId(found, "shed").recipe, "yard");
  assert.equal(byId(found, "auto-1-1").recipe, undefined);
});

test("a named room counts, and its open side gets no wall", () => {
  const stall = {
    width: 5,
    height: 5,
    legend,
    rows: [".....", ".###.", ".#.#.", ".#.#.", "....."],
    diorama: { buildings: [{ id: "stall", box: [1, 1, 3, 3], room: [[2, 2, 1, 2]] }] },
  };
  const found = byId(buildingsOf(stall), "stall");
  assert.equal(found.rect, true);
  assert.deepEqual(found.room, [
    [2, 2],
    [2, 3],
  ]);
  const south = wallsOn(found, "south").map((w) => [w.x, w.length]);
  assert.deepEqual(south, [
    [1, 1],
    [3, 1],
  ]);
});

test("squares that touch by a corner are one building; side by side doors are one opening", () => {
  const map = { width: 5, height: 4, legend, rows: [".....", ".#...", "..#++", "....."] };
  const found = buildingsOf(map);
  assert.equal(found.length, 1);
  assert.equal(found[0].rect, false);
  const south = wallsOn(found[0], "south").find((w) => w.y === 2);
  assert.deepEqual(south.openings, [
    {
      kind: "door",
      at: 1,
      wide: 2,
      cells: [
        [3, 2],
        [4, 2],
      ],
    },
  ]);
});

test("a long blank wall can be dressed with windows of its own", () => {
  assert.deepEqual(
    dress({ side: "north", x: 0, y: 0, length: 6, openings: [] }).map((o) => [o.kind, o.at]),
    [
      ["window", 1.5],
      ["window", 3.5],
    ],
  );
  assert.deepEqual(dress({ side: "north", x: 0, y: 0, length: 2, openings: [] }), []);
  assert.deepEqual(
    dress({ side: "north", x: 0, y: 0, length: 6, openings: [{ kind: "door", at: 2, wide: 1 }] }),
    [],
  );
});

test("a wall stands on the squares of its run, along its side", () => {
  assert.deepEqual(wallSquares({ side: "south", x: 1, y: 4, length: 3 }), [
    [1, 4],
    [2, 4],
    [3, 4],
  ]);
  assert.deepEqual(wallSquares({ side: "west", x: 1, y: 1, length: 2 }), [
    [1, 1],
    [1, 2],
  ]);
});

test("every wall of a building stands on its shell squares", () => {
  for (const building of buildingsOf(village)) {
    const shell = new Set(building.shell.map(([x, y]) => `${x},${y}`));
    for (const wall of building.walls) {
      for (const [x, y] of wallSquares(wall)) assert.ok(shell.has(`${x},${y}`), `${x},${y}`);
    }
  }
});
