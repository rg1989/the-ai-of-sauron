// What is under a pixel of the board (web/js/board/pick.js): the nearest of the scenery, the added pickers and the
// ground. The stage and the diorama are stand-ins: a view looking straight down on a small zone.
import assert from "node:assert/strict";
import test from "node:test";

import { distFor, project } from "../../web/js/board/camera.js";
import { makePick, nameAt, nearestHit } from "../../web/js/board/pick.js";

const zone = {
  id: "yard",
  width: 10,
  height: 8,
  objects: { E4: { name: "The old well" } },
  doors: { C2: { name: "the shed door" } },
  exits: { J8: { to: "The Underburrow" } },
};
const size = { w: 1000, h: 800 };
const view = { x: 5, y: 4, yaw: 0, tilt: Math.PI / 2 - 1e-6, dist: distFor(10, size) };
const stage = { view: () => view, size: () => size };
const at = (x, y, h = 0) => project(view, size, x, y, h);

function dioramaWith(boxes = {}, card = null) {
  return {
    active: () => true,
    pickables: () => ({ buildings: [], doors: [], rock: [], sets: [], ...boxes }),
    card: () => card,
  };
}

test("the nearest hit wins, and none is null", () => {
  assert.equal(nearestHit([]), null);
  assert.equal(nearestHit([null, { depth: 4, kind: "a" }, { depth: 2, kind: "b" }]).kind, "b");
});

test("a name comes from the zone's objects, exits and the door on any square of a door", () => {
  assert.equal(nameAt(zone, [4, 3]), "The old well");
  assert.equal(nameAt(zone, [9, 7]), "The Underburrow");
  assert.equal(nameAt(zone, [3, 1]), null);
  assert.equal(
    nameAt(
      zone,
      [3, 1],
      [
        [3, 1],
        [2, 1],
      ],
    ),
    "the shed door",
  );
});

test("over bare ground the pointer finds the ground's square", () => {
  const pick = makePick({ stage, zone: () => zone, diorama: dioramaWith() });
  const p = at(2.5, 6.5);
  const hit = pick.objectAt(p.x, p.y);
  assert.equal(hit.kind, "ground");
  assert.deepEqual(hit.cell, [2, 6]);
  assert.deepEqual(pick.cellAt(p.x, p.y), [2, 6]);
});

test("a set piece standing on a square is found before the ground, with its set and its name", () => {
  const well = { x0: 4, x1: 5, z0: 3, z1: 4, top: 2, cell: [4, 3], set: "well" };
  const pick = makePick({ stage, zone: () => zone, diorama: dioramaWith({ sets: [well] }) });
  const p = at(4.5, 3.5);
  const hit = pick.objectAt(p.x, p.y);
  assert.deepEqual([hit.kind, hit.set, hit.name], ["set", "well", "The old well"]);
});

test("the nearer of two things wins: a door's leaf before the building behind it", () => {
  const roof = { x0: 1, x1: 4, z0: 0, z1: 2, top: 1, cell: [2, 1], id: "shed" };
  const leaf = { x0: 3, x1: 4, z0: 1, z1: 2, top: 1.5, cell: [3, 1], id: "shed", squares: [[2, 1]] };
  const pick = makePick({
    stage,
    zone: () => zone,
    diorama: dioramaWith({ buildings: [roof], doors: [leaf] }),
  });
  const p = at(3.5, 1.5);
  const hit = pick.objectAt(p.x, p.y);
  assert.deepEqual([hit.kind, hit.name], ["door", "the shed door"]);
});

test("an added picker (the figures) takes the pixel when it is nearer, and can be taken away", () => {
  const pick = makePick({ stage, zone: () => zone, diorama: dioramaWith() });
  const off = pick.add(() => ({ kind: "figure", id: "nib", cell: [6, 6], depth: 1 }));
  const p = at(2.5, 2.5);
  assert.deepEqual([pick.objectAt(p.x, p.y).kind, pick.objectAt(p.x, p.y).id], ["figure", "nib"]);
  off();
  assert.equal(pick.objectAt(p.x, p.y).kind, "ground");
});

test("off the zone, or with no zone shown, the pointer finds nothing", () => {
  const pick = makePick({ stage, zone: () => zone, diorama: dioramaWith() });
  assert.equal(pick.cellAt(-5000, 400), null);
  const none = makePick({ stage, zone: () => null, diorama: dioramaWith() });
  assert.equal(none.objectAt(500, 400), null);
});

// The old well (owner's play test): every square a set over a way out covers answers as that set, also where the
// pointer looks down its open shaft onto the ground, so the whole well is "The old well" with one glow.
test("every square under a set standing over a way out answers as that set, the shaft too", () => {
  const shaft = {
    x0: 7.4,
    x1: 10.6,
    z0: 5.3,
    z1: 7.4, // its round foot covers less than half of its last row's squares
    top: 1,
    cell: [9, 7],
    set: "well",
    exact: () => null, // the ray goes down the open shaft and meets nothing of the well itself
  };
  const pick = makePick({ stage, zone: () => zone, diorama: dioramaWith({ sets: [shaft] }) });
  for (const [x, y] of [
    [7.5, 5.5],
    [9.5, 7.5],
    [8.5, 6.5],
  ]) {
    const p = at(x, y);
    const hit = pick.objectAt(p.x, p.y);
    assert.deepEqual([hit.kind, hit.set, hit.cell, hit.name], ["set", "well", [9, 7], "The Underburrow"]);
  }
  for (const [x, y] of [
    [6.5, 6.5],
    [8.5, 4.5],
  ]) {
    const off = at(x, y);
    assert.equal(pick.objectAt(off.x, off.y).kind, "ground");
  }
});

test("a set not over a way out leaves the ground round it to the ground", () => {
  const crate = { x0: 3.2, x1: 5.8, z0: 5.2, z1: 6.8, top: 1, cell: [4, 6], set: "crate", exact: () => null };
  const pick = makePick({ stage, zone: () => zone, diorama: dioramaWith({ sets: [crate] }) });
  const p = at(3.5, 5.5);
  assert.equal(pick.objectAt(p.x, p.y).kind, "ground");
});

test("calling a picker's remove function twice does not remove another picker", () => {
  const pick = makePick({ stage, zone: () => zone, diorama: dioramaWith() });
  const offFirst = pick.add(() => ({ kind: "figure", id: "first", cell: [2, 2], depth: 2 }));
  pick.add(() => ({ kind: "figure", id: "second", cell: [3, 3], depth: 1 }));
  offFirst();
  offFirst(); // second call must be a no-op, not splice(-1, 1)
  const p = at(2.5, 2.5);
  assert.equal(pick.objectAt(p.x, p.y).id, "second");
});
