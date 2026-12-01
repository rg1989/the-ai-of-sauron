// How the top of a cave's rock looks, standing or sunk (rock-sink.js, rock-sunk.js): one rock with the walls' own
// painting (their rough rock, rock-look.js roughOf), darker, so the top reads as the same rock as its faces and never
// as a flat table nor as a second material. Where it is sunk it is cut rock lying low in front of the room: its low
// ledges rise (rock-top.js reliefOf, the attributes "relief" and "reliefNormal" laid on by rock-lid.js), a lit lip
// runs along its rim where it meets the room's floor, and it falls off softly into the dark away from the room.
// Where the sink bends the top into a slope (from the sunk rock up to the standing rock, round a shaft's collar) the
// slope is lit as the slope it is (its normal follows the sink) and painted as a face of the rock, never stretched.
// All in the shader: nothing is rebuilt while the camera moves.
//
//   sunkTone(rim, sunk) -> factor      how much lighter (above 1) or darker the top is at `rim` squares from its
//                                      rim, sunk that far (0 to 1); 1 where it stands
//   sunkLook(material, wall) -> material   chains the look onto the top's material; wall: {rough, along, up}: the
//                                      walls' rough painting and the squares one repeat of it covers along and up a
//                                      face. It reads the lid's varying vRim (rock-lid.js), the room light's vRoomAt
//                                      (room-light.js) and the sink's sunkOf, sinkShape (rock-sink.js SINK_GLSL, which
//                                      rock-sunk.js sinking() puts in); it brings its own noise (rock-look.js NOISE_GLSL)
//   LIP_STONE, FALL_TO, FAR, RIM_REACH   RIM_REACH: how far from the rim the lid must measure (rock-lid.js)

import * as THREE from "../../../vendor/three/three.module.js";
import { NOISE_GLSL } from "./rock-look.js";

const LIP = 0.7; // how much lighter the sunk top is by the room than further out: the room's light on it
const LIP_FROM = 0.03; // squares from the rim: the lip at its brightest up to here
const LIP_TO = 1.2; // and gone here
const EDGE_TO = 0.14; // squares: the worn edge of the cut, pale stone where the room's light catches it
export const LIP_STONE = [0.3, 0.235, 0.17]; // its colour (linear light): the floor's warm stone, a little darker
const FALL_FROM = 1.5; // squares from the rim where the sunk top starts to fall off into the dark
export const FALL_TO = 6.0; // and is as dark as it goes
export const FAR = 0.45; // how dark that is, against the rock by the room
export const RIM_REACH = FALL_TO + 0.5;
const WALL = 0.95; // the walls' painting on the top, darker than on a face
const WIDER = 1.3; // and this much larger on the flat: it is seen from above, as larger blocks
const CRACK = [0.09, 0.06, 0.045]; // a crystal of the painting becomes the dark brown of its cracks (linear light)
const STEEP = [0.45, 0.8]; // from a normal this upright (its y) the top is painted as seen from above
const BUMP = 0.16; // how much the painting's light and dark stand up and sink in under the lamps (its form)
const FORM = [0.5, 0.75]; // the sunk top lit from the room's side: a face away from the room this dark, up to this

const smooth = (a, b, v) => {
  const k = Math.min(1, Math.max(0, (v - a) / (b - a)));
  return k * k * (3 - 2 * k);
};

export function sunkTone(rim, sunk) {
  const lip = 1 + LIP * (1 - smooth(LIP_FROM, LIP_TO, rim));
  const fall = 1 + (FAR - 1) * smooth(FALL_FROM, FALL_TO, rim);
  return 1 + (lip * fall - 1) * Math.min(1, Math.max(0, sunk));
}

const f = (v) => v.toFixed(3);
const vec3 = (rgb) => `vec3(${rgb.map(f).join(", ")})`;

