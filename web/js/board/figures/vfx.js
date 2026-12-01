// The runner of the figures' effects: it steps every part (vfx-parts.js, pages.js) each frame and ends the
// ones that are over, with a small pool of point lights an effect may borrow to light the models round it.
// Ported from the old board3d/vfx/index.js without the screen veils and world spectacles.
//
//   makeVfx(scene, camera) -> vfx
//     {scene, camera, add(part) -> part, lamp() -> PointLight, frame(t), count(), dispose()}

import * as THREE from "../../../vendor/three/three.module.js";

// Point lights always in the scene (dark until an effect needs one), so no shader is built again.
const LAMPS = 3;
const MOST_PARTS = 400; // a storm of effects never piles up past this

export function makeVfx(scene, camera) {
  const parts = [];
  const lamps = [];
  for (let i = 0; i < LAMPS; i++) {
    const lamp = new THREE.PointLight(0xffffff, 0, 7, 1.6);
    lamp.userData.busy = false;
    lamps.push(lamp);
    scene.add(lamp);
  }
  let turn = 0;
  let last = null;

  function lamp() {
    const free = lamps.find((l) => !l.userData.busy) || lamps[turn++ % LAMPS];
    free.userData.busy = true;
    return free;
  }

  function add(part) {
    if (parts.length < MOST_PARTS) parts.push(part);
    else part.end();
    return part;
  }

  function frame(t) {
    const dt = last === null ? 0 : Math.min(0.1, (t - last) / 1000);
    last = t;
    for (let i = parts.length - 1; i >= 0; i--) {
      if (parts[i].step(t, dt)) continue;
      parts[i].end();
      parts.splice(i, 1);
    }
  }

  function dispose() {
    parts.splice(0).forEach((part) => part.end());
    for (const l of lamps) {
      l.intensity = 0;
      l.userData.busy = false;
      l.removeFromParent();
    }
  }

  return { scene, camera, add, lamp, frame, dispose, count: () => parts.length };
}
