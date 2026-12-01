// How a weapon moves in the hand when the body has no clip of its own for the blow (docs/weapons.md section 3):
// a staff, a mace or an axe chops, a blade cuts across, a dagger or a spear thrusts, a bow is raised, drawn and
// loosed, a thrown weapon goes back over the shoulder and comes over the top. Pure: no three.js and no DOM.
//
// A move is a few key poses in time (ms from its start), eased from one to the next. Every pose is in the
// figure's own space (it faces +Z, its right hand on -X, up +Y), written for a weapon in the RIGHT hand; one in
// the left hand is mirrored (attach.js does it).
//   turn    [x, y, z] radians the weapon turns about its grip, on top of how it rests in the hand (a turn about x
//           tips a weapon's far end forward and down; the "Y, then X, then Z" order)
//   shift   [x, y, z] in figure heights: where the hand goes, for a figure with no bones (a static model)
//   arm     [x, y, z] radians the arm of that hand turns about its shoulder, for a rigged figure (x < 0 raises it
//           forward; x near 2.5 is up and back over the shoulder)
//   other   the same for the other arm (the hand that draws a bow's string)
//   squash  [x, y, z] the weapon's own scale (a bow bends as it is drawn)
//   lean    radians the whole figure leans forward (back while it winds up)
//   level   0 to 1: how far a long weapon held upright is laid level to point forward (a spear's thrust)
//
//   MOVES[name] -> {blow, keys: [[ms, pose, ease]]}   blow: ms from the start to the moment the blow lands (the
//                                                     arrow or the thrown weapon leaves the hand)
//   weaponMoveOf(use) -> name | null   null: a spell (its look is the cast; no weapon moves)
//   blowOf(name), lengthOf(name) -> ms
//   poseAt(name, ms, rest) -> {turn, shift, arm, other, squash, lean}   rest: the weapon's rest in the hand
//                                                     ("up" is laid level by `level`)
//   gripAt(name, ms) -> 0 to 1: how much the move holds the weapon instead of the hand's own swing
//   releases(name) -> true when the move lets a thing go at its blow (a bow, a throw)
//   handFor(use, holds, items) -> "right" | "left"   the hand that holds the weapon of that use

const REST = { turn: [0, 0, 0], shift: [0, 0, 0], arm: [0, 0, 0], other: [0, 0, 0], squash: [1, 1, 1] };
const TAU = Math.PI * 2;
const GRIP_IN = 120; // ms the grip takes to pass from the hand's swing to the move, and back at the end
const LEVEL = { up: Math.PI / 2, forward: 0, side: 0, flat: 0 };

const pose = (fields) => ({ ...REST, lean: 0, level: 0, ...fields });

export const MOVES = {
  chop: {
    blow: 430,
    keys: [
      [0, pose({})],
      [280, pose({ turn: [-1.4, 0, 0], shift: [0, 0.3, -0.1], arm: [-2.5, 0, 0], lean: -0.08 }), "out"],
      [430, pose({ turn: [1.0, 0, 0], shift: [0, 0.02, 0.24], arm: [-0.9, 0, 0], lean: 0.14 }), "in"],
      [560, pose({ turn: [1.1, 0, 0], shift: [0, 0, 0.2], arm: [-0.8, 0, 0], lean: 0.1 }), "out"],
      [850, pose({}), "both"],
    ],
  },
  cut: {
    blow: 400,
    keys: [
      [0, pose({})],
      [
        260,
        pose({ turn: [-0.6, 1.0, 0], shift: [-0.12, 0.26, -0.04], arm: [-2.2, 0.9, 0], lean: -0.06 }),
        "out",
      ],
      [400, pose({ turn: [0.5, -0.9, 0], shift: [0.1, 0.1, 0.22], arm: [-1.2, -0.6, 0], lean: 0.12 }), "in"],
      [
        520,
        pose({ turn: [0.6, -1.1, 0], shift: [0.12, 0.08, 0.18], arm: [-1.0, -0.8, 0], lean: 0.08 }),
        "out",
      ],
      [820, pose({}), "both"],
    ],
  },
  thrust: {
    blow: 330,
    keys: [
      [0, pose({})],
      [200, pose({ shift: [0, 0.08, -0.14], arm: [0.7, 0, 0], lean: -0.08, level: 1 }), "out"],
      [330, pose({ shift: [0, 0.1, 0.34], arm: [-1.45, 0, 0], lean: 0.14, level: 1 }), "in"],
      [460, pose({ shift: [0, 0.1, 0.32], arm: [-1.4, 0, 0], lean: 0.12, level: 1 }), "out"],
      [720, pose({}), "both"],
    ],
  },
  draw: {
    blow: 620,
    keys: [
      [0, pose({})],
      [260, pose({ shift: [0.12, 0.22, 0.14], arm: [-1.45, 0.25, 0], other: [-1.3, -0.5, 0] }), "out"],
      [
        560,
        pose({
          shift: [0.12, 0.22, 0.12],
          arm: [-1.45, 0.25, 0],
          other: [-1.0, -0.9, 0],
          squash: [1.32, 0.88, 1],
          lean: -0.04,
        }),
        "both",
      ],
      [
        620,
        pose({
          shift: [0.12, 0.22, 0.16],
          arm: [-1.45, 0.25, 0],
          other: [-1.25, -0.2, 0],
          squash: [0.94, 1.06, 1],
        }),
        "in",
      ],
      [700, pose({ shift: [0.12, 0.22, 0.15], arm: [-1.45, 0.25, 0], other: [-1.2, -0.3, 0] }), "out"],
      [950, pose({ shift: [0.12, 0.2, 0.14], arm: [-1.4, 0.25, 0], other: [-1.1, -0.3, 0] }), "both"],
      [1250, pose({}), "both"],
    ],
  },
  throw: {
    blow: 430,
    keys: [
      [0, pose({})],
      [320, pose({ turn: [-1.7, 0, 0], shift: [0, 0.42, -0.14], arm: [2.5, 0, 0], lean: -0.1 }), "out"],
      [430, pose({ turn: [0.4, 0, 0], shift: [0, 0.3, 0.2], arm: [4.3, 0, 0], lean: 0.12 }), "in"],
      [560, pose({ turn: [0.9, 0, 0], shift: [0, 0.12, 0.22], arm: [5.0, 0, 0], lean: 0.12 }), "out"],
      [850, pose({ arm: [TAU, 0, 0] }), "both"],
    ],
  },
  bash: {
    blow: 300,
    keys: [
      [0, pose({})],
      [180, pose({ shift: [0, 0.04, -0.1], arm: [0.4, 0, 0], lean: -0.06 }), "out"],
      [300, pose({ shift: [0, 0.06, 0.26], arm: [-1.2, 0, 0], lean: 0.14 }), "in"],
      [420, pose({ shift: [0, 0.06, 0.24], arm: [-1.15, 0, 0], lean: 0.1 }), "out"],
      [700, pose({}), "both"],
    ],
  },
  punch: {
    blow: 280,
    keys: [
      [0, pose({})],
      [170, pose({ shift: [0, 0.1, -0.1], arm: [0.5, 0, 0], lean: -0.06 }), "out"],
      [280, pose({ shift: [0, 0.12, 0.3], arm: [-1.4, 0, 0], lean: 0.14 }), "in"],
      [400, pose({ shift: [0, 0.12, 0.28], arm: [-1.35, 0, 0], lean: 0.1 }), "out"],
      [650, pose({}), "both"],
    ],
  },
  swipe: {
    blow: 320,
    keys: [
      [0, pose({})],
      [200, pose({ shift: [-0.12, 0.3, 0], arm: [-2.4, 0.8, 0], lean: -0.06 }), "out"],
      [320, pose({ shift: [0.1, 0.08, 0.24], arm: [-1.0, -0.7, 0], lean: 0.14 }), "in"],
      [440, pose({ shift: [0.12, 0.06, 0.2], arm: [-0.9, -0.8, 0], lean: 0.1 }), "out"],
      [700, pose({}), "both"],
    ],
  },
};

