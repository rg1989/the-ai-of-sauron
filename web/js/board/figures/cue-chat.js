// The chat cue (docs/decisions.md section 2a): `who` and `with` turn to face each other and trade their written
// exchange (`lines`, lines[0] by who, then turn about; or `by`: the speaker of each line), one line at a time in a
// speech bubble over its speaker (chat-bubbles.js times them, bubbles.js draws them). No voice. With no `with`
// (a snub said to nobody) nobody turns and every line is `who`'s. `emote`: who's emote, with its last line. The cue
// ends once they have turned; the bubbles play on by themselves. A chat with no lines is an error: never empty
// bubbles.
//
//   chat(board, beat)      board.bubble(id, text, at, ms): one line over a figure from time `at`;
//                          board.emoteAt(id, emote, at): an emote from time `at`

import { chatScript } from "./chat-bubbles.js";
import { faceToward } from "./figure-move.js";

const TURN_MS = 350;
const wait = (ms) => new Promise((done) => setTimeout(done, ms));

function speakerOf(beat, line, i) {
  if (Array.isArray(beat.by) && beat.by[i]) return beat.by[i];
  return line.side && beat.with ? beat.with : beat.who;
}

export async function chat(board, beat) {
  if (!Array.isArray(beat.lines) || !beat.lines.length) throw new Error(`a chat by ${beat.who} has no lines`);
  const a = await board.ready(beat.who);
  const now = board.now();
  if (beat.with) {
    const b = await board.ready(beat.with);
    faceToward(a.motion, b.motion.gx - a.motion.gx, b.motion.gz - a.motion.gz, now);
    faceToward(b.motion, a.motion.gx - b.motion.gx, a.motion.gz - b.motion.gz, now);
  }
  let last = 0;
  chatScript(beat.lines).forEach((line, i) => {
    const id = speakerOf(beat, line, i);
    if (id === beat.who) last = line.at;
    board.bubble?.(id, line.text, now + line.at, line.ms);
  });
  if (beat.emote) board.emoteAt?.(beat.who, beat.emote, now + last);
  await wait(TURN_MS);
}
