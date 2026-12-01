import assert from "node:assert/strict";
import test from "node:test";

import { unproject } from "../../web/js/board/camera.js";
import { cardBox, enter, nearest, pointAt, rayAt, shaded } from "../../web/js/board/diorama/ray.js";

const box = { x0: 4, x1: 6, z0: 4, z1: 6, top: 2 };
const down = { from: [5, 10, 5], dir: [0, -1, 0] };

test("a ray enters a box where it first touches it", () => {
  assert.equal(enter(down, box), 8);
  assert.equal(enter({ from: [9, 10, 9], dir: [0, -1, 0] }, box), null);
  assert.equal(enter({ from: [5, 1, 5], dir: [0, -1, 0] }, box), 0); // it starts inside
  assert.equal(enter({ from: [5, 10, 5], dir: [0, 1, 0] }, box), null); // it points away
  assert.deepEqual(pointAt(down, 8), [5, 2, 5]);
});

test("of several boxes the nearest one counts", () => {
  const low = { x0: 4, x1: 6, z0: 4, z1: 6, top: 1 };
  assert.equal(nearest(down, [low, box]).box, box);
  assert.equal(nearest(down, []), null);
});

test("the ray of a pixel meets the ground where the camera maths says", () => {
  const rig = { x: 20, y: 15, yaw: 0.6, tilt: 0.9, dist: 22 };
  const size = { w: 1200, h: 800 };
  for (const [px, py] of [
    [600, 400],
    [100, 700],
    [1100, 90],
  ]) {
    const ray = rayAt(rig, size, px, py);
    const t = -ray.from[1] / ray.dir[1];
    const ground = unproject(rig, size, px, py);
    assert.ok(Math.abs(pointAt(ray, t)[0] - ground.gx) < 1e-6);
    assert.ok(Math.abs(pointAt(ray, t)[2] - ground.gy) < 1e-6);
  }
});

test("a point is shaded when a box stands between it and the sun", () => {
  const toSun = [-1, 1, 0]; // the sun stands in the west, halfway up
  assert.equal(shaded(7, 0.5, 5, toSun, [box]), true);
  assert.equal(shaded(9, 0.5, 5, toSun, [box]), false); // the box is 2 high: its shadow is 2 long
  assert.equal(shaded(3, 0.5, 5, toSun, [box]), false); // on the sunny side
});

test("the box of an upright card on screen stands on its foot, and its depth counts as a ray's does", () => {
  const rig = { x: 20, y: 15, yaw: 0, tilt: 0.9, dist: 22 };
  const size = { w: 1200, h: 800 };
  const box = cardBox(rig, size, { x: 20, z: 15, wide: 2, tall: 3 }, 0.3);
  assert.ok(Math.abs((box.left + box.right) / 2 - 600) < 1e-6);
  assert.ok(Math.abs(box.bottom - 400) < 1e-6);
  assert.ok(box.top < box.bottom - 50);
  assert.ok(Math.abs(box.depth - 22) < 1e-6);
  const ray = rayAt(rig, size, 600, 400);
  assert.ok(Math.abs(-ray.from[1] / ray.dir[1] - box.depth) < 1e-6); // the ground under that pixel is as far
  assert.equal(cardBox(rig, size, { x: 20, z: 60, wide: 2, tall: 3 }, 0.3), null); // behind the eye
});

test("a card off the middle of the view leans out on screen, and its box says by how much", () => {
  const rig = { x: 20, y: 15, yaw: 0, tilt: 0.9, dist: 22 };
  const size = { w: 1200, h: 800 };
  const middle = cardBox(rig, size, { x: 20, z: 15, wide: 2, tall: 3 }, 0.3);
  assert.ok(Math.abs(middle.slant) < 1e-6); // in the middle the card stands straight up on screen
  const right = cardBox(rig, size, { x: 30, z: 15, wide: 2, tall: 3 }, 0.3);
  assert.ok(right.slant > 5); // its top is further from the middle of the view than its foot
  const left = cardBox(rig, size, { x: 10, z: 15, wide: 2, tall: 3 }, 0.3);
  assert.ok(Math.abs(left.slant + right.slant) < 1e-6); // the same lean the other way
});

test("a turned box is met where it stands, not at the corners of the bigger box round it", () => {
  // A long thin box, 4 wide and 0.4 deep round (10, 10), turned 45 degrees.
  const oriented = { px: 10, pz: 10, angle: Math.PI / 4, x0: -2, x1: 2, z0: -0.2, z1: 0.2, top: 1 };
  const box = { x0: 8.4, x1: 11.6, z0: 8.4, z1: 11.6, top: 1, oriented };
  const down = (x, z) => ({ from: [x, 5, z], dir: [0, -1, 0] });
  assert.notEqual(enter(down(10, 10), box), null); // its middle
  assert.notEqual(enter(down(10 + 1.2, 10 - 1.2), box), null); // along its length (+x turned 45 degrees)
  assert.equal(enter(down(10 + 1.2, 10 + 1.2), box), null); // a corner of the bigger box: open ground
  assert.equal(enter(down(10 + 1.2, 10 + 1.2), { ...box, oriented: null }) !== null, true); // the bigger box has it
});

test("a box with an exact test counts only where the ray meets the thing itself, not its box", () => {
  // A maypole's box is wide (its ribbons fly out); the pole itself is thin. A ray through the box but not the pole
  // goes on to what is behind it.
  const pole = { x0: 0, x1: 10, z0: 0, z1: 10, top: 5, exact: (ray) => (ray.from[0] === 5 ? 6 : null) };
  const stall = { x0: 2, x1: 4, z0: 2, z1: 4, top: 1 };
  const miss = { from: [3, 10, 3], dir: [0, -1, 0] };
  assert.equal(nearest(miss, [pole, stall]).box, stall);
  const hit = { from: [5, 10, 5], dir: [0, -1, 0] };
  assert.deepEqual(nearest(hit, [pole, stall]), { box: pole, t: 6 });
});

test("from inside a big box only the thing itself is met, never the box at once", () => {
  const big = { x0: 0, x1: 10, z0: 0, z1: 10, top: 5, exact: () => null };
  const near = { x0: 4, x1: 6, z0: 4, z1: 6, top: 1 };
  assert.equal(nearest({ from: [5, 3, 5], dir: [0, -1, 0] }, [big, near]).box, near);
});
