// What a creature laid to rest looks like (the `rested` cue, an act whose defeat is slay: game/rules/defeat.py): a
// pale, cold light rises from its feet up through its body and away over its head. The light is real light: a lamp
// of the effects' pool climbs with it and lights the model from within; a soft pale glow climbs with the lamp on
// the near side of the body, and a few pale motes drift up. Nothing flies anywhere. The glow sits in depth like any
// other effect: a figure standing in front of the creature hides it (it was drawn over everything before).
//
//   REST_MS                 how long the light takes
//   FADE_AT                 the part of REST_MS at which the figure starts to fade out (the light is in its chest)
//   restAt(part) -> {y, glow}   part 0..1: y the light's height in figure heights (0 its feet, past 1 over its
//                               head); glow 0..1
//   restLight(vfx, b, ms = REST_MS) -> part     b: {x, z, h, feet?, r?}
//   GLOW_DEPTH              the glow's depth options: depth-tested, writing no depth
//   glowAt(b, y, camera) -> {x, y, z}   on the body's axis at height y, its radius toward the camera

import * as THREE from "../../../vendor/three/three.module.js";
import { ORDER } from "../order.js";
import { burst } from "./vfx-parts.js";
import { tex } from "./vfx-textures.js";

export const REST_MS = 2000;
export const FADE_AT = 0.5;
const PALE = 0xdfe7ff;
const STRENGTH = 3.5; // the lamp at its brightest: a cold light, softer than a heal's
const RADIUS = 0.42; // a body's radius when the figure gives none (the heal's sleeve: heal-looks.js)
export const GLOW_DEPTH = { depthTest: true, depthWrite: false };

const clamp = (x) => Math.max(0, Math.min(1, x));
const easeInOut = (x) => (x < 0.5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2);

export function restAt(part) {
  const p = clamp(part);
  const y = -0.05 + 1.45 * easeInOut(p);
  const glow = p < 0.15 ? p / 0.15 : p > 0.75 ? (1 - p) / 0.25 : 1;
  return { y, glow: clamp(glow) };
}

// The glow on the near side of the body, so the body's own front does not hide it and a figure in front does.
export function glowAt(b, y, camera) {
  const r = b.r ?? RADIUS;
  const to = { x: camera.position.x - b.x, y: camera.position.y - y, z: camera.position.z - b.z };
  const far = Math.hypot(to.x, to.y, to.z);
  if (far < 1e-9) return { x: b.x, y, z: b.z };
  const k = Math.min(r, far) / far;
  return { x: b.x + to.x * k, y: y + to.y * k, z: b.z + to.z * k };
}

function paleGlow(vfx, size) {
  const material = new THREE.SpriteMaterial({
    map: tex("glow"),
    color: PALE,
    blending: THREE.AdditiveBlending,
    transparent: true,
    ...GLOW_DEPTH,
  });
  const sprite = new THREE.Sprite(material);
  sprite.renderOrder = ORDER.vfx;
  sprite.scale.set(size, size, 1);
  sprite.visible = false;
  vfx.scene.add(sprite);
  return sprite;
}

function motes(vfx, b, feet) {
  const o = { count: 5, texture: "glow", colors: [0xf2f5ff, 0xc9d6ff, 0xe8eeff], size: [0.04, 0.09] };
  const more = { speed: [0.3, 0.8], drag: 0.5, rise: 0.5, life: [900, 1500], spread: "up" };
  for (let i = 0; i < 3; i++) {
    const a = i * 2.1 + 0.9;
    const at = [b.x + Math.cos(a) * 0.25, feet + b.h * (0.2 + 0.25 * i), b.z + Math.sin(a) * 0.25];
    vfx.add(burst(vfx.scene, at, { ...o, ...more, delay: 200 + i * 260 }));
  }
}

export function restLight(vfx, b, ms = REST_MS) {
  const feet = b.feet ?? 0;
  const glow = paleGlow(vfx, Math.max(0.5, b.h * 0.6));
  const lamp = vfx.lamp();
  lamp.color.setHex(PALE);
  motes(vfx, b, feet);
  let t0 = null;
  return vfx.add({
    step(t) {
      if (t0 === null) t0 = t;
      const part = (t - t0) / ms;
      if (part >= 1) return false;
      const { y, glow: g } = restAt(part);
      const at = feet + Math.max(0.05, y) * b.h;
      const near = glowAt(b, at, vfx.camera);
      glow.position.set(near.x, near.y, near.z);
      glow.material.opacity = 0.6 * g;
      glow.visible = true;
      lamp.position.set(b.x, at + 0.15, b.z);
      lamp.intensity = STRENGTH * g;
      return true;
    },
    end() {
      lamp.intensity = 0;
      lamp.userData.busy = false;
      vfx.scene.remove(glow);
      glow.material.dispose();
    },
  });
}
