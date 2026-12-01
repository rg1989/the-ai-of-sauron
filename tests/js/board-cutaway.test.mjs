// The close camera's cutaway (web/js/board/diorama/cutaway.js): as in Baldur's Gate 3, a whole building, tree or
// tall set piece that stands between the eye and the square the camera looks at is lifted away as one piece (never
// a dithered hole), so the thing zoomed to is always seen and can be pointed at.
import assert from "node:assert/strict";
import test from "node:test";

import {
  FADE_MS,
  boxCut,
  closeness,
  cutOf,
  fadeStep,
  throughness,
} from "../../web/js/board/diorama/cutaway.js";

const eye = [10, 6, 20]; // south of the look point and above it
const focus = [10, 0, 14];

test("only a close camera cuts: from about nine squares across, fully under seven", () => {
  assert.equal(closeness(16), 0);
  assert.equal(closeness(10), 0);
  assert.ok(closeness(8) > 0 && closeness(8) < 1);
  assert.equal(closeness(6), 1);
});

test("a roof between the eye and the focus is cut; the building the focus stands at is not", () => {
  const cut = cutOf(eye, focus, 1);
  const roofBetween = { x0: 9, x1: 11, z0: 16, z1: 18, top: 3 };
  const wallAtFocus = { x0: 8, x1: 12, z0: 12, z1: 14.3, top: 2.5 };
  assert.equal(boxCut(cut, roofBetween), true);
  assert.equal(boxCut(cut, wallAtFocus), false);
});

test("nothing off the line of sight, behind the focus, or at a far camera is cut", () => {
  const cut = cutOf(eye, focus, 1);
  assert.equal(boxCut(cut, { x0: 20, x1: 22, z0: 16, z1: 18, top: 3 }), false); // off to the side
  assert.equal(boxCut(cut, { x0: 9, x1: 11, z0: 8, z1: 10, top: 3 }), false); // behind
  assert.equal(boxCut(cutOf(eye, focus, 0), { x0: 9, x1: 11, z0: 16, z1: 18, top: 3 }), false);
});

test("a low thing (a barrel, a crate stack, the well's wall) is never cut", () => {
  const cut = cutOf(eye, focus, 1);
  assert.equal(boxCut(cut, { x0: 9.6, x1: 10.4, z0: 15.6, z1: 16.4, top: 0.25 }), false);
  assert.equal(boxCut(cut, { x0: 9.6, x1: 10.4, z0: 15.6, z1: 16.4, top: 1.1 }), false);
});

test("a piece just off the line is not cut, but one already cut stays cut there (no flicker at the rim)", () => {
  const cut = cutOf(eye, focus, 1);
  const beside = { x0: 11.3, x1: 13, z0: 16, z1: 18, top: 2 };
  assert.equal(boxCut(cut, beside), false);
  assert.equal(boxCut(cut, beside, 1.6), true);
});

test("a cut piece fades out and back in over FADE_MS, whole", () => {
  assert.equal(fadeStep(0, true, FADE_MS), 1);
  assert.equal(fadeStep(1, false, FADE_MS), 0);
  const half = fadeStep(0, true, FADE_MS / 2);
  assert.ok(half > 0.4 && half < 0.6, `${half}`);
  assert.equal(fadeStep(0, false, 16), 0);
  assert.equal(fadeStep(1, true, 16), 1);
});

test("the building looked at is cut when the eye looks through the whole of it at its far side (the bakery's door)", () => {
  const door = [10, 0, 8.4]; // a door square on the north edge; the eye is south, behind the building
  const cut = cutOf([10, 6, 15], door, 1);
  const bakery = { x0: 7, x1: 13, z0: 8, z1: 13, top: 3.5 };
  assert.equal(boxCut(cut, bakery), true);
  const front = cutOf([10, 6, 2], door, 1); // from the door's own side the building stays
  assert.equal(boxCut(front, bakery), false);
});

test("seen through, the building looked at is cut at play distance too, but not from far off", () => {
  const door = [10, 0, 8.4];
  const bakery = { x0: 7, x1: 13, z0: 8, z1: 13, top: 3.5 };
  assert.equal(boxCut(cutOf([10, 9, 17], door, 0, throughness(12)), bakery), true);
  assert.equal(boxCut(cutOf([10, 9, 17], door, 0, throughness(30)), bakery), false);
  assert.equal(boxCut(cutOf([10, 9, 17], door, 0, 1), { x0: 9, x1: 11, z0: 14, z1: 15, top: 3 }), false); // no close cut
});

test("a look point deep inside a shut building at play distance leaves it shut", () => {
  const hall = { x0: 4, x1: 16, z0: 4, z1: 16, top: 4 };
  assert.equal(boxCut(cutOf([10, 12, 24], [10, 0, 9], 0, throughness(14)), hall), false);
});
