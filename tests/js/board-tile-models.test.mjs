import assert from "node:assert/strict";
import test from "node:test";

import { tileModels } from "../../web/js/board/diorama/tile-models.js";

const map = { width: 4, height: 1, legend: { ".": "grass", "o": "barrel", "x": "crate" }, rows: ["o.xo"] };
const tiles3d = {
  barrel: [{ model: "props/Barrel.gltf" }, { model: "props/Barrel_Apples.gltf" }],
  crate: [{ model: "props/Crate_Wooden.gltf", scale: 0.6, spin: 20 }],
};

test("each square of a tile with models gets one model inside it, the same on every load", () => {
  const first = tileModels(map, tiles3d);
  assert.deepEqual(first, tileModels(map, tiles3d));
  assert.deepEqual(
    first.map((item) => item.cell),
    [
      [0, 0],
      [2, 0],
      [3, 0],
    ],
  );
  for (const item of first) {
    assert.ok(Math.abs(item.at[0] - (item.cell[0] + 0.5)) <= 0.12);
    assert.ok(Math.abs(item.at[1] - 0.5) <= 0.12);
  }
  const crate = first[1];
  assert.equal(crate.model, "props/Crate_Wooden.gltf");
  assert.equal(crate.scale, 0.6);
  assert.ok(Math.abs(crate.turn) <= 20);
});

test("a square under a set piece gets no model", () => {
  const items = tileModels(map, tiles3d, new Set(["0,0", "2,0"]));
  assert.deepEqual(
    items.map((item) => item.cell),
    [[3, 0]],
  );
});

test("a bookcase against a wall faces the open squares beside it", () => {
  const room = {
    width: 3,
    height: 3,
    legend: { "#": "wall", ":": "floor-stone", "K": "bookshelf" },
    rows: ["###", "K::", "###"],
  };
  const [shelf] = tileModels(room, { bookshelf: [{ model: "props/Bookcase_2.gltf", face: "open" }] });
  assert.deepEqual([shelf.at, shelf.turn], [[0.5, 1.5], 90]); // the room is to its east
});

test("squares of a table in a row share one long table, with one small thing on it over each square", () => {
  const hall = { width: 5, height: 2, legend: { ".": "grass", "t": "table" }, rows: ["ttt..", "....t"] };
  const spec = { table: { run: { model: "table", long: 2, max: 4, height: 0.8, top: [{ model: "mug" }] } } };
  const items = tileModels(hall, spec, new Set(), 1);
  const tables = items.filter((item) => item.model === "table");
  assert.deepEqual(
    tables.map((item) => [item.at, item.turn, item.stretch]),
    [
      [[1.5, 0.5], 0, 1.5],
      [[4.5, 1.5], 0, 0.5],
    ],
  );
  const mugs = items.filter((item) => item.model === "mug");
  assert.equal(mugs.length, 4);
  assert.ok(mugs.every((mug) => mug.up === 0.8));
});

test("a thing on a table stands on the table's real top (its height times its deep) and never past its edge", () => {
  const hall = {
    width: 4,
    height: 3,
    legend: { ".": "grass", "t": "table" },
    rows: ["....", "tttt", "...t"],
  };
  const run = { model: "table", long: 2, deep: 0.7, max: 4, height: 0.8, top: [{ model: "mug" }] };
  const items = tileModels(hall, { table: { run } }, new Set(), 0.5);
  const mugs = items.filter((item) => item.model === "mug");
  assert.ok(mugs.length >= 4);
  assert.ok(
    mugs.every((mug) => Math.abs(mug.up - 0.8 * 0.7 * 0.5) < 1e-9),
    JSON.stringify(mugs.map((m) => m.up)),
  );
  const along = mugs.filter((mug) => mug.cell[1] === 1); // the table lies along x: across it is z
  assert.ok(
    along.every((mug) => Math.abs(mug.at[1] - 1.5) <= 0.06),
    JSON.stringify(along.map((m) => m.at)),
  );
});

test("a column of bench squares is one bench turned along the column", () => {
  const side = { width: 1, height: 3, legend: { b: "bench" }, rows: ["b", "b", "b"] };
  const [bench] = tileModels(side, { bench: { run: { model: "bench", long: 3 } } }, new Set(), 1);
  assert.deepEqual([bench.at, bench.turn, bench.stretch], [[0.5, 1.5], 90, 1]);
});

test("a fence down a column of 3 squares, cut into pieces of 2, keeps its last piece along the column", () => {
  const edge = { width: 1, height: 3, legend: { "|": "railing" }, rows: ["|", "|", "|"] };
  const pieces = tileModels(edge, { railing: { run: { model: "fence", long: 1, max: 2 } } }, new Set(), 1);
  assert.deepEqual(
    pieces.map((piece) => [piece.at, piece.turn]),
    [
      [[0.5, 1], 90],
      [[0.5, 2.5], 90],
    ],
  );
});
