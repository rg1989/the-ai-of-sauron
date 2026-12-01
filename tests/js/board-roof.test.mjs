import assert from "node:assert/strict";
import test from "node:test";

import { chimneySpot, hipRoof, roofFloors, roofHeights } from "../../web/js/board/diorama/roof.js";

function square(n) {
  const cells = [];
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) cells.push([x, y]);
  return cells;
}

function triangles(roof) {
  const out = [];
  for (let i = 0; i < roof.positions.length; i += 9) {
    const p = [0, 3, 6].map((k) => roof.positions.slice(i + k, i + k + 3));
    const uv = [0, 2, 4].map((k) => roof.uvs.slice((i / 9) * 6 + k, (i / 9) * 6 + k + 2));
    out.push({ p, uv });
  }
  return out;
}

function upOf([a, b, c]) {
  const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
  const v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
  return u[2] * v[0] - u[0] * v[2]; // the y part of u x v
}

test("a square of 2 by 2 is a pyramid: 8 triangles that rise to the middle", () => {
  const roof = hipRoof(square(2), { eaves: 1, pitch: 45, overhang: 0, tile: 2 });
  assert.equal(roof.positions.length, 8 * 9);
  assert.equal(roof.uvs.length, 8 * 6);
  assert.ok(Math.abs(roof.top - 2) < 1e-9);
  const heights = triangles(roof).flatMap((t) => t.p.map((p) => p[1]));
  assert.ok(Math.abs(Math.min(...heights) - 1) < 1e-9);
  assert.ok(Math.abs(Math.max(...heights) - 2) < 1e-9);
  for (const t of triangles(roof)) assert.equal(t.p.filter((p) => Math.abs(p[1] - 2) < 1e-9).length, 1);
});

test("every triangle faces up, also on an L shape", () => {
  const ell = [...square(3), [3, 0], [4, 0], [3, 1], [4, 1]];
  for (const cells of [square(2), square(5), ell]) {
    const roof = hipRoof(cells, { eaves: 1.6, pitch: 36, overhang: 0.3, tile: 2 });
    for (const t of triangles(roof)) assert.ok(upOf(t.p) > 0);
  }
});

test("the roof stops rising at its limit", () => {
  const roof = hipRoof(square(8), { eaves: 2, pitch: 45, overhang: 0, tile: 2, max: 1.5 });
  assert.ok(Math.abs(roof.top - 3.5) < 1e-9);
});

test("the edge hangs over the wall and a little lower", () => {
  const roof = hipRoof([[0, 0]], { eaves: 1, pitch: 45, overhang: 0.25, tile: 2 });
  const points = triangles(roof).flatMap((t) => t.p);
  assert.ok(Math.abs(Math.min(...points.map((p) => p[0])) + 0.25) < 1e-9);
  assert.ok(Math.abs(Math.max(...points.map((p) => p[2])) - 1.25) < 1e-9);
  for (const p of points) assert.ok(Math.abs(p[1] - 0.75) < 1e-9);
  assert.equal(roof.fascia.length, 4 * 18);
});

test("the slates run across each slope: the higher corner of a slope is further up the painting", () => {
  const roof = hipRoof(square(4), { eaves: 1, pitch: 30, overhang: 0, tile: 2 });
  for (const t of triangles(roof)) {
    const heights = t.p.map((p) => p[1]);
    if (Math.max(...heights) - Math.min(...heights) < 1e-9) continue; // a flat one
    const high = heights.indexOf(Math.max(...heights));
    const low = heights.indexOf(Math.min(...heights));
    assert.ok(t.uv[high][1] > t.uv[low][1]);
  }
});

test("the roof's height over each square, for clicks: low at the edge, high in the middle", () => {
  const heights = roofHeights(square(4), { eaves: 1, pitch: 45 });
  assert.equal(heights.size, 16);
  assert.ok(Math.abs(heights.get("0,0") - 1.25) < 1e-9); // one corner of that square is one step in
  assert.ok(Math.abs(heights.get("1,1") - 2.25) < 1e-9);
  assert.ok(Math.abs(roofHeights(square(8), { eaves: 2, pitch: 45, max: 1.5 }).get("3,3") - 3.5) < 1e-9);
});

test("a gable roof's chimney sits halfway down one slope, near one end, over a square of the house", () => {
  const tall = { x0: 16, y0: 20, x1: 23, y1: 28 }; // 7 wide, 8 deep: the ridge runs north to south
  const spot = chimneySpot(tall, 1.5, 40);
  assert.ok(Math.abs(spot.x - 21.25) < 1e-9 && Math.abs(spot.z - 20.9) < 1e-9);
  assert.deepEqual(spot.cell, [21, 20]);
  const wide = { x0: 0, y0: 0, x1: 6, y1: 4 }; // the ridge runs west to east
  const other = chimneySpot(wide, 1.5, 40);
  assert.ok(Math.abs(other.x - 5.1) < 1e-9 && Math.abs(other.z - 3) < 1e-9);
  assert.deepEqual(other.cell, [5, 3]);
});

test("the chimney stands above the ridge", () => {
  const box = { x0: 0, y0: 0, x1: 6, y1: 4 };
  const spot = chimneySpot(box, 1.5, 40);
  const ridge = 1.5 + 2 * Math.tan((40 * Math.PI) / 180);
  assert.ok(spot.top > ridge && spot.bottom < ridge);
  assert.ok(spot.half > 0.25 && spot.half < 0.5);
});

test("the lowest point of a hip roof over a square: the eaves at the wall's line, higher one square in", () => {
  const spec = { eaves: 1, pitch: 45, overhang: 0.25 };
  const floors = roofFloors(square(3), spec);
  assert.equal(floors.size, 9);
  assert.ok(Math.abs(floors.get("1,1") - 2) < 1e-9, `${floors.get("1,1")}`); // all its corners one square in
  assert.ok(Math.abs(floors.get("1,0") - 1) < 1e-9, `${floors.get("1,0")}`); // the overhang dips outside the wall
  assert.ok(Math.abs(floors.get("0,0") - 1) < 1e-9, `${floors.get("0,0")}`);
});

test("over a bump of one square the roof dips under the eaves: the overhang comes down on every side of it", () => {
  const cells = [...square(3), [1, -1]];
  const floors = roofFloors(cells, { eaves: 1, pitch: 45, overhang: 0.25 });
  assert.ok(Math.abs(floors.get("1,-1") - 0.75) < 1e-9, `${floors.get("1,-1")}`);
  assert.ok(Math.abs(floors.get("1,0") - 1) < 1e-9); // beside it the wall's line keeps the eaves
  assert.ok(Math.abs(floors.get("1,2") - 1) < 1e-9); // the far side is as before
});

test("at a step of the outline the roof dips under the eaves over the square in the step", () => {
  // 2,1 has a square of the roof east of it, none south of it and none north-east: a step, as round the tower
  const cells = [
    [0, 0],
    [1, 0],
    [2, 0],
    [0, 1],
    [1, 1],
    [2, 1],
    [3, 1],
    [0, 2],
    [1, 2],
  ];
  const floors = roofFloors(cells, { eaves: 1, pitch: 45, overhang: 0.25 });
  assert.ok(floors.get("2,1") < 0.9, `${floors.get("2,1")}`);
});
