// A thrust stops at the target's front (docs/weapons.md section 3): a spear is longer than the gap between two
// squares, so as its move drives it forward the spear slides back in the hand, along itself, until its point is
// at the target's front; it never runs through the body, on a hit or on a miss.
//
//   aimAt(from, where) -> aim     from: [x, z] of the attacker; where: the target's {x, z, h, feet} (index.js)
//   stopAtTarget(f, w)            after the move placed the weapon (weapon-pose.js), this frame

import * as THREE from "../../../vendor/three/three.module.js";
import { propAt, tipOf } from "./attach.js";
import { slideBack } from "./grip-plan.js";

const grip = new THREE.Vector3();
const was = new THREE.Vector3();
const now = new THREE.Vector3();

export function aimAt(from, where) {
  const dx = from[0] - where.x;
  const dz = from[1] - where.z;
  const n = Math.hypot(dx, dz) || 1;
  return {
    target: [where.x, (where.feet || 0) + where.h * 0.58, where.z],
    toward: [dx / n, 0, dz / n],
    r: Math.min(0.25, where.h * 0.2),
  };
}

export function stopAtTarget(f, w) {
  const entry = propAt(f.body, w.slot);
  if (!entry || !w.aim) return;
  entry.holder.updateWorldMatrix(true, true);
  const tip = tipOf(f.body, w.slot);
  if (!tip) return;
  entry.holder.getWorldPosition(grip);
  const s = slideBack({ tip: tip.toArray(), grip: grip.toArray(), ...w.aim });
  if (!(s > 0)) return;
  const axis = tip.sub(grip).normalize();
  const parent = entry.holder.parent;
  parent.worldToLocal(was.copy(grip));
  parent.worldToLocal(now.copy(grip).addScaledVector(axis, -s));
  entry.holder.position.add(now.sub(was));
}
