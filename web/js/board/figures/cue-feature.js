// The feature cue (a hero uses a class feature on a figure: Bardic Inspiration, Action Surge, Second Wind, Steady
// Aim): a warm light rises over the figure it was used on (heal-looks.js, the same light a heal shows) and the
// feature's name floats up over its head in gold (numbers.js "word"). Hit points it gives back are the heal cue's
// own.
//
//   feature(board, beat) -> Promise      beat: {who, target?, name?, feature?, text?}; target defaults to who

import { healLight } from "./heal-looks.js";
import { playClock } from "../../play/clock.js";

const LIGHT_MS = 1000;
const BASE = 0.42;
const wait = (ms) => playClock.wait(ms); // play time: it stands still while the table is paused

function nameOf(beat) {
  if (beat.name) return beat.name;
  const id = beat.feature || "";
  return id
    .split("-")
    .filter(Boolean)
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

export async function feature(board, beat) {
  const on = await board.ready(beat.target || beat.who);
  healLight(board.vfx, { ...board.where(on.id), r: BASE * (on.n || 1) }, LIGHT_MS);
  board.pop?.(on.id, "word", nameOf(beat));
  await wait(LIGHT_MS);
}
