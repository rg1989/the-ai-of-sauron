// The camera keys of one screen (the owner, 2026-11-14: "A, S, D, W, Q, and E"): W A S D move the view over the
// board while held, in the direction the camera faces (W ahead, S back, A left, D right); Q and E turn it. A tap
// of Q or E turns 45 degrees (controls.js does that on the key going down); held past the tap, the view keeps
// turning. Nothing happens while the player types in a text box, or with a modifier key (the browser's). The keys
// are the player's (core/keymap.js, Settings > Keys): the letters here name the directions by their default keys
// (w ahead, s back, a left, d right, q and e turn), whatever key the player put them on; a change of keys lets
// go of every held key.
//
//   heldStep(held, view, dtMs, heldMs) -> {x, y, yaw}   pure: where the view goes in dtMs with these keys held
//     held: Set of keys ("w", "a", "s", "d", "q", "e"); view: {x, y, yaw, dist}; heldMs: {q, e} ms each is held
//   keyOf(event, typing) -> "w" | ... | null            the direction of a key event (by the key map), or null
//   makeCameraKeys({rig, onFrame, now, target}) -> {dispose(), held()}   wires keydown / keyup on `target`
//     (document) and moves the rig every frame (camera.js lookAt and turnBy); each move counts as the player's
//     (camera.js byHand)

import { byHand, lookAt, turnBy } from "./camera.js";
import { actionOf, actionOfKey, onKeysChange } from "../core/keymap.js";

export const PAN_RATE = 0.2; // of the camera's distance, a second (about 4 squares at the opening zoom; play-1: 0.35 ran 6.7)
export const TURN_RATE = (75 * Math.PI) / 180; // radians a second while Q or E is held
export const TAP_MS = 250; // a press shorter than this is a tap (the 45-degree step); longer keeps turning
const MAX_DT = 100; // ms: a frame after a stall moves no farther than this
const DIRECTIONS = { panUp: "w", panLeft: "a", panDown: "s", panRight: "d", turnLeft: "q", turnRight: "e" };
const MOVES = { w: [0, 1], s: [0, -1], a: [-1, 0], d: [1, 0] }; // [right, ahead]

export function keyOf(event, typing) {
  if (typing) return null;
  return DIRECTIONS[actionOf(event)] || null;
}

// A key going up, whatever modifier is down by then.
function releasedOf(event) {
  return DIRECTIONS[actionOfKey(event)] || null;
}

// The view's ground point moves along the camera's forward and right (camera.js basis, on the ground).
export function heldStep(held, view, dtMs, heldMs = {}) {
  const dt = Math.min(Math.max(dtMs, 0), MAX_DT) / 1000;
  let [right, ahead] = [0, 0];
  for (const key of held) {
    const move = MOVES[key];
    if (move) [right, ahead] = [right + move[0], ahead + move[1]];
  }
  const length = Math.hypot(right, ahead);
  const speed = length ? (PAN_RATE * (view.dist || 10) * dt) / length : 0;
  const sy = Math.sin(view.yaw);
  const cy = Math.cos(view.yaw);
  const x = view.x + speed * (right * cy - ahead * sy);
  const y = view.y + speed * (-right * sy - ahead * cy);
  const turning = (key) => held.has(key) && (heldMs[key] || 0) > TAP_MS;
  const spin = (turning("e") ? 1 : 0) - (turning("q") ? 1 : 0);
  return { x, y, yaw: view.yaw + spin * TURN_RATE * dt };
}

const MODALS = ["levelUp", "confirm", "watchGate", "gamemenu", "settings", "heroWindow"];

function typingNow() {
  const doc = globalThis.document;
  if (!doc) return false;
  const view = doc.body?.dataset?.view;
  if (view && view !== "play") return true;
  const active = doc.activeElement;
  if (active && (["INPUT", "TEXTAREA", "SELECT"].includes(active.tagName) || active.isContentEditable))
    return true;
  if (typeof doc.getElementById !== "function") return false;
  return MODALS.some((id) => {
    const node = doc.getElementById(id);
    return Boolean(node && !node.hidden);
  });
}

export function makeCameraKeys({
  rig,
  onFrame,
  now = () => performance.now(),
  target = globalThis.document,
}) {
  const held = new Map(); // key -> when it went down
  let last = null;
  const down = (event) => {
    const key = keyOf(event, typingNow());
    if (!key) return;
    if (!held.has(key)) held.set(key, now());
    if (MOVES[key]) event.preventDefault();
  };
  const up = (event) => held.delete(releasedOf(event));
  const clear = () => held.clear();
  const offKeys = onKeysChange(clear);
  const frame = () => {
    const t = now();
    const dt = last === null ? 0 : t - last;
    last = t;
    if (!held.size) return;
    if (typingNow()) return clear(); // the player went into a text box with a key held
    const heldMs = { q: held.has("q") ? t - held.get("q") : 0, e: held.has("e") ? t - held.get("e") : 0 };
    const next = heldStep(new Set(held.keys()), rig.now, dt, heldMs);
    byHand(rig);
    if (next.x !== rig.now.x || next.y !== rig.now.y) lookAt(rig, next.x, next.y, 0, t);
    if (next.yaw !== rig.now.yaw && !rig.glides.yaw) turnBy(rig, next.yaw - rig.now.yaw, 0);
  };
  target.addEventListener("keydown", down);
  target.addEventListener("keyup", up);
  globalThis.addEventListener?.("blur", clear);
  const off = onFrame(frame);
  return {
    held: () => [...held.keys()],
    dispose() {
      off?.();
      offKeys();
      target.removeEventListener("keydown", down);
      target.removeEventListener("keyup", up);
      globalThis.removeEventListener?.("blur", clear);
    },
  };
}
