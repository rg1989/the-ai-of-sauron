// The shapes of the walls (web/js/board/diorama/slab-shape.js): a slab of one thickness with its holes, posts and
// piers, as plain arrays.
import assert from "node:assert/strict";
import test from "node:test";

import { pierShape, postShape, slabShape } from "../../web/js/board/diorama/slab-shape.js";

const T = 0.34;
const spec = { thick: T, tall: 2, period: 3, inside: () => false };
// A run east along row 1 from square 1,1 to 4,1, a room to its right (south), posts at both ends.
const run = {
  cells: [
    [1, 1],
    [2, 1],
    [3, 1],
    [4, 1],
  ],
  dx: 1,
  dy: 0,
  step: 1,
  length: 3,
  from: T / 2,
  to: 3 - T / 2,
  inside: { left: false, right: true },
};

function triangles(shape) {
  const out = [];
  const p = shape.positions;
  const n = shape.normals;
  for (const group of shape.groups) {
    for (let i = group.start; i < group.start + group.count; i += 3) {
      const [a, b, c] = [0, 1, 2].map((k) => shape.index[i + k]);
      const at = (v) => [p[v * 3], p[v * 3 + 1], p[v * 3 + 2]];
      out.push({
        corners: [at(a), at(b), at(c)],
        normal: [n[a * 3], n[a * 3 + 1], n[a * 3 + 2]],
        material: group.materialIndex,
      });
    }
  }
  return out;
}

function facing({ corners: [a, b, c], normal }) {
  const e1 = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
  const e2 = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
  const cross = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]];
  return cross[0] * normal[0] + cross[1] * normal[1] + cross[2] * normal[2];
}

test("a slab stands on its line, one thickness across, from the ground to its height", () => {
  const shape = slabShape(run, spec);
  const p = shape.positions;
  for (let i = 0; i < p.length; i += 3) {
    assert.ok(p[i] >= 1.5 + T / 2 - 1e-9 && p[i] <= 4.5 - T / 2 + 1e-9, `x ${p[i]}`);
    assert.ok(Math.abs(p[i + 2] - 1.5) <= T / 2 + 1e-9, `z ${p[i + 2]}`);
    assert.ok(p[i + 1] >= 0 && p[i + 1] <= 2);
  }
});

test("every face turns toward its own normal", () => {
  const holes = [
    { at: 1, wide: 0.8, bottom: 0, top: 1.3, head: "arch" },
    { at: 2, wide: 0.6, bottom: 0.6, top: 1.2, head: "round" },
  ];
  for (const one of [
    slabShape(run, spec),
    slabShape(run, { ...spec, openings: holes }),
    postShape({ x: 1, y: 1, slant: true }, spec),
  ]) {
    for (const tri of triangles(one)) assert.ok(facing(tri) > 0);
  }
});

test("the face toward the room wears the inside painting, the street side the outside one, the top the cap", () => {
  const tris = triangles(slabShape(run, spec));
  const south = tris.filter((t) => t.normal[2] > 0.9);
  const north = tris.filter((t) => t.normal[2] < -0.9);
  const top = tris.filter((t) => t.normal[1] > 0.9);
  assert.ok(south.length && south.every((t) => t.material === 1));
  assert.ok(north.length && north.every((t) => t.material === 0));
  assert.ok(top.length && top.every((t) => t.material === 2));
});

test("a door is a hole through the slab, with its reveal: nothing stands in the doorway", () => {
  const door = { at: 1.5, wide: 0.8, bottom: 0, top: 1.4, head: "flat" };
  const tris = triangles(slabShape(run, { ...spec, openings: [door] }));
  const middleOf = ({ corners }) => [0, 1, 2].map((k) => (corners[0][k] + corners[1][k] + corners[2][k]) / 3);
  for (const tri of tris) {
    const [x, y] = middleOf(tri);
    const inHole = x > 1.5 + 1.1 + 0.01 && x < 1.5 + 1.9 - 0.01 && y > 0.01 && y < 1.39;
    assert.ok(
      !inHole || tri.normal[1] !== 0 || Math.abs(tri.normal[0]) > 0.9,
      `a face across the doorway at ${x}, ${y}`,
    );
  }
  const sides = tris.filter((t) => Math.abs(t.normal[0]) > 0.9 && middleOf(t)[1] < 1.4);
  assert.ok(sides.length >= 4); // both upright sides of the doorway (and the slab's two ends)
  const head = tris.filter((t) => t.normal[1] < -0.9);
  assert.ok(head.length >= 2); // the head of the doorway looks down
});

test("a round head rises to the top of the hole in its middle, and is no higher than the sides at its ends", () => {
  const door = { at: 1.5, wide: 0.8, bottom: 0, top: 1.4, head: "arch" };
  const shape = slabShape(run, { ...spec, openings: [door] });
  const heads = triangles(shape).filter((t) => t.normal[1] < 0 && t.normal[1] > -0.99);
  assert.ok(heads.length > 4);
  const lowest = Math.min(...heads.flatMap((t) => t.corners.map((c) => c[1])));
  assert.ok(Math.abs(lowest - 1.0) < 1e-6, `${lowest}`); // the spring of the arch: top less half the width
});

test("a square post is a box a wall thick; an eight-sided one has its flats a half wall from its middle", () => {
  const square = triangles(postShape({ x: 2, y: 3, slant: false }, spec));
  assert.equal(square.length, 4 * 2 + 2);
  const eight = triangles(postShape({ x: 2, y: 3, slant: true }, spec));
  assert.equal(eight.length, 8 * 2 + 6);
  for (const tri of eight.filter((t) => t.normal[1] === 0)) {
    const [x, , z] = tri.corners[0];
    const reach = (x - 2.5) * tri.normal[0] + (z - 3.5) * tri.normal[2];
    assert.ok(Math.abs(reach - T / 2) < 1e-9);
  }
});

test("a pier fills its block of 2 by 2 from middle to middle, and half a wall more", () => {
  const p = pierShape([4, 4], spec).positions;
  const xs = p.filter((_, i) => i % 3 === 0);
  assert.ok(Math.abs(Math.min(...xs) - (4.5 - T / 2)) < 1e-9);
  assert.ok(Math.abs(Math.max(...xs) - (5.5 + T / 2)) < 1e-9);
});

test("a hole up to the slab's top is a notch: no cap and no face lies over it", () => {
  const notch = { at: 1.5, wide: 0.8, bottom: 0, top: spec.tall, head: "flat" };
  const tris = triangles(slabShape(run, { ...spec, openings: [notch] }));
  // run.cells[0] is square 1,1: s = 1.5 is x = 1.5 + 1.5 = 3; the slab's middle is z = 1.5
  const high = (tri) => tri.corners.every(([, y]) => y > spec.tall - 1e-6);
  const covers = ({ corners: [a, b, c] }, [x, z]) => {
    const side = (p, q) => (q[0] - p[0]) * (z - p[2]) - (q[2] - p[2]) * (x - p[0]);
    const [d1, d2, d3] = [side(a, b), side(b, c), side(c, a)];
    return (d1 >= 0 && d2 >= 0 && d3 >= 0) || (d1 <= 0 && d2 <= 0 && d3 <= 0);
  };
  for (const spot of [
    [3, 1.5],
    [2.7, 1.45],
    [3.3, 1.6],
  ])
    assert.deepEqual(
      tris.filter((tri) => high(tri) && covers(tri, spot)),
      [],
      `over ${spot}`,
    );
  const cap = tris.filter((t) => t.material === 2);
  assert.ok(cap.length >= 4, "the cap on both sides of the notch");
  for (const tri of tris) assert.ok(facing(tri) > 0);
});
