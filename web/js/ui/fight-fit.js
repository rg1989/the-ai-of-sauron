// Where the camera looks when a fight starts and when a turn begins, pure: every fighter's whole figure and its name
// plate on the free part of the screen (ui/free-area.js). It pans first, so the fighters stand in the screen's middle
// across (as far as the free part lets them) and the free part's middle down; when they do not all fit at the
// present distance it moves back a little at a time; a turn may come back toward the distance the fight opened at,
// never nearer (play-2 finding 12, after-slice: a hero under the top bar until its own turn; the rematch at the foot
// of the well, in a corner of the map; the critic's figures that ended up tiny).
// ui/fight-camera.js measures the page and the figures and applies the aim.
//
//   fighterBox(view, size, fighter) -> {l, t, r, b} | null   the screen box of its base, its head and the plate that
//     hangs under its base (or over its head, where a crowd puts it); null when a part of it is behind the eye.
//     fighter: {x, y, top, n, plate: {w, h}, reach?}: its ground point (squares), the height over its head, its
//     base (squares); reach {l, t, r, b} (px): how far its plate as the page shows it reaches past that box
//   plateReach(model, shown) -> {l, t, r, b} | null   px each side (0 or more) the shown plate's box reaches past the
//     modelled box: plate-crowd.js may hang a plate a row lower, beside or over the head
//   fitsIn(box, free) -> boolean
//   fitFighters({view, size, free, fighters, far, map, aimed, always, grow, parts, gap, edge, base})
//     -> null | {x, y, dist}
//     view: the rig's view (camera.js), far: its farthest distance (and never past three times view.dist),
//     map: {W, H} (the look point stays on the map), aimed(view): the view the board really draws (camera.js
//     clearOf: tilted up out of a roof), always: aim even when all fit already (a fight's start), grow: false never
//     moves back. free: where the fighters are centred. parts (the page parts, ui/free-area.js pageBoxes), gap,
//     edge: when given, a fighter is on the free part when its box keeps `edge` px from the canvas's sides and
//     `gap` px from every part (beside the party cards counts, after-slice critic findings 2 and 3); else when the
//     fighters' box is inside `free`. base: the distance the fight opened at; a turn comes back toward it (never
//     nearer) when all fit there and it gains more than a step (critic finding 3: the figures ended up tiny).
//     null: they all fit, leave the camera.
//   turnBegins(fight, before) -> "start" | "turn" | null   the snapshot's fight against the one shown before

import { project, unproject } from "../board/camera.js";

const GROW = 1.1; // each step back: a tenth farther
const STEPS = 30; // steps back at most
const MOST = 3; // never more than three times as far as it stood: a page that leaves too little free never sends
// the camera to the whole zone
const CENTRE_TRIES = 6; // pans to bring the fighters' middle onto the free part's middle
const NO_REACH = { l: 0, t: 0, r: 0, b: 0 };
const NEARER = 1.15; // a turn comes nearer by itself only when it gains more than a step back (GROW)

function pointsOf(f) {
  const half = f.n / 2;
  const base = [
    [f.x - half, f.y - half],
    [f.x + half, f.y - half],
    [f.x - half, f.y + half],
    [f.x + half, f.y + half],
  ].map(([x, y]) => [x, y, 0]);
  const head = [
    [f.x, f.y],
    [f.x - half, f.y],
    [f.x + half, f.y],
    [f.x, f.y - half],
    [f.x, f.y + half],
  ].map(([x, y]) => [x, y, f.top]);
  return { base, head };
}

export function fighterBox(view, size, fighter) {
  const { base, head } = pointsOf(fighter);
  const seen = [...base, ...head].map(([x, y, h]) => project(view, size, x, y, h));
  if (seen.some((p) => !p)) return null;
  const foot = project(view, size, fighter.x, fighter.y, 0);
  const xs = seen.map((p) => p.x);
  const ys = seen.map((p) => p.y);
  const plate = fighter.plate || { w: 0, h: 0 };
  const under = Math.max(...seen.slice(0, base.length).map((p) => p.y)); // the base's front edge
  const reach = fighter.reach || NO_REACH;
  return {
    l: Math.min(...xs, foot.x - plate.w / 2) - reach.l,
    t: Math.min(...ys) - plate.h - reach.t, // a crowded plate goes over the head (board/figures/plate-crowd.js)
    r: Math.max(...xs, foot.x + plate.w / 2) + reach.r,
    b: Math.max(...ys, under + plate.h) + reach.b,
  };
}

export function plateReach(model, shown) {
  if (!model || !shown) return null;
  return {
    l: Math.max(0, model.l - shown.l),
    t: Math.max(0, model.t - shown.t),
    r: Math.max(0, shown.r - model.r),
    b: Math.max(0, shown.b - model.b),
  };
}

