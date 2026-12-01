// The cues that move things between hands and the ground (docs/contracts.md section 3): a drop (the held prop
// leaves the hand bone, falls onto the square and lies there as the ground item), a pick-up (the ground item
// rises into the hand that now holds it) and a give (the prop is handed over in an arc). Which hand is the
// one whose item changed between the figure as the board shows it and the figure in the beat's state
// (cue-rules.js). The server also gives from a hero's pack and a person's stock (Maple's pies) and drops from a
// hero's pack (game/table/stage_things.py): then no hand let go, and the thing comes out at the right hand.
//
//   drop(board, beat), pickUp(board, beat), give(board, beat) -> Promise
//   dropSlot(board, f, slot, g) -> Promise     one held prop falls to be the ground item g (a burst drops
//                                              them all); slot null: it comes out of the pack
//   board: index.js (now, ready, vfx, ground, catalog)
//   carry(board, prop, to(), {ms, fall?, lift?}), handRest(f, slot, prop), inHandScale(f, design),
//   freshProp(board, f, held) -> {prop, design, held} | null     shared with cue-equip.js

import * as THREE from "../../../vendor/three/three.module.js";
import { roomLit } from "../diorama/room-light.js";
import { mountProp, unmountProp } from "./attach.js";
import { droppedSlot, figureIn, gaveSlot, givenHeld, groundIn, receivedSlot } from "./cue-rules.js";
import { designOf, skinOf } from "./designs.js";
import { heldKey } from "./figure.js";
import { FALL, arcAt, dropAt, eased } from "./motion.js";
import { propOf } from "./props.js";
import { landThrown } from "./cue-thrown.js";

const CARRY = 650; // ms, a thing handed over or picked up flies this long
const LIFT = 0.6; // squares it rises at the middle of its way

const transformOf = (o) => ({
  position: o.position.clone(),
  quaternion: o.quaternion.clone(),
  scale: o.scale.x,
});

// Move a prop that is in the scene to `to()` (where it must end now) in `ms`: falling, or on an arc.
export function carry(board, prop, to, { ms, fall = false, lift = 0 }) {
  const from = transformOf(prop);
  let t0 = null;
  return new Promise((done) => {
    board.vfx.add({
      step(t) {
        if (t0 === null) t0 = t;
        const f = Math.min(1, (t - t0) / ms);
        const end = to();
        const along = fall ? f : eased(f);
        prop.position.lerpVectors(from.position, end.position, along);
        if (fall) prop.position.y = from.position.y + (end.position.y - from.position.y) * dropAt(f);
        else prop.position.y += arcAt(f, lift);
        prop.quaternion.slerpQuaternions(from.quaternion, end.quaternion, Math.min(1, along * 1.4));
        prop.scale.setScalar(from.scale + (end.scale - from.scale) * along);
        return f < 1;
      },
      end: done,
    });
  });
}

// Where the hand of a figure is now in the scene, and the prop's size there.
export function handRest(f, slot, prop) {
  const grip = f.template.grips[slot];
  const bone = grip ? f.body.copy.root.getObjectByName(grip.name) : null;
  const position = bone
    ? bone.getWorldPosition(new THREE.Vector3())
    : f.body.stand.getWorldPosition(new THREE.Vector3());
  if (!bone) position.y += f.h * 0.45;
  return { position, quaternion: prop.quaternion.clone(), scale: prop.userData.inHand || prop.scale.x };
}

export function inHandScale(f, design) {
  return design.length * f.h;
}

// A new prop of `held` at the figure's right hand: a thing out of its pack or its stock. Null for a thing
// the model itself shows (armour): nothing to carry.
export async function freshProp(board, f, held) {
  const design = designOf(skinOf(held, board.catalog));
  if (design.build === "none") return null;
  const prop = await propOf(design);
  if (f.body.room) prop.traverse((part) => part.isMesh && roomLit(part.material, f.body.room, true));
  f.body.stand.parent.add(prop);
  prop.position.copy(handRest(f, "right", prop).position);
  prop.scale.setScalar(inHandScale(f, design));
  return { prop, design, held };
}

