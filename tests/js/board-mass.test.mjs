import assert from "node:assert/strict";
import test from "node:test";

import { cellsOf, edgesOf, lids, maskBytes, panels } from "../../web/js/board/diorama/mass.js";

const legend = { "C": "cave-wall", "c": "cave-floor", "^": "cliff-edge" };
const map = { width: 4, height: 3, legend, rows: ["CCCC", "Cc^C", "CCCC"] };

// The normal of a triangle of a geometry, by the right-hand rule: the side it shows.
function facing(shape, triangle) {
  const corner = (n) => shape.positions.slice(shape.index[triangle * 3 + n] * 3).slice(0, 3);
  const [a, b, c] = [corner(0), corner(1), corner(2)];
  const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
  const v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
  return [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
}

test("the squares of a tile kind, and their mask", () => {
  assert.equal(cellsOf(map, ["cave-wall"]).length, 10);
  assert.deepEqual(cellsOf(map, ["cliff-edge", "pit"]), [[2, 1]]);
  const bytes = maskBytes(map, ["cliff-edge"]);
  assert.equal(bytes[(1 * 4 + 2) * 4], 255);
  assert.equal(bytes.filter((b, i) => i % 4 === 0 && b === 255).length, 1);
});

test("rock has a face on every side that looks at another kind of square, and none at the edge of the map", () => {
  const edges = edgesOf(map, ["cave-wall"]);
  assert.equal(edges.length, 6); // 3 sides of the floor square and 3 of the drop
  assert.deepEqual(edges[0], { x: 1, y: 0, side: "south", to: [1, 1] });
});

test("with rim, rock also has a face on every side at the edge of the map, that takes the fog of its own square", () => {
  const edges = edgesOf(map, ["cave-wall"], { rim: true });
  assert.equal(edges.length, 6 + 14); // 4 + 4 sides on the north and south edges, 3 + 3 on the west and east
  assert.deepEqual(edges[0], { x: 0, y: 0, side: "north", to: [0, 0] });
  assert.equal(edgesOf(map, ["cliff-edge"], { rim: true }).length, 4); // a square inside the map: no change
});

test("a rock face looks out of its square and its painting runs left to right", () => {
  const south = [{ x: 1, y: 0, side: "south", to: [1, 1] }];
  const shape = panels(south, { from: 0, to: 2, period: 4 });
  assert.deepEqual(shape.positions, [1, 0, 1, 2, 0, 1, 2, 2, 1, 1, 2, 1]);
  assert.deepEqual(shape.uvs, [0.25, 0, 0.5, 0, 0.5, 1, 0.25, 1]);
  assert.ok(facing(shape, 0)[2] > 0 && facing(shape, 1)[2] > 0); // toward the south
  assert.deepEqual(shape.normals.slice(0, 3), [0, 0, 1]);
  for (const side of ["north", "east", "west"]) {
    const one = panels([{ x: 1, y: 1, side }], { from: 0, to: 1, period: 1 });
    const out = { north: [0, 0, -1], east: [1, 0, 0], west: [-1, 0, 0] }[side];
    assert.deepEqual(one.normals.slice(0, 3), out, side);
    const n = facing(one, 0);
    assert.ok(n[0] * out[0] + n[2] * out[2] > 0, side);
    assert.ok(one.uvs[2] > one.uvs[0], side);
  }
});

test("the side of a drop hangs below the ground and looks into the drop", () => {
  const edges = edgesOf(map, ["cliff-edge"]);
  assert.deepEqual(
    edges.map((e) => e.side),
    ["north", "south", "west", "east"],
  );
  const west = edges.filter((e) => e.side === "west"); // the drop square (2, 1) looks west at the floor (1, 1)
  const shape = panels(west, { from: -3, to: 0, period: 1, inward: true });
  assert.deepEqual(shape.positions.slice(0, 3), [2, -3, 2]);
  assert.ok(facing(shape, 0)[0] > 0); // it faces east, into the drop
  assert.deepEqual(shape.normals.slice(0, 3), [1, 0, 0]);
  assert.ok(shape.uvs[2] > shape.uvs[0]);
});

test("a lid lies over each square, faces up and wears its part of the ground painting", () => {
  const shape = lids([[2, 1]], 0.8, 4, 3);
  assert.deepEqual(shape.positions.slice(0, 6), [2, 0.8, 1, 2, 0.8, 2]);
  assert.deepEqual(shape.uvs.slice(0, 2), [0.5, 1 / 3]);
  assert.ok(facing(shape, 0)[1] > 0 && facing(shape, 1)[1] > 0);
});
