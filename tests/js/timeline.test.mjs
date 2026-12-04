// The beat queue of the play screen: beats play one at a time in seq order, a beat that returns a promise holds
// the queue until it settles, and nothing older than what was already taken plays again.
import { test } from "node:test";
import assert from "node:assert/strict";
import { LIMIT_MS, createTimeline } from "../../web/js/play/timeline.js";
import { VOICE_START_MS } from "../../web/js/play/timing.js";
import { fakeClock, flush } from "./fake-clock.mjs";

function deferred() {
  let resolve;
  const promise = new Promise((r) => (resolve = r));
  return { promise, resolve };
}

function recorder() {
  const played = [];
  const done = [];
  const holds = new Map();
  const timeline = createTimeline({
    play(beat) {
      played.push(beat.seq);
      if (!beat.hold) return undefined;
      const d = deferred();
      holds.set(beat.seq, d);
      return d.promise;
    },
    done(beat) {
      done.push(beat.seq);
    },
    limit: 50,
  });
  return { timeline, played, done, holds };
}

const tick = () => new Promise((r) => setTimeout(r, 0));

test("a beat that holds blocks the next until it settles", async () => {
  const { timeline, played, done, holds } = recorder();
  timeline.push({ seq: 1, hold: true });
  timeline.push({ seq: 2 });
  assert.deepEqual(played, [1]);
  holds.get(1).resolve();
  await tick();
  assert.deepEqual(played, [1, 2]);
  assert.deepEqual(done, [1, 2]);
});

test("beats that do not hold apply at once, in order", () => {
  const { timeline, played, done } = recorder();
  timeline.push({ seq: 5 });
  timeline.push({ seq: 6 });
  assert.deepEqual(played, [5, 6]);
  assert.deepEqual(done, [5, 6]);
});

test("beats are played in seq order even when they arrive out of order", async () => {
  const { timeline, played, holds } = recorder();
  timeline.push({ seq: 1, hold: true });
  timeline.push({ seq: 3 });
  timeline.push({ seq: 2 });
  holds.get(1).resolve();
  await tick();
  assert.deepEqual(played, [1, 2, 3]);
});

test("a beat with a seq already taken is dropped", () => {
  const { timeline, played } = recorder();
  timeline.push({ seq: 4 });
  timeline.push({ seq: 4 });
  timeline.push({ seq: 3 });
  assert.deepEqual(played, [4]);
});

test("reset drops what waits and ignores beats up to the given seq", async () => {
  const { timeline, played, done, holds } = recorder();
  timeline.push({ seq: 1, hold: true });
  timeline.push({ seq: 2 });
  timeline.reset(10);
  timeline.push({ seq: 9 });
  timeline.push({ seq: 11 });
  assert.deepEqual(played, [1, 11]);
  holds.get(1).resolve();
  await tick();
  // the beat that was playing when the screen reconnected does not report as done: its state is old
  assert.deepEqual(done, [11]);
});

test("reset cancels the currently playing beat before clearing it", () => {
  const cancelled = [];
  let activeDuringCancel = null;
  const timeline = createTimeline({
    play: () => new Promise(() => {}),
    cancel(beat) {
      cancelled.push(beat.seq);
      activeDuringCancel = timeline.current();
    },
    done() {},
    limit: 50,
  });
  timeline.push({ seq: 4 });
  timeline.reset(10);
  assert.deepEqual(cancelled, [4]);
  assert.equal(activeDuringCancel?.seq, 4);
  assert.equal(timeline.current(), null);
});

test("a beat that never settles is cancelled at the limit, then the next one plays", async () => {
  const events = [];
  const timeline = createTimeline({
    play(beat) {
      events.push(`play ${beat.seq}`);
      return beat.seq === 1 ? new Promise(() => {}) : undefined;
    },
    cancel(beat) {
      events.push(`cancel ${beat.seq}`);
    },
    done(beat) {
      events.push(`done ${beat.seq}`);
    },
    limit: 30,
  });
  timeline.push({ seq: 1 });
  timeline.push({ seq: 2 });
  await new Promise((r) => setTimeout(r, 80));
  assert.deepEqual(events, ["play 1", "cancel 1", "done 1", "play 2", "done 2"]);
});

test("a beat that settles in time is not cancelled", async () => {
  const cancelled = [];
  const { promise, resolve } = deferred();
  const timeline = createTimeline({
    play: () => promise,
    cancel: (b) => cancelled.push(b.seq),
    done() {},
    limit: 30,
  });
  timeline.push({ seq: 1 });
  resolve();
  await new Promise((r) => setTimeout(r, 60));
  assert.deepEqual(cancelled, []);
});

