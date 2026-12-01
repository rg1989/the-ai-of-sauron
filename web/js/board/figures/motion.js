// The timing curves of a figure on the board. Pure: no three.js and no DOM. Ported from the old
// board3d/motion.js (the walk, hop, breath, lunge, shake, tip, flinch and flier curves) with the curves of
// the new cues: a fade, a dive into an exit, the pop of a burst, a spawn growing in, a dropped thing falling,
// a thrown thing's arc, a pulse.
//
// A "part" is the time since a motion started, divided by its length: 0 at the start, 1 at the end. A motion
// that never started has an infinite part, and every curve then gives its rest value.

export const WALK = 1100; // ms, the shortest walk
const PER_SQUARE = 230; // ms a square at a steady walking pace
const WALK_MOST = 9000; // ms: a very long walk goes a little faster rather than keep everyone waiting

export function walkTime(squares) {
  return Math.min(WALK_MOST, Math.max(WALK, squares * PER_SQUARE));
}

const HOP = 275; // ms, one hop of a walk
const HOP_HIGH = 0.1; // squares
const BREATH = 3200; // ms, one idle breath
export const LUNGE = 220; // ms, out and back
export const LUNGE_MAX = 0.4; // squares
export const HIT = 360; // ms, the shake and the red flash
export const TIP = 650; // ms, falling over
export const FADE = 600; // ms, a figure that travels fades out
export const DIVE = 700; // ms, a fleeing figure dives into its exit
export const POP = 300; // ms, a caught figure pops into pages
export const GROW = 450; // ms, a spawned figure grows in
export const FALL = 520; // ms, a dropped thing falls to the ground

const clamped = (part) => Math.min(1, Math.max(0, part));

// 0 to 1, slow at both ends.
export function eased(part) {
  const p = clamped(part);
  return p * p * (3 - 2 * p);
}

// The height of the feet above the ground, ms into a walk that lasts `length` ms: a hop every HOP ms.
export function hopAt(ms, length = WALK) {
  if (!(ms > 0) || ms >= length) return 0;
  return HOP_HIGH * Math.abs(Math.sin((Math.PI * ms) / HOP));
}

// How much taller the figure is right now: 0 to 0.02.
export function breathAt(ms, phase) {
  return 0.01 * (1 - Math.cos((2 * Math.PI * (ms + phase)) / BREATH));
}

// 0 to 1 and back to 0: the reach of a lunge. It peaks early, as a blow does.
export function lungeAt(part) {
  if (!(part > 0) || part >= 1) return 0;
  return part < 0.45 ? part / 0.45 : (1 - part) / 0.55;
}

// The sideways offset of a figurine that was hit, in squares: a shake that dies away.
export function shakeAt(part) {
  if (!(part > 0) || part >= 1) return 0;
  return 0.09 * Math.sin(part * Math.PI * 4) * (1 - part);
}

// 0 standing, 1 lying: it falls faster and faster.
export function tipAt(part) {
  const p = clamped(part);
  return p * p;
}

// 0 to 1 and back: the flinch of a rigged model with no hit clip. It snaps back fast, staggers a little
// forward past its stance, and settles.
export const FLINCH = 450; // ms
export function flinchAt(part) {
  if (!(part > 0) || part >= 1) return 0;
  if (part < 0.2) return part / 0.2;
  const p = (part - 0.2) / 0.8;
  return Math.cos(p * Math.PI * 1.5) * (1 - p);
}

// A flier (figures.json "moves": "fly") hovers instead of standing, glides on an arc, swoops at its target,
// jolts when hit and drops to the ground when down.
export const HOVER = 0.4; // squares, its feet above the ground
const BOB = 0.05;
const BOB_MS = 2400;
const GLIDE = 0.2;
const SWOOP = 0.8;
const JOLT = 0.12;
export const DROP = 450; // ms, a downed flier drops to the ground

// at: {t, phase, walked (0 to 1 along a glide), out (the reach of a lunge), hitPart, down, dropPart,
// risePart, still}
export function flyAt({ t, phase, walked, out, hitPart, down, dropPart, risePart, still }) {
  const air = down ? 1 - tipAt(dropPart) : eased(risePart);
  const bob = still ? 0 : BOB * Math.sin((2 * Math.PI * (t + phase)) / BOB_MS);
  const glide = walked > 0 && walked < 1 ? GLIDE * Math.sin(Math.PI * walked) : 0;
  const jolt = hitPart > 0 && hitPart < 1 ? JOLT * Math.sin(hitPart * Math.PI * 3) * (1 - hitPart) : 0;
  return Math.max(0, air * (HOVER + bob + glide - SWOOP * HOVER * out) + jolt);
}

// 1 seen to 0 gone.
export function fadeAt(part) {
  return 1 - eased(part);
}

// A dive into an exit (a well, a hole): a hop up, then down below the ground, shrinking, and gone.
export function diveAt(part) {
  const p = clamped(part);
  const rising = p < 0.4;
  const q = rising ? 0 : (p - 0.4) / 0.6;
  const up = rising ? 0.32 * Math.sin((Math.PI / 2) * (p / 0.4)) : 0.32 - 1.1 * q * q;
  const opacity = p < 0.55 ? 1 : (1 - p) / 0.45;
  return { up, scale: 1 - 0.8 * q, opacity: Math.max(0, opacity) };
}

// The size of a caught figure as it pops: it swells a little, then shrinks to nothing.
export function popAt(part) {
  if (!(part > 0)) return 1;
  if (part >= 1) return 0;
  if (part <= 0.3) return 1 + 0.18 * (part / 0.3);
  return 1.18 * (1 - eased((part - 0.3) / 0.7));
}

// The size of a spawned figure: it grows from nothing, a little past its size, and settles.
export function growInAt(part) {
  if (!(part > 0)) return 0;
  if (part >= 1) return 1;
  const back = 1.70158;
  const p = part - 1;
  return 1 + (back + 1) * p * p * p + back * p * p;
}

// 0 to 1 of the way down: a dropped thing falls faster and faster, then bounces once.
export function dropAt(part) {
  if (!(part > 0)) return 0;
  if (part >= 1) return 1;
  if (part < 0.7) return (part / 0.7) ** 2;
  return 1 - 0.1 * Math.sin((Math.PI * (part - 0.7)) / 0.3);
}

// The height a thrown or handed thing rises over its straight way, `lift` at the middle.
export function arcAt(part, lift) {
  return lift * Math.sin(Math.PI * clamped(part));
}

// 1, down to 0 and back, once every `period` ms: the beat of a ring.
export function pulseAt(t, period) {
  return 0.5 + 0.5 * Math.cos((2 * Math.PI * t) / period);
}
