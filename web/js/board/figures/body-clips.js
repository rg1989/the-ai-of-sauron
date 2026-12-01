// The clips of a rigged body, frame by frame: idle while it stands, walk while it walks, the attack's move as
// it strikes, hit when hit, fall when down, an emote when nothing else plays, each fading into the next
// (clips.js). On top of the clips: a slump with no fall clip, a flinch with no hit clip, a flier's wings, a
// tail's sway (slump.js). Ported from the old board3d/model-body.js animateModel.
//
//   animateBody(body, s, t, still)     s: {down, walking, flies, hitStart, upStart, walkStart, walkLength,
//                                      walkMs, attack: {start, move} | null, emote: {id, seed, start} | null}
//   hasMove(body, name) -> true when the body can play that attack move (attack-moves.js): "slash" is its own
//                          attack clip, any other is an emote clip (Roman and Nina)
//   emoteClip(body, emote) -> {action, ms} | null    the clip of an emote it can play (emote-moves.js)
//   playing(body) -> the role it plays now ("idle", "walk", ...), or "" for a static body

import * as THREE from "../../../vendor/three/three.module.js";
import { SPANS, SPEED } from "./attack-moves.js";
import { BLEND, RISE, roleAt, slumpStep, tailSway, walkPace } from "./clips.js";
import { clipFor, emoteMs } from "./emote-moves.js";
import { FLINCH, flinchAt } from "./motion.js";
import { flapTo, flinchTo, restBones, slumpTo } from "./slump.js";

const FLAP_MID = (5 * Math.PI) / 180;
const FLAP = (30 * Math.PI) / 180;
const FLAP_MS = 850; // ms, one beat while it hovers
const FLAP_MOVING = 420; // ms, one beat while it glides
const FLICK = (6 * Math.PI) / 180; // per tail bone, a flinch flicks the tail
const SWAY_TURN = new THREE.Quaternion();
const SWAY_AXIS = new THREE.Vector3();

function extraAction(body, name) {
  const id = `emote:${name}`;
  if (!body.actions[id]) {
    const action = body.mixer.clipAction(body.template.emotes.get(name));
    action.setLoop(THREE.LoopOnce, 1);
    action.clampWhenFinished = true;
    body.actions[id] = action;
  }
  return body.actions[id];
}

export function hasMove(body, name) {
  if (!body.mixer || !SPANS[name]) return false;
  return name === "slash" ? !!body.actions.attack : !!body.template.emotes?.has(name);
}

export function emoteClip(body, emote) {
  if (!body.mixer || !emote) return null;
  const name = clipFor(emote.id, body.template.emotes, emote.seed);
  if (!name) return null;
  const action = extraAction(body, name);
  return { action, ms: emoteMs(emote.id, action.getClip().duration * 1000) };
}

function attackClip(body, attack) {
  if (!attack?.move || !hasMove(body, attack.move)) return null;
  const [start, , end] = SPANS[attack.move];
  const action = attack.move === "slash" ? body.actions.attack : extraAction(body, attack.move);
  return { action, from: start / 1000, ms: (end - start) / SPEED };
}

function rise(next) {
  const from = Math.min(next.time, (2 / 3) * next.getClip().duration);
  next.time = from;
  next.paused = false;
  next.enabled = true;
  next
    .setEffectiveWeight(1)
    .setEffectiveTimeScale(-(from * 1000) / RISE || -1)
    .play();
}

function actionOf(body, role) {
  if (role === "emote" || role === "attack") return body.now[role];
  return body.actions[role === "rise" ? "fall" : role];
}

// A clip that plays once (a blow, a flinch, an emote) starts again when its role starts again.
function start(body, role, next, plays) {
  next
    .reset()
    .setEffectiveTimeScale(role === "attack" ? SPEED : 1)
    .setEffectiveWeight(1)
    .fadeIn(body.playing ? BLEND : 0)
    .play();
  if (role === "attack") next.time = plays.move.from; // the move's span, not the clip's wind-up
}

