// Ported from the old board3d/slump.js. A rigged model with no fall clip slumps when down instead of tipping
// over in one piece (body-clips.js): its legs splay out, its body sinks toward the ground, its other limbs
// hang and its neck and head droop; it gets up the same way back. The bones are found by name: limb, leg,
// thigh, arm or wing for the limbs (a limb whose lowest bone is near the ground is a leg), neck or head for
// the head. With no leg found it has no slump, and tips over. The wings of a flier are found the same way
// (wing bones, or else the upper arms a biped rig weights them to), and so is the head a rigged model with no
// hit clip jerks back when it flinches.
//
//   makeSlump(root) -> slump | null     root: the model's copy, unturned and unmoved, at its rest pose
//   slumpTo(slump, part)                after the clips of the frame; part 0 standing to 1 slumped
//   makeFlinch(root) -> flinch | null   its neck and head
//   flinchTo(flinch, part)              after the clips of the frame; part 0 to 1 jerks the head back
//   makeWings(root) -> wings | null
//   flapTo(wings, angle)                after the clips of the frame; radians, + up
//   restBones(set)                      a slump's or wings' bones back to the rest pose, before the clips of
//                                       the frame
//   slump.sink                          how far it sinks when slumped, in the model's own units

import * as THREE from "../../../vendor/three/three.module.js";

const LIMB = /limb|leg|thigh|arm|wing/i;
const HEAD = /neck|head/i;
const WING = /wing/i;
const UPPER_ARM = /upper_?arm/i;
const SPLAY = (50 * Math.PI) / 180; // a leg turns out from the body
const HANG = 0.5; // of the way an other limb turns toward hanging straight down
const DROOP = (50 * Math.PI) / 180; // the neck and head together nod forward
const JERK = (30 * Math.PI) / 180; // the neck and head together jerk back in a flinch
const LOW = 0.25; // of the model's height: a limb that reaches lower is a leg
const SINK_MOST = 0.7; // of the lowest hip's height

const DOWN = new THREE.Vector3(0, -1, 0);
const FORWARD = new THREE.Vector3(0, 0, 1); // a template faces south, +Z (models.js)

const at = (bone) => bone.getWorldPosition(new THREE.Vector3());

function bonesOf(root) {
  root.updateMatrixWorld(true);
  const bones = [];
  root.traverse((part) => part.isBone && bones.push(part));
  return bones;
}

// A turn about a world axis, kept in the bone's parent frame: premultiplied onto the bone's own turn, it
// turns the bone and all below it about that axis.
function turnOf(bone, axis, angle) {
  const into = bone.parent.getWorldQuaternion(new THREE.Quaternion()).invert();
  return { bone, rest: bone.quaternion.clone(), axis: axis.clone().normalize().applyQuaternion(into), angle };
}

function lowest(bone) {
  let low = bone;
  bone.traverse(
    (part) => part.isBone && part.getWorldPosition(new THREE.Vector3()).y < at(low).y && (low = part),
  );
  return low;
}

const roots = (bones, name) =>
  bones.filter((b) => name.test(b.name) && !(b.parent?.isBone && name.test(b.parent.name)));

export function makeSlump(root) {
  const bones = bonesOf(root);
  if (!bones.length) return null;
  const height = Math.max(...bones.map((b) => at(b).y));
  const middle = bones.reduce((sum, b) => sum.add(at(b)), new THREE.Vector3()).divideScalar(bones.length);
  const turns = [];
  const feet = [];
  const hips = [];
  for (const limb of roots(bones, LIMB)) {
    const hip = at(limb);
    const foot = at(lowest(limb));
    const child = limb.children.find((c) => c.isBone);
    if (foot.y < LOW * height) {
      const out = new THREE.Vector3(hip.x - middle.x, 0, hip.z - middle.z);
      if (out.lengthSq() < 1e-8) continue;
      out.normalize();
      const axis = new THREE.Vector3().crossVectors(DOWN, out);
      turns.push(turnOf(limb, axis, SPLAY));
      feet.push(hip.y + foot.sub(hip).applyAxisAngle(axis.normalize(), SPLAY).y);
      hips.push(hip.y);
    } else if (child) {
      const along = at(child).sub(hip).normalize();
      const axis = new THREE.Vector3().crossVectors(along, DOWN);
      if (axis.lengthSq() > 1e-6) turns.push(turnOf(limb, axis, HANG * along.angleTo(DOWN)));
    }
  }
  if (!hips.length) return null;
  const head = headOf(bones);
  for (const bone of head) turns.push(turnOf(bone, new THREE.Vector3(1, 0, 0), DROOP / head.length));
  const sink = Math.max(0, Math.min(Math.min(...feet), SINK_MOST * Math.min(...hips)));
  return { turns, sink };
}

function headOf(bones) {
  return bones.filter((b) => HEAD.test(b.name) && b.children.some((c) => c.isBone));
}

export function makeFlinch(root) {
  const head = headOf(bonesOf(root));
  return head.length
    ? { turns: head.map((b) => turnOf(b, new THREE.Vector3(-1, 0, 0), JERK / head.length)) }
    : null;
}

export function makeWings(root) {
  const bones = bonesOf(root);
  const found = roots(bones, WING).length ? roots(bones, WING) : roots(bones, UPPER_ARM);
  if (!found.length) return null;
  const middle = bones.reduce((sum, b) => sum.add(at(b)), new THREE.Vector3()).divideScalar(bones.length);
  // Seen from behind as it faces +Z, its left is +X: a turn about +Z lifts a left wing, about -Z a right one.
  const turns = found.map((b) => turnOf(b, at(b).x >= middle.x ? FORWARD : FORWARD.clone().negate(), 1));
  return { turns };
}

const turn = new THREE.Quaternion();

function turnBy(set, part) {
  for (const { bone, axis, angle } of set.turns)
    bone.quaternion.premultiply(turn.setFromAxisAngle(axis, angle * part));
}

export const slumpTo = (slump, part) => part > 0 && turnBy(slump, part);
export const flapTo = (wings, angle) => turnBy(wings, angle);
export const flinchTo = (flinch, part) => part !== 0 && turnBy(flinch, part);

export function restBones(set) {
  for (const { bone, rest } of set.turns) bone.quaternion.copy(rest);
}
