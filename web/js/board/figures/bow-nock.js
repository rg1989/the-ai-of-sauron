// A drawn bow (docs/weapons.md section 3): it turns its string toward the archer, so it lies along the line of
// fire with its belly to the target (it rests flat to the front, like a shield), and an arrow sits on the string
// from the draw to the release, from the string hand through the bow. With no string hand near the line (a static
// figure, or a hand the rig leaves low) the arrow lies from the bow back toward the archer, aimed at the target.
//
//   yawOfBow(entry, slot) -> radians    the turn about the up axis for that bow in that hand (grip-plan.js)
//   nock(f, w, ms)                      every frame of a move, after the weapon is placed: the arrow on the string
//   unnock(f)                           the arrow leaves (the release, the end of the move, the figure goes)

import * as THREE from "../../../vendor/three/three.module.js";
import { propAt, restTurn } from "./attach.js";
import { arrowThing, disposeThing } from "./flying-things.js";
import { bowYaw } from "./grip-plan.js";
import { blowOf } from "./weapon-moves.js";

const NOCK_FROM = 160; // ms into the draw the arrow is on the string
const NEAR = 0.06; // of the prop's length: a vertex this close to the grip is the bow's handle
const ENDS = 0.15; // of its length from either end: the limbs' tips
const SAMPLES = 4000;
const v = new THREE.Vector3();
const bow = new THREE.Vector3();
const hand = new THREE.Vector3();
const ahead = new THREE.Vector3();

// The way from the handle to the limbs' tips (the string's side), in the holder's space (+Y along the bow).
function depthOf(prop, holder, grip) {
  holder.updateWorldMatrix(true, true);
  const back = holder.matrixWorld.clone().invert();
  const sums = { handle: [0, 0, 0], ends: [0, 0, 0] };
  prop.traverse((part) => {
    const pos = part.isMesh ? part.geometry.attributes.position : null;
    if (!pos) return;
    const m = back.clone().multiply(part.matrixWorld);
    const step = Math.max(1, Math.floor(pos.count / SAMPLES));
    for (let i = 0; i < pos.count; i += step) {
      v.fromBufferAttribute(pos, i).applyMatrix4(m);
      const y = v.y + grip; // 0 at the bow's lower end, 1 at its upper end
      const sum = Math.abs(v.y) < NEAR ? sums.handle : y < ENDS || y > 1 - ENDS ? sums.ends : null;
      if (sum) [sum[0], sum[1], sum[2]] = [sum[0] + v.x, sum[1] + v.z, sum[2] + 1];
    }
  });
  const mean = (s) => (s[2] ? [s[0] / s[2], s[1] / s[2]] : [0, 0]);
  const [hx, hz] = mean(sums.handle);
  const [ex, ez] = mean(sums.ends);
  return new THREE.Vector3(ex - hx, 0, ez - hz);
}

export function yawOfBow(entry, slot) {
  if (entry.design.rest !== "up") return 0;
  const depth = depthOf(entry.prop, entry.holder, entry.design.grip).applyQuaternion(restTurn("up", slot));
  return bowYaw(depth.toArray());
}

export function unnock(f) {
  if (!f.nocked) return;
  disposeThing(f.nocked);
  f.nocked = null;
}

// The string hand: the other hand's bone, when it is near the bow's height and within an arrow of it.
function stringHand(f, slot, long) {
  const grip = f.template.grips?.[slot === "left" ? "right" : "left"];
  const bone = grip ? f.body.copy.root.getObjectByName(grip.name) : null;
  if (!bone) return null;
  bone.getWorldPosition(hand);
  const near = hand.distanceTo(bow);
  return near > 0.05 && near < long * 1.1 && Math.abs(hand.y - bow.y) < 0.12 * f.template.h ? hand : null;
}

// The way the arrow points: from the string hand through the bow, else from the bow to the target.
function wayOf(f, w, long) {
  const from = stringHand(f, w.slot, long);
  if (from) return bow.clone().sub(from).normalize();
  if (w.aim) return new THREE.Vector3(...w.aim.target).sub(bow).normalize();
  return f.body.turn.getWorldDirection(ahead);
}

export function nock(f, w, ms) {
  const entry = propAt(f.body, w.slot);
  const drawn = w.name === "draw" && ms >= NOCK_FROM && ms < blowOf("draw") && !f.motion.down;
  if (!drawn || !entry || !entry.holder.visible) return unnock(f);
  if (!f.nocked) {
    f.nocked = arrowThing(f.template.h);
    f.body.stand.parent.add(f.nocked);
  }
  entry.holder.getWorldPosition(bow);
  const long = Math.max(0.42, 0.5 * f.template.h);
  const dir = wayOf(f, w, long).clone();
  const middle = bow.clone().addScaledVector(dir, 0.12 * long - long / 2); // its point just past the bow
  f.nocked.position.copy(middle);
  f.nocked.lookAt(middle.add(dir));
}
