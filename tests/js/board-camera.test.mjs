// The camera maths and the camera rig of the board (web/js/board/camera.js), cases ported from the old
// geometry.test.mjs and rig.test.mjs.
import assert from "node:assert/strict";
import test from "node:test";

import {
  CLOSEST,
  basis,
  clearOf,
  OPEN_ACROSS,
  OPEN_TILT,
  TILT_MAX,
  TILT_MIN,
  cellOf,
  corners,
  distFor,
  fit,
  fitDist,
  lookAt,
  makeRig,
  open,
  panBy,
  project,
  rayOf,
  step,
  stepYaw,
  turnBy,
  turnTo,
  unproject,
  zoomBy,
  zoomLimits,
  openYaw,
} from "../../web/js/board/camera.js";

const size = { w: 1280, h: 720 };
const deg = (d) => (d * Math.PI) / 180;
const close = (a, b, eps = 1e-6) => assert.ok(Math.abs(a - b) < eps, `${a} is not ${b}`);

const VIEWS = [
  { x: 28, y: 21, yaw: 0, tilt: deg(90), dist: 20 },
  { x: 28, y: 21, yaw: 0, tilt: deg(55), dist: 20 },
  { x: 10, y: 30, yaw: deg(45), tilt: deg(55), dist: 14 },
  { x: 40, y: 8, yaw: deg(200), tilt: deg(25), dist: 30 },
  { x: 3, y: 3, yaw: deg(-90), tilt: deg(70), dist: 9 },
];
const MAP_CORNERS = [
  [0, 0],
  [56, 0],
  [0, 42],
  [56, 42],
];

function rigOnZone() {
  const rig = makeRig();
  rig.size = size;
  rig.map = { W: 56, H: 42 };
  open(rig, 20, 20);
  step(rig, 0);
  return rig;
}

test("a ground point maps back to itself through the camera at 5 angles", () => {
  for (const view of VIEWS) {
    for (const [gx, gy] of [
      [view.x, view.y],
      [view.x + 2.5, view.y - 1.5],
      [view.x - 3.25, view.y + 2.75],
    ]) {
      const p = project(view, size, gx, gy);
      const g = unproject(view, size, p.x, p.y);
      close(g.gx, gx);
      close(g.gy, gy);
    }
  }
});

test("the look point shows in the middle of the view, at its distance", () => {
  for (const view of VIEWS) {
    const p = project(view, size, view.x, view.y);
    close(p.x, size.w / 2);
    close(p.y, size.h / 2);
    close(p.depth, view.dist);
  }
});

test("straight down with north up: east is right and south is down", () => {
  const view = VIEWS[0];
  const here = project(view, size, 28, 21);
  const east = project(view, size, 29, 21);
  const south = project(view, size, 28, 22);
  assert.ok(east.x > here.x);
  close(east.y, here.y);
  assert.ok(south.y > here.y);
  close(south.x, here.x);
});

test("a positive yaw turns the view so that west is up on screen", () => {
  const view = { x: 28, y: 21, yaw: deg(90), tilt: deg(90), dist: 20 };
  const here = project(view, size, 28, 21);
  const west = project(view, size, 27, 21);
  assert.ok(west.y < here.y);
  close(west.x, here.x);
});

test("a higher point shows higher on screen when the camera is tilted", () => {
  assert.ok(project(VIEWS[1], size, 28, 21, 1.5).y < project(VIEWS[1], size, 28, 21, 0).y);
});

test("a point behind the eye has no place on screen", () => {
  const view = VIEWS[1];
  assert.equal(project(view, size, 28, 60, 0), null);
});

test("the ray of a pixel comes down to the ground where unproject says", () => {
  const view = VIEWS[2];
  const { from, dir } = rayOf(view, size, 300, 500);
  const t = -from[1] / dir[1];
  const g = unproject(view, size, 300, 500);
  close(from[0] + dir[0] * t, g.gx);
  close(from[2] + dir[2] * t, g.gy);
});

test("distFor puts that many squares across the view", () => {
  const view = { x: 20, y: 20, yaw: 0, tilt: deg(90), dist: distFor(16, size) };
  close(project(view, size, 12, 20).x, 0);
  close(project(view, size, 28, 20).x, size.w);
});

test("fitDist shows the whole map and no more", () => {
  const outside = (p) => !p || p.x < -0.5 || p.x > size.w + 0.5 || p.y < -0.5 || p.y > size.h + 0.5;
  for (const view of VIEWS) {
    const fitted = { ...view, x: 28, y: 21, dist: fitDist(view, size, 56, 42) };
    for (const [x, y] of MAP_CORNERS) assert.ok(!outside(project(fitted, size, x, y)));
    const closer = { ...fitted, dist: fitted.dist * 0.97 };
    assert.ok(MAP_CORNERS.some(([x, y]) => outside(project(closer, size, x, y))));
  }
});

test("corners are the ground under the 4 corners of the view", () => {
  const view = { x: 20, y: 20, yaw: 0, tilt: deg(90), dist: distFor(16, size) };
  const [topLeft, topRight, bottomRight, bottomLeft] = corners(view, size);
  const half = (16 * size.h) / size.w / 2;
  close(topLeft.gx, 12);
  close(topLeft.gy, 20 - half);
  close(topRight.gx, 28);
  close(bottomRight.gy, 20 + half);
  close(bottomLeft.gx, 12);
});

