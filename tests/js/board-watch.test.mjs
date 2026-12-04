// The board's watchdog (play-2 finding 1): the host's board went black after the Underburrow load with no fault
// on screen and stayed so for the whole arrival; a plain reload drew it fine. The watch notices a board that stopped
// drawing, lost its drawing context, or whose camera holds no number, and says so once.
import { test } from "node:test";
import assert from "node:assert/strict";
import { boardVisible, makeBoardWatch } from "../../web/js/ui/board-watch.js";

function rig() {
  const box = { frame: 0, view: { x: 3, y: 4, yaw: 0, tilt: 1, dist: 10 }, visible: true, said: [] };
  const watch = makeBoardWatch({
    frame: () => box.frame,
    view: () => box.view,
    visible: () => box.visible,
    onStuck: (why) => box.said.push(why),
  });
  return { box, watch };
}

test("a board that keeps drawing is fine", () => {
  const { box, watch } = rig();
  for (let i = 0; i < 10; i++) {
    box.frame += 30;
    watch.tick(1000);
  }
  assert.deepEqual(box.said, []);
});

test("a board that drew nothing for the whole limit while shown is stuck, and is told once", () => {
  const { box, watch } = rig();
  box.frame = 100;
  watch.tick(1000);
  for (let i = 0; i < 8; i++) watch.tick(1000);
  assert.deepEqual(box.said, ["stopped"]);
});

test("a hidden page draws nothing and is not stuck", () => {
  const { box, watch } = rig();
  box.visible = false;
  for (let i = 0; i < 10; i++) watch.tick(1000);
  assert.deepEqual(box.said, []);
});

test("a camera with no number in it is stuck at once", () => {
  const { box, watch } = rig();
  box.frame = 1;
  box.view = { x: NaN, y: 4, yaw: 0, tilt: 1, dist: 10 };
  watch.tick(1000);
  assert.deepEqual(box.said, ["camera"]);
});

test("a lost drawing context is stuck at once", () => {
  const { box, watch } = rig();
  watch.lost();
  assert.deepEqual(box.said, ["lost"]);
});

// Under the curtain the board is held still on purpose (play/curtain.js): that is not a stuck board. On 2026-12-01
// the watch took it for one and loaded the page again in the middle of a new game's intro.
test("a board under the curtain, behind a menu or on a hidden page is not meant to draw", () => {
  const page = (view, classes = [], shown = "visible") => ({
    visibilityState: shown,
    body: { dataset: { view }, classList: { contains: (name) => classes.includes(name) } },
  });
  assert.equal(boardVisible(page("play")), true);
  assert.equal(boardVisible(page("play", ["curtain"])), false);
  assert.equal(boardVisible(page("play", ["cine-full"])), true, "a painting alone does not stop the board");
  assert.equal(boardVisible(page("title")), false);
  assert.equal(boardVisible(page("play", [], "hidden")), false);
});
