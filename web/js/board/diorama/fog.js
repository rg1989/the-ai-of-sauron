// The fog of war on the board (SPEC 8a): ground and scenery never seen are dark (near black, the painting still
// faintly there), known but not seen now is dimmed and cooler, seen is lit as painted. One small texture, SCALE
// texels a square (red: seen, green: known), the server's squares blurred (fog-soft.js) and read with a linear
// filter, so the edge of sight is a smooth curve fading over one to two squares, with no square steps. Past the map's
// edge everything melts into the far haze (edgeHaze, the preset's: ground.js setLook) over about eight squares; past
// the edge on the camera's side (edgeEye, ground.js setEye), where the wood steps aside (cutouts.js), over two and a
// half, so little of the mirrored painting shows there. A change fades over FADE ms: the texture walks toward its
// goals each frame. Every lit or painted thing of
// the board reads it through the same uniforms (the ground's room uniforms, room-light.js), so a roof or a wall in
// the dark is dark too.
//
//   makeFog(uniforms) -> {set(goals, W, H), frame(dt, still), levelAt(x, z) -> {seen, known}, active()}
//     uniforms: an object the fog adds its own to (fogMap, fogOn, edgeHaze, edgeEye); goals: fog-bits.js goalsOf,
//     or null
//   FOG_GLSL        the shader part: fogged(colour, square) -> the colour (in linear light) under the fog at a
//                   point (in squares); it needs `uniform vec2 grid` declared before it. A light that adds itself
//                   (beam.js) leaves edgeHaze unset (black): past the edge it fades out instead
//   foggedMaterial(material, uniforms) -> material   a material that is neither room-lit nor the ground (a card,
//                   a house's street face, a rock face) under the fog;
//                   uniforms: the ground's room uniforms

import * as THREE from "../../../vendor/three/three.module.js";
import { SCALE, softGoals } from "./fog-soft.js";

const FADE = 600; // ms for a change of the fog

export const FOG_GLSL = /* glsl */ `
uniform sampler2D fogMap;
uniform float fogOn;
uniform vec3 edgeHaze; // the far haze, in linear light (ground.js setLook): past the map's edge all melts into it
uniform vec2 edgeEye; // the flat way from the board toward the camera (ground.js setEye); (0, 0): none

vec3 fogged(vec3 colour, vec2 square) {
  vec2 past = max(-square, square - grid);
  // the land goes on into the haze; on the camera's side, where no wood stands past the edge, it melts sooner
  vec2 outward = max(square - grid, 0.0) - max(-square, 0.0);
  float facing = dot(outward, edgeEye) / max(length(outward), 0.0001);
  float reach = mix(9.0, 3.0, smoothstep(0.25, 0.55, facing));
  colour = mix(colour, edgeHaze, smoothstep(0.5, reach, max(past.x, past.y)));
  if (fogOn < 0.5) return colour;
  // the blurred field (fog-soft.js) is pulled in to the edge of sight and squared (light mixes in linear light),
  // so the dark starts at the last seen square's edge and fades over about a square: no half-lit band past a wall
  vec2 level = smoothstep(vec2(0.25), vec2(0.95), texture2D(fogMap, square / grid).rg);
  level *= level;
  float grey = dot(colour, vec3(0.3, 0.59, 0.11));
  vec3 dim = mix(vec3(grey), colour, 0.4) * vec3(0.11, 0.13, 0.21); // in linear light: about 40% on screen, cooler
  // about a sixth on screen (owner, 2026-11-22: "very, very dark, just so you get a sense of the geometry"): the
  // painting and the houses still there in shape; a bright thing (a glowing crystal) no brighter than pale ground,
  // so nothing shines through the dark
  float top = max(max(colour.r, colour.g), max(colour.b, 0.0001));
  vec3 dark = colour * 0.016 * min(1.0, 0.15 / top) + vec3(0.0004, 0.0005, 0.0009); // no pale ghosts
  return mix(dark, mix(dim, colour, level.r), level.g);
}
`;

