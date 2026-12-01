// The play clock (docs/SPEC.md 5b, Pause): its time and its timers stand still while it is held and go on from
// where they stood when it is released.
import { test } from "node:test";
import assert from "node:assert/strict";
import { fakeClock, flush } from "./fake-clock.mjs";

test("a timer fires after its ms of play time", () => {
  const { clock, time } = fakeClock();
  let fired = 0;
  clock.setTimeout(() => (fired += 1), 1000);
  time.advance(999);
  assert.equal(fired, 0);
  time.advance(1);
  assert.equal(fired, 1);
});

test("a held clock stops its timers and its time, and release goes on with what was left", () => {
  const { clock, time } = fakeClock();
  let fired = 0;
  clock.setTimeout(() => (fired += 1), 1000);
  time.advance(400);
  clock.hold();
  assert.equal(clock.held(), true);
  const stood = clock.now();
  time.advance(60000);
  assert.equal(fired, 0);
  assert.equal(clock.now(), stood);
  clock.release();
  assert.equal(clock.now(), stood);
  time.advance(599);
  assert.equal(fired, 0);
  time.advance(1);
  assert.equal(fired, 1);
  assert.equal(clock.now(), 1000);
});

test("a timer set while held starts counting at the release", () => {
  const { clock, time } = fakeClock();
  let fired = 0;
  clock.hold();
  clock.setTimeout(() => (fired += 1), 100);
  time.advance(5000);
  assert.equal(fired, 0);
  clock.release();
  time.advance(100);
  assert.equal(fired, 1);
});

test("a cleared timer never fires, held or not", () => {
  const { clock, time } = fakeClock();
  let fired = 0;
  const a = clock.setTimeout(() => (fired += 1), 100);
  const b = clock.setTimeout(() => (fired += 1), 100);
  clock.clearTimeout(a);
  clock.hold();
  clock.clearTimeout(b);
  clock.release();
  time.advance(1000);
  assert.equal(fired, 0);
  assert.equal(time.pending(), 0);
});

test("wait resolves after its play time; listeners hear every hold and release once", async () => {
  const { clock, time } = fakeClock();
  const heard = [];
  clock.onHold((held) => heard.push(held));
  let done = false;
  clock.wait(200).then(() => (done = true));
  clock.hold();
  clock.hold();
  time.advance(1000);
  await flush();
  assert.equal(done, false);
  clock.release();
  clock.release();
  time.advance(200);
  await flush();
  assert.equal(done, true);
  assert.deepEqual(heard, [true, false]);
});
