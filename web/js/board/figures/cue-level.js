// The level_up cue (docs/heroes.md section 4): a pillar of golden light on the hero's figure and the figure growing
// for a moment (level-looks.js); the page's level-up card follows it (web/js/ui/heroes/levelup.js). Nothing else
// changes on the board: the beat's state carries the new numbers (its health arc reads the new hit points).
//
//   levelUp(board, beat) -> Promise       board: index.js (ready, where, vfx, now)

import { PILLAR_MS, SWELL_MS, pillarLight } from "./level-looks.js";
import { playClock } from "../../play/clock.js";

const BASE = 0.46; // squares: a little wider than the base ring
const wait = (ms) => playClock.wait(ms); // play time: it stands still while the table is paused

export async function levelUp(board, beat) {
  const f = await board.ready(beat.who);
  const at = board.where(f.id);
  pillarLight(board.vfx, { ...at, r: BASE * (f.n || 1) });
  f.swell = { start: board.now() + 150, ms: SWELL_MS };
  await wait(PILLAR_MS);
  f.swell = null;
}
