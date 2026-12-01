// The ends of a creature in an act whose defeat is slay (docs/contracts.md section 3, game/rules/defeat.py). The
// creature of an act whose defeat is catch bursts into pages instead (cue-leave.js burst).
//   slain    it drops everything it holds, falls (its fall clip, else a slump or a tip, as `down` does), lies about
//            a second once down (LIE_MS; a beat's `ms` replaces it, for the tests), fades out and is gone
//   rested   laid to rest or tricked: it drops everything, stands still while a pale light rises through it
//            (rest-looks.js), fades out as the light passes its chest, and is gone
//   fade     let go, or gone by a bargain (a person's gone words say "cue": "fade"): it drops everything, stands a
//            moment (STILL_MS; a beat's `ms` replaces it), fades out where it stands with no light, and is gone
//
//   slain(board, beat), rested(board, beat), fade(board, beat) -> Promise
//   fallMs(f) -> ms     how long its fall takes: its fall clip, else TIP
//   board: index.js (now, ready, remove, where, vfx, ground)

import { dropsOf } from "./cue-leave.js";
import { dropSlot } from "./cue-things.js";
import { startFade } from "./figure.js";
import { setDown } from "./figure-move.js";
import { TIP } from "./motion.js";
import { FADE_AT, REST_MS, restLight } from "./rest-looks.js";
import { playClock } from "../../play/clock.js";

export const LIE_MS = 1000;
export const STILL_MS = 400;
const wait = (ms) => playClock.wait(ms); // play time: it stands still while the table is paused

// How long its fall takes: its fall clip's length, else the slump or the tip (motion.js TIP).
export function fallMs(f) {
  return Math.max(TIP, f.body?.template?.rig?.lengths?.fall || 0);
}

function dropAll(board, f, state) {
  return dropsOf(board, f, state).map(({ slot, g }) => dropSlot(board, f, slot, g));
}

async function fadeAway(board, f, falling) {
  await startFade(f, "fade", board.now());
  board.remove(f.id);
  await Promise.all(falling);
}

export async function slain(board, beat) {
  const f = await board.ready(beat.who);
  const falling = dropAll(board, f, beat.state);
  if (!f.motion.down) setDown(f.motion, true, board.now());
  const left = fallMs(f) - (board.now() - f.motion.downStart);
  if (left > 0) await wait(left);
  await wait(beat.ms ?? LIE_MS);
  await fadeAway(board, f, falling);
}

export async function rested(board, beat) {
  const f = await board.ready(beat.who);
  const falling = dropAll(board, f, beat.state);
  restLight(board.vfx, board.where(f.id), REST_MS);
  await wait(REST_MS * FADE_AT);
  await fadeAway(board, f, falling);
}

export async function fade(board, beat) {
  const f = await board.ready(beat.who);
  const falling = dropAll(board, f, beat.state);
  await wait(beat.ms ?? STILL_MS);
  await fadeAway(board, f, falling);
}
