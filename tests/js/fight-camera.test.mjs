// The fight's camera on one screen (ui/fight-camera.js): a fight's start and each turn frame every fighter; after
// the player moved the camera by hand nothing moves it until the next turn begins.
import { test } from "node:test";
import assert from "node:assert/strict";
import { OPEN_ACROSS, distFor, makeRig, project } from "../../web/js/board/camera.js";
import { fighterBox } from "../../web/js/ui/fight-fit.js";
import { makeFightCamera } from "../../web/js/ui/fight-camera.js";

const size = { w: 1440, h: 900 };

function liveWith() {
  const rig = makeRig();
  rig.size = size;
  rig.map = { W: 40, H: 40 };
  rig.now = { x: 5, y: 5, yaw: 0, tilt: 1, dist: distFor(16, size) };
  const framed = [];
  const board = {
    rig,
    frameTo: (view, ms) => framed.push({ ...view, ms }),
    seen: (view) => view,
    far: () => distFor(60, size),
  };
  const figures = { standOf: () => ({ top: 1.9, n: 1 }) };
  return { live: { board, figures, canvas: null }, framed };
}

const fightAt = (round, at, current) => ({ round, at, current, order: ["nib", "roman"] });
const state = (fight) => ({
  fight,
  figures: [
    { id: "nib", cell: [20, 20] },
    { id: "roman", cell: [22, 21] },
    { id: "folio", cell: [2, 2] },
  ],
});
const options = { boxes: () => [{ l: 500, t: 0, r: 900, b: 120 }], plateOf: () => ({ w: 90, h: 22 }) };

test("a fight's start frames its fighters; the same turn shown again does not", () => {
  const { live, framed } = liveWith();
  const camera = makeFightCamera(live, options);
  assert.equal(camera.turn(state(fightAt(1, 0, "nib"))), true);
  assert.equal(framed.length, 1);
  assert.ok(Math.abs(framed[0].x - 21.5) < 3 && Math.abs(framed[0].y - 21) < 4, "near the two fighters");
  assert.equal(camera.turn(state(fightAt(1, 0, "nib"))), false);
  assert.equal(framed.length, 1);
});

test("after a hand move the camera is held until the next turn begins, then framed again", () => {
  const { live, framed } = liveWith();
  const camera = makeFightCamera(live, options);
  camera.turn(state(fightAt(1, 0, "nib")));
  assert.equal(camera.held(), false);
  live.board.rig.hand += 1;
  assert.equal(camera.held(), true);
  live.board.rig.now = { ...live.board.rig.now, x: 2, y: 2 }; // the player looked away
  assert.equal(camera.turn(state(fightAt(1, 1, "roman"))), true);
  assert.equal(camera.held(), false);
  assert.equal(framed.length, 2, "the next turn brings the fighters back");
});

test("outside a fight nothing is held and nothing is framed", () => {
  const { live, framed } = liveWith();
  const camera = makeFightCamera(live, options);
  live.board.rig.hand += 1;
  assert.equal(camera.turn(state(null)), false);
  assert.equal(camera.held(), false);
  assert.equal(framed.length, 0);
});

test("a later turn comes back to the distance the fight opened at when all fit there", () => {
  const { live, framed } = liveWith();
  const camera = makeFightCamera(live, options);
  const opened = live.board.rig.now.dist;
  camera.turn(state(fightAt(1, 0, "nib")));
  live.board.rig.now = { ...live.board.rig.now, ...framed[0], dist: opened * 2 }; // it went back meanwhile
  assert.equal(camera.turn(state(fightAt(1, 1, "roman"))), true);
  assert.equal(framed.length, 2);
  assert.ok(Math.abs(framed[1].dist - opened) < 1e-9, `dist ${framed[1].dist} against ${opened}`);
});

test("a fighter at the canvas's edge counts as off the free part", () => {
  const { live, framed } = liveWith();
  const camera = makeFightCamera(live, { ...options, boxes: () => [] });
  camera.turn(state(fightAt(1, 0, "nib")));
  const there = framed[0];
  let edgy = null; // the camera moved so nib stands 2 to 30 px from the left edge
  for (let dx = 0; dx < 30 && !edgy; dx += 0.05) {
    live.board.rig.now = { ...live.board.rig.now, ...there, x: there.x + dx };
    const left = live.board.rig.now;
    const box = fighterBox(left, size, { x: 20.5, y: 20.5, top: 1.9, n: 1, plate: { w: 90, h: 22 } });
    if (box && box.l > 2 && box.l < 30) edgy = left;
  }
  assert.ok(edgy, "found");
  assert.equal(camera.turn(state(fightAt(1, 1, "roman"))), true);
  assert.equal(framed.length, 2, "framed again");
});