export function fitsIn(box, free) {
  return box.l >= free.l && box.t >= free.t && box.r <= free.r && box.b <= free.b;
}

function unionOf(boxes) {
  if (boxes.some((box) => !box)) return null;
  return {
    l: Math.min(...boxes.map((b) => b.l)),
    t: Math.min(...boxes.map((b) => b.t)),
    r: Math.max(...boxes.map((b) => b.r)),
    b: Math.max(...boxes.map((b) => b.b)),
  };
}

function between(value, low, high) {
  return Math.min(high, Math.max(low, value));
}

// The fighters' box as the board draws this view; null when one is behind the eye.
function boxAt(job, view) {
  const seen = job.aimed(view);
  return unionOf(job.fighters.map((f) => fighterBox(seen, job.size, f)));
}

// Where the fighters' box should have its middle: across, the screen's middle as far as the free part lets it (a
// roll card at the right moves them left only as far as it takes); down, the free part's middle.
function targetOf(box, free, size) {
  const half = (box.r - box.l) / 2;
  const across =
    half * 2 <= free.r - free.l ? between(size.w / 2, free.l + half, free.r - half) : (free.l + free.r) / 2;
  return [across, (free.t + free.b) / 2];
}

// Pan so the fighters' box has its middle on the target (perspective: a few tries).
function centred(job, view) {
  let now = view;
  const { free, size, map } = job;
  for (let i = 0; i < CENTRE_TRIES; i++) {
    const box = boxAt(job, now);
    if (!box) return now;
    const [x0, y0] = targetOf(box, free, size);
    const dx = (box.l + box.r) / 2 - x0;
    const dy = (box.t + box.b) / 2 - y0;
    if (Math.abs(dx) < 1 && Math.abs(dy) < 1) return now;
    const seen = job.aimed(now);
    const there = unproject(seen, size, size.w / 2 + dx, size.h / 2 + dy);
    const here = unproject(seen, size, size.w / 2, size.h / 2);
    if (!there || !here) return now;
    const x = between(now.x + there.gx - here.gx, 0, map.W);
    const y = between(now.y + there.gy - here.gy, 0, map.H);
    now = { ...now, x, y };
  }
  return now;
}

function clearOfParts(box, parts, gap) {
  return parts.every(
    (p) => box.r <= p.l - gap || box.l >= p.r + gap || box.b <= p.t - gap || box.t >= p.b + gap,
  );
}

function inside(box, size, edge) {
  return box.l >= edge && box.t >= edge && box.r <= size.w - edge && box.b <= size.h - edge;
}

// Each fighter inside the canvas's edge and clear of every page part.
function eachClear(job, view) {
  const seen = job.aimed(view);
  return job.fighters.every((f) => {
    const box = fighterBox(seen, job.size, f);
    return Boolean(box) && inside(box, job.size, job.edge) && clearOfParts(box, job.parts, job.gap);
  });
}

function fits(job, view) {
  if (job.parts) return eachClear(job, view);
  const box = boxAt(job, view);
  return Boolean(box) && fitsIn(box, job.free);
}

function realParts(parts) {
  return parts ? parts.filter((p) => p.r > p.l && p.b > p.t) : null;
}

// Back a little at a time until all fit, never past the farthest zoom nor three times as far as it stood.
function backed(job, from) {
  const most = Math.min(job.far, job.view.dist * MOST);
  let now = from;
  for (let step = 0; job.grow && step < STEPS && !fits(job, now) && now.dist < most; step++) {
    now = centred(job, { ...now, dist: Math.min(most, now.dist * GROW) });
  }
  return now;
}

// The job with its defaults: the board's own view, aim only when someone is off, move back when they need it.
function jobOf(ask) {
  const job = { aimed: (v) => v, always: false, grow: true, gap: 0, edge: 0, base: null, ...ask };
  return { ...job, parts: realParts(ask.parts) };
}

export function fitFighters(ask) {
  if (!ask.fighters.length) return null;
  const job = jobOf(ask);
  const { view, always } = job;
  const fitNow = fits(job, view);
  const nearest = job.base ? Math.min(view.dist, job.base) : view.dist;
  if (!always && fitNow && nearest >= view.dist) return null;
  const now = backed(job, centred(job, { ...view, dist: nearest }));
  if (!always && fitNow && now.dist * NEARER > view.dist) return null; // nearer by less than a step: leave it
  return { x: now.x, y: now.y, dist: now.dist };
}

export function turnBegins(fight, before) {
  if (!fight) return null;
  if (!before) return "start";
  const same = fight.round === before.round && fight.at === before.at && fight.current === before.current;
  return same ? null : "turn";
}
