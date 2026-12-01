// What a level-up looks like on the hero (docs/heroes.md section 6; the old game's spellfx-aura pillar): a pillar of
// golden light stands on the figure's base for PILLAR_MS, brightest at its foot and fading upward, with gold motes
// rising in it, and the figure grows to SWELL times its size for a moment and settles back. The pillar is an open
// tube that adds its light to the scene and tests depth (the body hides its back half), and a lamp of the effects'
// pool lights the model itself, so it reads by day and glows in the dark.
//
//   PILLAR_MS, SWELL_MS, SWELL
//   pillarAt(part) -> {glow 0..1, rise 0..1}   part 0..1 of PILLAR_MS: the light comes in, holds and fades; rise:
//                                              how far up the column the light has climbed
//   swellAt(part) -> scale                     part 0..1 of SWELL_MS: 1, up to SWELL, back to 1
//   pillarLight(vfx, b) -> part                b: {x, z, h, feet?, r?}

import * as THREE from "../../../vendor/three/three.module.js";
import { ORDER } from "../order.js";
import { burst } from "./vfx-parts.js";

export const PILLAR_MS = 2000;
export const SWELL_MS = 900;
export const SWELL = 1.25;
const HEIGHT = 2.6; // figure heights: the pillar stands well over the head
const GOLD = 0xffcf5a;

const clamp = (x) => Math.max(0, Math.min(1, x));

export function pillarAt(part) {
  const p = clamp(part);
  const glow = p < 0.15 ? p / 0.15 : p > 0.65 ? 1 - (p - 0.65) / 0.35 : 1;
  return { glow: clamp(glow), rise: clamp(p / 0.3) };
}

export function swellAt(part) {
  if (part <= 0 || part >= 1) return 1;
  return 1 + (SWELL - 1) * Math.sin(Math.PI * part);
}

const VERTEX = `
varying float vY;
varying vec3 vNormal;
varying vec3 vView;
void main() {
  vY = position.y;
  vec4 at = modelViewMatrix * vec4(position, 1.0);
  vNormal = normalize(normalMatrix * normal);
  vView = normalize(-at.xyz);
  gl_Position = projectionMatrix * at;
}`;

// Bright at the foot and near the tube's edges as seen, soft at the very edge and at its top, so no line is drawn.
const FRAGMENT = `
uniform float uGlow;
uniform float uRise;
varying float vY;
varying vec3 vNormal;
varying vec3 vView;
void main() {
  float up = vY / ${HEIGHT.toFixed(2)};
  float light = (1.0 - up) * (1.0 - smoothstep(uRise - 0.25, uRise + 0.02, up));
  float side = 1.0 - abs(dot(normalize(vNormal), normalize(vView)));
  float rim = pow(side, 2.0) * (1.0 - pow(side, 6.0));
  light *= (0.08 + 0.92 * rim) * smoothstep(0.0, 0.04, up) * uGlow;
  vec3 colour = mix(vec3(1.0, 0.72, 0.22), vec3(1.0, 0.95, 0.7), light) * light * 0.75;
  gl_FragColor = vec4(colour, 1.0);
}`;

function tube(r) {
  const geometry = new THREE.CylinderGeometry(r, r * 1.08, HEIGHT, 40, 10, true).translate(0, HEIGHT / 2, 0);
  const material = new THREE.ShaderMaterial({
    uniforms: { uGlow: { value: 0 }, uRise: { value: 0 } },
    vertexShader: VERTEX,
    fragmentShader: FRAGMENT,
    blending: THREE.AdditiveBlending,
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.renderOrder = ORDER.vfx;
  return mesh;
}

function motes(vfx, b, r, feet) {
  const o = { count: 6, texture: "glow", colors: [0xfff3c0, 0xffd34d, 0xffb43a], size: [0.05, 0.11] };
  for (let i = 0; i < 5; i++) {
    const a = i * 1.3 + 0.2;
    const at = [b.x + Math.cos(a) * r * 0.6, feet + 0.1, b.z + Math.sin(a) * r * 0.6];
    const more = { speed: [0.8, 1.6], drag: 0.3, rise: 0.6, life: [900, 1500], spread: "up" };
    vfx.add(burst(vfx.scene, at, { ...o, ...more, delay: 100 + i * 220 }));
  }
}

export function pillarLight(vfx, b) {
  const r = b.r ?? 0.46;
  const feet = b.feet ?? 0;
  const mesh = tube(r);
  mesh.scale.set(1, b.h, 1);
  mesh.position.set(b.x, feet + 0.01, b.z);
  vfx.scene.add(mesh);
  const lamp = vfx.lamp();
  lamp.color.setHex(GOLD);
  motes(vfx, b, r, feet);
  let t0 = null;
  return vfx.add({
    step(t) {
      if (t0 === null) t0 = t;
      const part = (t - t0) / PILLAR_MS;
      if (part >= 1) return false;
      const { glow, rise } = pillarAt(part);
      mesh.material.uniforms.uGlow.value = glow;
      mesh.material.uniforms.uRise.value = rise;
      lamp.position.set(b.x, feet + b.h * 0.6, b.z);
      lamp.intensity = 5 * glow;
      return true;
    },
    end() {
      lamp.intensity = 0;
      lamp.userData.busy = false;
      vfx.scene.remove(mesh);
      mesh.geometry.dispose();
      mesh.material.dispose();
    },
  });
}
