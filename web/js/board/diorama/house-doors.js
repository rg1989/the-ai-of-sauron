// The doors of a house: a hole through the thick wall (house-walls.js), a wooden frame lining it, 1 leaf that swings
// whole (2 only for a door of 2 squares whose recipe says "doubleDoor": a painting of one door is never sawn in half)
// with thickness on hinges in it, set back near the outer face. Behind a closed leaf stands the
// light of the room: it shows only in the cracks round the leaf (doorglow.js), and a faint spill lies on the ground
// under it; a second line behind the leaf looks into the room, for a door seen from inside. An open door shows the
// room itself through the doorway: no card stands in it. While its wall is sunk only a stub of its frame and its
// sill stand (door-stub.js).
//
//   doorHole(opening, run, recipe, kit, look) -> hole      the hole a door needs in its run (slab-shape.js)
//   addDoor(house, {frame, out, hole, opening, tall}, recipe, kit, look)   adds a door to house.doors; the recipe's
//     "doorTint" ("#rrggbb") multiplies its painting on both faces of the leaf (this house's own materials)
//   squaresOf(door) -> [[x, y]]                           the squares of its leaves
//   sameSquare(a, b)

import * as THREE from "../../../vendor/three/three.module.js";
import { POOL_DEEP, makeCrack, makePool } from "./doorglow.js";
import { makeStub } from "./door-stub.js";
import { doorWoods } from "./door-wood.js";
import { solid } from "./house-parts.js";
import { cropped } from "./paint.js";
import { archSpots, holeAt } from "./slab-shape.js";
import { THICK } from "./wall-graph.js";

const DOOR_FILL = 0.9; // a door's hole is this much of its squares across
const FRAME = 0.045; // the frame's width, inside the hole
const PROUD = 0.015; // how far the frame stands out of the wall's faces
const GAP = 0.028; // the crack between the frame and the leaf
const LEAF = 0.055; // a leaf's thickness
const SET_BACK = 0.07; // a leaf hangs this far in from the outer face
const ROUND = new Set(["door-round", "door-red"]); // painted with a round head
const STEPS = 32; // segments of a round head (as the wall's hole, slab-shape.js)
const DOOR_HIGH = 1.7; // squares a door's opening stands at least, where its wall is tall enough
const STEP = { deep: 0.22, high: 0.07, more: 0.12 }; // the stone step at the threshold
// The planks of each door painting: its painted frame and step are left out, the 3D frame and step stand there.
const LEAVES = {
  "door-round": [0.17, 0.09, 0.87, 0.89],
  "door-red": [0.25, 0.14, 0.76, 0.88],
  "door-shop": [0.17, 0.16, 0.83, 0.91],
};

export const sameSquare = (a, b) => a[0] === b[0] && a[1] === b[1];
export const squaresOf = (door) => [...door.cells, ...(door.depth || [])];

export function doorHole(opening, run, recipe, kit, look) {
  const piece = kit.piece(recipe.door);
  const wide = opening.wide * run.step * DOOR_FILL;
  const [x0, y0, x1, y1] = LEAVES[recipe.door] || [0, 0, 1, 1];
  const painted = ((wide - 2 * (FRAME + GAP)) * piece.px[1] * (y1 - y0)) / (piece.px[0] * (x1 - x0));
  const top = Math.min(look.tall - 0.18, Math.max(DOOR_HIGH, painted + FRAME + GAP));
  return { at: opening.at, wide, bottom: 0, top, head: ROUND.has(recipe.door) ? "arch" : "flat" };
}

// A hole in the door's own frame (x across, centred), shrunk by `inset` all round: a round head keeps its middle.
const shrunk = (hole, inset) => ({ ...hole, at: 0, wide: hole.wide - 2 * inset, top: hole.top - inset });
const headAt = (hole, x) => holeAt(hole, Math.max(-hole.wide / 2, Math.min(hole.wide / 2, x)))[1];

