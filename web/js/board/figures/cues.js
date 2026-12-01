// The board's cues (docs/contracts.md section 3): cue(beat) plays one cue beat and resolves when it has
// played. While it plays, its figures belong to it (a snapshot does not move them); when it is over the board
// takes the beat's state (sync), so the player calls cue(beat) for a cue beat and sync(state) for every other
// beat with a state. A beat the board cannot play (an unknown cue, a figure that is not there, an unknown
// use) rejects, after the board has taken its state all the same: the state is the only truth.
//
//   makeCues(board) -> cue(beat) -> Promise
//   walk: along beat.path, or every one of beat.moves [{who, path}] at the same time (a figure that comes into
//   sight fades in at its path's start); a sneaking walk ("sneak": true) plays slower (cue-rules.js paceOf); a
//   follower's ("follows": its hero) starts a beat after the hero's, at the hero's pace (cue-rules.js lateOf).
//   attack: the move of beat.use at beat.target (its clip, or the weapon's move in the hand, weapon-pose.js),
//   resolved as the blow lands (a shot or a throw: nearly at the target).
//   hit: a flinch and a red flash, and the blow's cartoon from beat.by's side (impact-looks.js: a slash, a stab, a
//   pow, a splat; bigger when beat.crit); a shot or a throw first meets the target. miss: a pale swish past and a
//   dodge with a puff of dust; a shot or a throw flies on past into the ground. emote: beat.emote (its clip, or a figurine move). turn: the ring of the current
//   fighter (who, or null). drop, pick_up, give: cue-things.js. flee, burst, travel, spawn: cue-leave.js. slain,
//   rested, fade (an act whose defeat is slay): cue-end.js. equip:
//   cue-equip.js. level_up: cue-level.js. feature: cue-feature.js. chat: cue-chat.js. A beat with
//   `ambient` (life) does not hold the queue: it plays on while the next beats play.

import { moveOf, untilBlow } from "./attack-moves.js";
import { heldFor, strike } from "./attack-looks.js";
import { landHit, puffAt, whiff } from "./impact-looks.js";
import { takeFlight } from "./shot-flight.js";
import { startWeapon } from "./weapon-pose.js";
import { aimAt } from "./weapon-reach.js";
import { hasMove } from "./body-clips.js";
import { burst, flee, spawn, travel } from "./cue-leave.js";
import { fade, rested, slain } from "./cue-end.js";
import { down, emote, heal, joinParty, leaveParty, rise } from "./cue-life.js";
import { checkBeat, figureIn, lateOf, movesOf, paceOf, targetOf, whoList } from "./cue-rules.js";
import { drop, give, pickUp } from "./cue-things.js";
import { equip } from "./cue-equip.js";
import { levelUp } from "./cue-level.js";
import { feature } from "./cue-feature.js";
import { chat } from "./cue-chat.js";
import { faceToward, startHit, startLunge, walkAlong } from "./figure-move.js";
import { LUNGE } from "./motion.js";
import { playClock } from "../../play/clock.js";

const HIT_MS = 650; // ms a hit takes to play: the flinch and the flash
const MISS_MS = 500;
const wait = (ms) => playClock.wait(ms); // play time: it stands still while the table is paused

// A figure not on the board walks in from its path's start: it comes into the party's sight (it fades in). One
// that is neither on the board nor in the state walks where nobody sees it: there is nothing to show.
async function walker(board, who, path, state) {
  const known = await board.ready(who).catch(() => null);
  if (known) return known;
  const snap = figureIn(state, who);
  return snap ? board.add(snap, { cell: path[0], appear: true }) : null;
}

async function walkOne(board, move, beat) {
  const { who, path } = move;
  if (!path?.length) throw new Error(`a walk of ${who} has no path`);
  const f = await walker(board, who, path, beat.state);
  if (!f) return; // a newer state took it off while its model loaded, or nobody sees it
  const late = lateOf(beat, move); // a follower lets its hero go first (cue-rules.js)
  if (late) await wait(late);
  const ms = walkAlong(f.motion, path, board.now(), paceOf(beat, move));
  if (ms) await wait(ms);
}

// Every figure of the walk at the same time: the beat ends when the longest walk ends.
async function walk(board, beat) {
  await Promise.all(movesOf(beat).map((move) => walkOne(board, move, beat)));
}

// A blow in reach steps in as it lands; a shot or a throw turns to face the target and stays, and so does a
// spear (it has the reach). A spell cast with no clip of its own (a static caster) steps in, as before: with no
// weapon move it would not move at all.
const STAYS = new Set(["bow", "thrown", "food", "spell", "spear"]);

