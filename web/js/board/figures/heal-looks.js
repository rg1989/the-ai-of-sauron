// What a heal looks like on the healed figure (owner, 2026-11-15: "healing effects have no graphical
// visualization"): a warm gold-green light rises from its base ring up over its body and fades (HEAL_MS), and a few
// small motes drift up. The light is real light: a lamp of the effects' pool rises with the band and lights the
// model itself, and the band is a glowing open sleeve round the body that tests depth, so the body hides its back
// half and it wraps the figure (never a flat disc, never a picture pasted over it). Its colours are added to the
// scene, so it reads by day and glows in the dark Underburrow.
//
//   HEAL_MS; RISE_MS (the heal of a downed figure: slower, so the light rises with it as it gets up); RISE_AT (the
//   part at which a downed figure starts to get up: the light reaches its body, lying on the ground)
//   healAt(part) -> {band, glow, fill}   part 0..1 of HEAL_MS. band: the height of the light in figure heights
//                                        (about 0 at the base ring to over the head); glow 0..1; fill 0..1: how much
//                                        of the heal the health arc shows (it fills as the light passes)
//   bandLight(y, band, glow) -> 0..1     the light of the sleeve at height y (figure heights)
//   healLight(vfx, b, ms = HEAL_MS) -> part   b: {x, z, h, feet?, r?} (r: the base ring's radius in squares;
//                                             feet: how high its feet are, a flier's hover)

import * as THREE from "../../../vendor/three/three.module.js";
import { ORDER } from "../order.js";
import { burst } from "./vfx-parts.js";

export const HEAL_MS = 1200;
export const RISE_MS = 1700; // a downed figure's heal: the light rises with it as it gets up (clips.js RISE)
export const RISE_AT = 0.05;
const WIDTH = 0.13; // of the figure's height: the band's half width
const TRAIL = 0.22; // the light the band leaves behind it, under it
const STRENGTH = 0.8; // the brightest the sleeve adds to the scene: the figure must still read through it
const GREEN = 0xb4ec5c;

const clamp = (x) => Math.max(0, Math.min(1, x));
const easeOut = (x) => 1 - Math.pow(1 - clamp(x), 2);

export function healAt(part) {
  const p = clamp(part);
  const band = -0.05 + 1.25 * easeOut(p / 0.8);
  const glow = p < 0.1 ? p / 0.1 : p > 0.7 ? 1 - (p - 0.7) / 0.3 : 1;
  return { band, glow: clamp(glow), fill: clamp(band) };
}

// The same light as the shader's (GLSL below), for the tests.
export function bandLight(y, band, glow) {
  const d = (y - band) / WIDTH;
  const peak = Math.exp(-d * d);
  const trail = y < band ? TRAIL * (1 - clamp((band - y) / 0.9)) : 0;
  return clamp((peak + trail) * glow);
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

// Brightest near the sleeve's edges as seen (a rim, soft at the very edge), faint across the body, so the figure
// reads through it; it fades out at its top and its foot, so no edge of the sleeve is ever drawn.
const FRAGMENT = `
uniform float uBand;
uniform float uGlow;
varying float vY;
varying vec3 vNormal;
varying vec3 vView;
void main() {
  float d = (vY - uBand) / ${WIDTH.toFixed(3)};
  float light = exp(-d * d);
  if (vY < uBand) light += ${TRAIL.toFixed(3)} * (1.0 - clamp((uBand - vY) / 0.9, 0.0, 1.0));
  light = clamp(light * uGlow, 0.0, 1.0);
  float side = 1.0 - abs(dot(normalize(vNormal), normalize(vView)));
  float rim = pow(side, 1.6) * (1.0 - pow(side, 7.0)); // soft at the very edge: no drawn line
  light *= smoothstep(1.15, 0.9, vY) * smoothstep(0.0, 0.06, vY); // no hard rim at its top or foot
  vec3 gold = vec3(1.0, 0.78, 0.26);
  vec3 pale = vec3(0.86, 1.0, 0.62);
  vec3 colour = mix(gold, pale, light) * light * (0.18 + 0.82 * rim) * ${STRENGTH.toFixed(2)};
  gl_FragColor = vec4(colour, 1.0);
}`;

// An open sleeve one figure height tall (scaled to the figure), gathering in toward the head.
function sleeve(r) {
  const geometry = new THREE.CylinderGeometry(r * 0.72, r, 1.15, 40, 8, true).translate(0, 0.575, 0);
  const material = new THREE.ShaderMaterial({
    uniforms: { uBand: { value: -1 }, uGlow: { value: 0 } },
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
  const o = { count: 4, texture: "glow", colors: [0xf4ffc4, 0xffd86a, 0xb8f07a], size: [0.05, 0.1] };
  for (let i = 0; i < 3; i++) {
    const a = i * 2.1 + 0.4;
    const at = [b.x + Math.cos(a) * r * 0.7, feet + 0.1, b.z + Math.sin(a) * r * 0.7];
    const more = { speed: [0.45, 1], drag: 0.5, rise: 0.35, life: [800, 1300], spread: "up" };
    vfx.add(burst(vfx.scene, at, { ...o, ...more, delay: 120 + i * 160 }));
  }
}

export function healLight(vfx, b, ms = HEAL_MS) {
  const r = b.r ?? 0.42;
  const feet = b.feet ?? 0;
  const mesh = sleeve(r);
  mesh.scale.set(1, b.h, 1);
  mesh.position.set(b.x, feet + 0.02, b.z); // dark until its first frame: added to the scene, black shows nothing
  vfx.scene.add(mesh);
  const lamp = vfx.lamp();
  lamp.color.setHex(GREEN);
  motes(vfx, b, r, feet);
  let t0 = null;
  return vfx.add({
    step(t) {
      if (t0 === null) t0 = t;
      const part = (t - t0) / ms;
      if (part >= 1) return false;
      const { band, glow } = healAt(part);
      mesh.material.uniforms.uBand.value = band;
      mesh.material.uniforms.uGlow.value = glow;
      lamp.position.set(b.x, feet + 0.25 + band * b.h, b.z);
      lamp.intensity = 4 * glow;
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