// The outline of a hole shrunk by `inset`, from the bottom of its left side up, over its head, down its right side.
function outline(hole, inset) {
  const inner = shrunk(hole, inset);
  const half = inner.wide / 2;
  const xs = hole.head === "arch" ? archSpots(-half, half, STEPS) : [-half, half];
  return [[-half, 0], ...xs.map((x) => [x, headAt(inner, x)]), [half, 0]];
}

// The frame: along each edge of the hole a face looking into the doorway, and a rim at each face of the wall.
function frameShape(hole) {
  const outer = outline(hole, 0);
  const inner = outline(hole, FRAME);
  const d = THICK / 2 + PROUD;
  const positions = [];
  const quad = (a, b, c, e) => positions.push(...a, ...b, ...c, ...a, ...c, ...e);
  for (let i = 0; i + 1 < outer.length; i++) {
    const [a, b] = [inner[i], inner[i + 1]];
    const [p, q] = [outer[i], outer[i + 1]];
    quad([a[0], a[1], d], [b[0], b[1], d], [b[0], b[1], -d], [a[0], a[1], -d]); // the lining
    quad([p[0], p[1], d], [q[0], q[1], d], [b[0], b[1], d], [a[0], a[1], d]); // the outer rim
    quad([a[0], a[1], -d], [b[0], b[1], -d], [q[0], q[1], -d], [p[0], p[1], -d]); // the inner rim
  }
  const shape = new THREE.BufferGeometry();
  shape.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  shape.computeVertexNormals();
  return shape;
}

// The outline of one leaf, from x0 to x1 in the door's frame, as a flat shape in its hinge's frame: x from 0 at the
// hinge (x0, or x1 for a right leaf) across the leaf, y up.
function leafOutline(hole, x0, x1, right) {
  const inner = shrunk(hole, FRAME + GAP);
  const at = (x) => (right ? x1 - x : x - x0);
  const shape = new THREE.Shape();
  shape.moveTo(at(x0), 0);
  shape.lineTo(at(x1), 0);
  const half = inner.wide / 2;
  const xs = hole.head === "arch" ? archSpots(-half, half, STEPS).filter((x) => x > x0 && x < x1) : [];
  for (const x of [x1, ...xs.reverse(), x0]) shape.lineTo(at(x), headAt(inner, x));
  shape.closePath();
  return shape;
}

// The two painted faces of a leaf: its part of the door's painting (each leaf of two its own half), the back one
// turned round: it looks into the room, in the door's own material (door-wood.js), so it takes the door's light.
function leafFaces(hinge, materials, { width, high, i, count, right }) {
  for (const side of [1, -1]) {
    const face = new THREE.PlaneGeometry(width, high).translate(width / 2, high / 2, 0);
    const uv = face.attributes.uv;
    for (let k = 0; k < uv.count; k++) uv.setX(k, (i + uv.getX(k)) / count);
    const mesh = solid(new THREE.Mesh(face, side > 0 ? materials.door : materials.room));
    mesh.position.set(right ? -width : 0, 0, (side * LEAF) / 2);
    if (side < 0) {
      mesh.rotation.y = Math.PI;
      mesh.position.x += width;
    }
    hinge.add(mesh);
  }
}

// One leaf on its hinge: its edge a block of dark wood, its two faces the painting.
function makeLeaf(materials, hole, i, count) {
  const inner = hole.wide / 2 - FRAME - GAP;
  const width = (2 * inner) / count;
  const x0 = -inner + width * i;
  const right = count === 2 && i === 1;
  const hinge = new THREE.Group();
  hinge.position.set(right ? inner : -inner, 0, THICK / 2 - SET_BACK);
  const depth = LEAF - 0.006;
  const edge = new THREE.ExtrudeGeometry(leafOutline(hole, x0, x0 + width, right), {
    depth,
    bevelEnabled: false,
    curveSegments: 4,
  }).translate(0, 0, -depth / 2);
  const block = solid(new THREE.Mesh(edge, materials.edge));
  if (right) block.scale.x = -1;
  hinge.add(block);
  leafFaces(hinge, materials, { width, high: hole.top - FRAME - GAP, i, count, right });
  return { hinge, way: right ? 1 : -1 }; // the turn that swings it outward
}