function switchTo(body, role, key, plays) {
  const before = body.playing && actionOf(body, body.playing.split("@")[0]);
  if (role === "emote") body.now.emote = plays.emote.action;
  if (role === "attack") body.now.attack = plays.move.action;
  const next = role && actionOf(body, role);
  if (before && before !== next) before.fadeOut(BLEND);
  const again = ["attack", "hit", "emote"].includes(role);
  if (role === "rise") rise(next);
  else if (next && (before !== next || again)) start(body, role, next, plays);
  body.playing = key;
}

function roleNow(body, s, t, plays) {
  const lengths = body.template.rig.lengths;
  const state = {
    down: s.down,
    walking: s.walking && !s.flies,
    sinceHit: t - s.hitStart,
    sinceAttack: plays.move ? t - s.attack.start : -1,
    sinceUp: t - s.upStart,
    sinceEmote: plays.emote ? t - s.emote.start : -1,
  };
  const known = { ...lengths, emote: plays.emote?.ms, attack: plays.move?.ms };
  return roleAt(state, known) ?? (lengths.idle ? "idle" : null);
}

function keyOf(role, s) {
  if (!role) return null;
  if (role === "emote") return `emote@${s.emote.start}`;
  const began = { attack: s.attack?.start, hit: s.hitStart, walk: s.walkStart, rise: s.upStart }[role] ?? 0;
  return `${role}@${began}`;
}

function slumpAndFlinch(body, s, t, dt, still) {
  if (body.slump) {
    body.slumped = slumpStep(body.slumped, s.down, still ? Infinity : dt * 1000);
    slumpTo(body.slump, body.slumped);
  }
  body.flinching = body.actions.hit || s.down || still ? 0 : flinchAt((t - s.hitStart) / FLINCH);
  if (body.flinch) flinchTo(body.flinch, body.flinching);
}

function flap(body, s, dt, still) {
  if (!body.wings || !s.flies || s.down) return;
  body.beat += still ? 0 : (2 * Math.PI * dt * 1000) / (s.walking ? FLAP_MOVING : FLAP_MS);
  flapTo(body.wings, FLAP_MID + FLAP * Math.sin(body.beat));
}

function sway(body, s, t, still) {
  if (still || s.down) return;
  body.tail.forEach(({ bone }, i) => {
    bone.parent.getWorldQuaternion(SWAY_TURN).invert();
    SWAY_AXIS.set(0, 1, 0).applyQuaternion(SWAY_TURN);
    bone.quaternion.premultiply(
      SWAY_TURN.setFromAxisAngle(SWAY_AXIS, tailSway(t, i) + FLICK * body.flinching),
    );
  });
}

// The bones moved on top of the clips go back to their rest first; a clip that keys one then sets it.
function restAll(body) {
  for (const { bone, rest } of body.tail) bone.quaternion.copy(rest);
  for (const set of [body.slump, body.wings, body.flinch]) if (set) restBones(set);
}

export function animateBody(body, s, t, still) {
  if (!body.mixer) return;
  body.now = body.now || {};
  const plays = {
    emote: s.down ? null : emoteClip(body, s.emote),
    move: s.down ? null : attackClip(body, s.attack),
  };
  const role = roleNow(body, s, t, plays);
  const key = keyOf(role, s);
  if (key !== body.playing) switchTo(body, role, key, plays);
  if (role === "walk") body.actions.walk.setEffectiveTimeScale(walkPace(s.walkLength, s.walkMs));
  const dt = body.last === null ? 0 : Math.min(0.1, (t - body.last) / 1000);
  body.last = t;
  restAll(body);
  body.mixer.update(still && (role === "idle" || role === "walk") ? 0 : dt);
  slumpAndFlinch(body, s, t, dt, still);
  flap(body, s, dt, still);
  sway(body, s, t, still);
}

export function playing(body) {
  return body.mixer ? body.playing?.split("@")[0] || "" : "";
}