export async function dropSlot(board, f, slot, g) {
  const held = { item: g.item, skin: g.skin };
  const out = (slot && unmountProp(f.body, slot)) || (await freshProp(board, f, held));
  if (!out) return; // the ground shows it from the state
  const rest = board.ground.restOf(out.design, g.cell, g.id);
  board.ground.adopt(g.id, out.prop, out.design, out.held);
  await carry(board, out.prop, () => rest, { ms: FALL, fall: true });
}

export async function drop(board, beat) {
  const f = await board.ready(beat.who);
  const g = groundIn(beat.state, beat.item);
  if (!g) throw new Error(`a drop by ${beat.who} names no ground item "${beat.item}" in its state`);
  const after = figureIn(beat.state, beat.who);
  const slot = droppedSlot(f.snap.holds, after?.holds, g); // null: out of a hero's pack
  if (after) f.armed = heldKey(after);
  if (beat.thrown) return landThrown(board, f, slot, g); // it flew already (cue-thrown.js)
  await dropSlot(board, f, slot, g);
}

// A prop flies to a figure's hand and stays there; with no hand for it, it goes into the figure's pack.
async function intoHand(board, f, slot, thing) {
  const { prop, design, held } = thing;
  prop.userData.inHand = inHandScale(f, design);
  if (!slot) {
    await carry(board, prop, () => ({ ...handRest(f, "right", prop), scale: 0.01 }), {
      ms: CARRY,
      lift: LIFT,
    });
    prop.removeFromParent();
    return;
  }
  await carry(board, prop, () => handRest(f, slot, prop), { ms: CARRY, lift: LIFT });
  try {
    mountProp(f.body, slot, prop, design, held);
  } catch (e) {
    prop.removeFromParent(); // the board was out of step: the state arms the hand
    throw e;
  }
}

export async function pickUp(board, beat) {
  const f = await board.ready(beat.who);
  const thing = board.ground.take(beat.item);
  if (!thing) throw new Error(`${beat.who} picks up "${beat.item}", which does not lie on the board`);
  const after = figureIn(beat.state, beat.who);
  const slot = after ? receivedSlot(f.snap.holds, after.holds, thing.held.item) : null;
  if (after) f.armed = heldKey(after);
  await intoHand(board, f, slot, thing);
}

// What the giver hands over, in the scene at its hand: the prop of the hand that let go, or a new one out of
// its pack or its stock.
async function handedOver(board, from, fromAfter, to, toAfter, item) {
  const slot = gaveSlot(from.snap.holds, fromAfter?.holds, item);
  const out = slot ? unmountProp(from.body, slot) : null;
  if (out) return out;
  const packs = { takerBefore: to.snap.pack, takerAfter: toAfter?.pack, giver: from.snap.pack };
  const held = slot ? from.snap.holds[slot] : givenHeld(item, to.snap.holds, toAfter?.holds, packs);
  if (!held) throw new Error(`${from.id} gives ${to.id} nothing: no item named, and no hand let go`);
  return freshProp(board, from, held);
}

export async function give(board, beat) {
  const from = await board.ready(beat.who);
  const to = await board.ready(beat.to);
  const fromAfter = figureIn(beat.state, beat.who);
  const toAfter = figureIn(beat.state, beat.to);
  const thing = await handedOver(board, from, fromAfter, to, toAfter, beat.item);
  if (fromAfter) from.armed = heldKey(fromAfter);
  if (!thing) return; // armour the models show: the state arms them
  const into = toAfter ? receivedSlot(to.snap.holds, toAfter.holds, thing.held.item) : null;
  if (toAfter) to.armed = heldKey(toAfter);
  await intoHand(board, to, into, thing);
}
