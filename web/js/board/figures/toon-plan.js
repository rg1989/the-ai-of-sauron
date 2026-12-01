// What the 2D cartoon of a blow is (docs/weapons.md section 4), pure: no three.js and no DOM. A strip is a row of
// frames drawn once on a canvas (toon-textures.js) and played over the 3D scene, facing the camera
// (toon-parts.js); the hit and the miss of each use get their own pictures, a critical hit a bigger one.
//
//   STRIPS[name] -> {frames, size (px of one frame), ms (the time its frames take)}
//     slash a bold crescent swoosh, stab a thrust streak with a star at its point, pow a comic impact star,
//     splat a red blot (its drops are `drop`), puff a dust cloud of round lobes, twang curved lines at a bow,
//     whoosh speed lines (one frame), drop a single drop (one frame)
//   frameAt(name, ms, life) -> the frame to show `ms` into a part that lasts `life` (default: the strip's own
//                              time; the last frame holds after the strip), -1 before it starts or once over
//   popAt(part) -> its size: it grows past its size and settles (part 0 to 1 of its life)
//   kindOf(use, type) -> cut | pierce | smash | shot | throw | food | spell | claws | bite    type: the
//                        weapon's damage type: a bludgeoning one smashes (a mace's use is "axe"); a thrown
//                        weapon's picture is its type's (hitLooks)
//   hitLooks(use, {type, crit}) -> [{look, size, paint?, delay?, across?, steep?}]   look: glint (the small
//                        glint under the cartoon) | a strip | spell (the glow of a spell, attack-looks.js); size: in
//                        the target's heights; paint: the splat's colours (blood or pie); claws rake three steep
//                        slashes set `across` (target heights) apart across their stroke
//   missLooks(use) -> [{look, size}]   whoosh (a pale swish past), puff, or spell
//   flyerOf(use, design) -> {thing: arrow | copy | orb, spin: point | tumble | flat} | null    what flies from
//                        the hand: a bow's arrow, a copy of the thrown thing in the hand (a dagger or a handaxe
//                        turns end over end, a javelin flies point first, a pie spins flat), a spell's orb

export const STRIPS = {
  slash: { frames: 8, size: 256, ms: 360 },
  stab: { frames: 8, size: 256, ms: 320 },
  pow: { frames: 6, size: 256, ms: 380 },
  splat: { frames: 6, size: 128, ms: 300 },
  puff: { frames: 8, size: 256, ms: 620 },
  twang: { frames: 6, size: 128, ms: 300 },
  whoosh: { frames: 1, size: 256, ms: 1 },
  drop: { frames: 1, size: 64, ms: 1 },
};

export function frameAt(name, ms, life) {
  const { frames, ms: span } = STRIPS[name];
  const end = life ?? span;
  if (ms < 0 || ms >= end) return -1;
  return Math.min(frames - 1, Math.floor((ms / span) * frames));
}

// Out past its size by a fifth, back a little under, and settled by 0.6 of its life.
export function popAt(part) {
  const p = Math.min(1, Math.max(0, part));
  if (p < 0.18) return 0.3 + (1.22 - 0.3) * Math.sin((Math.PI / 2) * (p / 0.18));
  if (p < 0.38) return 1.22 - 0.27 * Math.sin((Math.PI / 2) * ((p - 0.18) / 0.2));
  if (p < 0.6) return 0.95 + 0.05 * Math.sin((Math.PI / 2) * ((p - 0.38) / 0.22));
  return 1;
}

const KINDS = {
  blade: "cut",
  axe: "cut",
  staff: "smash",
  shield: "smash",
  unarmed: "smash",
  slam: "smash",
  dagger: "pierce",
  spear: "pierce",
  bow: "shot",
  thrown: "throw",
  food: "food",
  spell: "spell",
  claws: "claws",
  bite: "bite",
};
const BY_TYPE = { slashing: "cut", piercing: "pierce", bludgeoning: "smash" };
const WEAPONS = new Set(["cut", "smash", "pierce"]);

export function kindOf(use, type) {
  const kind = KINDS[use];
  if (!kind) throw new Error(`a blow needs a known use, not "${use}"`);
  return WEAPONS.has(kind) && type === "bludgeoning" ? "smash" : kind; // a mace's use is an axe's
}

const GLINT = { look: "glint", size: 0.4 };
const BLOOD = { look: "splat", size: 0.3, paint: "blood", delay: 40 };
const STAR = { cut: "slash", pierce: "stab", smash: "pow" };

function plainHit(kind, type) {
  if (kind === "spell") return [{ look: "spell", size: 1 }];
  if (kind === "food")
    return [
      { look: "pow", size: 0.5 },
      { ...BLOOD, paint: "pie", size: 0.42 },
    ];
  if (kind === "claws") {
    const rake = (across, i) => ({ look: "slash", size: 0.42, across, steep: true, delay: i * 60 });
    return [GLINT, ...[-0.17, 0, 0.17].map(rake), BLOOD];
  }
  if (kind === "bite") return [GLINT, { look: "pow", size: 0.55 }, BLOOD];
  if (kind === "shot") return [GLINT, { look: "pow", size: 0.45 }, BLOOD];
  const star = STAR[kind] || STAR[BY_TYPE[type]] || "stab"; // a thrown weapon: its damage type
  const size = { pow: 0.52, slash: 0.78, stab: 0.62 }[star];
  return star === "pow" ? [GLINT, { look: star, size }] : [GLINT, { look: star, size }, BLOOD];
}

export function hitLooks(use, { type, crit } = {}) {
  const kind = kindOf(use, type);
  const list = plainHit(kind, type);
  if (!crit || kind === "spell") return list;
  const big = list.map((one) => ({ ...one, size: one.size * 1.45 }));
  return big.some((one) => one.look === "pow") ? big : [...big, { look: "pow", size: 0.9, delay: 60 }];
}

export function missLooks(use) {
  const kind = kindOf(use);
  if (kind === "spell") return [{ look: "spell", size: 1 }];
  if (kind === "shot" || kind === "throw" || kind === "food") return [{ look: "puff", size: 0.6 }];
  return [
    { look: "whoosh", size: 0.52 },
    { look: "puff", size: 0.56 },
  ];
}

const LONG = 0.6; // of the figure's height: a thrown thing this long flies point first (a javelin)

export function flyerOf(use, design) {
  if (use === "bow") return { thing: "arrow", spin: "point" };
  if (use === "spell") return { thing: "orb", spin: "point" };
  if (use !== "thrown" && use !== "food") return null;
  if (!design) throw new Error(`a throw (${use}) with nothing in the hand`);
  if (design.rest === "flat") return { thing: "copy", spin: "flat" };
  return { thing: "copy", spin: design.length >= LONG ? "point" : "tumble" };
}
