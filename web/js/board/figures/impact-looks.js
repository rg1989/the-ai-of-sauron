// What a hit and a miss look like on the target (docs/weapons.md section 4): a flat cartoon over the 3D scene,
// picked by the blow's use and the weapon's damage type (toon-plan.js): a slash's crescent, a stab's streak, a
// pow's star, a splat of red drops thrown along the blow, a puff of dust at the dodge, a pale whoosh past it. The
// old light sparks stay only as a small glint under the cartoon. A spell keeps its glow (spell-looks.js).
//
//   landHit(vfx, b, o)    o: {use, type (the weapon's damage type), crit, from (the attacker, or null)}
//   whiff(vfx, a, b, o)   o: {use}: the blow passes beside the target
//   puffAt(vfx, at, size) a puff of dust on the ground (a shot or a throw that lands there)
//   a, b: {x, z, feet, h} of the attacker and the target (index.js where)

import * as THREE from "../../../vendor/three/three.module.js";
import { flash } from "./vfx-parts.js";
import { glowHit, glowWhiff } from "./spell-looks.js";
import { hitLooks, missLooks } from "./toon-plan.js";
import { drops, screenRoll, strip } from "./toon-parts.js";

const SLANT = 0.45; // radians: a slash runs from high on one side to low on the other
const STEEP = 1.2; // radians: a claw's rake runs down more than across
const PALE = 0xd4e4f2; // a miss's swish

// The flat way from the attacker to the target (a blow from nowhere comes from the south).
function blowDir(a, b) {
  const dx = a ? b.x - a.x : 0;
  const dz = a ? b.z - a.z : -1;
  const n = Math.hypot(dx, dz) || 1;
  return [dx / n, 0, dz / n];
}

// The front of the target's chest, on the attacker's side; a small attacker strikes no higher than it reaches.
function chestOf(b, dir, from) {
  const r = Math.min(0.25, b.h * 0.2);
  const reach = from ? (from.feet || 0) + from.h * 0.75 : Infinity;
  const y = Math.min((b.feet || 0) + b.h * 0.58, reach);
  return [b.x - dir[0] * r, y, b.z - dir[2] * r];
}

// Beside the target, a little past it: where a miss swishes by.
function besides(b, dir, far = 0.42) {
  return [b.x - dir[2] * far + dir[0] * 0.12, (b.feet || 0) + b.h * 0.55, b.z + dir[0] * far + dir[2] * 0.12];
}

// A blow that goes left on the screen draws its stroke mirrored.
const leftward = (vfx, dir) => Math.cos(screenRoll(vfx.camera, dir)) < 0;

// Moved `by` squares on the screen, across a stroke that the strip's roll turned to `roll`.
function across(vfx, at, roll, by) {
  if (!by) return at;
  const q = vfx.camera.quaternion;
  const right = new THREE.Vector3(1, 0, 0).applyQuaternion(q).multiplyScalar(-Math.sin(roll) * by);
  const up = new THREE.Vector3(0, 1, 0).applyQuaternion(q).multiplyScalar(Math.cos(roll) * by);
  return [at[0] + right.x + up.x, at[1] + right.y + up.y, at[2] + right.z + up.z];
}

function drawOne(vfx, one, at, dir, b) {
  const size = one.size * b.h;
  const left = leftward(vfx, dir);
  const base = { size, delay: one.delay || 0 };
  const scene = vfx.scene;
  const camera = vfx.camera;
  if (one.look === "glint") {
    const o = { texture: "spark", color: 0xfff1c2, size, ms: 200, lamp: vfx.lamp(), light: 3 };
    return vfx.add(flash(scene, at, o));
  }
  if (one.look === "slash") {
    const slant = one.steep ? STEEP : SLANT;
    const roll = left ? -slant : slant;
    const where = across(vfx, at, roll, (one.across || 0) * b.h);
    return vfx.add(strip(scene, camera, where, { ...base, name: "slash", roll, flip: left }));
  }
  if (one.look === "stab") {
    const back = size * 0.3; // its point (the right of the strip) at the blow
    const from = [at[0] - dir[0] * back, at[1], at[2] - dir[2] * back];
    return vfx.add(strip(scene, camera, from, { ...base, name: "stab", roll: screenRoll(camera, dir) }));
  }
  if (one.look === "pow")
    return vfx.add(strip(scene, camera, at, { ...base, name: "pow", roll: Math.random() * 0.6 - 0.3 }));
  if (one.look === "splat") {
    vfx.add(strip(scene, camera, at, { ...base, name: "splat", paint: one.paint, life: 560 }));
    const o = { paint: one.paint, size: 0.11 * b.h, delay: base.delay, count: one.paint === "pie" ? 9 : 7 };
    return vfx.add(drops(scene, camera, at, dir, o));
  }
  throw new Error(`no hit look "${one.look}"`);
}

export function landHit(vfx, b, o) {
  const looks = hitLooks(o.use, o);
  if (looks[0].look === "spell") return glowHit(vfx, b);
  const dir = blowDir(o.from, b);
  const at = chestOf(b, dir, o.from);
  for (const one of looks) drawOne(vfx, one, at, dir, b);
}

export function puffAt(vfx, at, size, delay = 0) {
  const o = { name: "puff", size, lift: 0.25, delay };
  vfx.add(strip(vfx.scene, vfx.camera, [at[0], at[1] + size * 0.3, at[2]], o));
}

export function whiff(vfx, a, b, o) {
  const looks = missLooks(o.use);
  if (looks[0].look === "spell") return glowWhiff(vfx, a, b);
  const dir = blowDir(a, b);
  for (const one of looks) {
    if (one.look === "puff") {
      const size = one.size * b.h;
      puffAt(vfx, [b.x + dir[2] * 0.25, b.feet || 0, b.z - dir[0] * 0.25], size, one.delay);
      continue;
    }
    const left = leftward(vfx, dir);
    const swish = { name: "slash", size: one.size * b.h, roll: left ? -SLANT : SLANT, flip: left };
    vfx.add(strip(vfx.scene, vfx.camera, besides(b, dir), { ...swish, color: PALE, opacity: 0.85 }));
  }
}
