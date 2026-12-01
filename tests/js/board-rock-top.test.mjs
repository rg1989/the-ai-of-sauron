// The top of the cave's rock (web/js/board/diorama/rock-top.js): an outline made dense, a top in small triangles
// that can bend as the rock sinks part way, and gentle lumps that leave the rim and the things on the top alone.
import assert from "node:assert/strict";
import test from "node:test";

import { bumpsOf, densify, refine } from "../../web/js/board/diorama/rock-top.js";

const length = (a, b) => Math.hypot(b[0] - a[0], b[1] - a[1]);

test("an outline made dense keeps its points and has no stretch longer than asked", () => {
  const loop = [
    [0, 0],
    [10, 0],
    [10, 3],
    [0, 3],
  ];
  const dense = densify([loop], 0.5)[0];
  for (const corner of loop) assert.ok(dense.some((p) => p[0] === corner[0] && p[1] === corner[1]));
  dense.forEach((a, i) => assert.ok(length(a, dense[(i + 1) % dense.length]) <= 0.5 + 1e-9));
});

test("a top refined into small triangles keeps its area and its rim", () => {
  const rim = densify(
    [
      [
        [0, 0],
        [6, 0],
        [6, 6],
        [0, 6],
      ],
    ],
    0.5,
  )[0];
  const points = [...rim, [3, 3]];
  const middle = rim.length;
  const triangles = rim.map((_, i) => [middle, i, (i + 1) % rim.length]);
  const onRim = (a, b) =>
    a < middle && b < middle && (Math.abs(a - b) === 1 || Math.abs(a - b) === middle - 1);
  const out = refine(points, triangles, onRim, 1);
  let area = 0;
  for (const [a, b, c] of out.triangles) {
    const [pa, pb, pc] = [out.points[a], out.points[b], out.points[c]];
    area += Math.abs((pb[0] - pa[0]) * (pc[1] - pa[1]) - (pc[0] - pa[0]) * (pb[1] - pa[1])) / 2;
    for (const [u, v] of [
      [a, b],
      [b, c],
      [c, a],
    ]) {
      assert.ok(length(out.points[u], out.points[v]) <= 1 + 1e-9, "every stretch is short");
    }
  }
  assert.ok(Math.abs(area - 36) < 1e-6);
  assert.deepEqual(out.points.slice(0, points.length), points); // the points it had keep their places
});

test("lumps on the top: none at the rim nor under a thing standing there, some further in", () => {
  const rimDistance = ([x, z]) => Math.min(x, z, 20 - x, 20 - z); // a square top 20 across
  const keep = [[10, 10]];
  const bumps = bumpsOf(
    [
      [0, 7],
      [10, 10],
      [10.3, 10],
      [5, 15],
      [15, 5],
      [6, 6],
    ],
    rimDistance,
    keep,
  );
  assert.equal(bumps[0], 0);
  assert.equal(bumps[1], 0);
  assert.ok(Math.abs(bumps[2]) < 0.02);
  assert.ok(bumps.slice(3).some((h) => Math.abs(h) > 0.03));
  assert.ok(bumps.every((h) => Math.abs(h) <= 0.35));
});