// The stone step at the threshold, outside the leaf, a little wider than the door.
function stepOf(hole, kit, look) {
  const stone = look.lambert({ map: kit.texture("wall-stone"), color: 0xbab2a8 });
  const shape = new THREE.BoxGeometry(hole.wide + STEP.more, STEP.high, STEP.deep);
  const uv = shape.attributes.uv;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 0.5, uv.getY(i) * 0.12);
  const step = solid(new THREE.Mesh(shape, stone));
  step.position.set(0, STEP.high / 2, THICK / 2 + STEP.deep / 2 - 0.02);
  return step;
}

export function addDoor(house, { frame, out, hole, opening }, recipe, kit, look) {
  const crop = LEAVES[recipe.door] || null;
  const painting = kit.texture(recipe.door);
  const tint = recipe.doorTint || "#ffffff";
  const map = crop ? cropped(painting, crop) : painting;
  house.doorMaterial ??= look.lambert({ map, alphaTest: 0.5, color: tint });
  const own = doorWoods(look, kit, house.doorMaterial.map); // its own: its light shows on no other door
  own.room.color.multiply(new THREE.Color(tint));
  const materials = { door: house.doorMaterial, room: own.room, edge: own.wood };
  const holder = new THREE.Group();
  holder.position.set(frame.x + frame.along[0] * hole.at, 0, frame.z + frame.along[1] * hole.at);
  holder.rotation.y = Math.atan2(out[0], out[1]); // +z looks out of the building
  const frameMesh = solid(new THREE.Mesh(frameShape(hole), own.wood));
  holder.add(frameMesh);
  const count = opening.wide >= 2 && recipe.doubleDoor ? 2 : 1; // a door painting is one door: one leaf, whole
  const leaves = Array.from({ length: count }, (_, i) => makeLeaf(materials, hole, i, count));
  for (const leaf of leaves) holder.add(leaf.hinge);
  const crack = makeCrack(outline(hole, FRAME), THICK / 2 - SET_BACK - LEAF / 2 - 0.01);
  const back = makeCrack(outline(hole, FRAME), THICK / 2 - SET_BACK + LEAF / 2 + 0.01); // seen from the room
  back.rotation.y = Math.PI; // it looks into the room (the outline is the same both ways round)
  const pool = makePool(hole.wide);
  pool.position.z = THICK / 2 + POOL_DEEP / 2; // the spill starts at the wall's outer face
  const stub = makeStub(hole, own.wood, own.sill);
  holder.add(crack, back, pool, stub);
  const step = kit.has("wall-stone") ? stepOf(hole, kit, look) : null;
  if (step) holder.add(step);
  house.materials.push(pool.material, crack.material, back.material);
  house.group.add(holder);
  house.doors.push({
    cells: opening.cells, // the squares its leaves stand on
    depth: [],
    tall: hole.top,
    wide: hole.wide,
    leaves,
    holder,
    frame: frameMesh,
    lit: own, // the materials that take its light under the pointer (door-hover.js lightDoor)
    stub, // what stands of it while its wall is sunk (door-stub.js)
    step, // the stone step before it, or null
    crack,
    back, // the line round the leaf seen from the room
    pool,
    middle: [holder.position.x, holder.position.z],
    out, // a step out of the building
    hot: 0, // how far the pointer's light has come up (door-hover.js)
    cue: null, // the tone of its light now: "warm" | "cool" | null
    angle: 0,
    target: 0,
    knockAt: -Infinity,
    fresh: true,
    hidden: false,
    locked: false,
    known: false, // the board told its state (no light shows before it, so a hidden door never flashes)
    low: false, // its wall is sunk
    inner: false, // it stands between two rooms: it shows while the room shows, and invites nobody from outside
  });
}
