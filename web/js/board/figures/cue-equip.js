// The equip cue (docs/heroes.md section 4): a hero changes what it holds. What left a hand goes into the pack (it
// shrinks into the hip), then what came to a hand comes out of it (it grows from the hip into the hand), so the new
// thing is in the hand at the cue, not before. A weapon moved from one hand to the other does both. Worn armour is
// on the model itself: the beat's state shows it (the sync arms the figure anew when what is worn changed).
//
//   equip(board, beat) -> Promise       board: index.js (now, ready, vfx, catalog)

import * as THREE from "../../../vendor/three/three.module.js";
import { mountProp, unmountProp } from "./attach.js";
import { equipMoves, figureIn } from "./cue-rules.js";
import { carry, freshProp, handRest, inHandScale } from "./cue-things.js";
import { heldKey } from "./figure.js";

const STOW_MS = 380;
const DRAW_MS = 460;
const LIFT = 0.12; // squares it rises on its short way
const TINY = 0.01;

// The hip of the figure in the scene: where the pack is.
function hipRest(f, prop) {
  const position = f.body.stand.getWorldPosition(new THREE.Vector3());
  position.y += f.h * 0.42;
  return { position, quaternion: prop.quaternion.clone(), scale: TINY };
}

async function stow(board, f, slot) {
  const out = unmountProp(f.body, slot);
  if (!out) return; // a hand the model showed nothing in
  await carry(board, out.prop, () => hipRest(f, out.prop), { ms: STOW_MS, lift: LIFT });
  out.prop.removeFromParent();
}

async function draw(board, f, slot, held) {
  const thing = await freshProp(board, f, held);
  if (!thing) return; // a thing the model itself shows
  const { prop, design } = thing;
  prop.userData.inHand = inHandScale(f, design);
  const hip = hipRest(f, prop);
  prop.position.copy(hip.position);
  prop.scale.setScalar(TINY);
  await carry(board, prop, () => handRest(f, slot, prop), { ms: DRAW_MS, lift: LIFT });
  try {
    mountProp(f.body, slot, prop, design, held);
  } catch (e) {
    prop.removeFromParent(); // the board was out of step: the state arms the hand
    throw e;
  }
}

export async function equip(board, beat) {
  const f = await board.ready(beat.who);
  const after = figureIn(beat.state, beat.who);
  if (!after) throw new Error(`an equip of ${beat.who} has no figure in its state`);
  const { gone, came, worn } = equipMoves(f.snap, after);
  if (!worn) f.armed = heldKey(after); // the hands are played here; a change of what is worn re-arms at the sync
  await Promise.all(gone.map((slot) => stow(board, f, slot)));
  await Promise.all(came.map((slot) => draw(board, f, slot, after.holds[slot])));
}
