// The shaders of the light of a road off the map (road-glow.js). All add their light (no alpha) in linear light and
// stay dim enough that the post pass's glow (post.js glowFrom) never grows a blocky halo round them.
//
//   DOOR_VERTEX, DOOR_FRAGMENT     the door of light: a soft round glow low in the doorway, no edge, shimmering
//   GROUND_FRAGMENT                its light lying on the road: brightest at the door, gone a little way into the map
//   RAY_VERTEX, RAY_FRAGMENT       a ray from the door down toward the road: a ribbon that faces the eye
//   MOTE_VERTEX, MOTE_FRAGMENT     motes drifting up in the light between the door and the map

const NOISE = /* glsl */ `
float roadHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float roadNoise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = mix(roadHash(i), roadHash(i + vec2(1.0, 0.0)), f.x);
  float b = mix(roadHash(i + vec2(0.0, 1.0)), roadHash(i + vec2(1.0, 1.0)), f.x);
  return mix(a, b, f.y);
}`;

const LIGHT = /* glsl */ `
uniform vec3 colour;
uniform float strength;
uniform float time;
uniform float span;
`;

export const DOOR_VERTEX = /* glsl */ `
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`;

export const DOOR_FRAGMENT = /* glsl */ `
${LIGHT}
varying vec2 vUv;
${NOISE}
void main() {
  float round = 1.0 - smoothstep(0.0, 1.0, length(vec2((vUv.x - 0.5) / 0.42, (vUv.y - 0.3) / 0.55)));
  float ground = smoothstep(0.0, 0.2, vUv.y); // soft where it meets the ground
  vec2 p = vec2(vUv.x * span * 1.3, vUv.y * 2.0);
  float shimmer = 0.72 + 0.18 * roadNoise(p - vec2(0.0, time * 0.2)) + 0.1 * roadNoise(p * 2.7 - vec2(0.0, time * 0.5));
  gl_FragColor = vec4(colour * strength * 1.8 * round * round * ground * shimmer, 1.0);
}`;

export const GROUND_FRAGMENT = /* glsl */ `
${LIGHT}
varying vec2 vUv;
${NOISE}
void main() {
  float sides = smoothstep(0.0, 0.32, vUv.x) * (1.0 - smoothstep(0.68, 1.0, vUv.x));
  float along = smoothstep(0.0, 0.3, vUv.y) * pow(1.0 - vUv.y, 1.7); // it rises softly in front of the door
  float streaks = 0.7 + 0.3 * roadNoise(vec2(vUv.x * span * 2.5, vUv.y * 0.8 - time * 0.08));
  gl_FragColor = vec4(colour * strength * sides * along * streaks, 1.0);
}`;

export const RAY_VERTEX = /* glsl */ `
uniform vec3 top;
uniform vec3 foot;
uniform vec2 wide;
varying float vSide;
varying float vAlong;
void main() {
  float along = position.y;
  vec3 axis = foot - top;
  vec3 middle = top + axis * along;
  vec3 side = normalize(cross(normalize(axis), normalize(cameraPosition - middle)));
  vec3 world = middle + side * mix(wide.x, wide.y, along) * position.x;
  vSide = position.x;
  vAlong = along;
  gl_Position = projectionMatrix * viewMatrix * vec4(world, 1.0);
}`;

export const RAY_FRAGMENT = /* glsl */ `
${LIGHT}
uniform float seed;
varying float vSide;
varying float vAlong;
void main() {
  float across = exp(-vSide * vSide * 4.0);
  float along = smoothstep(0.0, 0.12, vAlong) * pow(1.0 - vAlong, 1.3);
  float breathe = 0.65 + 0.35 * sin(time * 0.5 + seed * 6.28);
  gl_FragColor = vec4(colour * strength * 0.5 * across * along * breathe, 1.0);
}`;

export const MOTE_VERTEX = /* glsl */ `
attribute vec3 seed;
uniform float time;
uniform float span;
uniform vec3 box; // x: the door's distance past the edge, y: how high, z: how far into the map
uniform float pixels;
varying float vLife;
void main() {
  float life = fract(seed.x + time * (0.04 + 0.04 * seed.y));
  vLife = life;
  vec3 at = vec3((seed.z - 0.5) * span, life * box.y, mix(-box.x, box.z, seed.y));
  at.x += 0.08 * sin(time * 0.8 + seed.x * 40.0);
  vec4 view = modelViewMatrix * vec4(at, 1.0);
  gl_Position = projectionMatrix * view;
  gl_PointSize = (0.05 + 0.04 * seed.z) * projectionMatrix[1][1] * pixels / -view.z;
}`;

export const MOTE_FRAGMENT = /* glsl */ `
uniform vec3 colour;
uniform float strength;
varying float vLife;
void main() {
  float d = length(gl_PointCoord - 0.5) * 2.0;
  float soft = 1.0 - smoothstep(0.0, 1.0, d);
  gl_FragColor = vec4(colour * strength * 2.5 * soft * soft * sin(vLife * 3.14159), 1.0);
}`;
