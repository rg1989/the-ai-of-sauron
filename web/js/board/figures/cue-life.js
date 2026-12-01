// The cues of a figure's life and its place in the party (docs/contracts.md section 3), played on the board:
//   heal         the caster's move played before (the attack cue); a gold-green light rises over the healed figure
//                (heal-looks.js), a green "+N" floats up (numbers.js), its health arc fills as the light passes, and
//                a downed figure gets up (its fall played back, or its slump undone) as the light reaches it
//   rise         a downed figure that comes round (the fight's end: at 1 HP, a beaten party at half) gets up: its
//                fall played back or its slump undone, a green "+N", the arc at the new hp; no light (no spell
//                healed it)
//   down         it falls (its fall clip, a slump, or a figurine tipping over) and lies there
//   emote        beat.emote (its clip, or a figurine move)
//   join_party   it nods to the party and its ring turns to its new side (green)
//   leave_party  it waves to the party
//
//   heal(board, beat), rise(board, beat), down(board, beat), emote(board, beat), joinParty(board, beat), leaveParty(board, beat)
//   hpDuring(from, to, part) -> the hp the health arc shows `part` of the way through a heal

import { emoteClip } from "./body-clips.js";
import { figureIn } from "./cue-rules.js";
import { EMOTES, emoteMs } from "./emote-moves.js";
import { setDown } from "./figure-move.js";
import { HEAL_MS, RISE_AT, RISE_MS, healAt, healLight } from "./heal-looks.js";
import { setSide } from "./model-body.js";
import { RISE } from "./clips.js";
import { TIP } from "./motion.js";
import { playClock } from "../../play/clock.js";

const wait = (ms) => playClock.wait(ms); // play time: it stands still while the table is paused
const BASE = 0.42; // squares: the radius of a figure's base ring, where the heal's light starts

export function hpDuring(from, to, part) {
  return from + (to - from) * healAt(part).fill;
}

// While the light rises: the arc fills with it, and a downed figure gets up as it reaches the body.
function healing(board, f, beat, from, to, ms) {
  let start = null;
  let risen = !beat.rose;
  return {
    step(t) {
      if (start === null) start = t;
      const part = (t - start) / ms;
      f.hpShown = hpDuring(from, to, Math.min(1, part));
      if (!risen && part >= RISE_AT) {
        risen = true;
        setDown(f.motion, false, board.now());
      }
      return part < 1;
    },
    end() {
      if (!risen) setDown(f.motion, false, board.now());
    },
  };
}

export async function heal(board, beat) {
  const f = await board.ready(beat.who);
  const after = figureIn(beat.state, beat.who);
  const from = Number(f.snap.hp) || 0;
  const to = after ? Number(after.hp) : from + (Number(beat.amount) || 0);
  const at = board.where(f.id);
  const ms = beat.rose ? RISE_MS : HEAL_MS;
  healLight(board.vfx, { ...at, r: BASE * (f.n || 1) }, ms);
  board.vfx.add(healing(board, f, beat, from, to, ms));
  board.pop?.(f.id, "heal", beat.amount);
  await wait(ms);
  f.snap = { ...f.snap, hp: to }; // until the beat's state comes, the arc stays full
  f.hpShown = null;
}

export async function rise(board, beat) {
  const f = await board.ready(beat.who);
  const after = figureIn(beat.state, beat.who);
  setDown(f.motion, false, board.now());
  board.pop?.(f.id, "heal", beat.amount);
  await wait(beat.ms ?? RISE);
  if (after) f.snap = { ...f.snap, hp: Number(after.hp) };
}

export async function down(board, beat) {
  const f = await board.ready(beat.who);
  if (!f.motion.down) setDown(f.motion, true, board.now());
  const left = TIP - (board.now() - f.motion.downStart);
  if (left > 0) await wait(left);
}

async function play(board, f, id, seed = 0) {
  if (!EMOTES[id]) throw new Error(`no emote "${id}"`);
  const e = { id, seed, start: board.now() };
  f.emote = e;
  const ms = emoteClip(f.body, e)?.ms ?? emoteMs(e.id, 0);
  await wait(ms);
  if (f.emote === e) f.emote = null;
}

export async function emote(board, beat) {
  const f = await board.ready(beat.who);
  await play(board, f, beat.emote, beat.seed || 0);
}

export async function joinParty(board, beat) {
  const f = await board.ready(beat.who);
  const side = beat.side || figureIn(beat.state, beat.who)?.side;
  if (side && side !== f.snap.side) {
    f.snap = { ...f.snap, side };
    if (f.body) setSide(f.body, side);
  }
  await play(board, f, "yes");
}

export async function leaveParty(board, beat) {
  const f = await board.ready(beat.who);
  await play(board, f, "wave");
}
