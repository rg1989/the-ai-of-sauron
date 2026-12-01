// The buildings of a diorama (ported from the old houses.js; one building is house.js, its parts house-*.js).
// A building opens while a hero stands inside it (open.js): its roof rises and fades and its walls on the camera's
// side sink. The fog of war is gone: every building shows.
//
//   makeHouses(scene, room) -> houses
//   build(plans, kit)  plans: [{building, recipe, graph}] (graph: wall-plan.js wallPlans)
//   clear()
//   setOpen(ids)             the ids of the open buildings
//   cutBy(cuts)              cuts(box, was) -> bool (cut-view.js): the buildings a close camera takes away
//   cutIds()                 Set of the ids of the buildings taken away now
//   setDoors(states)         [{cells, open, locked, hidden}]: the first state of a door shows at once, a later swings
//   knock(cells, t)          the door on one of these squares shakes
//   lamps(amount)            0 to 1: how much the windows glow (and the doors that invite)
//   frame(t, yaw)
//   boxes()                  [{id, x0, x1, z0, z1, top, has, open, roofed}] for the shade behind buildings
//   columns()                [{x0, x1, z0, z1, top, cell, id}] one box per square of every closed roofed building and
//                            its chimney, for the pointer
//   leaves()                 [{x0, x1, z0, z1, top, cell, id, squares}] one box per square of every door that shows;
//                            squares: all the door's squares (a door two squares wide and two deep has 4)
//   point(cell)              "x,y" of the door under the pointer, or "": it shines stronger
//   doorState([x, y])        {open, locked, hidden} of the door on that square, or null
//   daylight()               [{id, x, z, open}] where the day falls in through each open outer door
//   doorLights()             [{id, x, z, inside, level, tone}] the lamps of the door under the pointer (door-hover.js)
//   ajar()                   Set of the ids of the buildings with a door standing open: their rooms show, lit

import * as THREE from "../../../vendor/three/three.module.js";
import { hoverLights } from "./door-hover.js";
import { foggedMaterial } from "./fog.js";
import { sameSquare, squaresOf } from "./house-doors.js";
import { eased, moveHouse, shows } from "./house-motion.js";
import { chimneyBox, makeHouse } from "./house.js";

const INWARD = { south: [0, -1], north: [0, 1], east: [-1, 0], west: [1, 0] }; // a step into the room
const box = (x, y, top, id) => ({ x0: x, x1: x + 1, z0: y, z1: y + 1, top, cell: [x, y], id });

function columnsOf(house) {
  if (!house.roof || house.open || house.cut) return [];
  const out = house.building.cells.map(([x, y]) => box(x, y, house.heights.get(`${x},${y}`), house.id));
  if (house.chimney) out.push({ ...chimneyBox(house.chimney), id: house.id });
  return out;
}

// A door's depth has no leaf: a box there would take the clicks meant for the room squares in front of it.
function leavesOf(house) {
  const out = [];
  for (const door of house.doors) {
    if ((door.hidden && door.angle === 0) || !shows(house, door)) continue;
    for (const [x, y] of door.cells)
      out.push({ ...box(x, y, door.tall, house.id), squares: squaresOf(door) });
  }
  return out;
}

function daylightOf(house) {
  const out = [];
  for (const door of house.doors) {
    if (door.inner || door.hidden || !door.side || door.angle <= 0) continue;
    const [ix, iz] = INWARD[door.side];
    const x = door.cells.reduce((sum, [cx]) => sum + cx + 0.5, 0) / door.cells.length + ix;
    const z = door.cells.reduce((sum, [, cy]) => sum + cy + 0.5, 0) / door.cells.length + iz;
    out.push({ id: house.id, x, z, open: eased(door.angle) });
  }
  return out;
}

function boxOf(house) {
  const { x0, x1, y0, y1 } = house.building.box;
  return {
    id: house.id,
    x0,
    x1,
    z0: y0,
    z1: y1,
    top: house.top,
    has: house.building.has,
    open: house.open,
    roofed: !!house.roof,
  };
}

