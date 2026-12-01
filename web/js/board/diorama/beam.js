// Daylight down a shaft going up (the ladder to the old well, glows.js): a soft shaft of dusty light and the sky in
// the collar's mouth.
//
//   makeBeam(room) -> mesh   a ribbon that always turns its face to the eye about its own axis, so from no side does
//                            it read as a sheet or a tube: brightest along its middle, fading to nothing at its sides,
//                            its top and its foot, with slow motes of dust in it; it is depth-tested (rock in front
//                            hides it) and adds its light (no rim). place(beam, top, foot) puts it; strength(beam, k)
//   makeMouth(room) -> mesh  the opening seen up the collar: a soft glow of daylight far up in its middle, the stone of
//                            the shaft round it darkening to the lip, never a flat disc. putMouth(mouth, at, radius, high)

import * as THREE from "../../../vendor/three/three.module.js";
import { ORDER } from "../order.js";
import { FOG_GLSL } from "./fog.js";

const BEAM_VERTEX = /* glsl */ `
uniform vec3 top;
uniform vec3 foot;
uniform vec2 wide;
varying float vSide;
varying float vAlong;
varying vec2 vSquare;
varying vec3 vWorld;
void main() {
  float along = position.y;
  vec3 axis = foot - top;
  vec3 middle = top + axis * along;
  vec3 eye = normalize(cameraPosition - middle);
  vec3 side = normalize(cross(normalize(axis), eye));
  vec3 world = middle + side * mix(wide.x, wide.y, along) * position.x;
  vSide = position.x;
  vAlong = along;
  vSquare = world.xz;
  vWorld = world;
  gl_Position = projectionMatrix * viewMatrix * vec4(world, 1.0);
}`;

const BEAM_FRAGMENT = /* glsl */ `
uniform vec2 grid;
${FOG_GLSL}
uniform vec3 colour;
uniform float strength;
uniform float time;
varying float vSide;
varying float vAlong;
varying vec2 vSquare;
varying vec3 vWorld;
void main() {
  float across = exp(-vSide * vSide * 3.2) - 0.04;
  float ends = smoothstep(0.0, 0.22, vAlong) * (1.0 - smoothstep(0.55, 1.0, vAlong));
  // dust: slow drifting bands and fine motes, so it reads as dusty air in a light and not as a solid cone
  float drift = sin(vWorld.y * 9.0 - time * 0.6 + vSide * 2.0) * sin(vWorld.y * 3.7 + time * 0.35);
  float fine = sin(vWorld.y * 31.0 + vSide * 7.0 - time * 1.1) * sin(vWorld.y * 17.0 - vSide * 11.0 + time * 0.7);
  float motes = 0.62 + 0.26 * drift + 0.12 * fine;
  float soft = max(across, 0.0) * ends * motes * (0.35 + 0.65 * (1.0 - vAlong));
  gl_FragColor = vec4(fogged(colour * strength * soft, vSquare), 1.0);
}`;

export function makeBeam(room) {
  const geometry = new THREE.PlaneGeometry(2, 1, 1, 24).translate(0, 0.5, 0); // x: -1..1 across, y: 0..1 along
  const uniforms = {
    top: { value: new THREE.Vector3() },
    foot: { value: new THREE.Vector3() },
    wide: { value: new THREE.Vector2(0.3, 0.75) },
    colour: { value: new THREE.Color(0xffd28e) }, // dusty sunlight, golden: never grey steam
    strength: { value: 0.3 },
    time: { value: 0 },
    grid: room?.grid || { value: new THREE.Vector2(1, 1) },
    fogMap: room?.fogMap || { value: null },
    fogOn: room?.fogOn || { value: 0 },
  };
  const material = new THREE.ShaderMaterial({
    uniforms,
    vertexShader: BEAM_VERTEX,
    fragmentShader: BEAM_FRAGMENT,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });
  const beam = new THREE.Mesh(geometry, material);
  beam.frustumCulled = false; // the shader places it
  beam.renderOrder = ORDER.vfx;
  beam.visible = false;
  return beam;
}

export function placeBeam(beam, top, foot) {
  beam.material.uniforms.top.value.copy(top);
  beam.material.uniforms.foot.value.copy(foot);
  beam.visible = true;
}

export function shineBeam(beam, strength, wide, t) {
  const u = beam.material.uniforms;
  u.strength.value = strength;
  u.wide.value.set(0.28 * wide, 0.7 * wide);
  u.time.value = t / 1000;
}

const MOUTH_VERTEX = /* glsl */ `
varying vec2 vAt;
varying vec2 vSquare;
void main() {
  vAt = position.xy;
  vSquare = (modelMatrix * vec4(position, 1.0)).xz;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`;

const MOUTH_FRAGMENT = /* glsl */ `
uniform vec2 grid;
${FOG_GLSL}
uniform float level;
varying vec2 vAt;
varying vec2 vSquare;
float mouthHash(vec2 p) {
  return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}
void main() {
  // looking up the shaft: courses of well stones round it, closer and closer toward its far end (depth), each
  // block its own tone with dark joints between, lit warm by the daylight far up in the middle and dimmer toward
  // the lip; in the middle a small patch of sky, soft at its edge
  float r = length(vAt);
  float depth = 1.6 / (r + 0.1);
  float row = floor(depth);
  float course = fract(depth);
  float turn = atan(vAt.y, vAt.x) / 6.2832 * (7.0 + row) + row * 0.37;
  float block = fract(turn);
  float seed = mouthHash(vec2(row, floor(turn)));
  float joint = smoothstep(0.0, 0.08, course) * smoothstep(1.0, 0.9, course);
  joint *= smoothstep(0.0, 0.05, block) * smoothstep(1.0, 0.95, block);
  vec3 stone = vec3(0.5, 0.42, 0.32) * (0.72 + 0.4 * seed) * mix(0.42, 1.0, joint);
  stone *= 0.4 + 1.1 * exp(-r * r * 3.0) + 0.1 * level;
  float sky = 1.0 - smoothstep(0.1, 0.3, r);
  vec3 day = mix(vec3(1.0, 0.93, 0.8), vec3(0.86, 0.92, 0.98), smoothstep(0.0, 0.18, r) * 0.5);
  vec3 colour = mix(stone, day * (0.85 + 0.15 * level), sky) * (0.8 + 0.12 * level);
  colour = pow(colour, vec3(2.2)) + (mouthHash(gl_FragCoord.xy) - 0.5) / 255.0; // no banding
  gl_FragColor = vec4(fogged(colour, vSquare), 1.0);
  #include <colorspace_fragment>
}`;

export function makeMouth(room) {
  const material = new THREE.ShaderMaterial({
    uniforms: {
      level: { value: 1 },
      grid: room?.grid || { value: new THREE.Vector2(1, 1) },
      fogMap: room?.fogMap || { value: null },
      fogOn: room?.fogOn || { value: 0 },
    },
    vertexShader: MOUTH_VERTEX,
    fragmentShader: MOUTH_FRAGMENT,
  });
  const mouth = new THREE.Mesh(new THREE.CircleGeometry(1, 40), material);
  mouth.renderOrder = ORDER.scenery;
  mouth.visible = false;
  return mouth;
}

export function putMouth(mouth, [x, z], radius, high) {
  mouth.position.set(x, high, z);
  mouth.rotation.set(-Math.PI / 2, 0, 0);
  mouth.scale.setScalar(radius);
  mouth.visible = true;
}