const OF_USE = {
  staff: "chop",
  axe: "chop",
  blade: "cut",
  dagger: "thrust",
  spear: "thrust",
  bow: "draw",
  thrown: "throw",
  food: "throw",
  shield: "bash",
  unarmed: "punch",
  slam: "punch",
  claws: "swipe",
  bite: "swipe",
  spell: null,
};

export function weaponMoveOf(use) {
  if (!(use in OF_USE)) throw new Error(`a weapon move needs a known use, not "${use}"`);
  return OF_USE[use];
}

const moveNamed = (name) => {
  const move = MOVES[name];
  if (!move) throw new Error(`no weapon move "${name}"`);
  return move;
};

export const blowOf = (name) => moveNamed(name).blow;
export const lengthOf = (name) => moveNamed(name).keys.at(-1)[0];
export const releases = (name) => name === "draw" || name === "throw";

const EASES = {
  in: (p) => p * p,
  out: (p) => 1 - (1 - p) * (1 - p),
  both: (p) => p * p * (3 - 2 * p),
};

const mix = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k);

function between(from, to, k) {
  const out = {};
  for (const name of ["turn", "shift", "arm", "other", "squash"]) out[name] = mix(from[name], to[name], k);
  out.lean = from.lean + (to.lean - from.lean) * k;
  out.level = from.level + (to.level - from.level) * k;
  return out;
}

function keyedAt(keys, ms) {
  if (!(ms > 0)) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    const [at, to, ease] = keys[i];
    if (ms >= at) continue;
    const [was, from] = keys[i - 1];
    return between(from, to, EASES[ease || "both"]((ms - was) / (at - was)));
  }
  return keys.at(-1)[1];
}

export function poseAt(name, ms, rest) {
  const { keys } = moveNamed(name);
  const p = keyedAt(keys, ms);
  const turn = [p.turn[0] + p.level * (LEVEL[rest] ?? 0), p.turn[1], p.turn[2]];
  return { turn, shift: p.shift, arm: p.arm, other: p.other, squash: p.squash, lean: p.lean };
}

export function gripAt(name, ms) {
  const end = lengthOf(name);
  if (!(ms > 0) || ms >= end) return 0;
  return EASES.both(Math.min(1, ms / GRIP_IN, (end - ms) / GRIP_IN));
}

const itemOf = (held, items) => (held ? items?.[held.item] : null);

function throwable(held, items) {
  return (itemOf(held, items)?.stats?.props || []).includes("thrown");
}

// The hand whose item has that use (a thrown weapon: one that can be thrown); a bow with nothing in the left hand
// is still drawn by the left, every other blow by the right.
export function handFor(use, holds, items) {
  const hands = ["right", "left"].filter((slot) => holds?.[slot]);
  const found =
    use === "thrown"
      ? hands.find((slot) => throwable(holds[slot], items))
      : hands.find((slot) => itemOf(holds[slot], items)?.use === use);
  if (found) return found;
  return use === "bow" ? "left" : "right";
}

// The bone a blow turns the arm at: "Upperarm" (the Sketchfab heroes), "UpperArm" (Tripo's own rig),
// "RightArm" and "LeftArm" (Mixamo's names: the gothic cast), never a forearm.
export const UPPER_ARM = /upper_?arm|(?:left|right)arm$/i;
