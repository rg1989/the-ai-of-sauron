// One figure on the board: its one body (model-body.js), what it holds and wears (attach.js), its marks
// (rings.js), its motion (figure-move.js) and the looks of the moment: the red flash of a hit, a breath, a
// fall, an emote's figurine move, the fade or dive of a figure leaving, the growth of one arriving, the swell
// of a level-up (f.swell, cue-level.js) and a weapon's move in the hand (f.weapon, weapon-pose.js).
//
//   makeFigure(snap, template, scene, room) -> f    f.snap is the snapshot figure it shows; room: stage.room
//   armFigure(f, catalog) -> Promise            its holds and wears: in its hands, on its head, its back
//   updateFigure(f, snap, t, catalog)           a new snapshot with no cue: it walks straight to its square
//   startFade(f, kind, t) -> Promise            "dive" | "fade" | "pop" | "grow" | "appear" (a figure that comes
//                                               into sight fades in): resolved when it is over
//   frameFigure(f, t, still) -> pose            place it for this frame (stepMotion's pose, and its top)
//   heldKey(snap), disposeFigure(f)

import { animateBody, emoteClip } from "./body-clips.js";
import { mountProp, unmountProp } from "./attach.js";
import { designOf, heldList, skinOf } from "./designs.js";
import { EMOTES, emoteMs, moveAt } from "./emote-moves.js";
import { faceFacing, makeMotion, setDown, stepMotion, walkAlong } from "./figure-move.js";
import { disposeBody, makeBody, setSide, showBody } from "./model-body.js";
import {
  DIVE,
  FADE,
  GROW,
  HIT,
  POP,
  TIP,
  breathAt,
  diveAt,
  fadeAt,
  growInAt,
  popAt,
  tipAt,
} from "./motion.js";
import { swellAt } from "./level-looks.js";
import { disposeProp, propOf } from "./props.js";
import { poseWeapon, weaponLean } from "./weapon-pose.js";
import { unnock } from "./bow-nock.js";
import { disposeRings, makeRings, showRings } from "./rings.js";
import { modelScale, spanOf, topHeight } from "./stand.js";
import { downOf } from "./sync-plan.js";

const FADES = { dive: DIVE, fade: FADE, pop: POP, grow: GROW, appear: FADE };
const ARRIVING = new Set(["grow", "appear"]); // over when they end: the figure stays
const RECOIL_MS = 1500; // a flinch recoils from a blow this recent

function phaseOf(id) {
  let h = 7;
  for (const c of String(id)) h = (h * 31 + c.charCodeAt(0)) % 9973;
  return h * 97;
}

export function heldKey(snap) {
  return JSON.stringify([snap.holds || {}, snap.wears || {}]);
}

export function makeFigure(snap, template, scene, room = null) {
  const entry = template.entry;
  const n = spanOf(entry.size);
  const k = modelScale(entry.size, n, template, entry.tall ?? 1);
  const motion = makeMotion({
    cell: snap.cell,
    n,
    facing: snap.facing ?? 180,
    flies: entry.moves === "fly",
    figurine: !template.rig?.clips.walk,
    phase: phaseOf(snap.id),
  });
  const body = makeBody(template, scene, snap.side, room);
  const f = { id: snap.id, snap, template, entry, n, k, h: template.h * k, motion, body };
  Object.assign(f, { rings: makeRings(scene), busy: 0, gone: false, attack: null, emote: null, fade: null });
  Object.assign(f, { speaking: false, turn: false, armed: null, weapon: null, hidden: null });
  setDown(motion, downOf(snap), -Infinity);
  return f;
}

export async function armFigure(f, catalog) {
  const key = heldKey(f.snap);
  f.armed = key;
  f.hidden = null; // new holders: nothing is out of the hand
  for (const slot of [...f.body.props.keys()]) {
    const out = unmountProp(f.body, slot);
    disposeProp(out.prop);
  }
  const list = heldList(f.snap.holds, f.snap.wears)
    .map(({ slot, held }) => ({ slot, held, design: designOf(skinOf(held, catalog)) }))
    .filter(({ design }) => design.build !== "none"); // armour the model itself shows
  const made = await Promise.all(list.map(async (one) => ({ ...one, prop: await propOf(one.design) })));
  if (f.armed !== key || f.gone) {
    for (const { prop } of made) disposeProp(prop);
    return; // it changed again while the props loaded
  }
  for (const { slot, held, design, prop } of made) mountProp(f.body, slot, prop, design, held);
}

