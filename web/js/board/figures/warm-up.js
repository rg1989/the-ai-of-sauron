// Every effect's shaders are built once when the board starts, not on the first blow: a shader built
// mid-fight stalls the frame (seconds on a software renderer). The effects are made in a scene of their own,
// compiled with the board's lights (renderer.compile with a target scene), and thrown away.
//
//   warmUp(stage)

import * as THREE from "../../../vendor/three/three.module.js";
import { USES } from "./attack-moves.js";
import { arrowThing, disposeThing } from "./flying-things.js";
import { landHit, puffAt, whiff } from "./impact-looks.js";
import { bolt } from "./spell-looks.js";
import { strip } from "./toon-parts.js";
import { healLight } from "./heal-looks.js";
import { burstPages } from "./pages.js";

export function warmUp(stage) {
  const scene = new THREE.Scene();
  const parts = [];
  const lamp = new THREE.PointLight(0xffffff, 0);
  const vfx = {
    scene,
    camera: stage.camera,
    add: (part) => parts.push(part) && part,
    lamp: () => lamp,
  };
  const a = { x: 0, z: 0, h: 1, hand: null };
  const b = { x: 1, z: 0, h: 1, hand: null };
  for (const use of Object.keys(USES)) {
    landHit(vfx, b, { use, from: a });
    whiff(vfx, a, b, { use });
  }
  puffAt(vfx, [1, 0, 0], 0.5);
  for (const name of ["twang", "whoosh"])
    parts.push(strip(scene, stage.camera, [1, 0.5, 0], { name, size: 1 }));
  const arrow = arrowThing(1);
  scene.add(arrow);
  bolt(vfx, a, b);
  burstPages(vfx, a, () => null);
  healLight(vfx, b);
  stage.renderer.compile(scene, stage.camera, stage.scene);
  for (const part of parts) part.end();
  disposeThing(arrow);
}
