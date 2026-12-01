// The emotes a figure can do, and how (pure: no three.js and no DOM). Ported from the old
// board3d/emote-moves.js without the picker's glyphs. A figure with a clip for the emote plays it (Roman and
// Nina carry Tripo's emotive clips); every other figure does a small figurine move instead: a giggle, a jump,
// a sway, a bow.
//
//   EMOTES[id] -> {clips, move, ms}   clips: clip names that can play it, by preference; move: the figurine
//                                     move of a figure with none of them (MOVES); ms: the longest it plays
//   clipFor(id, have, seed) -> the clip name to play, or null    have: a Map or Set of its clip names
//   emoteMs(id, clipMs) -> how long the emote plays: its clip's length, at most its ms
//   moveAt(move, part) -> {up, side, pitch, spin, squash}          part: 0 to 1 through the emote
//       up: squares its feet rise; side: radians it leans to its right; pitch: radians it leans forward;
//       spin: radians it turns about its middle; squash: how tall it stands (1 as it is)

export const EMOTES = {
  laugh: { clips: ["laugh_01", "laugh_02"], move: "giggle", ms: 4200 },
  cheer: { clips: ["cheer", "victory_celebration"], move: "jump", ms: 4200 },
  clap: { clips: ["clap"], move: "bounce", ms: 3600 },
  wave: { clips: ["greet_01", "wave_goodbye_01"], move: "sway", ms: 3600 },
  bow: { clips: ["bow"], move: "bow", ms: 3600 },
  dance: { clips: ["dance_01", "dance_02"], move: "spin", ms: 7000 },
  yes: { clips: ["agree"], move: "nod", ms: 3000 },
  wow: { clips: ["look_around"], move: "jolt", ms: 3600 },
  think: { clips: ["scratch", "fold_arms"], move: "tilt", ms: 3600 },
  sing: { clips: ["sing_01", "sing_02"], move: "sway", ms: 5000 },
  cry: { clips: ["cry", "sob"], move: "droop", ms: 4200 },
  angry: { clips: ["angry_01", "frustrated_01"], move: "stomp", ms: 3600 },
  scared: { clips: ["scared_01", "afraid"], move: "tremble", ms: 3600 },
  jump: { clips: ["jump"], move: "jump", ms: 2400 },
};

const has = (have, name) => !!have && typeof have.has === "function" && have.has(name);

export function clipFor(id, have, seed = 0) {
  const known = (EMOTES[id]?.clips || []).filter((name) => has(have, name));
  if (!known.length) return null;
  const n = Math.abs(Math.floor(Number(seed) || 0));
  return known[n % known.length];
}

export function emoteMs(id, clipMs) {
  const most = EMOTES[id]?.ms || 3000;
  return clipMs > 0 ? Math.min(clipMs, most) : most;
}

const DEG = Math.PI / 180;
const REST = { up: 0, side: 0, pitch: 0, spin: 0, squash: 1 };

// 0 at both ends of the emote and 1 in the middle: a move eases in and out, so it never snaps.
function envelope(p) {
  if (p < 0.12) return p / 0.12;
  if (p > 0.85) return (1 - p) / 0.15;
  return 1;
}

const hops = (p, count) => Math.abs(Math.sin(p * Math.PI * count));
const wave = (p, count) => Math.sin(p * Math.PI * 2 * count);
const smooth = (p) => p * p * (3 - 2 * p);

const MOVES = {
  giggle: (p, e) => ({ up: 0.035 * hops(p, 9) * e, side: 4 * DEG * wave(p, 4.5) * e }),
  jump: (p, e) => {
    const air = hops(p, 2);
    return { up: 0.28 * air * e, squash: 1 - 0.12 * (1 - air) * e * (p < 0.95 ? 1 : 0) };
  },
  bounce: (p, e) => ({ up: 0.06 * hops(p, 6) * e }),
  sway: (p, e) => ({ side: 9 * DEG * wave(p, 2) * e }),
  bow: (p, e) => ({ pitch: 32 * DEG * Math.sin(Math.min(1, p * 1.25) * Math.PI) * e }),
  nod: (p, e) => ({ pitch: 10 * DEG * hops(p, 3) * e }),
  spin: (p, e) => ({
    up: 0.05 * hops(p, 8) * e,
    spin: Math.PI * 2 * smooth(p),
    side: 6 * DEG * wave(p, 3) * e,
  }),
  tilt: (p, e) => ({ side: 13 * DEG * e }),
  droop: (p, e) => ({ pitch: 12 * DEG * e, squash: 1 - 0.08 * e, side: 2 * DEG * wave(p, 6) * e }),
  stomp: (p, e) => ({ up: 0.08 * hops(p, 4) * e, side: 3 * DEG * wave(p, 10) * e }),
  tremble: (p, e) => ({ side: 3 * DEG * wave(p, 22) * e, squash: 1 - 0.05 * e }),
  jolt: (p, e) => ({ up: 0.14 * Math.max(0, Math.sin(Math.min(1, p * 4) * Math.PI)), pitch: -10 * DEG * e }),
};

export function moveAt(move, part) {
  const how = MOVES[move];
  if (!how || !(part > 0) || part >= 1) return { ...REST };
  return { ...REST, ...how(part, envelope(part)) };
}
