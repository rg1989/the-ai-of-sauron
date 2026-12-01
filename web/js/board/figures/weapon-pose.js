// A weapon's move in the hand, frame by frame (weapon-moves.js gives the poses): on a rigged figure the arm turns
// about its shoulder and the weapon turns about its grip; on a static figure the weapon's holder moves where the
// hand would go. Applied after the clips (body-clips.js) and put back when the move ends. A thrown weapon's hand
// is empty from the release: a hero's until the drop cue that follows the throw takes the weapon away (a moment
// more at most), anyone else's until the arm is back. A thrust stops at the target's front (weapon-reach.js); a
// drawn bow turns its string to the archer and has an arrow on it until the release (bow-nock.js). A punch on a
// static figure moves nothing in the hand (its lunge is the blow, not a jab of whatever it holds).
//
//   startWeapon(f, use, t, items, aim) -> move | null    f.weapon: {name, use, start, slot, rest, aim, yaw};
//                                                   aim: weapon-reach.js aimAt (the target), or null; null: no move
//   poseWeapon(f, t)                                every frame, after the clips
//   weaponLean(f, t) -> radians                     the figure leans into the blow (back as it winds up)
//   hideHeld(f, slot, t, untilDrop)                 the hand lets its prop go (it flies as a copy)

import * as THREE from "../../../vendor/three/three.module.js";
import { propAt, restTurn } from "./attach.js";
import { nock, unnock, yawOfBow } from "./bow-nock.js";
import { UPPER_ARM, gripAt, handFor, lengthOf, poseAt, weaponMoveOf } from "./weapon-moves.js";
import { stopAtTarget } from "./weapon-reach.js";

const DROP_WAIT = 6000; // ms a hero's thrown weapon stays out of the hand, waiting for its drop cue
const euler = new THREE.Euler(0, 0, 0, "YXZ");

export function startWeapon(f, use, t, items, aim = null) {
  const name = weaponMoveOf(use);
  if (!name) return null;
  const slot = handFor(use, f.snap.holds, items);
  const entry = propAt(f.body, slot);
  const yaw = name === "draw" && entry ? yawOfBow(entry, slot) : 0;
  f.weapon = { name, use, start: t, slot, rest: entry?.design?.rest || "forward", aim, yaw };
  return f.weapon;
}

export function weaponLean(f, t) {
  const w = f.weapon;
  if (!w || t - w.start >= lengthOf(w.name)) return 0;
  return poseAt(w.name, t - w.start, w.rest).lean;
}

export function hideHeld(f, slot, t, untilDrop) {
  const p = propAt(f.body, slot);
  if (!p) return;
  p.holder.visible = false;
  const back = f.weapon ? f.weapon.start + lengthOf(f.weapon.name) : t + 400;
  f.hidden = { holder: p.holder, showAt: untilDrop ? t + DROP_WAIT : back };
}

function showHidden(f, t) {
  if (!f.hidden || t < f.hidden.showAt) return;
  f.hidden.holder.visible = true;
  f.hidden = null;
}

const quatOf = ([x, y, z]) => new THREE.Quaternion().setFromEuler(euler.set(x, y, z, "YXZ"));

// A node's turn in the model's space (the figure's copy.root), from the local turns up its chain.
function turnIn(node, root) {
  const q = new THREE.Quaternion();
  for (let o = node; o && o !== root; o = o.parent) q.premultiply(o.quaternion);
  return q;
}

function scaleIn(node, root) {
  let k = 1;
  for (let o = node; o && o !== root; o = o.parent) k *= o.scale.x;
  return k;
}

function mirrored(p, left) {
  if (!left) return p;
  const flip = ([x, y, z]) => [x, -y, -z];
  const [sx, sy, sz] = p.shift;
  return { ...p, turn: flip(p.turn), arm: flip(p.arm), other: flip(p.other), shift: [-sx, sy, sz] };
}

