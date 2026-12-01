// The figures of the board: everything that stands and moves on it, and the things lying on the ground. Every
// figure is its own 3D model (content/catalog/figures.json); a model that does not load is an error on the
// board, never a picture. The snapshot is the only truth: sync shows it, a cue plays the change a beat
// brings.
//
//   makeFigures(stage, catalog) -> figures
//     stage: {scene, camera, renderer, canvas, onFrame(fn) -> off, size() -> {w, h}, room (or null),
//             project(x, y, h) -> {x, y, ppu, depth} | null}
//     catalog: {figures, skins, items} (content/catalog/*.json as written: its variants are resolved here,
//              variants.js)
//   figures.sync(snapshot) -> Promise     create, update and remove figures and ground items to match; a
//                                         figure a cue plays is left to its cue; one that leaves with no cue
//                                         fades out (a warning)
//   figures.cue(beat) -> Promise          play a cue beat (cues.js), then take its state; a hit or a heal
//                                         floats its number over the head (numbers.js); a chat its
//                                         written lines in bubbles (bubbles.js); an ambient cue holds nothing
//   figures.speaking(id | null)           the speaking ring, the raised plate, the pulsing silhouette
//   figures.thinking(id | null)           the raised plate with typing dots while the DM answers that figure
//   figures.turn(id | null)               the ring of the current fighter
//   figures.mine(ids)                     the heroes this screen plays: a second bright ring under each
//   figures.figureTop(id) -> {x, y} | null      the screen point over its head
//   figures.where(id) -> {x, z, feet, h, hand} | null   where it stands now, in squares (mid-walk too)
//   figures.standOf(id) -> {top, n} | null      the height over its head and its base (squares): the fight's camera
//                                         (screen.js standOf: a figure placed but not yet framed stands too)
//   figures.pick(px, py) -> id | null     the figure under a canvas pixel (CSS pixels)
//   figures.hit(px, py) -> {kind: "figure", id, cell, depth} | null   the same, for board.addPick
//   figures.hover(px, py) -> {kind: "figure" | "item", id, name} | null   the figure (else the thing lying on
//                                         the ground) under the pointer; it lights up from its own model (hover.js:
//                                         a lift in brightness, never a ring or a sprite). hover(null) clears it.
//   figures.itemHit(px, py) -> {kind: "item", id, cell, depth, wins} | null   a ground item, for board.addPick;
//                                         wins: it wins over the figure under the pointer (pointed.js)
//   figures.errors() -> [text]            what failed to load or play
//   figures.clipOf(id) -> the role its clip plays ("idle", "walk"...; "" static; null: not on the board)
//   figures.dispose()

import { tipOf } from "./attach.js";
import { makeCues } from "./cues.js";
import { emote } from "./cue-life.js";
import { frameFigure, updateFigure } from "./figure.js";
import { makeBubbles } from "./bubbles.js";
import { makePlates } from "./labels.js";
import { makeNumbers } from "./numbers.js";
import { playing } from "./body-clips.js";
import { useXray } from "./model-body.js";
import { withVariants } from "./variants.js";
import { create, fail, makeRoster, now, ready, remove, sync } from "./roster.js";
import { easeGlow } from "./hover.js";
import { choosePointed } from "./pointed.js";
import { footPoint, hitAt, nearestAt, pickAt, rayAt, standOf, topPoint } from "./screen.js";
import { hasHead, headPoint, liveTop, outlineOf } from "./screen.js";
import { makeVfx } from "./vfx.js";
import { warmUp } from "./warm-up.js";
import { SPEAKING, pulseXray } from "./xray.js";
import { playClock } from "../../play/clock.js";

export function makeEmoteTimers(playFn, { clock = playClock } = {}) {
  const active = new Set();
  function schedule(who, name, at) {
    const delay = Math.max(0, at - clock.now());
    const id = clock.setTimeout(() => {
      active.delete(id);
      playFn(who, name);
    }, delay);
    active.add(id);
  }
  function clear() {
    for (const id of active) clock.clearTimeout(id);
    active.clear();
  }
  return { schedule, clear };
}

let reducedMotion = false;
const motionQuery = globalThis.window?.matchMedia?.("(prefers-reduced-motion: reduce)");
if (motionQuery) {
  reducedMotion = Boolean(motionQuery.matches);
  motionQuery.addEventListener?.("change", (e) => (reducedMotion = Boolean(e.matches)));
}
const reduced = () => reducedMotion;

