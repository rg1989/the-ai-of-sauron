// The houses of a diorama (web/js/board/diorama/houses.js) built in node: three.js needs no browser to build a
// scene, only the soft disc of a door's spill and the window frames are drawn on a canvas, so a stand-in canvas that
// draws nothing takes its place. One rule for every wall: a slab THICK across on the line of its squares.
import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";

import * as THREE from "../../web/vendor/three/three.module.js";
import { buildingsOf } from "../../web/js/board/diorama/buildings.js";
import { hipSpec } from "../../web/js/board/diorama/house-roof.js";
import { makeHouses } from "../../web/js/board/diorama/houses.js";
import { hipRoof } from "../../web/js/board/diorama/roof.js";
import { THICK } from "../../web/js/board/diorama/wall-graph.js";
import { wallPlans } from "../../web/js/board/diorama/wall-plan.js";

const pen = { createRadialGradient: () => ({ addColorStop() {} }), fillRect() {} };
globalThis.document ??= { createElement: () => ({ getContext: () => pen }) };

const legend = { ".": "grass", "#": "wall", "+": "door", "w": "window", "_": "floor-wood" };
// Two rooms: a partition north to south (x 4) with a door in it (4,3); the way in is a door on the south wall (2,4).
const twoRooms = {
  width: 9,
  height: 6,
  legend,
  rows: [".........", ".#######.", ".#__#__#.", ".#__+__w.", ".#+#####.", "........."],
};
const TALL = 2;
const STUB = 0.35; // house-motion.js: the height of a sunk wall
const recipe = {
  walls: { piece: "wall", tall: TALL },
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

function built(map, recipeOf = () => recipe) {
  const scene = new THREE.Scene();
  const houses = makeHouses(scene, {});
  const plans = buildingsOf(map).map((building) => ({ building, recipe: recipeOf(building) }));
  const graphs = wallPlans(map, plans);
  for (const plan of plans) plan.graph = graphs.get(plan.building.id);
  houses.build(plans, kit);
  return { scene, houses, id: plans[0].building.id, plans, house: houses.list()[0] };
}

function run(houses, from, to, yaw = 0) {
  for (let t = from; t <= to; t += 50) houses.frame(t, yaw);
}

function scaleY(part) {
  let k = 1;
  for (let at = part; at; at = at.parent) k *= at.scale.y;
  return k;
}

const sunk = (part) => Math.abs(scaleY(part) - STUB / TALL) < 1e-9;
const clicked = (houses) =>
  houses
    .leaves()
    .map((box) => box.cell.join(","))
    .sort();

test("every wall is one thickness: each run's slab is THICK across, on the middle of its squares", () => {
  const { house } = built(twoRooms);
  assert.ok(house.walls.length >= 6);
  for (const wall of house.walls) {
    wall.mesh.geometry.computeBoundingBox();
    const { min, max } = wall.mesh.geometry.boundingBox;
    const across = Math.min(max.x - min.x, max.z - min.z);
    assert.ok(Math.abs(across - THICK) < 1e-6, `${across}`);
    assert.ok(
      Math.abs(((min.x + max.x) / 2) % 1) - 0.5 < 1e-6 || Math.abs(((min.z + max.z) / 2) % 1) - 0.5 < 1e-6,
    );
  }
});

test("the walls on the camera's side and the partition sink while the building is open; the far ones stand", () => {
  const { houses, house, id } = built(twoRooms);
  houses.setOpen(new Set([id]));
  run(houses, 0, 600, 0); // the camera to the south
  const south = house.walls.find((w) => w.out[1] > 0.9);
  const north = house.walls.find((w) => w.out[1] < -0.9);
  const partition = house.walls.find((w) => w.inner);
  assert.ok(south && north && partition);
  assert.ok(sunk(south.body));
  assert.equal(scaleY(north.body), 1);
  assert.ok(sunk(partition.body));
  houses.setOpen(new Set());
  run(houses, 650, 1300, 0);
  for (const wall of house.walls) assert.equal(scaleY(wall.body), 1);
});

test("a post sinks only with the last of the walls it joins", () => {
  const { houses, house, id } = built(twoRooms);
  houses.setOpen(new Set([id]));
  run(houses, 0, 600, 0);
  const both = (post) => post.walls.every((w) => w.sunk === 1);
  assert.ok(house.posts.some((post) => !both(post) && scaleY(post.mesh) === 1));
  for (const post of house.posts.filter(both)) assert.ok(sunk(post.mesh));
});

test("one shadow twin for the walls stays up while the building is open", () => {
  const { scene, houses, id } = built(twoRooms);
  const twins = [];
  scene.traverse((part) => part.isMesh && part.name === "shadow twin" && twins.push(part));
  assert.ok(twins.length > 0);
  houses.setOpen(new Set([id]));
  run(houses, 0, 1500);
  for (const twin of twins) {
    assert.equal(scaleY(twin), 1);
    assert.equal(twin.material.colorWrite, false);
  }
});

test("a door has leaves with thickness on hinges, and swings open", () => {
  const { scene, houses, house } = built(twoRooms);
  const door = house.doors.find((d) => d.cells.some(([x, y]) => x === 2 && y === 4));
  assert.ok(door);
  door.leaves[0].hinge.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(door.leaves[0].hinge);
  assert.ok(box.max.z - box.min.z > 0.04 || box.max.x - box.min.x > 0.04);
  houses.setDoors([{ cells: [[2, 4]], open: true }]);
  run(houses, 0, 100);
  const swung = [];
  scene.traverse((part) => Math.abs(Math.abs(part.rotation.y) - 1.75) < 1e-6 && swung.push(part));
  assert.equal(swung.length, 1);
});

test("a shut door shows a line of warm light round its leaf, a locked one a cooler dimmer one, a hidden none", () => {
  const { houses, house } = built(twoRooms);
  const door = house.doors.find((d) => d.cells.some(([x, y]) => x === 2 && y === 4));
  const shown = (state) => {
    houses.setDoors([{ cells: [[2, 4]], ...state }]);
    run(houses, 0, 100);
    return door.crack.visible ? door.crack.material.color.clone() : null;
  };
  const warm = shown({ open: false });
  assert.ok(warm && warm.r > warm.b);
  const cool = shown({ open: false, locked: true });
  assert.ok(cool && cool.b > cool.r && cool.r + cool.g + cool.b < warm.r + warm.g + warm.b);
  assert.equal(shown({ open: false, hidden: true }), null);
});

test("an open door has no card in its doorway: the line goes, the room shows", () => {
  const { houses, house } = built(twoRooms);
  const door = house.doors.find((d) => d.cells.some(([x, y]) => x === 2 && y === 4));
  houses.setDoors([{ cells: [[2, 4]], open: true }]);
  run(houses, 0, 600);
  assert.equal(door.crack.visible, false);
  assert.ok(houses.ajar().has(house.id));
});

test("under the pointer a shut door's line grows clearly brighter and its spill wider", () => {
  const { houses, house } = built(twoRooms);
  const door = house.doors.find((d) => d.cells.some(([x, y]) => x === 2 && y === 4));
  houses.setDoors([{ cells: [[2, 4]], open: false }]);
  run(houses, 0, 100);
  const before = door.crack.material.color.r;
  const wide = door.pool.scale.x;
  houses.point("2,4");
  run(houses, 150, 200);
  assert.ok(door.crack.material.color.r > before * 1.5);
  assert.ok(door.pool.scale.x > wide);
});

test("a door between two rooms can be clicked while its building is open, and not while the roof covers it", () => {
  const { houses, id } = built(twoRooms);
  assert.deepEqual(clicked(houses), ["2,4"]);
  houses.setOpen(new Set([id]));
  assert.deepEqual(clicked(houses), ["2,4", "4,3"]);
});

test("a window is a hole with a pane set back in it, and its painting on the outer face", () => {
  const { house } = built(twoRooms);
  const east = house.walls.find((w) => w.out[0] > 0.9 && !w.inner);
  const meshes = east.body.children.filter((part) => part.isMesh);
  assert.equal(meshes.length, 3); // the slab, the window's painting, its pane
});

// ---------------------------------------------------------------- Thimblewick under its roofs
const RECIPES = new URL("../../content/kit/recipes/", import.meta.url);
const recipeFile = (id) => JSON.parse(fs.readFileSync(new URL(`${id}.json`, RECIPES)));

// The height of a roof's top at x, z: the lowest of its triangles over that point (a roof of one layer has one).
function roofAt(made, x, z) {
  let low = Infinity;
  const p = made.positions;
  for (let i = 0; i < p.length; i += 9) {
    const [ax, ay, az, bx, by, bz, cx, cy, cz] = p.slice(i, i + 9);
    const area = (bx - ax) * (cz - az) - (cx - ax) * (bz - az);
    if (Math.abs(area) < 1e-12) continue;
    const u = ((x - ax) * (cz - az) - (cx - ax) * (z - az)) / area;
    const v = ((bx - ax) * (z - az) - (x - ax) * (bz - az)) / area;
    if (u < -1e-9 || v < -1e-9 || u + v > 1 + 1e-9) continue;
    low = Math.min(low, ay + u * (by - ay) + v * (cy - ay));
  }
  return low;
}

test("on Thimblewick no wall rises through a hip roof, and every wall meets its roof", () => {
  const map = JSON.parse(
    fs.readFileSync(new URL("../../content/worlds/dappled-downs/zones/thimblewick.json", import.meta.url)),
  );
  const { houses, plans } = built(map, (building) => recipeFile(building.recipe));
  const out = [];
  houses.list().forEach((house, i) => {
    const own = plans[i].recipe;
    if (!own.roof || !house.walls.length) return;
    const made = hipRoof(plans[i].building.cells, hipSpec(own)); // the stand-in kit has no gable
    for (const part of [...house.walls.map((w) => w.mesh), ...house.posts.map((p) => p.mesh)]) {
      const p = part.geometry.attributes.position;
      for (let k = 0; k < p.count; k++) {
        const [x, y, z] = [p.getX(k), p.getY(k), p.getZ(k)];
        const roof = house.cone ? house.cone.heightAt(x, z) : roofAt(made, x, z);
        if (y > roof + 0.001) out.push(`${house.id} ${x.toFixed(2)},${z.toFixed(2)} ${y.toFixed(2)}`);
      }
    }
  });
  assert.deepEqual([...new Set(out)].slice(0, 5), []);
});
