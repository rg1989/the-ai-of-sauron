// The light a door under the pointer takes on itself (board-polish.md "After the slice: the hover glow of a door seen
// from inside", the critic's round): from inside, with its wall standing seen straight on or edge-on, the face of its
// leaf on the room's side and its frame take its warm light, so the door itself glows and not only the floor by it;
// over a sunk wall its stub and sill do. The outer face keeps its look (the cracks and the spill show there). Each
// door has its own materials, made at load: pointing at one door lights no other. A locked door's light is cool and
// lies on the door, never as a wash out on the street; a hidden door shows nothing, not even its doorway.

import assert from "node:assert/strict";
import test from "node:test";

import * as THREE from "../../web/vendor/three/three.module.js";
import { buildingsOf } from "../../web/js/board/diorama/buildings.js";
import { doorLamps } from "../../web/js/board/diorama/door-hover.js";
import { leafGain } from "../../web/js/board/diorama/door-wood.js";
import { makeHouses } from "../../web/js/board/diorama/houses.js";
import { wallPlans } from "../../web/js/board/diorama/wall-plan.js";

const pen = { createRadialGradient: () => ({ addColorStop() {} }), fillRect() {} };
globalThis.document ??= { createElement: () => ({ getContext: () => pen }) };

const legend = { ".": "grass", "#": "wall", "+": "door", "w": "window", "_": "floor-wood" };
// One room with a door on its south wall (2,4) and one on its north wall (2,1).
const twoDoors = {
  width: 7,
  height: 6,
  legend,
  rows: [".......", ".#+###.", ".#___#.", ".#___w.", ".#+###.", "......."],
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
  has: (name) => name === "wall-plank",
  bricks: null,
};
const SOUTH = 0; // the camera south of the building: the south wall sinks, the door on it is over a sunk wall
const NORTH = Math.PI; // the camera north: the south wall stands, seen straight on from inside
const EAST = Math.PI / 2; // the camera east: the south wall stands edge-on

function built() {
  const houses = makeHouses(new THREE.Scene(), {});
  const plans = buildingsOf(twoDoors).map((building) => ({ building, recipe }));
  const graphs = wallPlans(twoDoors, plans);
  for (const plan of plans) plan.graph = graphs.get(plan.building.id);
  houses.build(plans, kit);
  const house = houses.list()[0];
  const at = (x, y) => house.doors.find((d) => d.cells.some(([cx, cy]) => cx === x && cy === y));
  return { houses, house, door: at(2, 4), other: at(2, 1) };
}

const run = (houses, from, to, yaw) => {
  for (let t = from; t <= to; t += 50) houses.frame(t, yaw);
};

function drawn(part) {
  for (let at = part; at; at = at.parent) if (!at.visible) return false;
  return true;
}

// A hero inside, the camera at `yaw`, then the pointer on the south door (or not).
function inside(yaw, state = {}, point = "2,4") {
  const made = built();
  made.houses.setDoors([
    { cells: [[2, 4]], open: false, ...state },
    { cells: [[2, 1]], open: false },
  ]);
  made.houses.setOpen(new Set([made.house.id]));
  run(made.houses, 0, 600, yaw);
  made.houses.point(point);
  run(made.houses, 650, 1000, yaw);
  return made;
}

const light = (material) => material.emissive.r + material.emissive.g + material.emissive.b;
const meshesOf = (part) => {
  const found = [];
  part.traverse((one) => one.isMesh && found.push(one));
  return found;
};
// The leaf's face looking into the room (-z in the door's frame) and the one looking out.
function faces(door) {
  const flat = meshesOf(door.leaves[0].hinge).filter((mesh) => mesh.geometry.type === "PlaneGeometry");
  const turned = (mesh) => Math.abs(mesh.rotation.y) > 1;
  return { room: flat.find(turned).material, street: flat.find((mesh) => !turned(mesh)).material };
}

test("from inside, seen straight on, the leaf's room face and its frame take the door's warm light", () => {
  const { door } = inside(NORTH);
  assert.equal(door.low, false);
  const { room, street } = faces(door);
  assert.ok(light(room) > 0.6, "the leaf's face in the room is lit");
  assert.ok(room.emissive.r > room.emissive.g && room.emissive.g > room.emissive.b, "warm");
  assert.ok(room.emissiveMap, "the light lies on the painting of the planks: no flat sticker");
  assert.ok(light(door.frame.material) > 0.2, "its frame is lit too");
  assert.equal(light(street), 0, "the outer face keeps its look: the cracks and the spill show there");
});

