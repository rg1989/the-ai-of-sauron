// The shaft of a way out that goes down (the old well): a real hole under the rim, a round wall of dark stone going
// down into the ground with a cold light rising from deep inside it, and a floor of light at its bottom. The ground
// is one painted plane that writes no depth (ground.js), so a ring of nothing round the opening writes depth just
// under the ground first: the shaft shows only through the opening, never through the cobbles round it.
//
//   makeShaft({at: [x, z], radius, deep}, painting?, room?) -> {group, setGlow(k), dispose()}   room: the fog
//     radius, deep in squares; painting: a kit stone painting for the shaft's wall (it is dark down there anyway);
//     setGlow(k): how strong the light from inside is (1: at rest, a faint glow at the bottom; 2: under the
//     pointer, the light welling up to the rim)

import * as THREE from "../../../vendor/three/three.module.js";
import { ORDER } from "../order.js";
import { FOG_GLSL } from "./fog.js";

const COLD = new THREE.Color(0x6fb4ff);
const SIDES = 40;
const MASK_REACH = 14; // squares round the opening where the shaft may not show through the ground
const WALL_TALL = 1.6; // squares the stone painting's height covers on the shaft's wall

const VERTEX = `
varying vec2 vUv;
varying float vDeep;
varying vec2 vSquare;
uniform float deep;
void main() {
  vUv = uv;
  vDeep = clamp(-position.y / deep, 0.0, 1.0);
  vSquare = (modelMatrix * vec4(position, 1.0)).xz;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`;

// The wall: the stone painting, darker down the shaft, and the cold light growing from below.
const FOGGED = `
uniform vec2 grid;
${FOG_GLSL}
varying vec2 vSquare;
`;

const WALL = `${FOGGED}
uniform sampler2D painting;
uniform float textured;
uniform float glow;
uniform vec3 cold;
varying vec2 vUv;
varying float vDeep;
void main() {
  vec3 stone = mix(vec3(0.42, 0.4, 0.38), texture2D(painting, vUv).rgb, textured);
  float day = pow(1.0 - vDeep, 5.0) * 0.62; // the day reaches only the top of the shaft: dark soon below the rim
  float hot = clamp(glow - 1.0, 0.0, 1.0); // 0 at rest, 1 under the pointer
  float faint = 0.12 * pow(vDeep, 6.0); // at rest: the faintest cold glow at the very bottom: a deep shaft
  float rising = hot * (0.12 + 1.6 * pow(vDeep, 1.4)); // under the pointer the light wells up to the rim
  vec3 colour = stone * day + cold * (faint + rising) * (0.45 + 0.8 * stone);
  gl_FragColor = vec4(fogged(colour, vSquare), 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

// The bottom: a pool of cold light, brightest in the middle.
const FLOOR = `${FOGGED}
uniform float glow;
uniform vec3 cold;
varying vec2 vUv;
void main() {
  float r = length(vUv - 0.5) * 2.0;
  float hot = clamp(glow - 1.0, 0.0, 1.0);
  float k = 0.1 + 2.2 * hot; // at rest the bottom is far down and dim, under the pointer the light wells up
  vec3 colour = cold * k * (1.25 - 0.75 * r) + vec3(0.85, 0.95, 1.0) * k * 0.35 * (1.0 - smoothstep(0.0, 0.45, r));
  gl_FragColor = vec4(fogged(colour, vSquare), 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

function wallOf(radius, deep, uniforms) {
  const geometry = new THREE.CylinderGeometry(radius, radius, deep, SIDES, 1, true);
  geometry.translate(0, -deep / 2, 0);
  const uv = geometry.attributes.uv;
  const round = (2 * Math.PI * radius) / (WALL_TALL * 1.47);
  for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * round, (uv.getY(i) * deep) / WALL_TALL);
  const material = new THREE.ShaderMaterial({ uniforms, vertexShader: VERTEX, fragmentShader: WALL });
  material.side = THREE.BackSide; // seen from inside
  return new THREE.Mesh(geometry, material);
}

function floorOf(radius, deep, uniforms) {
  const geometry = new THREE.CircleGeometry(radius, SIDES).rotateX(-Math.PI / 2);
  geometry.translate(0, -deep, 0);
  const material = new THREE.ShaderMaterial({ uniforms, vertexShader: VERTEX, fragmentShader: FLOOR });
  return new THREE.Mesh(geometry, material);
}

// Nothing but depth, a hair under the ground: the shaft behind it does not draw.
function maskOf(radius) {
  const geometry = new THREE.RingGeometry(radius, MASK_REACH, SIDES, 1).rotateX(-Math.PI / 2);
  const material = new THREE.MeshBasicMaterial({ colorWrite: false });
  const mask = new THREE.Mesh(geometry, material);
  mask.position.y = -0.004;
  mask.renderOrder = ORDER.scenery - 0.2;
  return mask;
}

const NO_FOG = () => ({
  grid: { value: new THREE.Vector2(1, 1) },
  fogMap: { value: null },
  fogOn: { value: 0 },
});

export function makeShaft({ at, radius, deep }, painting = null, room = null) {
  const { grid, fogMap, fogOn } = room || NO_FOG();
  const uniforms = {
    grid,
    fogMap,
    fogOn,
    painting: { value: painting },
    textured: { value: painting ? 1 : 0 },
    glow: { value: 1 },
    cold: { value: COLD.clone() },
    deep: { value: deep },
  };
  const group = new THREE.Group();
  group.position.set(at[0], 0, at[1]);
  const parts = [wallOf(radius, deep, uniforms), floorOf(radius, deep, uniforms)];
  for (const part of parts) part.renderOrder = ORDER.scenery + 0.1; // after the mask and the rim
  group.add(maskOf(radius), ...parts);

  function dispose() {
    group.parent?.remove(group);
    group.traverse((mesh) => {
      if (!mesh.isMesh) return;
      mesh.geometry.dispose();
      mesh.material.dispose();
    });
  }

  return { group, setGlow: (k) => (uniforms.glow.value = k), dispose };
}
