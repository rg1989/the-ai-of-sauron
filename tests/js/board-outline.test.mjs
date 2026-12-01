import assert from "node:assert/strict";
import test from "node:test";

import { areaOf, loopsOf, maskOf, wallsOf } from "../../web/js/board/diorama/outline.js";

// A 3 by 3 block of rock in a 7 by 7 map.
const block = (x, y) => x >= 2 && x <= 4 && y >= 2 && y <= 4;

test("a block of rock is one round loop that keeps to its squares' sides along its straight runs", () => {
  const loops = loopsOf(block, 7, 7);
  assert.equal(loops.length, 1);
  const [loop] = loops;
  assert.ok(areaOf(loop) < 0); // an outer loop
  assert.ok(Math.abs(areaOf(loop)) > 7.5 && Math.abs(areaOf(loop)) < 9); // its corners are rounded
  const west = loop.filter(([x]) => x === 2).map(([, z]) => z);
  assert.ok(west.length && Math.min(...west) < 3.5 && Math.max(...west) > 3.5); // its west side is on x = 2
  assert.ok(!loop.some(([x, z]) => x === 2 && z === 2)); // no sharp corner
});

test("a hole in the rock is a loop of its own, the other way round", () => {
  const ring = (x, y) => x >= 1 && x <= 5 && y >= 1 && y <= 5 && !(x === 3 && y === 3);
  const loops = loopsOf(ring, 7, 7);
  assert.equal(loops.length, 2);
  assert.equal(loops.filter((loop) => areaOf(loop) > 0).length, 1);
});

test("a drop going on past the map leaves the land as an island with its own loop", () => {
  const land = (x, y) => block(x, y);
  const loops = loopsOf((x, y) => !land(x, y), 7, 7, { outside: true });
  assert.equal(loops.length, 1);
  const mask = maskOf(loops, 7, 7, 4, true);
  const at = (x, y) => mask[((y * 4 + 2) * 28 + (x * 4 + 2)) * 4];
  assert.equal(at(0, 0), 255); // the drop
  assert.equal(at(3, 3), 0); // the island
  assert.equal(at(6, 6), 255);
});

test("walls face away from rock, and into a drop", () => {
  const [loop] = loopsOf(block, 7, 7);
  const rock = wallsOf([loop], { from: 0, to: 1, period: 2, W: 7, H: 7 });
  const drop = wallsOf([loop], { from: -1, to: 0, period: 2, inward: true, W: 7, H: 7 });
  const westOf = (walls) => {
    const i = walls.positions.findIndex((v, n) => n % 3 === 0 && v === 2 && walls.positions[n + 2] > 3);
    return Math.round(walls.normals[i]);
  };
  assert.equal(westOf(rock), -1); // the west side of the rock faces west
  assert.equal(westOf(drop), 1);
  assert.equal(rock.looks.length, rock.positions.length / 12);
  assert.ok(rock.looks.every(([x, y]) => !block(x, y))); // each looks at a square off the rock
});

test("a drop's land that reaches the map's edge has no cliff along the board's own edge", () => {
  const land = (x, y) => x <= 2 && y >= 2 && y <= 4; // land touching the west edge
  const loops = loopsOf((x, y) => !land(x, y), 7, 7, { outside: true });
  const walls = wallsOf(loops, { from: -1, to: 0, period: 2, inward: true, edge: false, W: 7, H: 7 });
  const xs = walls.positions.filter((v, n) => n % 3 === 0);
  assert.ok(xs.length > 0);
  assert.ok(
    !walls.positions.some(
      (v, n) => n % 3 === 0 && v === 0 && walls.positions[n + 2] > 2.5 && walls.positions[n + 2] < 4.5,
    ),
  );
});
