// Parts of a model's mesh that the game hides: a prop baked into the figure that it now holds as a real prop
// instead (Roman's staff on his back; Gorp's pie on his palm). Ported from the old board3d/hide-parts.js.
// Each part is a capsule in the mesh's own space, listed in its figures.json entry ("hide"); every triangle
// whose three corners lie inside it is left out.
//
//   hideParts(scene, capsules)
//     capsules: [{from: [x, y, z], to: [x, y, z], radius, end, end_radius}] in the mesh's space: `end` is how
//     far from `from` the wider `end_radius` reaches (a staff's crystal)

import * as THREE from "../../../vendor/three/three.module.js";

function insideOf(capsule) {
  const a = new THREE.Vector3(...capsule.from);
  const b = new THREE.Vector3(...capsule.to);
  const length = a.distanceTo(b);
  const along = b.clone().sub(a).normalize();
  const p = new THREE.Vector3();
  const q = new THREE.Vector3();
  return (at, i) => {
    p.fromBufferAttribute(at, i);
    const s = p.clone().sub(a).dot(along);
    if (s < -0.06 || s > length + 0.03) return false;
    q.copy(a).addScaledVector(along, Math.max(0, Math.min(length, s)));
    const reach = s < (capsule.end || 0) ? capsule.end_radius || capsule.radius : capsule.radius;
    return p.distanceTo(q) < reach;
  };
}

export function hideParts(scene, capsules) {
  if (!capsules?.length) return;
  const tests = capsules.map(insideOf);
  scene.traverse((part) => {
    const g = part.isMesh && part.geometry;
    if (!g) return;
    if (!g.index) throw new Error("a mesh to cut parts from has no index");
    const at = g.attributes.position;
    const hidden = (i) => tests.some((inside) => inside(at, i));
    const kept = [];
    const index = g.index.array;
    for (let i = 0; i < index.length; i += 3) {
      if (hidden(index[i]) && hidden(index[i + 1]) && hidden(index[i + 2])) continue;
      kept.push(index[i], index[i + 1], index[i + 2]);
    }
    g.setIndex(kept);
  });
}
