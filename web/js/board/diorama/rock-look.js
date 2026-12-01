// How rock looks (terrain.js): no tile may show from the play camera. The faces read their painting twice, the
// second time shifted, and blend the two by a slow noise over the world, and a larger noise darkens and lightens
// whole stretches of rock, so the cave reads as one carved mass and not as wallpaper. The top of the rock wears the
// walls' rough rock (roughOf) through the sunk look (rock-sunk-look.js), which takes this file's noise.
//
//   faceLook(material, {rough, high, from, tallRough})   a rock face: its painting (with the pebbles at its foot) up to
//                          `high` squares above `from`, and above that the rough rock (roughOf), which runs on from the
//                          painting's top with no seam; tallRough: squares one repeat of the rough rock covers
//   roughOf(image, plain) -> texture   a wall painting without its foot (the bottom `plain` of it), and above it the
//                          same again upside down, so it repeats both ways with no seam
//   paintedLook(material, at, {edge, broad})   any painting that repeats over a large face (a thatch, a tent's canvas, a slate
//                          roof): read twice, the second shifted, blended by a slow noise over the world, and lighter
//                          and darker in large patches, so no tile shows; at: the varying with the world point
//                          ("vFogAt" on a fogged material, fog.js; "vRoomAt" on a room-lit one); edge: the
//                          eaves' height, below which a thatch is weathered darker; broad: how fine its patches are
//   NOISE_GLSL             the GLSL noise of these looks: rockHash, rockNoise, rockFbm(p) -> 0 to 1
//
// faceLook chains onto a room-lit material (room-light.js): it reads its varying vRoomAt (the point in the world).

import * as THREE from "../../../vendor/three/three.module.js";

export const NOISE_GLSL = /* glsl */ `
float rockHash(vec2 p) {
  return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}
float rockNoise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  float a = rockHash(i);
  float b = rockHash(i + vec2(1.0, 0.0));
  float c = rockHash(i + vec2(0.0, 1.0));
  float d = rockHash(i + vec2(1.0, 1.0));
  return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}
float rockFbm(vec2 p) {
  return 0.55 * rockNoise(p) + 0.3 * rockNoise(p * 2.13 + 7.1) + 0.15 * rockNoise(p * 4.37 + 3.3);
}
`;

// One look chained after the material's own onBeforeCompile (the room light).
function chain(material, key, uniforms, head, mapBody) {
  const before = material.onBeforeCompile;
  const beforeKey = material.customProgramCacheKey();
  material.onBeforeCompile = (shader, renderer) => {
    before?.call(material, shader, renderer);
    Object.assign(shader.uniforms, uniforms);
    shader.fragmentShader = `${NOISE_GLSL}\n${head}\n${shader.fragmentShader}`
      .replace("#include <map_fragment>", mapBody)
      .replace("#include <emissivemap_fragment>", "totalEmissiveRadiance *= rockSample.rgb * rockMacro;");
  };
  material.customProgramCacheKey = () => `${beforeKey}|${key}`;
  return material;
}

const FACE_BODY = /* glsl */ `
float rockAlong = vMapUv.x;
float rockUp = vRoomAt.y - rockFrom;
float rockMix = smoothstep(0.3, 0.7, rockFbm(vRoomAt.xz * 0.33 + vRoomAt.y * 0.2));
vec4 rockA;
vec4 rockB;
if (rockUp < rockHigh) {
  rockA = texture2D(map, vec2(rockAlong, rockUp / rockHigh));
  rockB = texture2D(map, vec2(rockAlong + 0.47, rockUp / rockHigh));
} else {
  float v = (rockUp - rockHigh) / rockTallRough;
  rockA = texture2D(roughMap, vec2(rockAlong, v));
  rockB = texture2D(roughMap, vec2(rockAlong + 0.47, v));
}
vec4 rockSample = mix(rockA, rockB, rockMix);
float rockMacro = 0.62 + 0.62 * rockFbm(vRoomAt.xz * 0.17 + vec2(vRoomAt.y * 0.4, 0.0));
diffuseColor.rgb *= rockSample.rgb * rockMacro;
`;

export function faceLook(material, { rough, high, from, tallRough }) {
  const uniforms = {
    roughMap: { value: rough },
    rockHigh: { value: high },
    rockFrom: { value: from },
    rockTallRough: { value: tallRough },
  };
  const head =
    "uniform sampler2D roughMap;\nuniform float rockHigh;\nuniform float rockFrom;\nuniform float rockTallRough;";
  return chain(material, "rock-face", uniforms, head, FACE_BODY);
}

export function roughOf(image, plain) {
  const w = image.width;
  const h = Math.round(image.height * (1 - plain));
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h * 2;
  const pen = canvas.getContext("2d");
  pen.drawImage(image, 0, 0, w, h, 0, 0, w, h);
  pen.translate(0, h * 2);
  pen.scale(1, -1);
  pen.drawImage(image, 0, 0, w, h, 0, 0, w, h);
  const texture = new THREE.CanvasTexture(canvas);
  texture.wrapS = THREE.RepeatWrapping;
  texture.wrapT = THREE.RepeatWrapping;
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

export function paintedLook(material, at, { edge = null, broad = 0.42 } = {}) {
  const before = material.onBeforeCompile;
  const key = material.customProgramCacheKey();
  // a thatch's lower edge (at `edge` squares up: its eaves) is weathered darker and greyer, as old straw is
  const eaves =
    edge === null
      ? ""
      : `diffuseColor.rgb *= mix(0.58, 1.0, smoothstep(${edge.toFixed(2)}, ${(edge + 0.7).toFixed(2)}, ${at}.y));`;
  material.onBeforeCompile = (shader, renderer) => {
    before?.call(material, shader, renderer);
    shader.fragmentShader = `${NOISE_GLSL}\n${shader.fragmentShader}`.replace(
      "#include <map_fragment>",
      `#ifdef USE_MAP
      float lookMix = smoothstep(0.32, 0.68, rockFbm(${at}.xz * ${broad.toFixed(2)} + ${at}.y * 0.31));
      vec4 lookA = texture2D(map, vMapUv);
      vec4 lookB = texture2D(map, vMapUv * vec2(0.91, 1.13) + vec2(0.37, 0.53));
      diffuseColor *= mix(lookA, lookB, lookMix);
      float lookAge = rockFbm(${at}.xz * ${(broad * 1.3).toFixed(2)} + ${at}.y * 0.4 + 9.0); // weathered patches
      vec3 lookGrey = vec3(dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11)));
      diffuseColor.rgb = mix(diffuseColor.rgb, lookGrey * 0.9, 0.24 * (1.0 - smoothstep(0.3, 0.6, lookAge)));
      diffuseColor.rgb *= 0.72 + 0.5 * lookAge;
      ${eaves}
      #endif`,
    );
  };
  material.customProgramCacheKey = () => `${key}|painted-look${edge ?? ""}|${broad}`;
  return material;
}
