// A thrown weapon lands on the target's square (docs/contracts.md section 3: after the hit or the miss, the
// thrower's `drop` with `thrown: true`). The weapon already flew: a copy of it left the hand at the blow and lies
// at the target's feet or past it (thing-rest.js). The drop puts the real prop where the copy lies and lets it
// settle onto its ground item's place: it flies once, and never falls a second time from the hand.
//
//   landThrown(board, f, slot, g) -> Promise    slot: the hand that let go (null: none did, a fresh prop)
//                                               g: the ground item of the state

import * as THREE from "../../../vendor/three/three.module.js";
import { unmountProp } from "./attach.js";
import { carry, freshProp } from "./cue-things.js";
import { disposeThing, propOfThing } from "./flying-things.js";
import { takeLanded } from "./thing-rest.js";

const SETTLE = 260; // ms it slides from where the copy lay onto its ground item's place

// Where the copy lies now, as the frame of a prop in the scene.
function frameOf(thing) {
  const prop = propOfThing(thing);
  prop.updateMatrixWorld(true);
  const position = new THREE.Vector3();
  const quaternion = new THREE.Quaternion();
  const scale = new THREE.Vector3();
  prop.matrixWorld.decompose(position, quaternion, scale);
  return { position, quaternion, scale: scale.x };
}

// With no copy (the throw was not seen here): over the middle of the target's square, low.
function overSquare(g, scale) {
  const position = new THREE.Vector3(g.cell[0] + 0.5, 0.3, g.cell[1] + 0.5);
  return { position, quaternion: new THREE.Quaternion(), scale };
}

export async function landThrown(board, f, slot, g) {
  const thing = takeLanded(board.vfx, f.id);
  const held = { item: g.item, skin: g.skin };
  const out = (slot && unmountProp(f.body, slot)) || (await freshProp(board, f, held));
  if (!out) {
    if (thing) disposeThing(thing);
    return;
  }
  const at = thing ? frameOf(thing) : overSquare(g, out.prop.scale.x);
  if (thing) disposeThing(thing);
  out.prop.position.copy(at.position);
  out.prop.quaternion.copy(at.quaternion);
  out.prop.scale.setScalar(at.scale);
  out.prop.visible = true;
  const rest = board.ground.restOf(out.design, g.cell, g.id);
  board.ground.adopt(g.id, out.prop, out.design, out.held);
  await carry(board, out.prop, () => rest, { ms: SETTLE });
}
