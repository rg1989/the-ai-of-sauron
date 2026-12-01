// The cues that bring a figure onto the board or take it off (docs/contracts.md section 3, SPEC section 6): a
// flee walks the server's path at a run and dives into the exit; a burst drops everything the creature holds,
// pops it into a swirl of pages that fly to Folio, and it is gone; a travel fades the party out; a spawn
// walks in along its path (or grows in on its square when the beat has no path).
//
//   flee(board, beat), burst(board, beat), travel(board, beat), spawn(board, beat) -> Promise
//   dropsOf(board, f, state) -> [{slot, g}]   what a leaving creature drops: the state's new ground items
//   board: index.js (now, ready, add, remove, vfx, ground, catalog, where, folio)

import { droppedSlot, figureIn, whoList } from "./cue-rules.js";
import { dropSlot } from "./cue-things.js";
import { startFade } from "./figure.js";
import { walkAlong } from "./figure-move.js";
import { burstPages } from "./pages.js";
import { playClock } from "../../play/clock.js";

const FLEE_PACE = 1.6; // a fleeing figure runs
const wait = (ms) => playClock.wait(ms); // play time: it stands still while the table is paused

async function walkThen(board, f, path, pace) {
  const ms = walkAlong(f.motion, path, board.now(), pace);
  if (ms) await wait(ms);
}

export async function flee(board, beat) {
  const f = await board.ready(beat.who);
  await walkThen(board, f, beat.path, FLEE_PACE);
  if (beat.exit) await walkThen(board, f, [beat.exit], FLEE_PACE);
  await startFade(f, "dive", board.now());
  board.remove(f.id);
}

// The ground items of the burst's state that are new on the board: what the creature drops as it is caught (or
// slain, or laid to rest: cue-end.js).
export function dropsOf(board, f, state) {
  const fresh = (state?.ground || []).filter((g) => !board.ground.has(g.id));
  const drops = [];
  let holds = { ...(f.snap.holds || {}) };
  for (const g of fresh) {
    const slot = droppedSlot(holds, {}, g);
    if (!slot) continue;
    drops.push({ slot, g });
    holds = { ...holds, [slot]: undefined };
  }
  return drops;
}

export async function burst(board, beat) {
  const f = await board.ready(beat.who);
  const drops = dropsOf(board, f, beat.state);
  const falling = drops.map(({ slot, g }) => dropSlot(board, f, slot, g));
  const at = board.where(f.id);
  const popped = startFade(f, "pop", board.now());
  const pages = burstPages(board.vfx, at, () => board.folio(f.id));
  await popped;
  board.remove(f.id);
  await Promise.all([pages, ...falling]);
}

export async function travel(board, beat) {
  const figures = await Promise.all(whoList(beat).map((id) => board.ready(id)));
  await Promise.all(figures.map((f) => startFade(f, "fade", board.now())));
  for (const f of figures) board.remove(f.id);
}

export async function spawn(board, beat) {
  const snap = figureIn(beat.state, beat.who);
  if (!snap) throw new Error(`a spawn of ${beat.who} has no such figure in its state`);
  if (beat.path?.length > 1) {
    // It stands at the start of its way from its first frame.
    const f = await board.add(snap, { cell: beat.path[0] });
    if (f) await walkThen(board, f, beat.path.slice(1), 1);
    return;
  }
  const f = await board.add(snap, { grow: true });
  await f?.arrived; // null: a newer state took it off while its model loaded
}
