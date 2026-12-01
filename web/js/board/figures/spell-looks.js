// The glow of a spell (docs/weapons.md section 4: a spell keeps its look): a bolt that flies as a lit orb, a hit
// that lands sparks and a flash with a lamp and a ring on the ground, a miss that swishes past beside the target.
// The light parts of vfx-parts.js, added over the scene. Ported from the old board3d/vfx/attacks.js and
// impacts.js; it was the look of every blow before the cartoon (impact-looks.js).
//
//   bolt(vfx, a, b) -> Promise    the orb flies from the attacker's hand to the target's chest; resolved there
//   glowHit(vfx, b), glowWhiff(vfx, a, b)
//   a, b: {x, z, feet, h, hand} (hand: [x, y, z] where a shot starts, or null)

import * as THREE from "../../../vendor/three/three.module.js";
import { ORDER } from "../order.js";
import { arc, burst, flash, flight, lying } from "./vfx-parts.js";

const STEEL = { core: 0xffffff, mid: 0xfff1c2, edge: 0xffa640 };
const SLANT = 0.5;

const chest = (w, part = 0.6) => [w.x, (w.feet || 0) + w.h * part, w.z];
const feet = (w) => [w.x, 0.03, w.z];
const handOf = (w) => w.hand || chest(w, 0.7);

function besides(a, b, far = 0.75) {
  const dx = b.x - a.x;
  const dz = b.z - a.z;
  const n = Math.hypot(dx, dz) || 1;
  return [b.x - (dz / n) * far + (dx / n) * 0.3, b.h * 0.6, b.z + (dx / n) * far + (dz / n) * 0.3];
}

function orb() {
  const mesh = new THREE.Mesh(
    new THREE.SphereGeometry(0.09, 12, 8),
    new THREE.MeshBasicMaterial({ color: 0xbfe8ff, fog: false }),
  );
  mesh.renderOrder = ORDER.vfx;
  return mesh;
}

export function bolt(vfx, a, b) {
  return new Promise((done) => {
    const to = chest(b, 0.55);
    const far = Math.hypot(to[0] - a.x, to[2] - a.z);
    const thing = orb();
    const o = { thing, ms: Math.min(650, 200 + far * 50), lift: Math.min(1.6, far * 0.05), spin: 1 };
    const part = flight(vfx.scene, handOf(a), to, { ...o, onHit: done });
    const end = part.end;
    part.end = () => {
      end();
      thing.geometry.dispose();
      thing.material.dispose();
    };
    vfx.add(part);
  });
}

export function glowHit(vfx, b) {
  const at = chest(b);
  vfx.add(flash(vfx.scene, at, { color: STEEL.mid, size: 1.7, ms: 360, lamp: vfx.lamp(), light: 6 }));
  vfx.add(flash(vfx.scene, at, { color: STEEL.core, size: 1.1, ms: 220, texture: "impact", turn: 0.6 }));
  vfx.add(lying(vfx.scene, feet(b), { texture: "ring", color: STEEL.mid, from: 0.3, to: 2.1, ms: 560 }));
  const sparks = { count: 18, texture: "spark", colors: [STEEL.core, STEEL.mid, STEEL.edge], gravity: 6 };
  vfx.add(burst(vfx.scene, at, { ...sparks, size: [0.12, 0.24], speed: [2.5, 5.5], life: [250, 550] }));
}

export function glowWhiff(vfx, a, b) {
  const o = { color: 0x9fb4c8, core: 0xe8f2ff, radius: 0.5, width: 0.16, ms: 380, roll: SLANT };
  vfx.add(arc(vfx.scene, vfx.camera, besides(a, b), o));
  const puff = { count: 6, texture: "smoke", colors: [0x8a7a68], size: [0.2, 0.4], spread: "ring" };
  vfx.add(burst(vfx.scene, feet(b), { ...puff, speed: [0.4, 1], life: [400, 700], grow: 1 }));
}