function stand(door, state) {
  door.target = state.open ? 1 : 0;
  door.hidden = !!state.hidden;
  door.locked = !!state.locked;
  door.known = true;
  if (door.fresh) door.angle = door.target;
  door.fresh = false;
}

// A door's light (its crack and the pool before it) is light in the scene: it is dark in the fog too.
function fogLights(group, room) {
  const done = new Set();
  group.traverse((part) => {
    const material = part.isMesh ? part.material : null;
    if (!material?.isMeshBasicMaterial || !material.colorWrite || done.has(material)) return;
    if (material.customProgramCacheKey().includes("fogged")) return;
    done.add(material);
    foggedMaterial(material, room);
  });
}

// A wall's shapes for each set of its hidden doors (house-walls.js cutWall), drawn now or not.
function freeCut(cut) {
  cut.standing.dispose();
  cut.sunk?.dispose();
}

function dropHouse(root, house) {
  root.remove(house.group);
  house.group.traverse((part) => part.geometry?.dispose());
  for (const wall of house.walls) {
    for (const cut of wall.cuts?.values() || []) freeCut(cut);
  }
  house.materials.forEach((material) => material.dispose());
}

// A close camera takes away a roofed building that stands between it and its look point (cutaway.js): its roof
// lifts off and its walls sink, as an open one's do; its room stays unlit.
function cutHouses(built, cuts) {
  for (const house of built) house.cut = !!house.roof && !house.open && cuts(boxOf(house), house.cut);
}

// The windows glow as much as the hour's lamps are lit (0 to 1).
const glowWindows = (house, k) => house.windowMaterial?.emissive.setRGB(0.95 * k, 0.7 * k, 0.32 * k);

const idsOf = (houses) => new Set(houses.map((house) => house.id));

export function makeHouses(scene, room) {
  const root = new THREE.Group();
  scene.add(root);
  let built = [];
  let last = 0;
  let hot = "";
  let night = 0;
  const still = !!globalThis.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

  function clear() {
    built.forEach((house) => dropHouse(root, house));
    built = [];
  }

  function build(plans, kit) {
    clear();
    for (const { building, recipe, graph } of plans) {
      const house = makeHouse(building, recipe, kit, room, graph);
      fogLights(house.group, room);
      root.add(house.group);
      built.push(house);
    }
  }

  // Every door with a square among these.
  const doorsOn = (cells) =>
    built.flatMap((house) =>
      house.doors.filter((door) => squaresOf(door).some((c) => cells.some((other) => sameSquare(c, other)))),
    );

  function lamps(amount) {
    night = amount;
    built.forEach((house) => glowWindows(house, amount));
  }

  function frame(t, yaw) {
    const dt = Math.min(100, t - last);
    last = t;
    for (const house of built) moveHouse(house, { dt, t, yaw, hot, night, still });
  }

  return {
    build,
    clear,
    cutBy: (cuts) => cutHouses(built, cuts),
    cutIds: () => idsOf(built.filter((house) => house.cut)),
    setOpen: (ids) => built.forEach((house) => (house.open = ids.has(house.id))),
    setDoors: (states) =>
      states.forEach((state) => doorsOn(state.cells).forEach((door) => stand(door, state))),
    knock: (cells, t) => doorsOn(cells).forEach((door) => (door.knockAt = t)),
    lamps,
    frame,
    boxes: () => built.map(boxOf),
    columns: () => built.flatMap(columnsOf),
    leaves: () => built.flatMap(leavesOf),
    point: (cell) => (hot = cell || ""),
    doorState: (cell) => {
      const [door] = doorsOn([cell]);
      return door ? { open: door.target === 1, locked: door.locked, hidden: door.hidden } : null;
    },
    daylight: () => built.flatMap(daylightOf),
    doorLights: () => built.flatMap((house) => house.doors.flatMap((door) => hoverLights(house, door))),
    ajar: () => idsOf(built.filter((house) => house.doors.some((door) => door.angle > 0))),
    list: () => built,
    // how far a building's wall (its run in the wall graph) is sunk, 0 to 1
    wallSunk: (id, run) => built.find((house) => house.id === id)?.walls[run]?.sunk ?? 0,
  };
}
