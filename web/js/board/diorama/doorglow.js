// The light at a door that invites the party in (open.js entranceCue says which doors, and how strongly). Behind a
// closed leaf stands the room's light: it shows only in the cracks round the leaf, a thin warm line, and a faint
// spill of it lies on the ground under the door. A locked door shows a cooler, dimmer line; a hidden one nothing.
// Under the pointer the line grows clearly brighter and the spill wider. An open door has no line: the room shows
// through it, and its light spills out on the ground. It reads as light in the scene, never as a sticker.
//
//   makePool(wide) -> mesh       the spill before a door `wide` squares across, lying in its door's frame (+z is
//                                outside). It tests depth and never writes it (ORDER.marks)
//   makeCrack(points, z) -> mesh the room's light behind a closed leaf: a flat shape of the doorway's outline
//                                ([[x, y]] round it), at z in the door's frame, looking out
//   makeFront(run) -> group      the spill before an open front of a building (open.js openSides), in world squares
//   showCue(door, cue, amount, hot)   door: {crack, back?, pool, angle, low?}: back is the line seen from the room,
//                                shown only while hot; low: its wall is sunk, no leaf stands; cue: "warm" | "cool" |
//                                null; amount: 0 to 1 (open.js cueGlow); hot: the pointer is on the door
//   showPool(pool, cue, amount, wider)   only the spill (an open front has no crack)

import * as THREE from "../../../vendor/three/three.module.js";
import { ORDER } from "../order.js";

const COLOUR = { warm: new THREE.Color(0xffb35c), cool: new THREE.Color(0x8fb2dc) };
const POOL_OUT = 0.55; // squares from the wall to the middle of the pool
export const POOL_DEEP = 1.6; // squares the pool reaches out from the door
const POOL_SPILL = 0.5; // squares the pool spreads past each post
const POOL_UP = 0.015; // just over the ground
const POOL_STRENGTH = 0.5; // a pool at full glow adds this much light to the ground
const SHUT_SPILL = 0.3; // under a shut door only a little of it spills out
const HOT = 2.2; // a door under the pointer shines this much more
const HOT_WIDE = 1.08; // and its spill a little further out, the same shape
const CRACK = 0.55; // the line round a shut leaf at full glow (1: the full colour)

const TURN = { south: 0, north: Math.PI, east: Math.PI / 2, west: -Math.PI / 2 }; // +z faces that side

const wedges = new Map(); // one painting of the spill per share of the opening, for the page
const WEDGE = 128;

// Light falling out of a doorway: as wide as the opening at the step (`opening`: its share of the pool's width),
// spreading and fading outwards, soft at its sides, with no rim.
function wedgeOf(opening) {
  const key = Math.round(opening * 20) / 20;
  if (wedges.has(key)) return wedges.get(key);
  const data = new Uint8Array(WEDGE * WEDGE * 4);
  for (let j = 0; j < WEDGE; j++) {
    const out = j / (WEDGE - 1); // 0 at the wall, 1 at the far end
    const half = (key + (1 - key) * Math.min(1, out * 1.2)) / 2;
    const fall = Math.pow(1 - out, 1.6) * Math.min(1, out * 14 + 0.35);
    const row = WEDGE - 1 - j; // the wall's row is the top of the texture (v = 1: the far side, -z)
    for (let i = 0; i < WEDGE; i++) {
      const side = Math.abs((i + 0.5) / WEDGE - 0.5) / Math.max(half, 0.01);
      const edge = 1 - Math.min(1, Math.max(0, (side - 0.55) / 0.45));
      const v = Math.round(255 * fall * edge * edge * (3 - 2 * edge)); // the light as colour: no banding
      data.set([v, v, v, 255], (row * WEDGE + i) * 4);
    }
  }
  const texture = new THREE.DataTexture(data, WEDGE, WEDGE);
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearFilter;
  texture.needsUpdate = true;
  wedges.set(key, texture);
  return texture;
}

export function makePool(wide) {
  const material = new THREE.MeshBasicMaterial({
    map: wedgeOf(wide / (wide + 2 * POOL_SPILL)),
    color: 0x000000,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending, // light adds to the ground: it brightens it and never darkens it
  });
  const shape = new THREE.PlaneGeometry(wide + 2 * POOL_SPILL, POOL_DEEP).rotateX(-Math.PI / 2);
  const pool = new THREE.Mesh(shape, material);
  pool.position.set(0, POOL_UP, POOL_OUT);
  pool.renderOrder = ORDER.marks;
  pool.visible = false;
  return pool;
}

// The middle of a run's outer edge, [x, z], in world squares.
function edgeMiddle({ side, x, y, length }) {
  if (side === "north") return [x + length / 2, y];
  if (side === "south") return [x + length / 2, y + 1];
  if (side === "west") return [x, y + length / 2];
  return [x + 1, y + length / 2];
}

export function makeFront(run) {
  const holder = new THREE.Group();
  const [x, z] = edgeMiddle(run);
  holder.position.set(x, 0, z);
  holder.rotation.y = TURN[run.side];
  holder.add(makePool(run.length - 2 * POOL_SPILL + 0.4)); // the front is wide already: spill a little only
  return holder;
}

export function makeCrack(points, z) {
  const shape = new THREE.Shape(points.map(([x, y]) => new THREE.Vector2(x, y)));
  const material = new THREE.MeshBasicMaterial({ color: 0x000000, toneMapped: false });
  const crack = new THREE.Mesh(new THREE.ShapeGeometry(shape), material);
  crack.position.z = z;
  crack.renderOrder = ORDER.scenery;
  crack.visible = false;
  return crack;
}

export function showPool(pool, cue, amount, wider = 1) {
  pool.visible = !!cue && amount > 0;
  pool.scale.x = wider;
  pool.scale.z = 0.75 + 0.25 * wider;
  if (pool.visible) pool.material.color.copy(COLOUR[cue]).multiplyScalar(POOL_STRENGTH * amount);
}

// One line round a shut leaf: `lit` says whether it shows; its strength `level` (the cue's amount, and more when hot).
function showLine(line, lit, cue, level) {
  line.visible = lit;
  if (lit) line.material.color.copy(COLOUR[cue]).multiplyScalar(Math.min(1.6, CRACK * level));
}

// hot: the pointer is on the door: its light answers, clearly stronger and wider
export function showCue(door, cue, amount, hot = false) {
  const more = hot ? HOT : 1;
  const shut = door.angle < 0.02; // a shut door spills a little only, drawn or not (a locked one: no pale wash)
  showPool(door.pool, cue, amount * more * (shut ? SHUT_SPILL : 1), hot ? HOT_WIDE : 1);
  const lit = shut && !door.low && !!cue && amount > 0; // on a sunk wall no leaf, no line round it
  showLine(door.crack, lit, cue, amount * more);
  if (door.back) showLine(door.back, lit && hot, cue, amount * more); // the room side answers the pointer only
}
