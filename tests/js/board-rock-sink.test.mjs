// The cave's rock sinks out of the way of the camera (web/js/board/diorama/rock-sink.js).
import assert from "node:assert/strict";
import test from "node:test";

import {
  SINK_MS,
  STUB,
  heightOf,
  makeRockSink,
  rockHides,
  sinkStep,
} from "../../web/js/board/diorama/rock-sink.js";

// A room of floor from x 4 to 12 and z 4 to 12, rock all round it (and past the map's edge).
const isRock = (x, y) => !(x >= 4 && x < 12 && y >= 4 && y < 12);
const TALL = 2.2;

test("the camera high over the room sees its floor: the rock stays", () => {
  assert.equal(rockHides(isRock, [8, 20, 14], [8, 8], TALL), false);
});

test("a low camera looking over the rock at a square near the wall: the rock sinks", () => {
  // the eye is south of the room, low, over the rock; the floor by the south wall is behind the rock's top
  assert.equal(rockHides(isRock, [8, 4, 18], [8, 10.5], TALL), true);
});

test("the ground round the focus counts too: a wall at the near side hides it", () => {
  // the focus itself shows over the wall, but the floor a square nearer the eye does not
  assert.equal(rockHides(isRock, [8, 9, 17], [8, 9.5], TALL), true);
  assert.equal(rockHides(isRock, [8, 30, 17], [8, 9.5], TALL), false);
});

test("a point inside the rock is never one that must show", () => {
  // looking at the floor by the west wall from straight above: the point a square to the west is rock
  assert.equal(rockHides(isRock, [4.4, 25, 8.01], [4.4, 8], TALL), false);
});

test("the rock sinks to a knee-high stub over a short glide, and rises again", () => {
  assert.equal(heightOf(TALL, 0), TALL);
  assert.ok(Math.abs(heightOf(TALL, 1) - STUB) < 1e-9);
  assert.ok(STUB > 0.3 && STUB < 0.8);
  assert.equal(sinkStep(0, true, SINK_MS / 2), 0.5);
  assert.equal(sinkStep(0.5, true, SINK_MS), 1);
  assert.equal(sinkStep(1, false, SINK_MS / 4), 0.75);
  assert.equal(sinkStep(0.1, false, SINK_MS), 0);
});

test("a rock sink follows the camera frame by frame", () => {
  const sink = makeRockSink(isRock, TALL);
  const low = [8, 4, 18];
  assert.equal(sink.step(low, [8, 10.5], 0), 0); // the first frame only sets the clock
  const half = sink.step(low, [8, 10.5], 100);
  assert.ok(half > 0 && half < 1);
  for (let t = 200; t <= 800; t += 100) sink.step(low, [8, 10.5], t);
  assert.equal(sink.level(), 1);
  for (let t = 900; t <= 1600; t += 100) sink.step([8, 20, 14], [8, 8], t);
  assert.equal(sink.level(), 0);
});

// Round 5, fix 2: only the rock on the eye's side of the look point sinks; the rock past it stands, and what stands
// on the rock (a crystal on its top, the ladder leaning on its face) goes with the rock where it stands.
import { sunkHeight, sunkness } from "../../web/js/board/diorama/rock-sink.js";

test("the rock between the eye and the look point sinks, the rock past it stands", () => {
  const view = { level: 1, focus: [8, 8], toward: [0, 1] }; // the eye is to the south (+z)
  assert.equal(sunkness(view, 8, 13), 1); // the near wall
  assert.equal(sunkness(view, 8, 3), 0); // the far wall stands
  const side = sunkness(view, 3, 8); // beside the look point: part way
  assert.ok(side > 0 && side < 1);
  assert.equal(sunkness({ ...view, level: 0.5 }, 8, 13), 0.5);
  assert.equal(sunkness({ ...view, level: 0 }, 8, 13), 0);
});

test("a sunk rock squashes what stands against its face and lowers what stands on its top", () => {
  assert.equal(sunkHeight(TALL, 0, TALL), TALL);
  assert.ok(Math.abs(sunkHeight(TALL, 1, TALL) - STUB) < 1e-9);
  assert.equal(sunkHeight(0, 1, TALL), 0); // the ladder's foot stays on the floor
  const top = sunkHeight(TALL + 0.6, 1, TALL); // a crystal's tip on the top: rides down, whole
  assert.ok(Math.abs(top - (STUB + 0.6)) < 1e-9);
  const half = sunkHeight(TALL / 2, 1, TALL); // the middle of the face: squashed with the rock
  assert.ok(Math.abs(half - STUB / 2) < 1e-9);
});

test("a rock sink says where it sinks: the look point and the way to the eye", () => {
  const sink = makeRockSink(isRock, TALL);
  for (let t = 0; t <= 600; t += 100) sink.step([8, 4, 18], [8, 10.5], t);
  const view = sink.view();
  assert.equal(view.level, 1);
  assert.deepEqual(view.focus, [8, 10.5]);
  assert.ok(Math.abs(view.toward[0]) < 1e-9 && Math.abs(view.toward[1] - 1) < 1e-9);
});
