// The player's own hand on the camera (board/camera.js byHand, the rig's `hand` count): a drag, the wheel, Q and E,
// and W A S D held each count, so the fight's camera (ui/fight-camera.js) leaves the camera alone until the next
// turn. frameTo glides the look point and the distance together.
import assert from "node:assert/strict";
import test from "node:test";

import { byHand, frameTo, lookAt, makeRig, step } from "../../web/js/board/camera.js";
import { makeCameraKeys } from "../../web/js/board/keys.js";
import { makeControls } from "../../web/js/board/controls.js";

function rigOn() {
  const rig = makeRig();
  rig.size = { w: 800, h: 600 };
  rig.map = { W: 40, H: 40 };
  rig.now = { x: 20, y: 20, yaw: 0, tilt: 1, dist: 10 };
  return rig;
}

function target() {
  const on = {};
  return {
    on,
    addEventListener: (type, fn) => (on[type] = fn),
    removeEventListener() {},
    getBoundingClientRect: () => ({ left: 0, top: 0 }),
    setPointerCapture() {},
  };
}

test("a new rig has no hand moves; frameTo glides the look point and the distance", () => {
  const rig = rigOn();
  assert.equal(rig.hand, 0);
  frameTo(rig, { x: 25, y: 22, dist: 14 }, 500, 0);
  step(rig, 500);
  assert.deepEqual([rig.now.x, rig.now.y, rig.now.dist], [25, 22, 14]);
  assert.equal(rig.hand, 0, "the board's own glide is not a hand move");
});

test("W held counts as a hand move", () => {
  const rig = rigOn();
  const keys = target();
  let tick = null;
  let t = 0;
  makeCameraKeys({ rig, onFrame: (fn) => (tick = fn), now: () => t, target: keys });
  keys.on.keydown({ key: "w", preventDefault() {} });
  tick();
  t = 100;
  tick();
  assert.ok(rig.hand > 0);
});

test("a drag, the wheel and Q count as hand moves; a click does not", () => {
  const saved = globalThis.document;
  const page = target();
  globalThis.document = { ...page, activeElement: null };
  try {
    const rig = rigOn();
    const canvas = target();
    makeControls(canvas, { rig, now: () => 0 });
    canvas.on.pointerdown({ button: 0, clientX: 100, clientY: 100, pointerId: 1 });
    canvas.on.pointerup({ type: "pointerup", button: 0, clientX: 100, clientY: 100 });
    assert.equal(rig.hand, 0, "a click");
    canvas.on.pointerdown({ button: 0, clientX: 100, clientY: 100, pointerId: 1 });
    canvas.on.pointermove({ clientX: 140, clientY: 100 });
    assert.equal(rig.hand, 1, "a drag");
    canvas.on.pointerup({ type: "pointerup", button: 0, clientX: 140, clientY: 100 });
    canvas.on.wheel({ deltaY: 100, clientX: 400, clientY: 300, preventDefault() {} });
    assert.equal(rig.hand, 2, "the wheel");
    page.on.keydown({ key: "q", preventDefault() {} });
    assert.equal(rig.hand, 3, "Q");
  } finally {
    globalThis.document = saved;
  }
});

// Review: a turn that began while W was held (or a drag, or Q E) framed with a glide of the look point and the
// distance; the keys' jumps ended the look point's glide only, so the camera zoomed by itself under the player's hand.
test("a hand move ends the fight's framing glide, the distance too", () => {
  const rig = rigOn();
  const keys = target();
  let tick = null;
  let t = 0;
  makeCameraKeys({ rig, onFrame: (fn) => (tick = fn), now: () => t, target: keys });
  keys.on.keydown({ key: "w", preventDefault() {} });
  frameTo(rig, { x: 25, y: 22, dist: 14 }, 700, 0); // the turn began under the held key
  for (t = 0; t <= 800; t += 100) {
    tick();
    step(rig, t);
  }
  assert.equal(rig.now.dist, 10, "the distance stays where the player had it");
  assert.ok(rig.now.y < 20, "the view went ahead (north) with W, not to the fight's frame");
});

test("a hand move leaves the walk's follow", () => {
  const rig = rigOn();
  lookAt(rig, 25, 22, 500, 0); // following my hero's walk
  byHand(rig); // the wheel, say
  step(rig, 500);
  assert.deepEqual([rig.now.x, rig.now.y], [25, 22]);
});
