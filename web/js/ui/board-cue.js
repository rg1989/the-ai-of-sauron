// A cue beat on the board (ui/board-view.js view.cue): the figures play it, and a cast's attack cue with an `area`
// flashes the squares it covered on every screen (docs/heroes.md section 8). Moved out of ui/board-view.js.
//
//   playCue(live, beat) -> Promise      live: {board, figures}
//   cueCap(beat) -> ms the board waits for the cue before it goes on (a long walk takes longer)

import { flashOf } from "./area-preview.js";

const CUE_MS_PER_SQUARE = 1000;
const STEP_CAP_MS = 15000;

export function playCue(live, beat) {
  const flash = flashOf(beat);
  if (flash) live.board.flashArea(flash.cells, flash.colour);
  return live.figures.cue(beat);
}

export function cueCap(beat) {
  const paths = beat.moves ? beat.moves.map((m) => m.path || []) : [beat.path || []];
  return Math.max(STEP_CAP_MS, ...paths.map((path) => path.length * CUE_MS_PER_SQUARE));
}
