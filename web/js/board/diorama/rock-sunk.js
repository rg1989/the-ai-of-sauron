// The rock's sinking on the screen (rock-sink.js): the rock's faces and top, and what stands on the rock or leans on
// it, are pressed down in their vertex shaders, so the rock sinks on the eye's side of the look point and stands
// past it, with no seam between the two. Their shadows sink with them (a depth material of their own).
//
//   sinkUniforms(tall) -> uniforms         one set per part; the meshes' own points are in the world (no transform)
//   setSink(uniforms, view)                view: terrain.js sink's view (level, focus, toward, hold)
//   sinking(material, uniforms, whole) -> material   chains onto the material's shader; whole: each piece sinks as
//                                          the rock where it meets it (its "anchor" attribute, set-melt.js), so a
//                                          ladder or a collar on a slope of the sinking rock is never sheared
//   sinkingMesh(mesh, uniforms, whole)     its material and its shadow sink

import * as THREE from "../../../vendor/three/three.module.js";
import { SINK_GLSL, STUB } from "./rock-sink.js";

export function sinkUniforms(tall) {
  return {
    sinkView: { value: new THREE.Vector4(0, 0, 0, 0) },
    sinkShape: { value: new THREE.Vector3(0, Math.max(tall, STUB + 0.01), STUB) },
    sinkHold: { value: new THREE.Vector3(0, 0, 0) }, // x, z, radius: rock that sinks as one round a shaft
  };
}

export function setSink(uniforms, view) {
  uniforms.sinkView.value.set(view.focus[0], view.focus[1], view.toward[0], view.toward[1]);
  uniforms.sinkShape.value.x = view.level;
  const [x, z, radius] = view.hold || [0, 0, 0];
  uniforms.sinkHold.value.set(x, z, radius); // what stands on the rock sinks as the rock where it stands
}

export function sinking(material, uniforms, whole = false) {
  const line = whole ? "attribute vec2 anchor;\n" : "";
  const sink = whole
    ? "transformed = sunkPiece(transformed, anchor);"
    : "transformed = sunkPoint(transformed);";
  const before = material.onBeforeCompile;
  material.onBeforeCompile = (shader, renderer) => {
    before?.call(material, shader, renderer);
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = `${line}${SINK_GLSL}\n${shader.vertexShader}`.replace(
      "#include <begin_vertex>",
      `#include <begin_vertex>\n${sink}`,
    );
  };
  const key = material.customProgramCacheKey();
  material.customProgramCacheKey = () => `${key}|sink${whole ? "-whole" : ""}`;
  return material;
}

export function sinkingMesh(mesh, uniforms, whole = false) {
  sinking(mesh.material, uniforms, whole);
  const depth = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
  mesh.customDepthMaterial = sinking(depth, uniforms, whole);
}