function blank(W, H) {
  const texture = new THREE.DataTexture(new Uint8Array(W * H * 4), W, H);
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearFilter;
  texture.needsUpdate = true;
  return texture;
}

export function makeFog(uniforms) {
  uniforms.fogMap = { value: blank(1, 1) };
  uniforms.fogOn = { value: 0 };
  uniforms.edgeHaze = { value: new THREE.Vector3() };
  uniforms.edgeEye = { value: new THREE.Vector2() };
  let goals = null;
  let now = null; // Float32Array, as the texture shows it (0 to 255)
  let size = { W: 1, H: 1 };
  let moving = false;

  function set(next, W, H) {
    if (!next) {
      goals = null;
      uniforms.fogOn.value = 0;
      return;
    }
    const fresh = !goals || size.W !== W || size.H !== H;
    goals = softGoals(next, W, H);
    if (fresh) {
      size = { W, H };
      uniforms.fogMap.value.dispose();
      uniforms.fogMap.value = blank(W * SCALE, H * SCALE);
      now = Float32Array.from(goals); // the first field shows at once: no fade from black
      show();
    }
    uniforms.fogOn.value = 1;
    moving = true;
  }

  function show() {
    uniforms.fogMap.value.image.data.set(now);
    uniforms.fogMap.value.needsUpdate = true;
  }

  function frame(dt, still) {
    if (!moving || !goals) return;
    const step = still ? 255 : (255 * Math.max(dt, 0)) / FADE;
    let left = false;
    for (let i = 0; i < now.length; i++) {
      const gap = goals[i] - now[i];
      if (gap === 0) continue;
      now[i] += Math.sign(gap) * Math.min(Math.abs(gap), step);
      if (now[i] !== goals[i]) left = true;
    }
    show();
    moving = left;
  }

  // How seen and known a point is now (0 to 1 each); with no fog, everything is.
  function levelAt(x, z) {
    if (!goals) return { seen: 1, known: 1 };
    const w = size.W * SCALE;
    const cx = Math.min(w - 1, Math.max(0, Math.floor(x * SCALE)));
    const cz = Math.min(size.H * SCALE - 1, Math.max(0, Math.floor(z * SCALE)));
    const i = (cz * w + cx) * 4;
    return { seen: now[i] / 255, known: now[i + 1] / 255 };
  }

  return { set, frame, levelAt, active: () => !!goals };
}

const VERTEX_HEAD = `
varying vec3 vFogAt;
`;

const VERTEX_BODY = `
#ifdef USE_INSTANCING
vFogAt = (modelMatrix * instanceMatrix * vec4(transformed, 1.0)).xyz;
#else
vFogAt = (modelMatrix * vec4(transformed, 1.0)).xyz;
#endif
`;

export function foggedMaterial(material, uniforms) {
  const before = material.onBeforeCompile;
  material.onBeforeCompile = (shader, renderer) => {
    before?.call(material, shader, renderer);
    shader.uniforms.grid = uniforms.grid;
    shader.uniforms.fogMap = uniforms.fogMap;
    shader.uniforms.fogOn = uniforms.fogOn;
    shader.uniforms.edgeHaze = uniforms.edgeHaze;
    shader.uniforms.edgeEye = uniforms.edgeEye;
    shader.vertexShader = VERTEX_HEAD + shader.vertexShader;
    shader.vertexShader = shader.vertexShader.replace(
      "#include <project_vertex>",
      `#include <project_vertex>\n${VERTEX_BODY}`,
    );
    shader.fragmentShader = `uniform vec2 grid;\n${FOG_GLSL}\nvarying vec3 vFogAt;\n${shader.fragmentShader}`;
    shader.fragmentShader = shader.fragmentShader.replace(
      "#include <opaque_fragment>",
      "#include <opaque_fragment>\ngl_FragColor.rgb = fogged(gl_FragColor.rgb, vFogAt.xz);",
    );
  };
  const key = material.customProgramCacheKey?.call(material) ?? "";
  material.customProgramCacheKey = () => `${key}|board-fogged`;
  return material;
}
