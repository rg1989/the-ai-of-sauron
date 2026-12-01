// The two states of a screen: "latest" (the newest snapshot received) and "shown" (the beat being played).
import { test } from "node:test";
import assert from "node:assert/strict";
import { makeStates } from "../../web/js/play/states.js";

test("latest takes only newer or equal versions", () => {
  const states = makeStates();
  assert.equal(states.take({ v: 5 }), true);
  assert.equal(states.take({ v: 4 }), false);
  assert.equal(states.latest.v, 5);
  assert.equal(states.take({ v: 5, seq: 9 }), true);
  assert.equal(states.latest.seq, 9);
});

test("shown changes only when shown, and tells its listeners", () => {
  const states = makeStates();
  const seen = [];
  states.onShown((state, before) => seen.push([state.v, before ? before.v : null]));
  states.take({ v: 7 });
  assert.equal(states.shown, null);
  states.show({ v: 6 });
  states.show({ v: 7 });
  assert.deepEqual(seen, [
    [6, null],
    [7, 6],
  ]);
});

test("reset sets both at once (a hello)", () => {
  const states = makeStates();
  const latest = [];
  states.onLatest((s) => latest.push(s.v));
  states.take({ v: 50 });
  states.reset({ v: 3 });
  assert.equal(states.latest.v, 3);
  assert.equal(states.shown.v, 3);
  assert.deepEqual(latest, [50, 3]);
});