function handOf(f) {
  const tip = tipOf(f.body, "right");
  if (tip) return tip.toArray();
  const grip = f.template.grips.right;
  const bone = grip && f.body.copy.root.getObjectByName(grip.name);
  return bone ? bone.getWorldPosition(bone.position.clone()).toArray() : null;
}

function where(r, id) {
  const f = r.figures.get(id);
  if (!f) return null;
  const pose = r.poses.get(id);
  const feet = Math.max(0, pose?.y ?? 0); // a flier hovers: its feet are above the ground
  return { x: pose?.x ?? f.motion.gx, z: pose?.z ?? f.motion.gz, feet, h: f.h, hand: handOf(f) };
}

// Where the pages of a burst fly in: over the Folio figure (the Grand Bestiary), or nowhere (up and away).
function folio(r, from) {
  const book = r.figures.get("folio") || [...r.figures.values()].find((f) => f.snap.model.endsWith("/folio"));
  if (!book || book.id === from || book.gone) return null;
  const pose = r.poses.get(book.id);
  return pose ? [pose.x, pose.top, pose.z] : null;
}

function speaking(r, id) {
  if (id && !r.figures.has(id) && !r.loading.has(id)) {
    console.error(`board figures: ${id} speaks, but is not on the board`);
  }
  r.speakingId = id || null;
  for (const f of r.figures.values()) markSpeaking(r, f);
}

function markSpeaking(r, f) {
  const on = f.id === r.speakingId;
  if (on !== f.speaking) useXray(f.body, on ? SPEAKING : null);
  f.speaking = on;
}

function thinking(r, id) {
  for (const f of r.figures.values()) f.thinking = f.id === id;
}

function turn(r, id) {
  r.turnId = id || null;
  for (const f of r.figures.values()) f.turn = f.id === r.turnId;
}

// Where a figure's name plate hangs this frame and what of the figure is on the screen (labels.js).
function plateAt(stage, f, pose) {
  return {
    foot: footPoint(stage, pose, f.n),
    top: topPoint(stage, pose),
    head: headPoint(stage, f, pose),
    slim: hasHead(f),
    outline: outlineOf(stage, pose, f.n),
    opacity: pose.opacity,
    speaking: f.speaking || f.thinking,
    thinking: f.thinking && !f.speaking,
    turn: f.turn,
  };
}

function frame(r, vfx, numbers, bubbles) {
  r.frameId = (r.frameId || 0) + 1;
  r.pointerCache = null;
  const t = now();
  const dt = r.lastFrame === undefined ? 0 : t - r.lastFrame;
  r.lastFrame = t;
  const still = reduced();
  pulseXray(t);
  r.plates.frame();
  r.ground.frame(dt);
  for (const f of r.figures.values()) {
    f.glow = easeGlow(f.glow || 0, f.id === r.hoverId ? 1 : 0, dt);
    f.mine = r.mineIds.has(f.id);
    const pose = frameFigure(f, t, still);
    r.poses.set(f.id, pose);
    r.plates.place(f.id, plateAt(r.stage, f, pose));
  }
  r.plates.settle();
  vfx.frame(t);
  const topOf = (id) => {
    const pose = r.poses.get(id);
    return pose ? liveTop(r.stage, r.figures.get(id), pose) : null;
  };
  numbers.frame(t, topOf, { plates: r.plates.boxes(), bodies: r.plates.bodies(), mark: r.plates.mark });
  bubbles.frame(t, topOf);
}

// After an ambient cue (life) its figures take the newest state the board has seen for them.
function catchUp(r, ids) {
  for (const id of ids) {
    const f = r.figures.get(id);
    const snap = r.latest.get(id);
    if (f && snap && !(r.busy.get(id) > 0)) updateFigure(f, snap, now(), r.catalog);
  }
}

// What the cues may do on the board (cues.js, cue-things.js, cue-leave.js).
function boardOf(r, vfx, numbers, bubbles) {
  const board = {
    now,
    vfx,
    pop: (id, kind, amount) => numbers.pop(id, kind, amount, now()),
    bubble: (id, text, at, ms) => bubbles.say(id, text, at, ms),
    catchUp: (ids) => catchUp(r, ids),
    catalog: r.catalog,
    ground: r.ground,
    ready: (id) => ready(r, id),
    add: (snap, opts) => create(r, snap, opts),
    remove: (id) => remove(r, id),
    sync: (state) => sync(r, state),
    where: (id) => where(r, id),
    folio: (from) => folio(r, from),
    figure: (id) => r.figures.get(id),
    setTurn: (id) => turn(r, id),
    hold: (ids) => ids.forEach((id) => r.busy.set(id, (r.busy.get(id) || 0) + 1)),
    release: (ids) => ids.forEach((id) => r.busy.set(id, r.busy.get(id) - 1)),
  };
  // a chat's emote with its last line (cue-chat.js): played later on the play clock, holding nothing
  const emotes = makeEmoteTimers((who, name) =>
    emote(board, { who, emote: name }).catch((e) => console.warn("a chat's emote", e)),
  );
  board.emoteAt = (who, name, at) => emotes.schedule(who, name, at);
  board.clearEmotes = () => emotes.clear();
  return board;
}

