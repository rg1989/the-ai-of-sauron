// The safe corridor to an open submenu (web/js/ui/menu-corridor.js; the critic: a slow hand moving from "Spells" to
// the submenu's lowest row crossed Shove and Steal and lost the submenu). The pointer heads for the submenu while it
// stays inside the triangle from its last position to the submenu's two near corners.
import { test } from "node:test";
import assert from "node:assert/strict";
import { headingTo, inTriangle } from "../../web/js/ui/menu-corridor.js";

const A = { x: 0, y: 0 };
const B = { x: 100, y: 0 };
const C = { x: 0, y: 100 };

test("a point is in a triangle inside it and on its edges, not outside it, whichever way round its corners go", () => {
  assert.equal(inTriangle({ x: 20, y: 20 }, A, B, C), true);
  assert.equal(inTriangle({ x: 50, y: 0 }, A, B, C), true);
  assert.equal(inTriangle({ x: 60, y: 60 }, A, B, C), false);
  assert.equal(inTriangle({ x: -1, y: 10 }, A, B, C), false);
  assert.equal(inTriangle({ x: 20, y: 20 }, A, C, B), true);
});

const RIGHT = { left: 400, right: 620, top: 100, bottom: 400 }; // a submenu to the right of the menu
const LEFT = { left: 0, right: 220, top: 100, bottom: 400 }; // one to the left

test("to a submenu on the right: down and to the right toward its lower rows is heading to it", () => {
  const last = { x: 300, y: 120 };
  assert.equal(headingTo(last, { x: 306, y: 128 }, RIGHT, "right"), true);
  assert.equal(headingTo(last, { x: 302, y: 140 }, RIGHT, "right"), false); // straight down: another row
  assert.equal(headingTo(last, { x: 294, y: 124 }, RIGHT, "right"), false); // back to the left
  assert.equal(headingTo(last, { x: 310, y: 60 }, RIGHT, "right"), false); // above its top corner
});

test("to a submenu on the left: the triangle goes to its right edge's corners", () => {
  const last = { x: 320, y: 120 };
  assert.equal(headingTo(last, { x: 314, y: 128 }, LEFT, "left"), true);
  assert.equal(headingTo(last, { x: 326, y: 128 }, LEFT, "left"), false);
  assert.equal(headingTo(last, { x: 320, y: 160 }, LEFT, "left"), false);
});

test("no last position, or no box, is no heading", () => {
  assert.equal(headingTo(null, { x: 1, y: 1 }, RIGHT, "right"), false);
  assert.equal(headingTo({ x: 1, y: 1 }, { x: 2, y: 2 }, null, "right"), false);
});
