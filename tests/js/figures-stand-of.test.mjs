// What the fight's camera frames a figure by (figures.standOf): the height over its head and its base. A figure
// placed in the same step as the camera has had no frame yet and so no pose; it is still framed, at the height it
// will stand at, never left out (fight-camera.js skips a figure with no stand).
import { test } from "node:test";
import assert from "node:assert/strict";
import { makeMotion, setDown, stepMotion } from "../../web/js/board/figures/figure-move.js";
import { standOf, topHeight } from "../../web/js/board/figures/screen.js";
import { topHeight as standTop } from "../../web/js/board/figures/stand.js";

const close = (a, b, what) => assert.ok(Math.abs(a - b) < 1e-9, `${what}: ${a} is not ${b}`);

// A placed figure, fresh each time (as the roster makes it).
function placed({ h = 1.5, n = 1, flies = false, down = false } = {}) {
  const motion = makeMotion({ cell: [3, 4], n, flies });
  if (down) setDown(motion, true, -10000);
  return { h, n, motion };
}

// Its pose once its first frames have run (figure.js frameFigure): still, its top over its feet.
function framed(f) {
  const pose = stepMotion(f.motion, 10000, true);
  pose.top = pose.y + standTop(f.h, 1, f.motion.down);
  return pose;
}

test("a figure on the board but not on the board's frames yet still has a stand", () => {
  const stand = standOf(placed(), undefined);
  assert.ok(stand, "it is framed");
  assert.equal(stand.n, 1);
});

for (const [what, opts] of [
  ["a walker", {}],
  ["a large figure", { h: 2.1, n: 2 }],
  ["a flier", { flies: true }],
  ["a figure that is down", { down: true }],
  ["a flier that is down", { flies: true, down: true }],
]) {
  test(`${what} before its first frame stands as high as after it`, () => {
    const before = standOf(placed(opts), undefined);
    const f = placed(opts);
    const after = standOf(f, framed(f));
    close(before.top, after.top, "top");
    assert.equal(before.n, after.n);
  });
}

test("a figure with a pose stands by its pose", () => {
  const f = placed();
  const pose = { ...framed(f), top: 0.9, bob: 0 };
  close(standOf(f, pose).top, topHeight(pose), "top");
});

test("no figure, no stand", () => {
  assert.equal(standOf(undefined, undefined), null);
  assert.equal(standOf(undefined, { top: 1 }), null);
});