test("the limit is long enough for a voice that starts late and then speaks", () => {
  assert.ok(LIMIT_MS >= VOICE_START_MS + 30000);
});

test("a beat whose play throws or rejects still lets the next one play", async () => {
  const played = [];
  const timeline = createTimeline({
    play(beat) {
      played.push(beat.seq);
      if (beat.seq === 1) return Promise.reject(new Error("no"));
      if (beat.seq === 2) throw new Error("bad");
      return undefined;
    },
    done() {},
    limit: 50,
  });
  timeline.push({ seq: 1 });
  timeline.push({ seq: 2 });
  timeline.push({ seq: 3 });
  await tick();
  assert.deepEqual(played, [1, 2, 3]);
});

test("current() names the beat being played and waiting() counts the rest", () => {
  const { timeline } = recorder();
  assert.equal(timeline.current(), null);
  timeline.push({ seq: 1, hold: true });
  timeline.push({ seq: 2 });
  assert.equal(timeline.current().seq, 1);
  assert.equal(timeline.waiting(), 1);
});

// --- the pause (docs/SPEC.md 5b): the queue starts no beat while its clock is held, and its limit stands still ---

function heldRecorder() {
  const { clock, time } = fakeClock();
  const played = [];
  const cancelled = [];
  const holds = new Map();
  const timeline = createTimeline({
    play(beat) {
      played.push(beat.seq);
      if (!beat.hold) return undefined;
      const d = deferred();
      holds.set(beat.seq, d);
      return d.promise;
    },
    done() {},
    cancel: (beat) => cancelled.push(beat.seq),
    limit: 1000,
    clock,
  });
  return { timeline, played, cancelled, holds, clock, time };
}

test("while held no beat starts, and after the release they play in order", async () => {
  const { timeline, played, holds, clock } = heldRecorder();
  timeline.push({ seq: 1, hold: true });
  clock.hold();
  timeline.push({ seq: 2 });
  timeline.push({ seq: 3 });
  holds.get(1).resolve();
  await flush();
  assert.deepEqual(played, [1]);
  assert.equal(timeline.waiting(), 2);
  clock.release();
  await flush();
  assert.deepEqual(played, [1, 2, 3]);
});

test("a beat pushed while held waits for the release", () => {
  const { timeline, played, clock } = heldRecorder();
  clock.hold();
  timeline.push({ seq: 1 });
  assert.deepEqual(played, []);
  clock.release();
  assert.deepEqual(played, [1]);
});

test("the last-resort limit does not run out while held", async () => {
  const { timeline, cancelled, played, clock, time } = heldRecorder();
  timeline.push({ seq: 1, hold: true });
  timeline.push({ seq: 2 });
  time.advance(600);
  clock.hold();
  time.advance(LIMIT_MS * 10);
  await flush();
  assert.deepEqual(cancelled, []);
  clock.release();
  time.advance(399);
  await flush();
  assert.deepEqual(cancelled, []);
  time.advance(1);
  await flush();
  assert.deepEqual(cancelled, [1]);
  assert.deepEqual(played, [1, 2]);
});

// The player looks ahead (play/player.js: a scene that follows a scene keeps its painting up; a travel into a scene
// does not load the zone first). It asks when it needs to know: the beats that wait may have come while it played.
test("play can ask for the beats that wait behind the one it plays, as they are at that moment", () => {
  const asks = [];
  const timeline = createTimeline({
    play(beat, ahead) {
      asks.push(ahead);
      return beat.hold ? new Promise(() => {}) : undefined;
    },
    done() {},
    limit: 50,
  });
  timeline.push({ seq: 1, hold: true });
  assert.deepEqual(asks[0](), []);
  timeline.push({ seq: 3 });
  timeline.push({ seq: 2 });
  assert.deepEqual(
    asks[0]().map((waiting) => waiting.seq),
    [2, 3],
  );
});

test("the beats that wait are a copy: a player cannot change the queue", async () => {
  const played = [];
  const hold = deferred();
  const timeline = createTimeline({
    play(beat, ahead) {
      played.push(beat.seq);
      ahead().length = 0;
      return beat.seq === 1 ? hold.promise : undefined;
    },
    done() {},
    limit: 5000,
  });
  timeline.push({ seq: 1 });
  timeline.push({ seq: 2 });
  timeline.push({ seq: 3 });
  hold.resolve();
  await tick();
  assert.deepEqual(played, [1, 2, 3]);
});