function upperArm(f, slot) {
  f.body.arms = f.body.arms || {};
  if (slot in f.body.arms) return f.body.arms[slot];
  const grip = f.template.grips[slot];
  let bone = grip ? f.body.copy.root.getObjectByName(grip.name) : null;
  for (let k = 0; bone && k < 6 && !UPPER_ARM.test(bone.name); k++) bone = bone.parent;
  f.body.arms[slot] = bone && UPPER_ARM.test(bone.name) ? bone : null;
  return f.body.arms[slot];
}

// The arm turns about its shoulder in the model's space. A bone no clip keys keeps what it was given, so it is
// put back first when it still holds this move's turn.
function turnArm(f, slot, arm) {
  const bone = upperArm(f, slot);
  if (!bone) return false;
  const was = (bone.userData.weaponArm = bone.userData.weaponArm || {
    before: new THREE.Quaternion(),
    mine: null,
  });
  if (was.mine && bone.quaternion.equals(was.mine)) bone.quaternion.copy(was.before);
  was.before.copy(bone.quaternion);
  const q = turnIn(bone.parent, f.body.copy.root);
  bone.quaternion.premultiply(q.clone().invert().multiply(quatOf(arm)).multiply(q));
  was.mine = bone.quaternion.clone();
  return true;
}

function armsBack(f) {
  for (const bone of Object.values(f.body.arms || {})) {
    const was = bone?.userData.weaponArm;
    if (was?.mine && bone.quaternion.equals(was.mine)) bone.quaternion.copy(was.before);
    if (was) was.mine = null;
  }
}

// The holder turns from the hand's own swing to the move's turn (grip 0 to 1) and, with no arm to move it,
// goes where the hand would.
function placeHolder(f, w, p, grip, shift) {
  const entry = propAt(f.body, w.slot);
  if (!entry) return;
  const { holder } = entry;
  const base = holder.userData.base;
  const root = f.body.copy.root;
  const inModel = turnIn(holder.parent, root);
  const back = inModel.clone().invert();
  const hand = inModel.clone().multiply(base.quaternion);
  const set = quatOf(p.turn).multiply(restTurn(entry.design.rest, w.slot));
  holder.quaternion.copy(back.clone().multiply(hand.slerp(set, grip)));
  holder.position.copy(base.position);
  if (shift) {
    const by = new THREE.Vector3(...p.shift).multiplyScalar(f.template.h / scaleIn(holder.parent, root));
    holder.position.add(by.applyQuaternion(back));
  }
  holder.scale.set(base.scale.x * p.squash[0], base.scale.y * p.squash[1], base.scale.z * p.squash[2]);
}

function endWeapon(f) {
  const w = f.weapon;
  f.weapon = null;
  unnock(f);
  armsBack(f);
  const holder = propAt(f.body, w.slot)?.holder;
  const base = holder?.userData.base;
  if (!base) return;
  holder.position.copy(base.position);
  holder.quaternion.copy(base.quaternion);
  holder.scale.copy(base.scale);
}

export function poseWeapon(f, t) {
  showHidden(f, t);
  const w = f.weapon;
  if (!w) return;
  const ms = t - w.start;
  if (ms >= lengthOf(w.name) || f.motion.down) return endWeapon(f);
  const p = mirrored(poseAt(w.name, ms, w.rest), w.slot === "left");
  if (w.yaw) p.turn = [p.turn[0], p.turn[1] + w.yaw, p.turn[2]];
  const other = w.slot === "left" ? "right" : "left";
  const armed = Boolean(f.body.mixer) && turnArm(f, w.slot, p.arm);
  if (armed) turnArm(f, other, p.other);
  if (!armed && w.name === "punch") return;
  placeHolder(f, w, p, gripAt(w.name, ms), !armed);
  f.body.stand.updateWorldMatrix(true, true);
  if (w.name === "thrust") stopAtTarget(f, w);
  nock(f, w, ms);
}
