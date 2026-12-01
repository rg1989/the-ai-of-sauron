import assert from "node:assert/strict";
import test from "node:test";

import { cellName, cutoutsOf } from "../../web/js/board/diorama/scatter.js";

const pieces = {
  "tree-oak": { tall: 3, vary: 0.1, jitter: 0.3 },
  "tree-apple": { tall: 2, vary: 0.1, jitter: 0.3 },
  "maypole": { tall: 4, vary: 0, jitter: 0 },
  "lamp-post": { tall: 2.1 },
};
const legend = { ".": "grass", "T": "tree", "P": "pillar" };
const map = { width: 4, height: 2, legend, rows: ["T..T", ".P.T"] };
const props = { props: { tree: ["tree-oak", "tree-apple"] }, at: { B2: "maypole" }, items: [] };

test("cell names are the board's: A1, AB1", () => {
  assert.equal(cellName(0, 0), "A1");
  assert.equal(cellName(27, 0), "AB1");
  assert.equal(cellName(52, 13), "BA14");
});

test("each tile with a piece gets one cut-out inside its square, the same on every load", () => {
  const first = cutoutsOf(map, props, pieces);
  assert.deepEqual(first, cutoutsOf(map, props, pieces));
  assert.equal(first.length, 4);
  for (const item of first.filter((i) => i.piece.startsWith("tree"))) {
    assert.ok(Math.abs(item.x - (item.cell[0] + 0.5)) <= 0.3);
    assert.ok(Math.abs(item.z - (item.cell[1] + 0.5)) <= 0.3);
    const usual = pieces[item.piece].tall;
    assert.ok(item.tall >= usual * 0.9 - 1e-9 && item.tall <= usual * 1.1 + 1e-9);
  }
});

test("a square's own piece wins over its tile's, and stands in the middle when it has no jitter", () => {
  const pole = cutoutsOf(map, props, pieces).find((i) => i.piece === "maypole");
  assert.deepEqual([pole.x, pole.z, pole.tall, pole.cell], [1.5, 1.5, 4, [1, 1]]);
});

test("another tree elsewhere does not move the ones that were there", () => {
  const more = { ...map, rows: ["T.TT", ".P.T"] };
  const before = cutoutsOf(map, props, pieces).filter((i) => i.cell[0] === 3);
  const after = cutoutsOf(more, props, pieces).filter((i) => i.cell[0] === 3);
  assert.deepEqual(before, after);
});

test("items stand where the map says", () => {
  const withLamp = { ...props, items: [{ piece: "lamp-post", at: [2.25, 0.5] }] };
  const lamp = cutoutsOf(map, withLamp, pieces).find((i) => i.piece === "lamp-post");
  assert.deepEqual(lamp, {
    piece: "lamp-post",
    x: 2.25,
    z: 0.5,
    up: 0,
    tall: 2.1,
    mirror: false,
    cell: [2, 0],
  });
});

const wood = {
  width: 6,
  height: 2,
  legend: { "T": "tree", ".": "grass", "C": "cave-wall" },
  rows: ["TTTTTT", "..CC.."],
};

test("an area's props win over the map's inside its box", () => {
  const withArea = { ...props, at: {}, areas: [{ box: [0, 0, 2, 1], props: { tree: ["maypole"] } }] };
  const found = cutoutsOf(wood, withArea, pieces);
  assert.deepEqual(
    found.filter((i) => i.piece === "maypole").map((i) => i.cell),
    [
      [0, 0],
      [1, 0],
    ],
  );
  assert.equal(found.filter((i) => i.piece.startsWith("tree")).length, 4);
});

test("the pick of a piece does not repeat in rows", () => {
  const row = { width: 40, height: 1, legend, rows: ["T".repeat(40)] };
  const picks = cutoutsOf(row, props, pieces).map((i) => i.piece);
  const period3 = picks.every((piece, i) => i < 3 || piece === picks[i - 3]);
  const period2 = picks.every((piece, i) => i < 2 || piece === picks[i - 2]);
  assert.equal(period2 || period3, false);
  assert.ok(picks.filter((p) => p === "tree-oak").length >= 10);
  assert.ok(picks.filter((p) => p === "tree-apple").length >= 10);
});

test("a sprinkle rule gives some squares of a tile a piece, only where nothing else stands", () => {
  const field = { width: 30, height: 30, legend: { ".": "grass", "T": "tree" }, rows: [] };
  for (let y = 0; y < 30; y++) field.rows.push(y === 0 ? "T".repeat(30) : ".".repeat(30));
  const rule = { tile: "grass", one_in: 10, pieces: ["lamp-post"], salt: 0 };
  const bare = { ...props, at: {} };
  const found = cutoutsOf(field, { ...bare, sprinkle: [rule] }, pieces);
  const lamps = found.filter((i) => i.piece === "lamp-post");
  assert.ok(lamps.length > 50 && lamps.length < 130, `${lamps.length} of 870`);
  assert.ok(lamps.every((i) => i.cell[1] > 0));
  assert.deepEqual(found, cutoutsOf(field, { ...bare, sprinkle: [rule] }, pieces));
  const boxed = cutoutsOf(field, { ...bare, sprinkle: [{ ...rule, box: [0, 1, 5, 5] }] }, pieces);
  assert.ok(boxed.filter((i) => i.piece === "lamp-post").every((i) => i.cell[0] < 5 && i.cell[1] < 6));
  const rim = cutoutsOf(field, { ...bare, sprinkle: [{ ...rule, one_in: 1, touching: ["tree"] }] }, pieces);
  assert.equal(rim.filter((i) => i.piece === "lamp-post").length, 30); // the row of grass under the trees
});

