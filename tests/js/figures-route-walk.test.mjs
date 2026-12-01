import assert from "node:assert/strict";
import test from "node:test";

import { lengthOf, pointAt, routePoints } from "../../web/js/board/figures/route-walk.js";

test("a figure follows the server's route, and steps in one line are one stretch", () => {
  const path = [
    [0, 0],
    [1, 0],
    [2, 0],
    [2, 1],
    [2, 2],
  ];
  assert.deepEqual(routePoints([0.5, 0.5], [2.5, 2.5], path), [
    [0.5, 0.5],
    [2.5, 0.5],
    [2.5, 2.5],
  ]);
});

test("a route that does not end on the goal is not used: the figure goes straight", () => {
  const stale = [
    [0, 0],
    [5, 5],
  ];
  assert.deepEqual(routePoints([0.5, 0.5], [2.5, 2.5], stale), [
    [0.5, 0.5],
    [2.5, 2.5],
  ]);
  assert.deepEqual(routePoints([0.5, 0.5], [2.5, 2.5], undefined), [
    [0.5, 0.5],
    [2.5, 2.5],
  ]);
});

test("a big unit's route runs through the middles of its squares", () => {
  const points = routePoints(
    [1, 1],
    [3, 1],
    [
      [0, 0],
      [1, 0],
      [2, 0],
    ],
    1,
  );
  assert.deepEqual(points, [
    [1, 1],
    [3, 1],
  ]);
});

test("the point on the way: half way round a corner is at the corner", () => {
  const points = [
    [0.5, 0.5],
    [2.5, 0.5],
    [2.5, 2.5],
  ];
  assert.deepEqual(pointAt(points, 0), { x: 0.5, z: 0.5, dx: 2, dz: 0, leg: 0 });
  assert.deepEqual(pointAt(points, 0.5), { x: 2.5, z: 0.5, dx: 2, dz: 0, leg: 0 });
  assert.deepEqual(pointAt(points, 0.75), { x: 2.5, z: 1.5, dx: 0, dz: 2, leg: 1 });
  assert.deepEqual(pointAt(points, 1), { x: 2.5, z: 2.5, dx: 0, dz: 2, leg: 1 });
  assert.equal(
    lengthOf([
      [0, 0],
      [30, 0],
      [30, 10],
    ]),
    40,
  );
});