// The normal of the top as the sink bends it. The top stands at height h (its lumps' slope sb, from objectNormal);
// sunk by s it stands at h * keep below the rock's height (or h - tall * (1 - keep) above it, rock-sink.js sunkBy),
// keep = 1 - s * k, and its ledges rise by s * relief (their slope sr, from reliefNormal): the slope of all that,
// with the sink's own slope found a little to each side.
const VERTEX_HEAD = /* glsl */ `
attribute float relief;
attribute vec3 reliefNormal;
varying float vSunk;
varying vec3 vSunkNormal;
vec2 slopeOf(vec3 n) {
  return -n.xz / max(n.y, 0.05);
}
vec3 sunkNormal(vec3 p, vec3 lumps, vec3 raised, float rise) {
  const float e = 0.06;
  float s = sunkOf(p.xz);
  vec2 ds = vec2(sunkOf(p.xz + vec2(e, 0.0)) - sunkOf(p.xz - vec2(e, 0.0)),
    sunkOf(p.xz + vec2(0.0, e)) - sunkOf(p.xz - vec2(0.0, e))) / (2.0 * e);
  float k = (sinkShape.y - sinkShape.z) / sinkShape.y;
  vec2 sb = slopeOf(lumps);
  vec2 slope = p.y <= sinkShape.y ? sb * (1.0 - s * k) - p.y * k * ds : sb - sinkShape.y * k * ds;
  slope += (slopeOf(raised) - sb) * s + rise * ds;
  return normalize(vec3(-slope.x, 1.0, -slope.y));
}
`;

const NORMAL_BODY = /* glsl */ `
float sunkShare = sunkHere(position);
objectNormal = sunkNormal(position, objectNormal, reliefNormal, relief);
vSunkNormal = objectNormal;
`;

// The ledges rise just before the point is projected (after the sink has pressed the top down).
const RISE_BODY = /* glsl */ `
transformed.y += sunkShare * relief;
vSunk = sunkShare;
`;

const FRAGMENT_HEAD = /* glsl */ `
${NOISE_GLSL}uniform sampler2D sunkWall;
uniform vec2 sunkRepeat;
uniform vec4 sinkView; // the look point and the way to the eye (rock-sunk.js)
varying float vSunk;
varying vec3 vSunkNormal;
// how far a read of the walls' painting is from a line where it turns upside down (rock-look.js roughOf)
float sunkMirror(float v) {
  float folded = fract(v * 2.0);
  return min(folded, 1.0 - folded);
}
float sunkTone(float rim, float sunk) {
  float lip = 1.0 + ${f(LIP)} * (1.0 - smoothstep(${f(LIP_FROM)}, ${f(LIP_TO)}, rim));
  float fall = mix(1.0, ${f(FAR)}, smoothstep(${f(FALL_FROM)}, ${f(FALL_TO)}, rim));
  return mix(1.0, lip * fall, clamp(sunk, 0.0, 1.0));
}
`;

