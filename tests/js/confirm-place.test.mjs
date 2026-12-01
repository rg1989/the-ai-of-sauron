// Where the Go / Stay question stands (web/js/ui/confirm.js placeOf). Menu critic, 2026-11-15: "This ends the game
// in play for everybody." stood on top of the "Play this story" button it came from.
import { test } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { confirmAt, placeOf } from "../../web/js/ui/confirm.js";

const VIEW = { width: 1440, height: 900 };
const SIZE = { width: 300, height: 96 };

test("a question at the pointer stands just under it, inside the window", () => {
  assert.deepEqual(placeOf({ x: 700, y: 400 }, SIZE, VIEW), { x: 550, y: 414 });
  assert.deepEqual(placeOf({ x: 5, y: 890 }, SIZE, VIEW), { x: 12, y: 792 });
});

test("a question from a button stands under the button, never on it", () => {
  const at = { x: 729, y: 542, clear: { top: 520, bottom: 564 } };
  const place = placeOf(at, SIZE, VIEW);
  assert.ok(place.y >= 564, `the top ${place.y} is under the button's foot`);
});

test("with no room under the button the question stands above it", () => {
  const at = { x: 729, y: 842, clear: { top: 820, bottom: 864 } };
  const place = placeOf(at, SIZE, VIEW);
  assert.ok(place.y + SIZE.height <= 820, `the foot ${place.y + SIZE.height} is above the button`);
});

function installConfirmHost() {
  const doc = installDom();
  const root = el("div");
  root.id = "confirm";
  root.hidden = true;
  root.contains = (node) => node === root || root.all().includes(node);
  doc.getElementById = (id) => (id === "confirm" ? root : null);
  const listeners = { keydown: [], pointerdown: [] };
  const saved = {
    add: globalThis.addEventListener,
    remove: globalThis.removeEventListener,
    w: globalThis.innerWidth,
    h: globalThis.innerHeight,
  };
  globalThis.addEventListener = (type, fn) => (listeners[type] ||= []).push(fn);
  globalThis.removeEventListener = (type, fn) => {
    listeners[type] = (listeners[type] || []).filter((f) => f !== fn);
  };
  globalThis.innerWidth = 1440;
  globalThis.innerHeight = 900;
  return {
    root,
    listeners,
    fire(type, event) {
      for (const fn of [...(listeners[type] || [])]) fn(event);
    },
    restore() {
      globalThis.addEventListener = saved.add;
      globalThis.removeEventListener = saved.remove;
      globalThis.innerWidth = saved.w;
      globalThis.innerHeight = saved.h;
    },
  };
}

test("confirmAt stops propagation on Escape, Enter and other keys while open", async () => {
  const host = installConfirmHost();
  try {
    const p1 = confirmAt("Leave?", { x: 200, y: 200 });
    let otherStopped = 0;
    host.fire("keydown", {
      key: "v",
      stopPropagation: () => (otherStopped += 1),
      stopImmediatePropagation: () => (otherStopped += 1),
    });
    assert.ok(otherStopped > 0, "other keys must not propagate while confirm is open");
    let escPrevented = 0;
    let escImmediate = 0;
    host.fire("keydown", {
      key: "Escape",
      preventDefault: () => (escPrevented += 1),
      stopImmediatePropagation: () => (escImmediate += 1),
    });
    assert.equal(await p1, false);
    assert.equal(escPrevented, 1);
    assert.equal(escImmediate, 1);

    const p2 = confirmAt("Go?", { x: 200, y: 200 });
    let enterPrevented = 0;
    let enterImmediate = 0;
    host.fire("keydown", {
      key: "Enter",
      preventDefault: () => (enterPrevented += 1),
      stopImmediatePropagation: () => (enterImmediate += 1),
    });
    assert.equal(await p2, true);
    assert.equal(enterPrevented, 1);
    assert.equal(enterImmediate, 1);
  } finally {
    host.restore();
  }
});

test("confirmAt called while already open resolves previous promise false and detaches old listeners", async () => {
  const host = installConfirmHost();
  try {
    const first = confirmAt("First?", { x: 100, y: 100 });
    const second = confirmAt("Second?", { x: 120, y: 120 });
    assert.equal(await first, false);
    assert.equal(host.listeners.keydown.length, 1);
    assert.equal(host.listeners.pointerdown.length, 1);
    host.fire("keydown", { key: "Enter", preventDefault() {}, stopImmediatePropagation() {} });
    assert.equal(await second, true);
    assert.equal(host.listeners.keydown.length, 0);
  } finally {
    host.restore();
  }
});
