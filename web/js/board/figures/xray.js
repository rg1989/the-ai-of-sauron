// The covered look of a figure (docs/SPEC.md section 8, docs/integration.md section 9): every mesh of a figure and
// of its held props gets a twin that shares its geometry (and its skeleton, so it plays the same clip). The twin
// wears the mesh's OWN texture and colour, lit flat (no light, no shade), mixed about half toward the figure's side
// colour, and is drawn with depthFunc GreaterDepth and no depth write, at ORDER.xray: after the scenery has written
// its depth and before the figures draw. So the twin shows only where scenery is nearer than the figure: the covered
// part reads as that same 3D model, tinted by its side, over the scenery. Scenery never changes and the figure is
// never swapped. Figures do not show through each other: the real figures draw after every twin. While a figure
// speaks its twins mix toward a bright cyan that beats.
//
//   xrayMaterial(side) -> the look of a side (hero, friend, foe, neutral): {name, colour, mix, lift} uniforms
//   SPEAKING -> the look of the speaking figure's twins; pulseXray(t) beats it
//   addTwins(root, look) -> [twins]    a twin beside every mesh under root (twins are never twinned)
//   setTwins(twins, look), showTwins(twins, shown), removeTwins(twins)
//   twinMaterial(source, look) -> the twin material of one source material in a look (cached)

import * as THREE from "../../../vendor/three/three.module.js";
import { ORDER } from "../order.js";
import { pulseAt } from "./motion.js";

export const SIDE_COLOURS = { hero: 0x58b4ff, friend: 0x62dc8e, foe: 0xff5f4f, neutral: 0xe8d39a };
const OPACITY = 0.9;
const MIX = 0.5; // how far the texture goes toward the side colour
const SPEAK_MS = 700; // one beat of the speaking figure's silhouette

function lookOf(name, colour, mix = MIX, lift = 1) {
  return {
    name,
    colour: { value: new THREE.Color(colour) },
    mix: { value: mix },
    lift: { value: lift },
  };
}

const looks = new Map();

export function xrayMaterial(side) {
  if (!SIDE_COLOURS[side])
    throw new Error(`a figure needs a side of ${Object.keys(SIDE_COLOURS).join(", ")}`);
  if (!looks.has(side)) looks.set(side, lookOf(side, SIDE_COLOURS[side]));
  return looks.get(side);
}

export const SPEAKING = lookOf("speaking", 0xbffcff, 0.5, 1.3);

export function pulseXray(t) {
  const beat = pulseAt(t, SPEAK_MS);
  SPEAKING.colour.value.setHSL(0.5, 1, 0.72 + 0.2 * beat);
  SPEAKING.lift.value = 1.2 + 0.35 * beat;
}

const MIX_GLSL = `outgoingLight = mix(outgoingLight, xSide, xMix) * xLift;
#include <opaque_fragment>`;

function made(source, look) {
  const material = new THREE.MeshBasicMaterial({
    map: source.map || null,
    color: source.color ? source.color.clone() : new THREE.Color(0xffffff),
    vertexColors: Boolean(source.vertexColors),
    alphaTest: source.alphaTest || 0,
    side: source.side ?? THREE.FrontSide,
    opacity: OPACITY,
    transparent: false, // it stays in the opaque list, so ORDER holds; CustomBlending still blends it
    blending: THREE.CustomBlending,
    depthTest: true,
    depthFunc: THREE.GreaterDepth,
    depthWrite: false,
    fog: false,
  });
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, { xSide: look.colour, xMix: look.mix, xLift: look.lift });
    shader.fragmentShader = `uniform vec3 xSide;\nuniform float xMix;\nuniform float xLift;\n${shader.fragmentShader}`;
    shader.fragmentShader = shader.fragmentShader.replace("#include <opaque_fragment>", MIX_GLSL);
  };
  material.customProgramCacheKey = () => "xray-twin";
  return material;
}

const twinsBySource = new WeakMap(); // source material -> Map(look name -> twin material)

export function twinMaterial(source, look) {
  if (Array.isArray(source)) return source.map((one) => twinMaterial(one, look));
  if (!twinsBySource.has(source)) twinsBySource.set(source, new Map());
  const byLook = twinsBySource.get(source);
  if (!byLook.has(look.name)) byLook.set(look.name, made(source, look));
  return byLook.get(look.name);
}

function twinOf(mesh, look) {
  const material = twinMaterial(mesh.material, look);
  const twin = mesh.isSkinnedMesh
    ? new THREE.SkinnedMesh(mesh.geometry, material)
    : new THREE.Mesh(mesh.geometry, material);
  if (mesh.isSkinnedMesh) {
    twin.bindMode = mesh.bindMode;
    twin.bind(mesh.skeleton, mesh.bindMatrix);
  }
  twin.position.copy(mesh.position);
  twin.quaternion.copy(mesh.quaternion);
  twin.scale.copy(mesh.scale);
  twin.frustumCulled = false;
  twin.renderOrder = ORDER.xray;
  twin.castShadow = false;
  twin.userData.xray = true;
  twin.userData.source = mesh.material;
  return twin;
}

export function addTwins(root, look) {
  const meshes = [];
  root.traverse((part) => part.isMesh && !part.userData.xray && meshes.push(part));
  return meshes.map((mesh) => {
    const twin = twinOf(mesh, look);
    mesh.parent.add(twin);
    return twin;
  });
}

export function setTwins(twins, look) {
  for (const twin of twins) twin.material = twinMaterial(twin.userData.source, look);
}

export function showTwins(twins, shown) {
  for (const twin of twins) twin.visible = shown;
}

export function removeTwins(twins) {
  for (const twin of twins) twin.removeFromParent();
}
