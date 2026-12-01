// The clips of a rigged model (pure, tested by Node): which clip of the file plays which role, and which role
// plays now. Ported from the old board3d/clips.js. A role the model has no clip for keeps the figurine motion
// (motion.js): no walk clip, it hops; no fall clip, it slumps or tips over; no hit clip, it flinches.
//
//   clipRoles(names) -> {idle, walk, attack, hit, fall}   each the index of its clip in `names`, or absent
//   missingRoles(listed, roles) -> the roles the catalogue lists (figures.json "clips") that the file lacks
//   roleAt(state, lengths) -> a role or null              state: {down, walking, sinceHit, sinceAttack,
//                                                         sinceUp, sinceEmote} in ms; lengths: role -> its
//                                                         clip's ms. "rise": the fall clip played backwards
//                                                         for RISE ms
//   spanOf(role, ms) -> [from, to] ms of a clip `ms` long that the role plays
//   walkPace(squares, ms) -> the walk clip's speed for a walk of `squares` that takes `ms`
//   slumpStep(part, down, ms) -> part      a slump (slump.js) `ms` later: 0 standing, 1 slumped
//   isTail(name), tailSway(t, i) -> radians the i-th tail bone turns about the up axis at `t` ms

export const ROLES = ["idle", "walk", "attack", "hit", "fall"];

// Tripo's slash (6.6 s) winds up until 0.9 s and strikes by 1.9 s; its hurt (13.9 s) hunches in 0.6 s and
// stays. A clip longer than its role's span plays only the span, then fades to the idle.
const SPAN = { attack: [900, 2300], hit: [0, 1000] };
export const BLEND = 0.2; // s, one clip fades into the next
const STRIDE = 1.4; // squares a walk clip covers in a second at its own speed
export const RISE = 1000; // ms, a figure gets up
const SLUMP = 700; // ms, a model with no fall clip slumps to the ground, or gets up again

// A walk is never a run or a jump; an attack is never a block.
const NAMES = {
  idle: /idle|relax|wait|breath/i,
  walk: /walk|march/i,
  attack: /slash|punch|attack|\batk|swing|chop|strike|kick|shoot|cast|bite|claw/i,
  hit: /hurt|hit|damage|flinch|recoil/i,
  fall: /fall|death|die|dead|defeat|knock/i,
};
const NOT = { walk: /jump|run/i, attack: /block/i };

function bestFor(role, names) {
  let best = -1;
  let score = 0;
  names.forEach((name, i) => {
    const found = String(name).match(NAMES[role]);
    if (!found || NOT[role]?.test(name)) return;
    const s = found[0].length / String(name).length; // "Walking" before "WalkSlow_02"
    if (s > score) [best, score] = [i, s];
  });
  return best;
}

export function clipRoles(names) {
  const roles = {};
  for (const role of ROLES) {
    const best = bestFor(role, names);
    if (best >= 0) roles[role] = best;
  }
  return roles;
}

export function missingRoles(listed, roles) {
  return (listed || []).filter((role) => !(role in roles));
}

const within = (since, length) => length && since >= 0 && since < length;

// A clip that plays once and then gives way: getting up, a flinch, a blow.
function onceRole({ sinceHit, sinceAttack, sinceUp = -1 }, lengths) {
  if (lengths.fall && within(sinceUp, RISE)) return "rise";
  if (within(sinceHit, lengths.hit)) return "hit";
  if (within(sinceAttack, lengths.attack)) return "attack";
  return null;
}

export function roleAt(state, lengths) {
  const { down, walking, sinceEmote = -1 } = state;
  if (down) return lengths.fall ? "fall" : null;
  const once = onceRole(state, lengths);
  if (once) return once;
  if (walking && lengths.walk) return "walk";
  if (within(sinceEmote, lengths.emote)) return "emote";
  return lengths.idle ? "idle" : null;
}

export function spanOf(role, ms) {
  const span = SPAN[role];
  return span && ms > span[1] ? span : [0, ms];
}

const SWAY = (3.5 * Math.PI) / 180; // per bone: ten bones swing the tip about 35 degrees
const SWAY_MS = 2600; // one swing there and back
const SWAY_LAG = 0.45; // radians each bone lags the one before, so a wave runs down the tail

export const isTail = (name) => /tail/i.test(name);
export const tailSway = (t, i) => SWAY * Math.sin((2 * Math.PI * t) / SWAY_MS - i * SWAY_LAG);

export function slumpStep(part, down, ms) {
  return Math.max(0, Math.min(1, part + ((down ? 1 : -1) * ms) / SLUMP));
}

export function walkPace(squares, ms) {
  if (!(ms > 0) || !(squares > 0)) return 1;
  return Math.max(0.6, Math.min(2.5, squares / (ms / 1000) / STRIDE));
}