test("from the side, the door's frame lining and the leaf's edge take its light: no black slot", () => {
  const { door } = inside(EAST);
  assert.equal(door.low, false);
  assert.ok(drawn(door.frame));
  assert.ok(light(door.frame.material) > 0.2);
  const edge = meshesOf(door.leaves[0].hinge).find((mesh) => mesh.geometry.type === "ExtrudeGeometry");
  assert.ok(light(edge.material) > 0.2);
});

test("over a sunk wall, the stub of the frame and the sill take the door's light, and are painted wood", () => {
  const { door } = inside(SOUTH);
  assert.equal(door.low, true);
  const parts = meshesOf(door.stub);
  assert.ok(parts.length >= 3);
  for (const part of parts) assert.ok(light(part.material) > 0.2, "every part of the stub is lit");
  assert.ok(
    parts.some((part) => part.material.map),
    "the sill is painted timber, not a plain slab",
  );
});

test("pointing at one door lights no other door of its building", () => {
  const { door, other } = inside(NORTH);
  assert.ok(light(faces(door).room) > 0);
  assert.equal(light(faces(other).room), 0);
  assert.equal(light(other.frame.material), 0);
  assert.notEqual(door.frame.material, other.frame.material, "each door has its own materials, made at load");
});

test("the door's light goes when the pointer leaves it", () => {
  const { houses, door } = inside(NORTH);
  houses.point("");
  run(houses, 1050, 1600, NORTH);
  assert.equal(light(faces(door).room), 0);
  assert.equal(light(door.frame.material), 0);
});

test("a locked door's light on itself is cool and plainly there, and it puts no wash on the street", () => {
  const warm = inside(NORTH).door;
  const { door } = inside(NORTH, { locked: true });
  const room = faces(door).room;
  assert.ok(room.emissive.b > room.emissive.r, "cool, as its label says it is locked");
  assert.ok(light(room) > 0.35 * light(faces(warm).room), "dimmer, but it shows");
  const sunk = inside(SOUTH, { locked: true });
  const out = sunk.houses.doorLights().filter((one) => !one.inside);
  assert.deepEqual(out, [], "no cool lamp out on the grass");
});

// Its wall, cut with no doorway, standing and sunk, inside and out: board-door-secret.test.mjs.
test("a hidden door on a sunk wall shows no stub and takes no light", () => {
  const { door } = inside(SOUTH, { hidden: true });
  assert.equal(drawn(door.stub), false, "no frame or sill gives the secret away");
  assert.equal(drawn(door.frame), false);
  assert.equal(light(door.frame.material), 0);
});

test("the door's lamp in the room is small and at the doorway: light at the door, not a wash over the room", () => {
  const { houses, door } = inside(SOUTH);
  const lights = houses.doorLights();
  const room = lights.find((one) => one.inside);
  const [x, z] = door.middle;
  assert.ok(Math.hypot(room.x - x, room.z - z) <= 0.35, "it stands in the doorway's mouth");
  const [lamp] = doorLamps([room], () => 1);
  assert.ok(lamp.radius <= 1.6, `its light reaches ${lamp.radius} squares`);
});

test("a dark painted leaf takes more of the light than a pale one, so every door shows it as plainly", () => {
  const tower = Array.from({ length: 50 }, () => 0.134); // the round tower door's planks (linear luminance)
  const green = [...Array.from({ length: 40 }, () => 0.059), ...Array.from({ length: 10 }, () => 0.8)]; // a dark
  // leaf in a white painted frame: the frame must not make it count as pale
  const pale = Array.from({ length: 50 }, () => 0.4);
  assert.ok(Math.abs(leafGain(tower) - 1) < 0.05, "the tower door is the measure");
  assert.ok(leafGain(green) > 1.8);
  assert.ok(leafGain(pale) < 1 && leafGain(pale) >= 0.6, "a pale one less, within reason");
  assert.equal(leafGain([]), 1, "no painting read (no canvas): as the tower door");
  assert.ok(leafGain([0.001, 0.002]) <= 2.5, "a black one never burns");
});