export function updateFigure(f, snap, t, catalog) {
  const before = f.snap;
  f.snap = snap;
  const goal = f.motion.cell; // where it stands, or walks to now
  const moved = snap.cell[0] !== goal[0] || snap.cell[1] !== goal[1];
  if (moved) walkAlong(f.motion, [snap.cell], t);
  else if ((snap.facing ?? 180) !== (before.facing ?? 180)) faceFacing(f.motion, snap.facing ?? 180, t);
  if (snap.side !== before.side) setSide(f.body, snap.side);
  setDown(f.motion, downOf(snap), t); // at 0 HP (sync-plan.js)
  if (heldKey(snap) !== f.armed) return armFigure(f, catalog);
  return Promise.resolve();
}

export function startFade(f, kind, t) {
  return new Promise((done) => {
    f.fade?.done();
    f.fade = { kind, start: t, ms: FADES[kind], done };
  });
}

function fadeLook(f, t) {
  const fade = f.fade;
  if (!fade) return { opacity: 1, grow: 1, sink: 0 };
  const part = (t - fade.start) / fade.ms;
  if (part >= 1 && ARRIVING.has(fade.kind)) {
    f.fade = null;
    fade.done();
  } else if (part >= 1 && !fade.over) {
    fade.over = true; // it stays gone until the cue takes it off the board
    fade.done();
  }
  if (fade.kind === "dive") {
    const d = diveAt(part);
    return { opacity: d.opacity, grow: d.scale, sink: -d.up };
  }
  if (fade.kind === "pop") return { opacity: part >= 1 ? 0 : 1, grow: popAt(part), sink: 0 };
  if (fade.kind === "grow") return { opacity: 1, grow: growInAt(part), sink: 0 };
  if (fade.kind === "appear") return { opacity: 1 - fadeAt(part), grow: 1, sink: 0 };
  return { opacity: fadeAt(part), grow: 1 - 0.15 * (1 - fadeAt(part)), sink: 0 };
}

function emoteLook(f, t, still) {
  const e = f.emote;
  if (!e || f.motion.down || still || emoteClip(f.body, e)) return moveAt(null, 0);
  const part = (t - e.start) / emoteMs(e.id, 0);
  return moveAt(EMOTES[e.id]?.move, part);
}

function lookOf(f, pose, t, still) {
  const m = f.motion;
  const moved = emoteLook(f, t, still);
  const recent = t - m.hitStart < RECOIL_MS;
  const side = [Math.cos(pose.yaw), -Math.sin(pose.yaw)];
  return {
    k: f.k,
    flash: m.down ? 0 : Math.max(0, 1 - (t - m.hitStart) / HIT),
    breath: m.down || still ? 0 : breathAt(t, m.phase),
    tip: m.down ? tipAt((t - m.downStart) / TIP) : 0,
    fall: m.down || f.body.slumped > 0 ? side : null,
    recoil: recent ? m.hitFrom : null,
    sway: moved.side,
    pitch: moved.pitch + weaponLean(f, t),
    spin: moved.spin,
    squash: moved.squash,
    up: moved.up,
    glow: f.glow || 0, // the hover light (index.js eases it)
    ...swelled(fadeLook(f, t), f, t),
  };
}

// A level-up's moment of growth (cue-level.js) on top of any fade.
function swelled(look, f, t) {
  if (!f.swell) return look;
  return { ...look, grow: look.grow * swellAt((t - f.swell.start) / f.swell.ms) };
}

export function frameFigure(f, t, still) {
  const m = f.motion;
  const pose = stepMotion(m, t, still);
  const look = lookOf(f, pose, t, still);
  pose.y += look.up;
  animateBody(
    f.body,
    {
      down: m.down,
      walking: pose.walking,
      flies: m.flies,
      hitStart: m.hitStart,
      upStart: m.upStart,
      walkStart: m.walk?.start ?? -Infinity,
      walkLength: pose.walkLength,
      walkMs: pose.walkMs,
      attack: f.attack,
      emote: f.emote,
    },
    t,
    still,
  );
  showBody(f.body, pose, look);
  poseWeapon(f, t); // after the body is placed: a thrust and a nocked arrow are measured in the scene
  const marks = {
    side: f.snap.side,
    hp: f.hpShown ?? f.snap.hp, // a heal fills the arc as its light passes (cue-life.js)
    max_hp: f.snap.max_hp,
    down: m.down,
    opacity: look.opacity,
  };
  showRings(
    f.rings,
    { gx: pose.gx, gz: pose.gz, n: f.n },
    {
      ...marks,
      turn: f.turn,
      speaking: f.speaking,
      mine: f.mine,
    },
    t,
  );
  pose.top = pose.y + topHeight(f.h, look.grow ?? 1, Boolean(m.down));
  pose.opacity = look.opacity;
  return pose;
}

export function disposeFigure(f) {
  f.gone = true;
  unnock(f);
  f.fade?.done();
  disposeRings(f.rings);
  disposeBody(f.body);
}