test("what stands on rock stands on its top", () => {
  const upAt = (x, y) => (y === 1 && (x === 2 || x === 3) ? 0.8 : 0);
  const rule = { tile: "cave-wall", one_in: 1, pieces: ["lamp-post"], salt: 0 };
  const found = cutoutsOf(wood, { ...props, sprinkle: [rule] }, pieces, upAt);
  assert.deepEqual(
    found.filter((i) => i.piece === "lamp-post").map((i) => i.up),
    [0.8, 0.8],
  );
  assert.ok(found.filter((i) => i.piece.startsWith("tree")).every((i) => i.up === 0));
  const item = { piece: "lamp-post", at: [2.5, 1.5] };
  assert.equal(cutoutsOf(wood, { ...props, items: [item] }, pieces, upAt).at(-1).up, 0.8);
  assert.equal(cutoutsOf(wood, { ...props, items: [{ ...item, up: 2 }] }, pieces, upAt).at(-1).up, 2);
});

const forest = { width: 20, height: 10, legend, rows: Array(10).fill("T".repeat(20)) };
const kinds = { props: { tree: ["tree-oak", "tree-apple", "maypole", "lamp-post"] }, at: {}, items: [] };

test("a square always shows the same piece, and the squares of one tile use all its pieces", () => {
  const items = cutoutsOf(forest, kinds, pieces);
  assert.deepEqual(items, cutoutsOf(forest, kinds, pieces));
  const used = new Set(items.map((i) => i.piece));
  assert.deepEqual([...used].sort(), ["lamp-post", "maypole", "tree-apple", "tree-oak"]);
});

test("each scattered cut-out has a slight seeded tint and a mirror flip, so two of one piece do not look copied", () => {
  const trees = cutoutsOf(forest, { ...kinds, props: { tree: ["tree-oak"] } }, pieces);
  for (const item of trees) {
    assert.equal(item.hue.length, 3);
    for (const c of item.hue) assert.ok(c >= 0.86 && c <= 1.07, String(c));
  }
  const hues = new Set(trees.map((i) => i.hue.join(",")));
  assert.ok(hues.size > trees.length * 0.9); // nearly every tree its own tint
  const mirrored = trees.filter((i) => i.mirror).length;
  assert.ok(mirrored > 0.3 * trees.length && mirrored < 0.7 * trees.length);
  const talls = trees.map((i) => i.tall);
  assert.ok(Math.max(...talls) - Math.min(...talls) > 0.3); // 3 squares tall, 10% either way
});

test("a piece that covers more squares than one is drawn once for its block, in the middle of it", () => {
  const stall = { stall: { tall: 1.6, vary: 0, jitter: 0, covers: [2, 2] } };
  const market = {
    width: 4,
    height: 3,
    legend: { ".": "grass", "t": "table" },
    rows: ["tt..", "tttt", "..tt"],
  };
  const stalls = cutoutsOf(market, { props: { table: ["stall"] }, at: {}, items: [] }, stall);
  assert.deepEqual(
    stalls.map((item) => [item.x, item.z, item.cell]),
    [
      [1, 1, [0, 0]],
      [3, 2, [2, 1]],
    ],
  );
});

test("a block of three squares by three holds four stalls, not nine", () => {
  const stall = { stall: { tall: 1.6, vary: 0, jitter: 0, covers: [2, 2] } };
  const market = { width: 3, height: 3, legend: { t: "table" }, rows: ["ttt", "ttt", "ttt"] };
  const stalls = cutoutsOf(market, { props: { table: ["stall"] }, at: {}, items: [] }, stall);
  assert.deepEqual(
    stalls.map((item) => [item.x, item.z]),
    [
      [1, 1],
      [2.5, 1],
      [1, 2.5],
      [2.5, 2.5],
    ],
  );
});

test("a stall the map places by hand stands alone: nothing is scattered on the squares under it", () => {
  const kit = {
    stall: { tall: 2.3, covers: [3, 2] },
    table: { tall: 0.9, vary: 0, jitter: 0 },
  };
  const market = { width: 5, height: 2, legend: { ".": "grass", "t": "table" }, rows: ["ttttt", "tttt."] };
  const placed = { props: { table: ["table"] }, at: {}, items: [{ piece: "stall", at: [2.0, 1.0] }] };
  const items = cutoutsOf(market, placed, kit);
  assert.deepEqual(
    items.map((item) => [item.piece, item.cell]),
    [
      ["table", [4, 0]],
      ["stall", [2, 1]],
    ],
  );
});
