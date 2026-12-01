// What leaves the hand at the blow (docs/weapons.md section 3), one look per use (attack-moves.js lookOf): a bow
// looses an arrow with a twang at the bow, a thrown weapon or a pie flies as a copy of what the hand held (the
// hand is empty from the release), a spell flies as its glowing bolt (spell-looks.js). A blow in reach lets
// nothing go: its picture is the hit or the miss on the target (impact-looks.js).
//
//   strike(board, a, b, use) -> Promise    a, b: the attacker's and the target's figures; resolved when the
//                                          blow lands (a shot or a throw: nearly at the target; the hit or miss
//                                          cue that follows ends its flight, shot-flight.js)
//   heldFor(f, use, items) -> {slot, held, prop, design} | null    the hand that strikes and what it holds

import { propAt, propPoint } from "./attach.js";
import { lookOf } from "./attack-moves.js";
import { arrowThing, copyThing } from "./flying-things.js";
import { pastPoint } from "./flight-path.js";
import { launch } from "./shot-flight.js";
import { bolt } from "./spell-looks.js";
import { flyerOf } from "./toon-plan.js";
import { strip } from "./toon-parts.js";
import { handFor } from "./weapon-moves.js";
import { hideHeld } from "./weapon-pose.js";
import { playClock } from "../../play/clock.js";

const ARROW = 17; // squares a second
const THROWN = 12;
const PIE = 10;
const wait = (ms) => playClock.wait(ms); // play time: it stands still while the table is paused

export function heldFor(f, use, items) {
  const slot = handFor(use, f.snap.holds, items);
  const p = propAt(f.body, slot);
  const held = f.snap.holds?.[slot] || null;
  return { slot, held, prop: p?.prop || null, holder: p?.holder || null, design: p?.design || null };
}

const worldOf = (object) => object.getWorldPosition(object.position.clone()).toArray();

// Where the blow meets the target: the front of its chest, on the attacker's side.
function meetPoint(from, b) {
  const dx = from[0] - b.x;
  const dz = from[2] - b.z;
  const n = Math.hypot(dx, dz) || 1;
  const r = Math.min(0.22, b.h * 0.18);
  return [b.x + (dx / n) * r, (b.feet || 0) + b.h * 0.58, b.z + (dz / n) * r];
}

function loose(board, a, b, w) {
  const where = board.where(a.id);
  const from = w.holder ? worldOf(w.holder) : where.hand || [where.x, where.h * 0.65, where.z];
  const twang = { name: "twang", size: Math.max(0.3, a.h * 0.38) };
  board.vfx.add(strip(board.vfx.scene, board.vfx.camera, from, twang));
  const to = meetPoint(from, b);
  const o = { thing: arrowThing(a.h), kind: "arrow", spin: "point", from, to, speed: ARROW };
  return launch(board.vfx, {
    ...o,
    lift: 0.02,
    past: pastPoint(from, [b.x, 0, b.z], b.h),
    target: b.id,
    by: a.id,
  });
}

function throwHeld(board, a, b, use, w) {
  const flyer = flyerOf(use, w.design); // a throw with nothing in the hand is an error
  const thing = copyThing(w.prop, w.design);
  const from = propPoint(a.body, w.slot).toArray();
  hideHeld(a, w.slot, board.now(), use === "thrown" && a.snap.side === "hero");
  const to = meetPoint(from, b);
  const far = Math.hypot(to[0] - from[0], to[2] - from[2]);
  const kind = use === "food" ? "pie" : "copy";
  const speed = kind === "pie" ? PIE : THROWN;
  const lift = Math.min(1.2, far * (kind === "pie" ? 0.15 : 0.1));
  const past = pastPoint(from, [b.x, 0, b.z], b.h);
  const o = { thing, kind, spin: flyer.spin, from, to, past, speed, lift, target: b.id, by: a.id };
  return launch(board.vfx, o);
}

export async function strike(board, a, target, use) {
  const look = lookOf(use);
  const b = { ...board.where(target.id), id: target.id };
  if (look === "bolt") return bolt(board.vfx, board.where(a.id), b);
  const w = heldFor(a, use, board.catalog?.items);
  if (look === "shot") return loose(board, a, b, w);
  if (look === "throw") {
    if (!w.prop) throw new Error(`${a.id} throws (${use}) with nothing in its hands`);
    return throwHeld(board, a, b, use, w);
  }
  return wait(70);
}
