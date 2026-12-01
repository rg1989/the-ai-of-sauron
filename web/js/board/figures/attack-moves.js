// How an attack moves, picked by the item's `use` (docs/contracts.md section 1.6): a staff or an axe chops, a
// blade slashes, a dagger stabs, a bow shoots, claws and a bite swipe, food is thrown, a spell is cast. Pure:
// no three.js and no DOM. Ported from the old board3d/attack-moves.js, keyed by the use instead of the
// attack's words.
//
// A figure with emote clips (the dev fixtures' Roman and Nina carry Tripo's emotive clips: chop, shoot, box_01,
// pitch_baseball...) plays the use's own move. A rigged figure with only its own attack clip ("slash", cut by
// clips.js) plays it for claws, a bite and a spell, as before; for every other use (a blade, a bow, a throw, a
// dagger, a spear, a staff, a mace, an axe, a shield) it plays no clip and the weapon itself moves in the hand
// with the arm (weapon-moves.js, docs/weapons.md section 3), as on a static figure, which also lunges
// (figure-move.js). A blade never plays the body's slash: on the Tripo-rigged heroes (Roman, Nina, Tansy) that
// clip bends the body double with the blade at its own feet just as the blow lands.
//
//   USES[use] -> {move, look}   move: a clip name of SPANS (null: always the weapon's move); look: how the board
//                               draws it (attack-looks.js)
//   moveOf(use, have) -> name | null   have(name): the figure can play that clip ("slash": it has an attack
//                                      clip); null: no clip, the weapon moves in the hand
//   lookOf(use) -> look
//   SPANS[name] -> [start, strike, end]   ms into the clip: it begins at start, the blow lands at strike, it
//                                         fades back to the idle after end
//   SPEED                               the moves play this much faster than the clips: quick, like a blow
//   untilBlow(name, use) -> ms from the start of the move to the blow (name null: the weapon's move of the use,
//                           or a plain lunge for a use with none)

import { LUNGE } from "./motion.js";
import { blowOf, weaponMoveOf } from "./weapon-moves.js";

export const USES = {
  staff: { move: "chop", look: "smash" },
  axe: { move: "chop", look: "smash" },
  blade: { move: null, look: "slash" },
  dagger: { move: "box_01", look: "stab" },
  spear: { move: "box_01", look: "stab" },
  bow: { move: "shoot", look: "shot" },
  thrown: { move: "pitch_baseball", look: "throw" },
  food: { move: "pitch_baseball", look: "throw" },
  spell: { move: "cast_a_spell", look: "bolt" },
  claws: { move: "slash", look: "swipe" },
  bite: { move: "slash", look: "swipe" },
  slam: { move: "box_01", look: "smash" },
  shield: { move: "box_02", look: "smash" },
  unarmed: { move: "box_01", look: "smash" },
};

// Measured on the old board (the fastest hand or foot of each clip, 2026-11-13).
export const SPANS = {
  slash: [250, 1170, 1400],
  chop: [1300, 2070, 2900],
  box_01: [0, 470, 1100],
  box_02: [1300, 1870, 2500],
  shoot: [300, 950, 1900],
  pitch_baseball: [1100, 1870, 2700],
  cast_a_spell: [1500, 2400, 3600],
};

export const SPEED = 1.3;

function useOf(use) {
  const found = USES[use];
  if (!found) throw new Error(`an attack needs a known use, not "${use}"`);
  return found;
}

// The uses whose blow the figure's own attack clip (a slash) may play when it lacks the use's own clip.
const SLASHED = new Set(["claws", "bite", "spell"]);

export function moveOf(use, have) {
  const { move } = useOf(use);
  if (move && have(move)) return move;
  return SLASHED.has(use) && have("slash") ? "slash" : null;
}

export function lookOf(use) {
  return useOf(use).look;
}

export function untilBlow(name, use) {
  if (name) return (SPANS[name][1] - SPANS[name][0]) / SPEED;
  const weapon = use ? weaponMoveOf(use) : null;
  return weapon ? blowOf(weapon) : LUNGE * 0.45;
}
