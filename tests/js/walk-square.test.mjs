// The walk square on the ground shows only on plain ground a hero can walk to (play-3: a square drawn at the door,
// inside the well's shaft, and under things pointed at).
import assert from "node:assert/strict";
import test from "node:test";

import { walkSquare } from "../../web/js/ui/walkable.js";

const zone = {
  width: 4,
  height: 3,
  rows: ["....", "....", "...."],
  legend: {},
  doors: { B1: { name: "the door" } },
  exits: { D3: { to: "the old well", zone: "underburrow" } },
  objects: { C2: { name: "the pump" } },
};

test("plain walkable ground draws the square", () => {
  assert.deepEqual(walkSquare({ kind: "ground", cell: [0, 2], walkable: true }, zone), [0, 2]);
});

test("ground a hero cannot walk to draws none", () => {
  assert.equal(walkSquare({ kind: "ground", cell: [0, 2], walkable: false }, zone), null);
});

test("a figure, a thing on the ground, a door, a way out or a named object draws none", () => {
  for (const kind of ["figure", "item", "door", "exit", "object"]) {
    assert.equal(walkSquare({ kind, cell: [0, 0], walkable: true }, zone), null, kind);
  }
  assert.equal(walkSquare(null, zone), null);
});

test("the ground of a door's, a way out's or an object's own square draws none", () => {
  for (const cell of [
    [1, 0],
    [3, 2],
    [2, 1],
  ]) {
    assert.equal(walkSquare({ kind: "ground", cell, walkable: true }, zone), null, String(cell));
  }
});