test("cellOf gives the square as [x, y], or null outside the map", () => {
  assert.deepEqual(cellOf({ gx: 3.7, gy: 0.2 }, 56, 42), [3, 0]);
  assert.equal(cellOf({ gx: -0.1, gy: 5 }, 56, 42), null);
  assert.equal(cellOf({ gx: 56, gy: 5 }, 56, 42), null);
  assert.equal(cellOf(null, 56, 42), null);
});

test("the opening view is north up, 55 degrees, 16 squares across, on the point", () => {
  const rig = rigOnZone();
  assert.deepEqual([rig.now.x, rig.now.y, rig.now.yaw], [20, 20, 0]);
  close(rig.now.tilt, OPEN_TILT);
  close(rig.now.dist, distFor(OPEN_ACROSS, size));
});

test("the tilt stays between 25 and 90 degrees", () => {
  const rig = rigOnZone();
  turnBy(rig, 0, 5);
  close(rig.now.tilt, TILT_MAX);
  turnBy(rig, 0, -5);
  close(rig.now.tilt, TILT_MIN);
});

test("the zoom stops at 8 squares across and at the whole zone", () => {
  const rig = rigOnZone();
  zoomBy(rig, 1000, 640, 360);
  close(rig.now.dist, distFor(CLOSEST, size));
  zoomBy(rig, 0.0001, 640, 360);
  close(rig.now.dist, zoomLimits(rig)[1]);
});

test("a zoom keeps the ground under the pointer", () => {
  const rig = rigOnZone();
  const pointer = [900, 250];
  const before = unproject(rig.now, size, ...pointer);
  zoomBy(rig, 1.5, ...pointer);
  const after = unproject(rig.now, size, ...pointer);
  close(after.gx, before.gx);
  close(after.gy, before.gy);
  assert.ok(Math.abs(rig.now.x - 20) > 0.1, "the look point moved to keep the pointer's ground in place");
});

test("the look point stays inside the map", () => {
  const rig = rigOnZone();
  for (let i = 0; i < 200; i++) panBy(rig, 300, 300);
  assert.deepEqual([rig.now.x, rig.now.y], [0, 0]);
  for (let i = 0; i < 400; i++) panBy(rig, -300, -300);
  assert.deepEqual([rig.now.x, rig.now.y], [56, 42]);
});

test("fit shows the whole map from its middle", () => {
  const rig = rigOnZone();
  fit(rig);
  assert.deepEqual([rig.now.x, rig.now.y], [28, 21]);
  close(rig.now.dist, zoomLimits(rig)[1]);
});

test("a turn step goes to the next multiple of 45 degrees", () => {
  close(stepYaw(deg(10), 1), deg(45));
  close(stepYaw(deg(45), 1), deg(90));
  close(stepYaw(deg(50), -1), deg(45));
  close(stepYaw(0, -1), deg(-45));
});

test("a glide ends at its goal and then the view is still", () => {
  const rig = rigOnZone();
  lookAt(rig, 30, 25, 1000, 0);
  assert.equal(step(rig, 500), true);
  assert.ok(rig.now.x > 20 && rig.now.x < 30);
  assert.equal(step(rig, 1000), true);
  assert.deepEqual([rig.now.x, rig.now.y], [30, 25]);
  assert.equal(step(rig, 1100), false);
});

test("a pan stops a glide of the look point, a turn does not", () => {
  const rig = rigOnZone();
  lookAt(rig, 30, 25, 1000, 0);
  turnBy(rig, 0.2, 0);
  step(rig, 1000);
  assert.deepEqual([rig.now.x, rig.now.y], [30, 25]);
  lookAt(rig, 10, 10, 1000, 2000);
  panBy(rig, 5, 0);
  const x = rig.now.x;
  step(rig, 3000);
  close(rig.now.x, x);
});

test("a turn glide ends at the asked angles", () => {
  const rig = rigOnZone();
  turnTo(rig, deg(45), deg(40), 250, 0);
  step(rig, 250);
  close(rig.now.yaw, deg(45));
  close(rig.now.tilt, deg(40));
});

test("the eye never sits inside a building or rock: the view tilts up until it is clear", () => {
  const view = { x: 10, y: 10, yaw: 0, tilt: (25 * Math.PI) / 180, dist: 4 };
  const eye = basis(view).eye;
  const box = { x0: eye[0] - 1, x1: eye[0] + 1, z0: eye[2] - 1, z1: eye[2] + 1, top: eye[1] + 0.5 };
  const clear = clearOf(view, [box]);
  assert.ok(clear.tilt > view.tilt);
  const [x, h, z] = basis(clear).eye;
  const inside = x > box.x0 && x < box.x1 && z > box.z0 && z < box.z1 && h < box.top;
  assert.equal(inside, false);
  assert.equal(clearOf(view, []), view);
});

test("a zone may open the view turned: its diorama.camera.yaw, in degrees (owner, 2026-11-22)", () => {
  assert.equal(openYaw({ diorama: { camera: { yaw: 45 } } }), deg(45));
  assert.equal(openYaw({ diorama: {} }), 0);
  assert.equal(openYaw({}), 0);
  const rig = makeRig();
  rig.size = size;
  rig.map = { W: 56, H: 42 };
  open(rig, 20, 20, deg(45));
  assert.equal(rig.now.yaw, deg(45));
});