function aim(a, b, use, blow, now, move) {
  const at = [b.motion.gx, b.motion.gz];
  const lunges = !STAYS.has(use) || (use === "spell" && !move);
  if (lunges) return startLunge(a.motion, at, now, Math.max(0, blow - LUNGE * 0.45));
  faceToward(a.motion, at[0] - a.motion.gx, at[1] - a.motion.gz, now);
}

async function attack(board, beat) {
  if (!beat.use) throw new Error(`an attack by ${beat.who} names no use`);
  const a = await board.ready(beat.who);
  const target = targetOf(beat);
  const b = target ? await board.ready(target) : null;
  const move = moveOf(beat.use, (name) => hasMove(a.body, name));
  const now = board.now();
  const blow = untilBlow(move, beat.use);
  a.attack = { start: now, move };
  const from = board.where(a.id);
  const reach = b ? aimAt([from.x, from.z], board.where(b.id)) : null;
  if (!move) startWeapon(a, beat.use, now, board.catalog?.items, reach);
  if (b) aim(a, b, beat.use, blow, now, move);
  await wait(blow);
  if (b) await strike(board, a, b, beat.use);
}

// The damage type of the weapon the attacker strikes with (a mace smashes though its use is an axe's).
function typeOf(board, by, use) {
  if (!by) return undefined;
  const { held } = heldFor(by, use, board.catalog?.items);
  return held ? board.catalog?.items?.[held.item]?.stats?.type : undefined;
}

async function hit(board, beat) {
  const f = await board.ready(beat.who);
  const by = beat.by ? board.figure(beat.by) : null;
  const shot = takeFlight(board.vfx, f.id);
  if (shot) await shot.land("hit", f.body);
  startHit(f.motion, by ? [by.motion.gx, by.motion.gz] : null, board.now());
  const from = by ? board.where(by.id) : null;
  const use = beat.use || "unarmed";
  landHit(board.vfx, board.where(f.id), { use, type: typeOf(board, by, use), crit: beat.crit, from });
  board.pop?.(f.id, "hit", beat.damage);
  await wait(HIT_MS);
}

async function miss(board, beat) {
  const f = await board.ready(beat.who);
  const by = beat.by ? board.figure(beat.by) : null;
  const at = board.where(f.id);
  const from = by ? board.where(by.id) : { ...at, z: at.z + 1 };
  const side = [-(at.z - from.z), at.x - from.x]; // a step to one side of the blow
  const n = Math.hypot(side[0], side[1]) || 1;
  startLunge(f.motion, [at.x + side[0] / n, at.z + side[1] / n], board.now(), 0, false);
  const shot = takeFlight(board.vfx, f.id);
  if (!shot) whiff(board.vfx, from, at, { use: beat.use || "unarmed" });
  if (shot) puffAt(board.vfx, (await shot.land("miss")).at, Math.max(0.35, at.h * 0.45));
  await wait(MISS_MS);
}

async function turn(board, beat) {
  board.setTurn(beat.who || null);
}

// One handler for each cue of the list both sides read (cues.json; tests/js/figures-cue-names.test.mjs).
const PLAYS = {
  walk,
  attack,
  hit,
  miss,
  heal,
  rise,
  down,
  drop,
  pick_up: pickUp,
  give,
  equip,
  level_up: levelUp,
  feature,
  flee,
  burst,
  slain,
  rested,
  fade,
  spawn,
  travel,
  emote,
  join_party: joinParty,
  leave_party: leaveParty,
  turn,
  chat,
};

export const CUE_NAMES = Object.keys(PLAYS);

// An ambient cue (life's walks, emotes and chats: docs/decisions.md section 2a) plays on by itself: the beat
// queue goes on at once, and when it ends its figures take the newest state (board.catchUp).
async function play(board, beat) {
  checkBeat(beat);
  const ids = whoList(beat);
  board.hold(ids);
  const run = Promise.resolve()
    .then(() => PLAYS[beat.cue](board, beat))
    .finally(() => board.release(ids));
  if (!beat.ambient) return run;
  run.then(
    () => board.catchUp?.(ids),
    (e) => console.warn("an ambient cue did not play", beat.cue, e),
  );
}

// After a cue that failed, its figures take what they hold from the state again (the sync arms them anew).
function rearm(board, beat) {
  for (const id of [...whoList(beat), targetOf(beat)]) {
    const f = id ? board.figure(id) : null;
    if (f) f.armed = null;
  }
}

async function takeState(board, beat, failed) {
  if (!beat?.state) return;
  try {
    await board.sync(beat.state);
  } catch (e) {
    if (!failed) throw e; // the cue's own error is the one to tell
  }
}

export function makeCues(board) {
  return async function cue(beat) {
    const failed = await play(board, beat).then(
      () => null,
      (e) => e,
    );
    if (failed && beat) rearm(board, beat);
    await takeState(board, beat, failed);
    if (failed) throw failed;
  };
}
