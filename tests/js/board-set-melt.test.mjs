// set-melt.js melted(): a model shrunk with meshopt keeps its positions quantized (normalized 16-bit numbers in
// -1..1, dequantized by its node's scale). Melting writes each mesh's world matrix into its shape, so the shape
// must become plain floats first, or every vertex is clamped to -1..1 (the made pie pile stood at the origin).
import assert from "node:assert/strict";
import test from "node:test";

import * as THREE from "../../web/vendor/three/three.module.js";
import { melted } from "../../web/js/board/diorama/set-melt.js";

const MATERIAL = new THREE.MeshStandardMaterial(); // one model: its copies share the material

function quantizedPiece(x, z) {
  const shape = new THREE.BufferGeometry();
  const q = new Int16Array([0, 0, 0, 32767, 0, 0, 0, 32767, 0]);
  shape.setAttribute("position", new THREE.BufferAttribute(q, 3, true));
  const mesh = new THREE.Mesh(shape, MATERIAL);
  mesh.userData = { cloth: "", bright: 1, tint: "", emit: 0 };
  const group = new THREE.Group();
  group.add(mesh);
  group.scale.setScalar(0.5);
  group.position.set(x, 0, z);
  return group;
}

test("a quantized model melts where it stands, not clamped to -1..1", () => {
  const out = melted([quantizedPiece(7.5, 8.5), quantizedPiece(20, 3)], null);
  const meshes = out.children.filter((c) => c.isMesh);
  assert.equal(meshes.length, 1);
  meshes[0].geometry.computeBoundingBox();
  const box = meshes[0].geometry.boundingBox;
  assert.ok(Math.abs(box.min.x - 7.5) < 1e-3, `min x ${box.min.x}`);
  assert.ok(Math.abs(box.max.x - 20.5) < 1e-3, `max x ${box.max.x}`);
  assert.ok(Math.abs(box.max.z - 8.5) < 1e-3, `max z ${box.max.z}`);
  assert.ok(Math.abs(box.max.y - 0.5) < 1e-3, `max y ${box.max.y}`);
});