// The walls' rough rock: on the flat seen from above, read twice (the second turned and shifted) and blended by a
// slow noise, so no tile shows; on a slope as a face, read along it (as the walls are) from the two sides it may
// face, so it is never stretched down the slope. Its crystals are left out, as a scatter of small bright marks over
// a large top reads as confetti, not rock. A broad gentle tone (rockMacro) darkens and lightens whole stretches.
const FRAGMENT_BODY = /* glsl */ `
float rockMacro = 0.8 + 0.35 * rockFbm(vRoomAt.xz * 0.11 + 4.0); // broad and gentle: no smoky blotches
vec3 sunkN = normalize(vSunkNormal);
vec2 sunkAt = vRoomAt.xz;
vec2 sunkTurned = mat2(0.8, -0.6, 0.6, 0.8) * sunkAt + vec2(0.41, 0.73);
vec2 sunkUvA = sunkAt / (sunkRepeat * ${f(WIDER)});
vec2 sunkUvB = sunkTurned / (sunkRepeat * ${f(WIDER * 0.87)});
float sunkPick = (sunkMirror(sunkUvB.y) - sunkMirror(sunkUvA.y)) + 0.3 * (rockFbm(sunkAt * 0.23 + 1.7) - 0.5);
vec3 sunkPaint = mix(texture2D(sunkWall, sunkUvA).rgb, texture2D(sunkWall, sunkUvB).rgb, smoothstep(-0.07, 0.07, sunkPick));
vec3 sunkSideX = texture2D(sunkWall, vec2(vRoomAt.z, vRoomAt.y) / sunkRepeat).rgb;
vec3 sunkSideZ = texture2D(sunkWall, vec2(vRoomAt.x, vRoomAt.y) / sunkRepeat).rgb;
vec2 sunkFacing = abs(sunkN.xz) + 0.001;
vec3 sunkSide = (sunkSideX * sunkFacing.x + sunkSideZ * sunkFacing.y) / (sunkFacing.x + sunkFacing.y);
sunkPaint = mix(sunkSide, sunkPaint, smoothstep(${f(STEEP[0])}, ${f(STEEP[1])}, sunkN.y));
float sunkGem = smoothstep(-0.02, 0.06, sunkPaint.b - sunkPaint.g); // a crystal of the walls (pink, blue): not on top
sunkPaint = mix(sunkPaint, ${vec3(CRACK)}, sunkGem) * ${f(WALL)} * rockMacro;
float sunkLift = dot(sunkPaint, vec3(0.3, 0.59, 0.11)); // its light stands up, its dark cracks sink in
vec3 sunkDx = dFdx(vRoomAt);
vec3 sunkDy = dFdy(vRoomAt);
vec3 sunkR1 = cross(sunkDy, sunkN);
vec3 sunkR2 = cross(sunkN, sunkDx);
float sunkDet = dot(sunkDx, sunkR1);
vec3 sunkGrad = sign(sunkDet) * ${f(BUMP)} * (dFdx(sunkLift) * sunkR1 + dFdy(sunkLift) * sunkR2);
vec3 sunkLampNormal = normalize(abs(sunkDet) * sunkN - sunkGrad);
normal = normalize((viewMatrix * vec4(sunkLampNormal, 0.0)).xyz);
float sunkEdge = (1.0 - smoothstep(0.0, ${f(EDGE_TO)}, vRim)) * smoothstep(0.5, 1.0, vSunk) * smoothstep(0.7, 0.9, sunkN.y);
float sunkGrain = dot(sunkPaint, vec3(0.3, 0.59, 0.11)) / ${f(WALL * 0.3)};
vec3 sunkLip = ${vec3(LIP_STONE)} * clamp(0.75 + 0.25 * sunkGrain, 0.6, 1.2);
sunkPaint = mix(sunkPaint, sunkLip, sunkEdge);
diffuseColor.rgb = diffuse * sunkPaint;
totalEmissiveRadiance = emissive * sunkPaint;
vec3 sunkFromRoom = normalize(vec3(-sinkView.z, 1.0, -sinkView.w)); // the room lies past the look point
float sunkForm = ${f(FORM[0])} + ${f(FORM[1])} * max(dot(sunkLampNormal, sunkFromRoom), 0.0);
float sunkShade = sunkTone(vRim, vSunk) * mix(1.0, sunkForm, clamp(vSunk, 0.0, 1.0));
diffuseColor.rgb *= sunkShade;
totalEmissiveRadiance *= sunkShade;
`;

// Before the lights: the painting, the tone and the lip reach the lamps' light and the painting's own glow alike. Its
// ledges and the painting's relief take the light from the room's side (sunkForm), so the sunk top has form even
// where no lamp reaches it.
export function sunkLook(material, wall) {
  const before = material.onBeforeCompile;
  const key = material.customProgramCacheKey();
  const uniforms = {
    sunkWall: { value: wall.rough },
    sunkRepeat: { value: new THREE.Vector2(wall.along, wall.up) },
  };
  material.onBeforeCompile = (shader, renderer) => {
    before?.call(material, shader, renderer);
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = `${VERTEX_HEAD}${shader.vertexShader}`
      .replace("#include <beginnormal_vertex>", `#include <beginnormal_vertex>\n${NORMAL_BODY}`)
      .replace("#include <project_vertex>", `${RISE_BODY}\n#include <project_vertex>`);
    shader.fragmentShader = `${FRAGMENT_HEAD}${shader.fragmentShader}`
      .replace("#include <lights_lambert_fragment>", `${FRAGMENT_BODY}\n#include <lights_lambert_fragment>`)
      .replaceAll("normalize(vRoomNormal)", "sunkLampNormal"); // the room's lamps light its form too
  };
  material.customProgramCacheKey = () => `${key}|sunk-look`;
  return material;
}
