// The look of a set part that glows of itself (a crystal; its part's "emit"), moved out of set-melt.js as it was.
//
//   shining(material, emit)   the material, already lit by the room (room-light.js), made a crystal with light inside

import * as THREE from "../../../vendor/three/three.module.js";

// A crystal is deep coloured, its light deeper still: never a pale or white plastic; a third of its own pale tint
// kept, so a magenta is a jewel's magenta and not a flat full one.
export function shining(material, emit) {
  const own = material.color.clone();
  const deep = deepened(own);
  material.emissive
    .copy(deep)
    .lerp(own, 0.35)
    .multiplyScalar(emit * 1.5);
  material.color.copy(deep).multiplyScalar(0.32); // the cave's light on it is little: its own light is most
  glowsWithin(material);
}

// A colour made deeper: each channel by how much it leads (a pale blue becomes a deep blue), as bright at its top.
function deepened(colour) {
  const top = Math.max(colour.r, colour.g, colour.b, 0.001);
  const floor = Math.min(colour.r, colour.g, colour.b);
  const k = (c) => Math.max(0, (c - floor * 0.85) / (top - floor * 0.85 + 0.001)) ** 1.5 * top;
  return new THREE.Color(k(colour.r), k(colour.g), k(colour.b));
}

// A thing that glows of itself (a crystal) is cut stone with light inside: flat facets (each its own shade of the
// cave's light), the glow brightest in the facets that look at the eye and dark at the edge-on ones, so its facets
// and edges read. Its own lamp (set glows) lights the floor round it, not its own faces, and its colour is softly
// held under its brightest so it never clips to flat colour or white.
const CRYSTAL_TONE = /* glsl */ `
float crystalTop = max(max(gl_FragColor.r, gl_FragColor.g), max(gl_FragColor.b, 0.0001));
gl_FragColor.rgb *= 0.95 / (0.95 + 0.4 * crystalTop);
gl_FragColor.rgb = fogged(gl_FragColor.rgb, vRoomAt.xz);`;

// In view space: a cut stone with light inside, deep at its foot and paler toward its tip. Each flat facet is its own shade (a seeded strength from its
// direction), so neighbouring facets never read as one smooth plastic face; a facet that looks at the eye shows the
// deep colour from within (the core), an edge-on one catches the cave's light as a paler rim; a facet turned up is
// a little brighter, and one turned to the light above has a glint.
const CRYSTAL_FACETS = /* glsl */ `
vec3 facetN = normalize(normal);
vec3 facetW = normalize((vec4(facetN, 0.0) * viewMatrix).xyz);
float within = abs(dot(facetN, normalize(vViewPosition)));
float facetOwn = 0.5 + 0.5 * sin(dot(facetW, vec3(23.1, 41.7, 17.3)) + 1.3);
float lift = clamp(facetW.y * 0.5 + 0.5, 0.0, 1.0);
vec3 inner = totalEmissiveRadiance;
vec3 pale = mix(inner, vec3(max(inner.r, max(inner.g, inner.b))), 0.5);
float core = within * within;
float rim = pow(1.0 - within, 2.0);
// deep and dim at its foot, its colour rising paler and brighter to the tip: light inside a stone
vec3 grown = mix(inner * 0.45, pale * 1.3, smoothstep(0.0, 1.0, vRise));
// a fracture or two inside, catching the light: thin pale bands across the stone, a little different on each facet
float fracture = pow(abs(sin(vRise * 7.0 + dot(vRoomAt.xz, vec2(4.3, 2.9)) + facetOwn * 3.0)), 18.0);
diffuseColor.rgb *= 0.5; // a dark glassy body: the light is inside it, not on it
totalEmissiveRadiance = grown * (0.15 + 1.7 * core) * (0.25 + 1.5 * facetOwn) * (0.6 + 0.6 * lift);
totalEmissiveRadiance += pale * (rim * (0.25 + 0.6 * facetOwn) * 0.7 + fracture * 0.35);
float glint = pow(max(dot(facetN, normalize((viewMatrix * vec4(-0.35, 1.0, 0.45, 0.0)).xyz)), 0.0), 8.0);
totalEmissiveRadiance += pale * glint * 0.9;`;

function glowsWithin(material) {
  material.flatShading = true;
  if (material.roughness !== undefined) material.roughness = Math.max(material.roughness, 0.35);
  const before = material.onBeforeCompile;
  material.onBeforeCompile = (shader, renderer) => {
    before?.call(material, shader, renderer);
    shader.vertexShader = `attribute float rise;\nvarying float vRise;\n${shader.vertexShader}`.replace(
      "#include <begin_vertex>",
      "#include <begin_vertex>\nvRise = rise;",
    );
    shader.fragmentShader = `varying float vRise;\n${shader.fragmentShader}`
      .replace("#include <emissivemap_fragment>", `#include <emissivemap_fragment>\n${CRYSTAL_FACETS}`)
      .replace("* lampSoft(lampLight(vRoomAt", "* 0.18 * lampSoft(lampLight(vRoomAt")
      .replace("gl_FragColor.rgb = fogged(gl_FragColor.rgb, vRoomAt.xz);", CRYSTAL_TONE);
  };
  const key = material.customProgramCacheKey();
  material.customProgramCacheKey = () => `${key}|within5`;
}
