// The camera controls of one screen (SPEC section 8): a left or middle drag pans (the ground follows the pointer),
// a right drag (or Alt and a left drag) turns and tilts, the wheel zooms toward the pointer, Q and E turn 45 degrees
// (the player's keys: core/keymap.js). A press that did not move is a click. Ported from the old battle/map.js. Each
// move by the player counts on the rig (camera.js byHand): the fight's camera then leaves it alone for the turn.
//
//   makeControls(canvas, {rig, now, glide, onClick, onHover}) -> {dispose()}
//     rig: camera.js rig; now(): the frame clock in ms; glide(ms): ms with reduced motion respected
//     onClick(px, py, button), onHover(px, py) | onHover(null): CSS pixels of the canvas

import { byHand, panBy, stepYaw, turnBy, turnTo, zoomBy } from "./camera.js";
import { actionOf } from "../core/keymap.js";

const TURN = 0.006; // radians of turn per pixel
const TILT = 0.005; // radians of tilt per pixel
const MOVED = 4; // pixels: a press that moved less is a click
const TURN_STEP = 250; // ms, a turn of 45 degrees
const ZOOM = 0.0015; // the wheel: zoom by exp(-deltaY * ZOOM)
const TURNS = { turnLeft: -1, turnRight: 1 }; // the key map's actions (core/keymap.js: Q and E out of the box)

function local(canvas, e) {
  const box = canvas.getBoundingClientRect();
  return [e.clientX - box.left, e.clientY - box.top];
}

// A press of a button: where it went down and whether it turns the view.
function pressOf(e, [x, y]) {
  const turn = e.button === 2 || (e.button === 0 && e.altKey);
  return { x, y, startX: x, startY: y, turn, moved: false, button: e.button };
}

// The pointer: a drag pans or turns, a press that did not move is a click, a move with no press is a hover.
function makeDrag(canvas, rig, onClick, onHover) {
  let drag = null;
  function down(e) {
    if (e.button > 2) return;
    drag = pressOf(e, local(canvas, e));
    try {
      canvas.setPointerCapture(e.pointerId);
    } catch {
      // a pointer the browser does not know (a scripted press): the drag works without the capture
    }
    if (e.button === 1) e.preventDefault();
  }
  function move(e) {
    const [x, y] = local(canvas, e);
    if (!drag) return onHover(x, y);
    const [dx, dy] = [x - drag.x, y - drag.y];
    Object.assign(drag, { x, y });
    drag.moved ||= Math.hypot(x - drag.startX, y - drag.startY) >= MOVED;
    if (!drag.moved) return;
    byHand(rig);
    if (drag.turn) turnBy(rig, -dx * TURN, dy * TILT);
    else panBy(rig, dx, dy);
  }
  function up(e) {
    const done = drag;
    drag = null;
    if (done && !done.moved && e.type === "pointerup") onClick(done.startX, done.startY, done.button);
  }
  const leave = () => !drag && onHover(null);
  return { down, move, up, leave };
}

const MODALS = ["levelUp", "confirm", "watchGate", "gamemenu", "settings", "heroWindow"];

function blockedKeys() {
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

// Q and E (the player's turn keys) turn the view 45 degrees; never while the player types.
function keyTurner(rig, now, glide) {
  return (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey || e.repeat) return;
    if (blockedKeys()) return;
    const dir = TURNS[actionOf(e)];
    if (!dir) return;
    e.preventDefault();
    byHand(rig);
    const from = rig.glides.yaw ? rig.glides.yaw.to : rig.now.yaw; // mid-turn: step on from where it is going
    turnTo(rig, stepYaw(from, dir), rig.now.tilt, glide(TURN_STEP), now());
  };
}

export function makeControls(
  canvas,
  { rig, now, glide = (ms) => ms, onClick = () => {}, onHover = () => {} },
) {
  const drag = makeDrag(canvas, rig, onClick, onHover);
  const wheel = (e) => {
    e.preventDefault();
    byHand(rig);
    zoomBy(rig, Math.exp(-e.deltaY * ZOOM), ...local(canvas, e));
  };
  const listeners = [
    [canvas, "pointerdown", drag.down],
    [canvas, "pointermove", drag.move],
    [canvas, "pointerup", drag.up],
    [canvas, "pointercancel", drag.up],
    [canvas, "pointerleave", drag.leave],
    [canvas, "wheel", wheel, { passive: false }],
    [canvas, "contextmenu", (e) => e.preventDefault()],
    [document, "keydown", keyTurner(rig, now, glide)],
  ];
  for (const [target, type, fn, options] of listeners) target.addEventListener(type, fn, options);
  return {
    dispose: () => listeners.forEach(([target, type, fn]) => target.removeEventListener(type, fn)),
  };
}