function itemName(r, item) {
  return r.catalog.items?.[item]?.name || String(item).replace(/-/g, " ");
}

// The figure or the thing lying on the ground under the pointer (pointed.js has the rules); it lights up, everything
// else goes dark.
function underPointer(r, px, py) {
  if (px === null || px === undefined) {
    r.pointerCache = null;
    return { id: null, lying: null };
  }
  const hit = r.pointerCache;
  if (hit && hit.frameId === r.frameId && hit.px === px && hit.py === py) return hit.result;
  const item = r.ground.pick(rayAt(r.stage, px, py));
  const near = nearestAt(r.stage, r.figures.values(), px, py);
  const figure = near && {
    id: near.f.id,
    distance: near.distance,
    side: near.f.snap.side,
    mine: r.mineIds.has(near.f.id),
  };
  const atFeet = figure?.mine ? r.ground.atCell(near.f.motion.cell) : null;
  const result = choosePointed({ item, figure, fight: r.fight, atFeet });
  r.pointerCache = { frameId: r.frameId, px, py, result };
  return result;
}

function hover(r, px, py) {
  const { id, lying } = underPointer(r, px, py);
  r.hoverId = id;
  r.ground.setHover(lying?.id ?? null);
  if (id) return { kind: "figure", id, name: r.figures.get(id).snap.name };
  return lying ? { kind: "item", id: lying.id, name: itemName(r, lying.item) } : null;
}

function itemHit(r, px, py) {
  const { lying } = underPointer(r, px, py);
  const pointed = lying || r.ground.pick(rayAt(r.stage, px, py));
  if (!pointed) return null;
  const { point } = pointed;
  const depth = r.stage.project(point.x, point.z, point.y)?.depth;
  const cell = [Math.floor(point.x), Math.floor(point.z)];
  return { kind: "item", id: pointed.id, cell, depth, wins: Boolean(lying) };
}

function topOf(r, id) {
  const pose = r.poses.get(id);
  const point = pose && topPoint(r.stage, pose);
  return point ? { x: point.x, y: point.y } : null;
}

export function makeFigures(stage, catalog) {
  const resolved = { ...catalog, figures: withVariants(catalog.figures) };
  const r = makeRoster(stage, resolved, makePlates(stage.canvas));
  r.mineIds = new Set();
  const vfx = makeVfx(stage.scene, stage.camera);
  const numbers = makeNumbers(stage.canvas);
  const bubbles = makeBubbles(stage.canvas);
  warmUp(stage);
  r.onPlaced = (f) => {
    f.turn = f.id === r.turnId;
    markSpeaking(r, f);
  };
  const board = boardOf(r, vfx, numbers, bubbles);
  const cue = makeCues(board);
  const off = stage.onFrame(() => frame(r, vfx, numbers, bubbles));
  const failed = (e) => {
    fail(r, e);
    throw e;
  };
  return {
    sync: (state) => {
      r.fight = Boolean(state && state.fight);
      return sync(r, state);
    },
    cue: (beat) => cue(beat).catch(failed),
    speaking: (id) => speaking(r, id),
    thinking: (id) => thinking(r, id),
    turn: (id) => turn(r, id),
    mine: (ids) => (r.mineIds = new Set(ids || [])),
    figureTop: (id) => topOf(r, id),
    where: (id) => where(r, id),
    standOf: (id) => standOf(r.figures.get(id), r.poses.get(id)),
    pick: (px, py) => pickAt(stage, r.figures.values(), px, py),
    hit: (px, py) => hitAt(stage, r.figures.values(), px, py),
    hover: (px, py) => hover(r, px, py),
    itemHit: (px, py) => itemHit(r, px, py),
    errors: () => r.plates.errors(),
    clipOf: (id) => (r.figures.has(id) ? playing(r.figures.get(id).body) : null),
    dispose() {
      off();
      board.clearEmotes();
      for (const id of [...r.figures.keys()]) remove(r, id);
      r.ground.dispose();
      vfx.dispose();
      numbers.dispose();
      bubbles.dispose();
      r.plates.dispose();
    },
  };
}
