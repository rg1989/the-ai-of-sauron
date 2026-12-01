// The camera keys (web/js/board/keys.js): W A S D move the view the way the camera faces, Q and E keep turning
// when held past a tap, nothing while typing.
import assert from "node:assert/strict";
import test from "node:test";

import { PAN_RATE, TAP_MS, TURN_RATE, heldStep, keyOf, makeCameraKeys } from "../../web/js/board/keys.js";
import { makeRig } from "../../web/js/board/camera.js";
import { rebind, reset } from "../../web/js/core/keymap.js";
import { makeControls } from "../../web/js/board/controls.js";
import { fakeStorage, fakeTarget, keyEvent, useStorage } from "./settings-fakes.mjs";

const view = { x: 10, y: 10, yaw: 0, dist: 10 };
const near = (a, b) => Math.abs(a - b) < 1e-9;

test("W moves the view ahead: at yaw 0 the camera looks north, so y goes down", () => {
  const next = heldStep(new Set(["w"]), view, 100);
  assert.ok(near(next.x, 10));
  assert.ok(near(next.y, 10 - PAN_RATE * 10 * 0.1));
});

test("S moves back, A left and D right of the way the camera faces", () => {
  assert.ok(heldStep(new Set(["s"]), view, 100).y > 10);
  assert.ok(heldStep(new Set(["a"]), view, 100).x < 10);
  assert.ok(heldStep(new Set(["d"]), view, 100).x > 10);
});

test("turned a quarter, W moves along the new ahead", () => {
  const turned = { ...view, yaw: Math.PI / 2 }; // the camera on the east side, looking west
  const next = heldStep(new Set(["w"]), turned, 100);
  assert.ok(next.x < 10 && near(next.y, 10));
});

test("two keys together move no faster than one", () => {
  const one = heldStep(new Set(["w"]), view, 100);
  const two = heldStep(new Set(["w", "d"]), view, 100);
  const far = (p) => Math.hypot(p.x - 10, p.y - 10);
  assert.ok(near(far(one), far(two)));
});

test("Q and E turn only when held past a tap (the tap's own 45 degrees is controls.js's)", () => {
  assert.equal(heldStep(new Set(["e"]), view, 100, { e: TAP_MS - 10 }).yaw, 0);
  assert.ok(near(heldStep(new Set(["e"]), view, 100, { e: TAP_MS + 10 }).yaw, TURN_RATE * 0.1));
  assert.ok(near(heldStep(new Set(["q"]), view, 100, { q: TAP_MS + 10 }).yaw, -TURN_RATE * 0.1));
});

test("a stalled frame moves no farther than a tenth of a second", () => {
  assert.deepEqual(heldStep(new Set(["w"]), view, 5000), heldStep(new Set(["w"]), view, 100));
});

test("keys are the camera's only when not typing and with no modifier", () => {
  assert.equal(keyOf({ key: "W" }, false), "w");
  assert.equal(keyOf({ key: "w" }, true), null);
  assert.equal(keyOf({ key: "w", metaKey: true }, false), null);
  assert.equal(keyOf({ key: "x" }, false), null);
});

test("held keys move the rig every frame and stop on key up", () => {
  const listeners = {};
  const target = { addEventListener: (type, fn) => (listeners[type] = fn), removeEventListener() {} };
  let tick = null;
  let t = 0;
  const rig = makeRig();
  rig.size = { w: 800, h: 600 };
  rig.map = { W: 40, H: 40 };
  rig.now = { x: 20, y: 20, yaw: 0, tilt: 1, dist: 10 };
  const keys = makeCameraKeys({ rig, onFrame: (fn) => (tick = fn), now: () => t, target });
  listeners.keydown({ key: "w", preventDefault() {} });
  tick();
  t = 100;
  tick();
  assert.ok(rig.now.y < 20);
  const y = rig.now.y;
  listeners.keyup({ key: "w" });
  t = 200;
  tick();
  assert.equal(rig.now.y, y);
  assert.deepEqual(keys.held(), []);
});

// ---- the key map (web/js/core/keymap.js, Settings > Keys): the camera keys follow a rebind

function rigAt() {
  const rig = makeRig();
  rig.size = { w: 800, h: 600 };
  rig.map = { W: 40, H: 40 };
  rig.now = { x: 20, y: 20, yaw: 0, tilt: 1, dist: 10 };
  return rig;
}

