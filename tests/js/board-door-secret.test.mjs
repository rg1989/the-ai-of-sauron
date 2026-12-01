// A secret door (R34): while it is hidden and shut, nothing of it shows, on a standing wall and on a sunk one, from
// inside and from outside: no hole in its wall (nor in the wall's shadow), no frame, no stub, no notch, no step, no
// light, even under the pointer. Found (no longer hidden), the same door shows as every other door does.

import assert from "node:assert/strict";
import test from "node:test";

import * as THREE from "../../web/vendor/three/three.module.js";
import { buildingsOf } from "../../web/js/board/diorama/buildings.js";
import { makeHouses } from "../../web/js/board/diorama/houses.js";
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
  has: (name) => name === "wall-stone" || name === "wall-plank", // the door has its stone step
  bricks: null,
};
const SOUTH = 0; // yaw: the camera south of the building, the door's wall on its side
const NORTH = Math.PI; // the camera north of it: the door's wall is the far one, standing
const VIEWS = {
  "a standing wall from outside": { yaw: SOUTH, open: false, low: false },
  "a standing wall from inside": { yaw: NORTH, open: true, low: false },
  "a sunk wall from inside": { yaw: SOUTH, open: true, low: true },
  "a sunk wall from outside (the close camera takes the building away)": { yaw: SOUTH, cut: true, low: true },
};

function built() {
  const scene = new THREE.Scene();
  const houses = makeHouses(scene, {});
  const plans = buildingsOf(oneRoom).map((building) => ({ building, recipe }));
  const graphs = wallPlans(oneRoom, plans);
  for (const plan of plans) plan.graph = graphs.get(plan.building.id);
  houses.build(plans, kit);
  const house = houses.list()[0];
  const door = house.doors.find((d) => d.cells.some(([x, y]) => x === 2 && y === 4));
  return { scene, houses, house, door };
}

const run = (houses, from, to, yaw) => {
  for (let t = from; t <= to; t += 50) houses.frame(t, yaw);
};

function drawn(part) {
  for (let at = part; at; at = at.parent) if (!at.visible) return false;
  return true;
}

// The door told `states` in turn (each played for a while), seen as `view` says, the pointer on it at the end.
function seen(view, states) {
  const made = built();
  const { houses, house } = made;
  houses.setOpen(new Set(view.open ? [house.id] : []));
  houses.cutBy(() => !!view.cut);
  let t = 0;
  for (const state of states) {
    houses.setDoors([{ cells: [[2, 4]], open: false, ...state }]);
    run(houses, t, t + 600, view.yaw);
    t += 650;
  }
  houses.point("2,4");
  run(houses, t, t + 400, view.yaw);
  made.scene.updateMatrixWorld(true);
  return made;
}

// Whether a ray straight through the middle of the doorway, `high` over the floor, meets one of these meshes.
function blocked(door, meshes, high) {
  const [x, z] = door.middle;
  const [ox, oz] = door.out;
  const from = new THREE.Vector3(x + ox, high, z + oz);
  const ray = new THREE.Raycaster(from, new THREE.Vector3(-ox, 0, -oz), 0, 1.5);
  return ray.intersectObjects(meshes, false).length > 0;
}

const wallMeshes = (house) => house.walls.flatMap((wall) => [wall.mesh, wall.notched]).filter(Boolean);
function twins(scene) {
  const found = [];
  scene.traverse((part) => part.isMesh && part.name === "shadow twin" && found.push(part));
  return found;
}

const anyLight = (door) => ["room", "wood", "sill"].some((part) => door.lit[part].emissive.getHex() !== 0);

// What shows of the door, as one record, to compare a found door with one that was never hidden.
function looks(made, view) {
  const { house, door, houses, scene } = made;
  const drawnWalls = wallMeshes(house).filter(drawn);
  const high = view.low ? 0.15 : 1.0;
  return {
    hole: !blocked(door, drawnWalls, high),
    shadowHole: !blocked(door, twins(scene), 1.0),
    frame: drawn(door.frame),
    step: !!door.step && drawn(door.step),
    stub: drawn(door.stub),
    leaves: door.leaves.some((leaf) => drawn(leaf.hinge)),
    crack: drawn(door.crack) || drawn(door.back) || drawn(door.pool),
    light: anyLight(door) || houses.doorLights().length > 0,
    pointable: houses.leaves().length > 0,
  };
}

const NOTHING = {
  hole: false,
  shadowHole: false,
  frame: false,
  step: false,
  stub: false,
  leaves: false,
  crack: false,
  light: false,
  pointable: false,
};

for (const [name, view] of Object.entries(VIEWS)) {
  test(`a hidden door shut in ${name} shows nothing at all, not even under the pointer`, () => {
    const made = seen(view, [{ hidden: true }]);
    assert.equal(made.door.low, view.low);
    assert.deepEqual(looks(made, view), NOTHING);
  });

  test(`a hidden door found, in ${name}, shows as every other door does`, () => {
    const found = seen(view, [{ hidden: true }, { hidden: false }]);
    const plain = seen(view, [{ hidden: false }]);
    assert.ok(found.door.step, "the door has its step");
    const shown = looks(found, view);
    assert.deepEqual(shown, looks(plain, view));
    assert.equal(shown.hole, true, "its doorway is cut through its wall again");
    assert.equal(shown.frame || shown.stub, true, "its frame shows, or its stub over a sunk wall");
  });
}

test("a hidden door that opens shows its doorway as it swings", () => {
  const view = VIEWS["a standing wall from inside"];
  const made = seen(view, [{ hidden: true }, { hidden: true, open: true }]);
  const shown = looks(made, view);
  assert.equal(shown.hole, true);
  assert.equal(shown.frame && shown.leaves && shown.step, true);
});
