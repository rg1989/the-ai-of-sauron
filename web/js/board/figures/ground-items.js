// The things lying on the ground (the snapshot's `ground`): each is its skin's 3D prop lying on its square, a
// flat one as it is, a long one on its side, turned and set off the middle by its id, so a figure standing on
// the square does not hide it and two on one square do not overlap. A dropped prop becomes the ground item it
// fell as (adopt); a picked-up one leaves the ground for a hand (take).
//
//   makeGround(stage, catalog) -> ground     its things take the light of the room they lie in (stage.room)
//   ground.sync(state) -> Promise          lay the new ones, take away the ones gone
//   ground.restOf(design, cell, id) -> {position, quaternion, scale}   where an item lies on its square
//   ground.adopt(id, prop, design, held)   a prop that fell there is now that ground item
//   ground.take(id) -> {prop, design, held} | null    it leaves the ground (still in the scene)
//   ground.has(id), ground.ids(), ground.dispose()
//   ground.pick(ray) -> {id, item, point} | null    the thing a ray through the pointer finds (its model, or the
//                                          ground within PAD squares of its middle: a pie is small to point at)
//   ground.atCell([x, y]) -> {id, item, point} | null   a thing lying on that square
//   ground.setHover(id | null), ground.frame(dtMs)   the hover light on that thing (hover.js), eased each frame, and
//                                          a small warm lamp just over it that lights the ground round it (play-3
//                                          h20: a hovered pie showed no light that could be seen)

import * as THREE from "../../../vendor/three/three.module.js";
import { roomLit } from "../diorama/room-light.js";
import { GROUND, designOf, lyingTurn, skinOf } from "./designs.js";
import { easeGlow, litColour, litEmissive } from "./hover.js";
import { disposeProp, propOf } from "./props.js";
import { planGround } from "./sync-plan.js";

const LIFT = 0.015; // squares over the ground
const AWAY = 0.3; // squares off the middle of its square, so a figure standing there does not hide it
const PAD = 0.38; // squares round the middle of a thing lying there that still point at it
const LAMP = 0.9; // the hover lamp's strength, fully lit
const LAMP_REACH = 1.3; // squares
const LAMP_HIGH = 0.35; // squares over the thing
const box = new THREE.Box3();
const middle = new THREE.Vector3();
const floor = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
const onFloor = new THREE.Vector3();

function hashOf(id) {
  let h = 17;
  for (const c of String(id)) h = (h * 31 + c.charCodeAt(0)) % 10007;
  return h / 10007;
}

export function restOf(design, cell, id) {
  const h = hashOf(id);
  const length = design.length * GROUND;
  const [x, y, z] = lyingTurn(design.rest);
  const lie = new THREE.Quaternion().setFromEuler(new THREE.Euler(x, y, z));
  const yaw = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), h * Math.PI * 2);
  const quaternion = yaw.multiply(lie);
  const middle = new THREE.Vector3(0, 0.5, 0).applyQuaternion(quaternion).multiplyScalar(length);
  const side = hashOf(`${id}side`) * Math.PI * 2;
  const position = new THREE.Vector3(
    cell[0] + 0.5 + Math.cos(side) * AWAY - middle.x,
    LIFT,
    cell[1] + 0.5 + Math.sin(side) * AWAY - middle.z,
  );
  return { position, quaternion, scale: length };
}

function pickIn(items, ray) {
  let best = null;
  for (const [id, thing] of items) {
    const hit = ray.intersectObject(thing.prop, true)[0];
    if (hit && (!best || hit.distance < best.distance))
      best = { id, item: thing.held.item, point: hit.point, distance: hit.distance };
  }
  if (best || !ray.ray.intersectPlane(floor, onFloor)) return best;
  for (const [id, thing] of items) {
    box.setFromObject(thing.prop).getCenter(middle);
    const off = Math.hypot(middle.x - onFloor.x, middle.z - onFloor.z);
    if (off < PAD && (!best || off < best.off))
      best = { id, item: thing.held.item, point: onFloor.clone(), off };
  }
  return best;
}

function atCell(items, cell) {
  for (const [id, thing] of items) {
    box.setFromObject(thing.prop).getCenter(middle);
    if (Math.floor(middle.x) === cell[0] && Math.floor(middle.z) === cell[1])
      return { id, item: thing.held.item, point: middle.clone() };
  }
  return null;
}

function light(thing, glow) {
  thing.glow = glow;
  thing.prop.traverse((part) => {
    if (!part.isMesh || !part.userData.colour) return;
    const lit = litColour(part.userData.colour, glow);
    part.material.color.setRGB(lit.r, lit.g, lit.b);
    if (part.material.emissive) part.material.emissive.setRGB(...litEmissive(glow));
  });
}

// One warm lamp, made once (no shader is built on a hover), moved over the thing under the pointer.
function hoverLamp(scene) {
  const lamp = new THREE.PointLight(0xffd9a0, 0, LAMP_REACH, 1.5);
  scene.add(lamp);
  return lamp;
}

function lampOver(lamp, thing, glow) {
  box.setFromObject(thing.prop).getCenter(middle);
  lamp.position.set(middle.x, middle.y + LAMP_HIGH, middle.z);
  lamp.intensity = Math.max(lamp.intensity, LAMP * glow);
}

function laid(prop, rest, room) {
  prop.position.copy(rest.position);
  prop.quaternion.copy(rest.quaternion);
  prop.scale.setScalar(rest.scale);
  if (room) prop.traverse((part) => part.isMesh && roomLit(part.material, room));
}

export function makeGround(stage, catalog) {
  const scene = stage.scene;
  const items = new Map(); // id -> {prop, design, held}
  const laying = new Set(); // ids whose prop is loading

  async function lay(g) {
    laying.add(g.id);
    const held = { item: g.item, skin: g.skin };
    const design = designOf(skinOf(held, catalog));
    const prop = await propOf(design);
    if (!laying.delete(g.id) || items.has(g.id)) return disposeProp(prop); // it went again, or a drop got there first
    laid(prop, restOf(design, g.cell, g.id), stage.room);
    scene.add(prop);
    items.set(g.id, { prop, design, held });
  }

  function forget(id) {
    laying.delete(id);
    const thing = items.get(id);
    items.delete(id);
    disposeProp(thing?.prop);
  }

  function sync(state) {
    const plan = planGround(new Set([...items.keys(), ...laying]), state);
    plan.gone.forEach(forget);
    return Promise.all(plan.add.map(lay));
  }

  let hovered = null;
  const lamp = hoverLamp(scene);
  function frame(dtMs) {
    lamp.intensity = 0;
    for (const [id, thing] of items) {
      const glow = easeGlow(thing.glow || 0, id === hovered ? 1 : 0, dtMs);
      if (glow !== (thing.glow || 0)) light(thing, glow);
      if (glow > 0) lampOver(lamp, thing, glow);
    }
  }

  function take(id) {
    const thing = items.get(id);
    items.delete(id);
    if (thing?.glow) light(thing, 0); // a thing picked up leaves its hover light on the ground
    return thing || null;
  }

  return {
    sync,
    restOf,
    adopt: (id, prop, design, held) => items.set(id, { prop, design, held }),
    take,
    has: (id) => items.has(id),
    ids: () => [...items.keys()],
    pick: (ray) => pickIn(items, ray),
    atCell: (cell) => atCell(items, cell),
    frame,
    setHover: (id) => (hovered = id || null),
    dispose: () => {
      [...items.keys()].forEach(forget);
      lamp.removeFromParent();
    },
  };
}