test("the camera keys follow a rebind: the new key moves the view, the old one does nothing", () => {
  useStorage(fakeStorage());
  rebind("panUp", "i");
  assert.equal(keyOf({ key: "i" }, false), "w");
  assert.equal(keyOf({ key: "w" }, false), null);
  const target = fakeTarget();
  let tick = null;
  let t = 0;
  const rig = rigAt();
  makeCameraKeys({ rig, onFrame: (fn) => (tick = fn), now: () => t, target });
  target.fire("keydown", keyEvent("w"));
  tick();
  t = 100;
  tick();
  assert.equal(rig.now.y, 20);
  target.fire("keydown", keyEvent("i"));
  t = 200;
  tick();
  assert.ok(rig.now.y < 20);
  target.fire("keyup", keyEvent("i"));
  reset();
});

test("a rebind while a key is held lets go of it, so no key is left stuck", () => {
  useStorage(fakeStorage());
  const target = fakeTarget();
  const rig = rigAt();
  const keys = makeCameraKeys({ rig, onFrame: () => {}, now: () => 0, target });
  target.fire("keydown", keyEvent("w"));
  assert.deepEqual(keys.held(), ["w"]);
  rebind("panUp", "i");
  assert.deepEqual(keys.held(), []);
  keys.dispose();
  reset();
});

test("the tap turn of Q and E (board/controls.js) follows a rebind too", () => {
  useStorage(fakeStorage());
  const doc = fakeTarget();
  doc.activeElement = null;
  globalThis.document = doc;
  const canvas = { ...fakeTarget(), getBoundingClientRect: () => ({ left: 0, top: 0 }) };
  const rig = rigAt();
  const controls = makeControls(canvas, { rig, now: () => 0 });
  rebind("turnRight", "o");
  doc.fire("keydown", keyEvent("e"));
  assert.equal(rig.glides.yaw, undefined);
  doc.fire("keydown", keyEvent("o"));
  assert.ok(rig.glides.yaw && rig.glides.yaw.to > 0);
  controls.dispose();
  reset();
});

test("camera keys and Q/E tap turn are guarded when view !== play, typing in SELECT/contentEditable, or modal open", () => {
  useStorage(fakeStorage());
  const modals = new Map();
  for (const id of ["levelUp", "confirm", "watchGate", "gamemenu", "settings", "heroWindow"]) {
    modals.set(id, { hidden: true });
  }
  const doc = fakeTarget();
  doc.activeElement = null;
  doc.body = { dataset: { view: "title" } };
  doc.getElementById = (id) => modals.get(id) || null;
  globalThis.document = doc;

  const canvas = { ...fakeTarget(), getBoundingClientRect: () => ({ left: 0, top: 0 }) };
  const rig = rigAt();
  const controls = makeControls(canvas, { rig, now: () => 0 });
  let tick = null;
  let t = 0;
  const keys = makeCameraKeys({ rig, onFrame: (fn) => (tick = fn), now: () => t, target: doc });

  // Blocked on title view
  doc.fire("keydown", keyEvent("q"));
  doc.fire("keydown", keyEvent("w"));
  assert.equal(rig.glides.yaw, undefined);
  assert.deepEqual(keys.held(), []);

  // Blocked in SELECT / contentEditable
  doc.body.dataset.view = "play";
  doc.activeElement = { tagName: "SELECT" };
  doc.fire("keydown", keyEvent("q"));
  doc.fire("keydown", keyEvent("w"));
  assert.equal(rig.glides.yaw, undefined);
  assert.deepEqual(keys.held(), []);
  doc.activeElement = { tagName: "DIV", isContentEditable: true };
  doc.fire("keydown", keyEvent("q"));
  assert.equal(rig.glides.yaw, undefined);

  // Blocked while modal open
  doc.activeElement = null;
  modals.get("levelUp").hidden = false;
  doc.fire("keydown", keyEvent("q"));
  doc.fire("keydown", keyEvent("w"));
  assert.equal(rig.glides.yaw, undefined);
  assert.deepEqual(keys.held(), []);

  // Opening a modal while holding W clears held keys on frame
  modals.get("levelUp").hidden = true;
  doc.fire("keydown", keyEvent("w"));
  assert.deepEqual(keys.held(), ["w"]);
  modals.get("heroWindow").hidden = false;
  t = 100;
  tick();
  assert.deepEqual(keys.held(), []);

  keys.dispose();
  controls.dispose();
  reset();
});
