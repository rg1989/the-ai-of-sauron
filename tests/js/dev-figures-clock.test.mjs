import assert from "node:assert/strict";
import test from "node:test";

import { installClock } from "../../web/dev/figures-clock.js";

function fakeWindow() {
  let real = 1000;
  const win = {
    performance: { now: () => real },
    setTimeout: () => 0,
    clearTimeout: () => {},
    setInterval: () => 0,
  };
  return { win, advance: (ms) => (real += ms) };
}

test("a frozen clock stays at its moment, yet never twice the same: the animation mixer still writes", () => {
  const { win, advance } = fakeWindow();
  const clock = installClock(win);
  advance(500);
  clock.freeze();
  const a = win.performance.now();
  advance(3000);
  const b = win.performance.now();
  assert.ok(b > a, "it creeps");
  assert.ok(b - a < 0.01, "by a hair, not by the real time");
});

test("thawed, it goes on from where it stopped", () => {
  const { win, advance } = fakeWindow();
  const clock = installClock(win);
  clock.freeze();
  const at = win.performance.now();
  advance(2000);
  clock.thaw();
  advance(10);
  const now = win.performance.now();
  assert.ok(now - at > 9 && now - at < 11, `${now - at}`);
});
