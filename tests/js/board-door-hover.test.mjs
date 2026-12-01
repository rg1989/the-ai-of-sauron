// The hover light of a door from every side (board-polish.md "After the slice: the hover glow of a door seen from
// inside"): with the wall on the camera's side sunk, the door's light lies on what is still drawn there (the stub of
// its frame, the threshold, the floor on both sides); with its wall standing and the camera inside, it shows in the
// cracks round the leaf on the room's side. A hidden door shows nothing. No material is made or changed on a hover.

import assert from "node:assert/strict";
import test from "node:test";

import * as THREE from "../../web/vendor/three/three.module.js";
import { buildingsOf } from "../../web/js/board/diorama/buildings.js";
import { doorLamps } from "../../web/js/board/diorama/door-hover.js";
import { makeHouses } from "../../web/js/board/diorama/houses.js";
import { makeRooms } from "../../web/js/board/diorama/rooms.js";
import { wallPlans } from "../../web/js/board/diorama/wall-plan.js";

const pen = { createRadialGradient: () => ({ addColorStop() {} }), fillRect() {} };
globalThis.document ??= { createElement: () => ({ getContext: () => pen }) };

const legend = { ".": "grass", "#": "wall", "+": "door", "w": "window", "_": "floor-wood" };
// One room; its way in is a door on the south wall (2,4).
const oneRoom = {
  width: 7,
  height: 6,
  legend,
  rows: [".......", ".#####.", ".#___#.", ".#___w.", ".#+###.", "......."],
};
const recipe = {
  walls: { piece: "wall", tall: 2 },
  roof: { kind: "hip", piece: "roof", pitch: 30, overhang: 0.2, tile: 2, max: 3 },
  door: "door",
  window: "window",
  dress: false,
};
const kit = {
  texture: () => new THREE.Texture(),
  px: () => [200, 100],
  piece: () => ({ px: [100, 200], wide: 0.9 }),
  has: () => false,
  bricks: null,
};
const SOUTH = 0; // yaw: the camera south of the building, looking north at the door's wall
const NORTH = Math.PI; // the camera north of it: the door's wall is the far one

function built(own = recipe) {
  const scene = new THREE.Scene();
  const houses = makeHouses(scene, {});
  const plans = buildingsOf(oneRoom).map((building) => ({ building, recipe: own }));
  const graphs = wallPlans(oneRoom, plans);
  for (const plan of plans) plan.graph = graphs.get(plan.building.id);
  houses.build(plans, kit);
  const house = houses.list()[0];
  const door = house.doors.find((d) => d.cells.some(([x, y]) => x === 2 && y === 4));
  return { scene, houses, plans, house, door, id: house.id };
}

function run(houses, from, to, yaw) {
  for (let t = from; t <= to; t += 50) houses.frame(t, yaw);
}

// Shown in the scene: it and every parent visible.
function drawn(part) {
  for (let at = part; at; at = at.parent) if (!at.visible) return false;
  return true;
}

// A hero inside, the camera at `yaw`, the door shut (or as `state` says), then the pointer on the door.
function inside(yaw, state = {}) {
  const made = built();
  made.houses.setDoors([{ cells: [[2, 4]], open: false, ...state }]);
  made.houses.setOpen(new Set([made.id]));
  run(made.houses, 0, 600, yaw);
  made.houses.point("2,4");
  run(made.houses, 650, 1000, yaw);
  return made;
}

test("from inside over the sunk wall, the door's frame stands as a stub on its threshold, no leaf", () => {
  const { door } = inside(SOUTH);
  assert.equal(door.low, true);
  assert.ok(drawn(door.stub), "the stub of the frame and the threshold show");
  assert.ok(
    door.leaves.every((leaf) => !drawn(leaf.hinge)),
    "no leaf stands alone on a sunk wall",
  );
  assert.equal(drawn(door.frame), false, "the frame's full height goes with its wall");
  const box = new THREE.Box3().setFromObject(door.stub);
  assert.ok(box.max.y < 0.5, "the stub is no taller than the sunk wall");
});

test("a sunk wall leaves its doorway open: no strip of the wall over the door lies across it", () => {
  const { house, door } = inside(SOUTH);
  const wall = house.walls.find((one) => one.doors.includes(door));
  assert.ok(wall.notched, "a run with a door has a notched stub");
  assert.equal(drawn(wall.mesh), false);
  assert.ok(drawn(wall.notched));
  const standing = inside(NORTH);
  const far = standing.house.walls.find((one) => one.doors.includes(standing.door));
  assert.ok(drawn(far.mesh) && !drawn(far.notched), "a standing wall keeps the wall over its door");
});

test("from inside over the sunk wall, the pointed door lights the floor on both sides and spills out", () => {
  const { houses, door, id } = inside(SOUTH);
  const lights = houses.doorLights();
  assert.equal(lights.length, 2);
  const room = lights.find((one) => one.inside);
  const street = lights.find((one) => !one.inside);
  assert.ok(room && street);
  assert.equal(room.id, id);
  assert.ok(room.z < 4.5 && street.z > 4.5, "one a step into the room (north), one a step out (south)");
  assert.ok(room.level > 0 && street.level > 0);
  assert.equal(room.tone, "warm");
  assert.ok(drawn(door.pool), "the spill lies on the ground outside");
  assert.equal(drawn(door.crack), false, "no crack line with no leaf");
});