// Once the glide has ended and the plates have found their places, the plates as the page shows them are checked:
// one under a page part (a row lower than modelled) frames the fighters again, with that plate's reach.
test("after the glide a plate shown under a page part frames the fighters again", () => {
  const { live, framed } = liveWith();
  const bar = { l: 0, t: 640, r: 1440, b: 900 };
  const later = [];
  const lower = 60; // px under its foot: two rows lower than modelled
  const plateOf = (id) => {
    const cell = id === "nib" ? [20.5, 20.5] : [22.5, 21.5];
    const foot = project(live.board.rig.now, size, cell[0], cell[1], 0);
    const box = { l: foot.x - 45, t: foot.y + lower, r: foot.x + 45, b: foot.y + lower + 22 };
    return { w: 90, h: 22, box };
  };
  const camera = makeFightCamera(live, { boxes: () => [bar], plateOf, wait: (fn) => later.push(fn) });
  camera.turn(state(fightAt(1, 0, "nib")));
  let low = null; // a view where nib's modelled box fits over the bar but its shown plate is under it
  for (let dy = 0; dy > -12 && !low; dy -= 0.05) {
    const v = { ...live.board.rig.now, ...framed[0], y: framed[0].y + dy };
    const plate = { w: 90, h: 22 };
    const model = fighterBox(v, size, { x: 20.5, y: 20.5, top: 1.9, n: 1, plate });
    const foot = project(v, size, 20.5, 20.5, 0);
    if (model.b < bar.t - 10 && foot.y + lower + 22 > bar.t) low = v;
  }
  assert.ok(low, "found");
  live.board.rig.now = low;
  camera.turn(state(fightAt(1, 0, "nib"))); // the same turn shown again, a new snapshot (a beat played meanwhile)
  assert.equal(later.length, 1, "a check after the glide is waiting");
  later.shift()();
  assert.equal(framed.length, 2, "framed again");
  live.board.rig.now = { ...live.board.rig.now, ...framed[1] };
  for (const id of ["nib", "roman"]) assert.ok(plateOf(id).box.b <= bar.t, `${id}'s plate over the bar`);
});

test("the check after the glide leaves a camera the player moved, and a turn that has passed", () => {
  const { live, framed } = liveWith();
  const later = [];
  const camera = makeFightCamera(live, { ...options, wait: (fn) => later.push(fn) });
  camera.turn(state(fightAt(1, 0, "nib")));
  live.board.rig.hand += 1;
  later.shift()();
  assert.equal(framed.length, 1, "held by hand");
  camera.turn(state(fightAt(1, 1, "roman")));
  camera.turn(state(fightAt(1, 2, "nib")));
  const count = framed.length;
  live.board.rig.now = { ...live.board.rig.now, x: 2, y: 2 }; // looking away: a check would frame
  later.shift()(); // the check of roman's turn, now passed
  assert.equal(framed.length, count, "a passed turn's check does nothing");
  later.shift()(); // nib's turn: its own check frames
  assert.equal(framed.length, count + 1);
});

// After-slice critic finding 3: the rematch opened a step or two back (the camera stood farther when the party came
// down the well), the four fighters small in a corner of a black screen. A fight opens at the play distance (the
// distance a zone opens at, board/camera.js OPEN_ACROSS) when all fit there, else as far back as they need.
test("a fight opens at the play distance when the camera stood farther back", () => {
  const { live, framed } = liveWith();
  const camera = makeFightCamera(live, options);
  const play = distFor(OPEN_ACROSS, size);
  live.board.rig.now = { ...live.board.rig.now, x: 21, y: 21, dist: play * 1.3 };
  camera.turn(state(fightAt(1, 0, "nib")));
  assert.ok(Math.abs(framed[0].dist - play) < 1e-9, `dist ${framed[0].dist} against ${play}`);
});

test("a fight opens no farther than it stood when the camera stood nearer than the play distance", () => {
  const { live, framed } = liveWith();
  const camera = makeFightCamera(live, options);
  const near = distFor(OPEN_ACROSS, size) * 0.8;
  live.board.rig.now = { ...live.board.rig.now, x: 21, y: 21, dist: near };
  camera.turn(state(fightAt(1, 0, "nib")));
  assert.ok(framed[0].dist >= near - 1e-9 && framed[0].dist < near * 1.5);
});

// Review: a Large figure (n 2) stands on the middle of its four squares, cell + 1 (board/figures/stand.js
// middleOf), not on cell + 0.5; the fit modelled the Wobbler half a square north-west of where it stands.
test("a Large fighter is framed on the middle of the squares it covers", () => {
  const { live, framed } = liveWith();
  live.figures.standOf = () => ({ top: 2.4, n: 2 });
  const camera = makeFightCamera(live, { ...options, boxes: () => [] });
  const fight = { round: 1, at: 0, current: "wobbler", order: ["wobbler"] };
  camera.turn({ fight, figures: [{ id: "wobbler", cell: [20, 20] }] });
  assert.equal(framed.length, 1);
  assert.ok(Math.abs(framed[0].x - 21) < 0.05, `x ${framed[0].x} against 21`);
});

// Review: a fighter whose plate is not shown borrowed the biggest shown plate whole, its box on the page too, so the
// check after the glide stretched that fighter's box out to the other fighter's plate.
test("a fighter whose plate is not shown borrows only the size of the biggest one, not its place", () => {
  const { live, framed } = liveWith();
  const later = [];
  let parts = [];
  const plateOf = (id) => {
    if (id !== "nib") return null; // roman's plate is not shown (under a page part, too far off)
    const foot = project(live.board.rig.now, size, 20.5, 20.5, 0);
    return { w: 90, h: 22, box: { l: foot.x - 45, t: foot.y, r: foot.x + 45, b: foot.y + 22 } };
  };
  const camera = makeFightCamera(live, { boxes: () => parts, plateOf, wait: (fn) => later.push(fn) });
  camera.turn(state(fightAt(1, 0, "nib")));
  live.board.rig.now = { ...live.board.rig.now, ...framed[0] };
  const plate = { w: 90, h: 22 };
  const view = live.board.rig.now;
  const nib = fighterBox(view, size, { x: 20.5, y: 20.5, top: 1.9, n: 1, plate });
  const roman = fighterBox(view, size, { x: 22.5, y: 21.5, top: 1.9, n: 1, plate });
  const between = { l: nib.r + 15, t: 0, r: roman.l - 15, b: size.h }; // a part between the two, clear of both
  assert.ok(between.r > between.l, "room between them");
  parts = [between];
  later.shift()();
  assert.equal(framed.length, 1, "both are clear: the check after the glide leaves the camera");
});
