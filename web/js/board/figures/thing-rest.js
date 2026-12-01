// What a thing that flew does once it is there (docs/weapons.md section 4): an arrow that hit stays in the target
// for about a second and fades; one that missed stands in the ground and fades. A thrown weapon that hit falls at
// the target's feet; one that missed lies (a javelin stands) in the ground past it; either waits there for the
// thrower's drop cue, which puts the real weapon in its place (cue-thrown.js), and fades if none comes. A pie that
// hit is gone in its splat; one that missed lies a moment and fades.
//
//   afterFlight(vfx, o, end)    o: launch's (shot-flight.js); end: {outcome, at, heading, t, body}: an arrow
//                               that hit rides the target's nearest bone of its trunk (it folds with the body's
//                               own flinch), or its stand when it has no bones
//   takeLanded(vfx, by) -> thing | null    the thrown thing of that thrower lying there now (it leaves the
//                                          board's effects: the taker owns it)

import * as THREE from "../../../vendor/three/three.module.js";
import { dropAt } from "./motion.js";
import { disposeThing, fadeThing } from "./flying-things.js";

const STAY = 1000; // ms an arrow stays where it struck
const FADE = 300;
const WAIT = 6000; // ms a thrown weapon waits on the ground for its drop cue
const FALL = 380; // ms a thrown weapon that hit falls to the target's feet
const landed = new WeakMap(); // vfx -> Map(thrower id -> rest)
const look = new THREE.Object3D();
const TRUNK = /spine|chest|neck|hip|pelvis|torso/i;
const point = new THREE.Vector3();
const bonePoint = new THREE.Vector3();

// The bone of the trunk nearest the point the arrow struck; the stand of a figure with none.
function anchorOf(body, at) {
  point.set(...at);
  let best = null;
  let far = Infinity;
  body.copy?.root?.traverse((o) => {
    if (!o.isBone || !TRUNK.test(o.name)) return;
    const d = o.getWorldPosition(bonePoint).distanceTo(point);
    if (d < far) [best, far] = [o, d];
  });
  return best || body.stand;
}

function landedOf(vfx) {
  if (!landed.has(vfx)) landed.set(vfx, new Map());
  return landed.get(vfx);
}

export function takeLanded(vfx, by) {
  const map = landedOf(vfx);
  const rest = map.get(by);
  if (!rest) return null;
  map.delete(by);
  rest.taken = true;
  return rest.thing;
}

// It stays `stay` ms, then fades and is gone (unless a drop cue took it first).
function linger(vfx, thing, stay, rest = {}) {
  let t0 = null;
  vfx.add({
    step(t) {
      if (rest.taken) return false;
      if (t0 === null) t0 = t;
      const a = t - t0 - stay;
      if (a > FADE) return false;
      fadeThing(thing, a > 0 ? 1 - a / FADE : 1);
      return true;
    },
    end() {
      if (!rest.taken) disposeThing(thing);
    },
  });
}

// Lying along its flight on the ground (its flat side down).
function lyingTurn(at, heading) {
  look.position.set(at[0], 0, at[2]);
  look.lookAt(at[0] + heading[0], 0, at[2] + heading[2]);
  return look.quaternion.clone();
}

// A thrown weapon that hit drops from the target's chest to its feet, turning to lie down.
function fallToFeet(vfx, thing, end, rest) {
  const from = thing.position.clone();
  const turn = thing.quaternion.clone();
  const to = new THREE.Vector3(end.at[0] - end.heading[0] * 0.04, 0.05, end.at[2] - end.heading[2] * 0.04);
  const lie = lyingTurn(end.at, end.heading);
  let t0 = null;
  vfx.add({
    step(t) {
      if (rest.taken) return false;
      if (t0 === null) t0 = t;
      const f = Math.min(1, (t - t0) / FALL);
      thing.position.lerpVectors(from, to, f);
      thing.position.y = from.y + (to.y - from.y) * dropAt(f);
      thing.quaternion.slerpQuaternions(turn, lie, Math.min(1, f * 1.3));
      return f < 1;
    },
    end() {
      if (!rest.taken) linger(vfx, thing, WAIT, rest);
    },
  });
}

function rested(vfx, o, end) {
  const rest = { thing: o.thing, taken: false };
  landedOf(vfx).set(o.by, rest);
  if (end.outcome === "hit") return fallToFeet(vfx, o.thing, end, rest);
  if (o.spin !== "point") o.thing.quaternion.copy(lyingTurn(end.at, end.heading));
  o.thing.position.y = o.spin === "point" ? end.at[1] : 0.05;
  linger(vfx, o.thing, WAIT, rest);
}

export function afterFlight(vfx, o, end) {
  if (o.kind === "pie") {
    if (end.outcome === "hit") return disposeThing(o.thing);
    o.thing.position.y = 0.04;
    return linger(vfx, o.thing, 700);
  }
  if (o.kind === "copy") return rested(vfx, o, end);
  if (end.outcome === "hit" && end.body) {
    const n = Math.hypot(...end.heading) || 1;
    o.thing.position.addScaledVector(new THREE.Vector3(...end.heading), 0.08 / n); // the tip goes in
    anchorOf(end.body, end.at).attach(o.thing);
  }
  linger(vfx, o.thing, STAY);
}