test("from inside with the door's wall standing, the cracks round the leaf glow on the room's side", () => {
  const { houses, door } = inside(NORTH);
  assert.equal(door.low, false);
  assert.ok(drawn(door.back), "the line round the leaf, seen from the room");
  assert.ok(door.back.material.color.r > 0.3);
  door.back.updateWorldMatrix(true, false); // nothing draws in node: bring its place in the world up to date
  const facing = new THREE.Vector3(0, 0, 1).transformDirection(door.back.matrixWorld);
  assert.ok(facing.x * door.out[0] + facing.z * door.out[1] < -0.9, "the line faces into the room");
  assert.ok(
    door.back.position.z > door.crack.position.z,
    "it stands on the street side of the leaf, round it",
  );
  const lights = houses.doorLights();
  assert.equal(lights.length, 1, "the floor before the door is lit from within, no lamp out in the street");
  assert.equal(lights[0].inside, true);
});

// A room with no roof (a cellar in a cave): from outside the camera looks down into it, at the room side of its door.
test("a roofless room's door invites from outside, but its room side shows no line until it is pointed at", () => {
  const { houses, door } = built({ ...recipe, roof: null });
  houses.setDoors([{ cells: [[2, 4]], open: false }]);
  run(houses, 0, 600, NORTH);
  assert.equal(door.low, false);
  assert.ok(drawn(door.crack), "the invitation shows outside, round the leaf");
  assert.equal(drawn(door.back), false, "no pulsing line on the room side with no pointer on the door");
  houses.point("2,4");
  run(houses, 650, 1000, NORTH);
  assert.ok(drawn(door.back), "pointed at, the door answers on its room side too");
});

test("a locked door pointed at from inside shows the cool light it shows from outside", () => {
  const { houses, door } = inside(NORTH, { locked: true });
  assert.ok(drawn(door.back));
  const line = door.back.material.color;
  assert.ok(line.b > line.r, "cool, as its label says it is locked");
  assert.deepEqual(
    houses.doorLights().map((one) => one.tone),
    ["cool"],
  );
});

test("the light of a door seen from inside goes when the pointer leaves it", () => {
  const { houses, door } = inside(SOUTH);
  houses.point("");
  run(houses, 1050, 1600, SOUTH);
  assert.deepEqual(houses.doorLights(), []);
  assert.equal(drawn(door.pool), false);
  assert.ok(drawn(door.stub), "the stub stays: the doorway still shows where it is");
});

test("a hidden door shows nothing under the pointer, from inside or out", () => {
  for (const yaw of [SOUTH, NORTH]) {
    const { houses, door } = inside(yaw, { hidden: true });
    assert.deepEqual(houses.doorLights(), []);
    assert.equal(drawn(door.crack) || drawn(door.back) || drawn(door.pool), false);
  }
});

test("from outside a closed building, the pointed door shows its cracks and spill and lights nothing inside", () => {
  const { houses, door } = built();
  houses.setDoors([{ cells: [[2, 4]], open: false }]);
  run(houses, 0, 300, SOUTH);
  houses.point("2,4");
  run(houses, 350, 700, SOUTH);
  assert.ok(drawn(door.crack) && drawn(door.pool));
  assert.equal(drawn(door.stub), false);
  assert.deepEqual(houses.doorLights(), [], "the room under its roof takes no lamp");
});

test("no material is made, rebuilt or added on a hover", () => {
  const { scene, houses } = inside(SOUTH);
  houses.point("");
  run(houses, 1050, 1400, SOUTH);
  const versions = () => {
    const seen = new Map();
    scene.traverse((part) => [part.material].flat().forEach((m) => m && seen.set(m.uuid, m.version)));
    return seen;
  };
  const before = versions();
  houses.point("2,4");
  run(houses, 1450, 1800, SOUTH);
  assert.deepEqual(versions(), before);
});

test("a door's lamps: the one in the room lights only its building, the one outside only the street", () => {
  const { houses, plans, id } = inside(SOUTH);
  const lights = houses.doorLights();
  const lamps = doorLamps(lights, () => 1);
  assert.equal(lamps.length, 2);
  const room = lamps[lights.findIndex((one) => one.inside)];
  const street = lamps[lights.findIndex((one) => !one.inside)];
  assert.equal(room.number, 1);
  assert.equal(street.number, 0);
  assert.ok(room.colour[0] > room.colour[2], "warm");
  const [cool] = doorLamps([{ ...lights[0], tone: "cool" }], () => 1);
  const sum = (lamp) => lamp.colour.reduce((a, b) => a + b, 0);
  assert.ok(cool.colour[2] > cool.colour[0], "a locked door's light is cool");
  assert.ok(sum(cool) < 0.6 * sum(lamps[0]), "and dimmer: no pale wash over the floor");
  const all = makeRooms(plans).lamps(0, {
    flames: [],
    daylight: [],
    open: new Set([id]),
    exits: [],
    preset: { lamps: 0, sun: null },
    still: true,
    doors: lights,
  });
  assert.equal(all.filter((lamp) => lamp.radius > 0).length, 2);
  assert.ok(all.some((lamp) => lamp.number > 0) && all.some((lamp) => lamp.number === 0));
});
