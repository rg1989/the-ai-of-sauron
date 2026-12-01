// The figures on the board and their life: made from the snapshot (their model loads once per catalogue key),
// updated from it, taken off by their cue, faded out quietly when they leave the party's sight (and in again when
// they come back into it), or faded out with a warning when they leave a snapshot without a fog with no cue. A new
// zone is a new board. A model that does not load is an error shown on the board, never a picture.
//
//   makeRoster(stage, catalog, plates) -> r    r.figures: id -> figure (model in); r.busy: id -> cues playing
//   create(r, snap, opts) -> Promise<figure | null>   opts: {cell: where it starts, grow: it grows in
//                                              (f.arrived), appear: it fades in (it came into sight)}; null: it
//                                              left the board while its model loaded
//   sync(r, state) -> Promise                     the figures and ground items of the snapshot
//   ready(r, id) -> Promise<figure>               rejects when it is not on the board
//   remove(r, id), fail(r, error)

import { armFigure, disposeFigure, makeFigure, startFade, updateFigure } from "./figure.js";
import { makeGround } from "./ground-items.js";
import { loadTemplate } from "./models.js";
import { planSync } from "./sync-plan.js";
import { SIDE_COLOURS } from "./xray.js";
import { playClock } from "../../play/clock.js";

// The figures' time is play time (play/clock.js): while the table is paused their walks, clips and effects freeze.
// A figure that comes into sight while paused (a page opened or reloaded then) stands there at once: its fade in
// would stand still at nothing.
export const now = () => playClock.now();
const fadesIn = () => !playClock.held();

export function makeRoster(stage, catalog, plates) {
  return {
    stage,
    catalog,
    plates,
    figures: new Map(),
    loading: new Map(), // id -> Promise<figure>
    latest: new Map(), // id -> the newest snapshot figure seen
    busy: new Map(), // id -> how many cues play it now
    poses: new Map(), // id -> its pose this frame
    ground: makeGround(stage, catalog),
    zone: null,
    turnId: null,
    speakingId: null,
    onPlaced: () => {},
  };
}

export function fail(r, e) {
  console.error("board figures:", e);
  r.plates.error(e?.message || String(e));
}

function plateOf(r, snap) {
  r.plates.sync(snap.id, { name: snap.name, colour: SIDE_COLOURS[snap.side] });
}

async function placed(r, snap, template, opts) {
  const start = opts.cell ? { ...snap, cell: opts.cell } : snap;
  const f = makeFigure(start, template, r.stage.scene, r.stage.room || null);
  f.snap = snap;
  if (opts.grow) f.arrived = startFade(f, "grow", now());
  else if (opts.appear && fadesIn()) startFade(f, "appear", now());
  r.figures.set(snap.id, f);
  plateOf(r, snap);
  r.onPlaced(f);
  await armFigure(f, r.catalog);
  const newer = r.latest.get(snap.id);
  if (newer && newer !== snap && !r.busy.get(snap.id)) await updateFigure(f, newer, now(), r.catalog);
  return f;
}

// r.loading holds the one load each figure on the board was made by. A load that is no longer there when its
// model is in (the figure left the snapshot, or a new zone made it again) places nothing and gives null.
export function create(r, snap, opts = {}) {
  if (r.loading.has(snap.id)) return r.loading.get(snap.id);
  const entry = r.catalog.figures[snap.model];
  const mine = () => r.loading.get(snap.id) === made;
  const made = Promise.resolve()
    .then(() => {
      if (!entry) throw new Error(`no figure model "${snap.model}" in the catalogue for ${snap.id}`);
      return loadTemplate(snap.model, entry);
    })
    .then((template) => (mine() ? placed(r, snap, template, opts) : null));
  r.loading.set(snap.id, made);
  made.catch((e) => {
    if (mine()) r.loading.delete(snap.id);
    fail(r, e);
  });
  return made;
}

export function remove(r, id) {
  const f = r.figures.get(id);
  r.figures.delete(id);
  r.loading.delete(id);
  r.poses.delete(id);
  r.plates.remove(id);
  if (f) disposeFigure(f);
}

// A figure that left the snapshot with no cue fades out: quietly when it left the party's sight, else the board
// says so. Seen again before the fade is over, it stays (sync fades it back in).
async function leave(r, id, quiet) {
  const f = r.figures.get(id);
  if (!f) {
    remove(r, id); // it left while its model loaded: it never stands on the board
    return;
  }
  if (f.leaving) return;
  if (!quiet) console.warn(`board figures: ${id} left the board without a cue`);
  f.leaving = true;
  await startFade(f, "fade", now());
  if (f.leaving && r.figures.get(id) === f) remove(r, id);
}

// A fading figure the snapshot shows again comes back: it fades in where it is.
function comeBack(f) {
  if (!f.leaving) return;
  f.leaving = false;
  if (fadesIn()) return startFade(f, "appear", now());
  f.fade?.done();
  f.fade = null;
  return undefined;
}

function known(r) {
  const ids = new Set([...r.figures.keys(), ...r.loading.keys()]);
  const busy = (id) => r.busy.get(id) > 0;
  return new Map([...ids].map((id) => [id, { busy: busy(id) }]));
}

export function sync(r, state) {
  const plan = planSync(known(r), state, r.zone);
  r.zone = state.zone;
  for (const f of state.figures || []) r.latest.set(f.id, f);
  const work = [r.ground.sync(state)];
  for (const id of plan.gone) {
    if (plan.newZone) remove(r, id);
    else work.push(leave(r, id, false));
  }
  for (const id of plan.unseen) leave(r, id, true); // out of sight: a quiet fade (nobody waits for it)
  for (const snap of plan.add) work.push(create(r, snap, { appear: !plan.newZone }));
  for (const snap of plan.update) {
    const f = r.figures.get(snap.id);
    if (f) comeBack(f);
    plateOf(r, snap);
    if (f) work.push(updateFigure(f, snap, now(), r.catalog));
  }
  return Promise.all(work);
}

export async function ready(r, id) {
  const f = r.figures.get(id) || (await r.loading.get(id));
  if (!f || f.gone) throw new Error(`no figure "${id}" on the board`);
  return f;
}
