// The board's work in order (a zone load, a sync, a cue), pure of the board itself: nothing runs before the board
// has started, a board that failed to start runs nothing, and one step that never ends is let go after its cap so
// the board does not freeze behind it.
import { test } from "node:test";
import assert from "node:assert/strict";
import { makeSteps } from "../../web/js/ui/board-steps.js";

function deferred() {
  let resolve;
  const promise = new Promise((r) => (resolve = r));
  return { promise, resolve };
}

const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const quiet = { warn: () => {} };

test("steps run one after another, in the order asked", async () => {
  const steps = makeSteps(Promise.resolve(true), quiet);
  const ran = [];
  const first = deferred();
  steps.run(() => {
    ran.push(1);
    return first.promise;
  });
  steps.run(() => ran.push(2));
  await pause(0);
  assert.deepEqual(ran, [1]);
  first.resolve();
  await pause(0);
  assert.deepEqual(ran, [1, 2]);
});

test("nothing runs before the board has started, then everything asked runs", async () => {
  const ready = deferred();
  const steps = makeSteps(ready.promise, quiet);
  const ran = [];
  steps.run(() => ran.push("cue"));
  assert.ok(steps.settled());
  await pause(0);
  assert.deepEqual(ran, []);
  ready.resolve(true);
  await pause(0);
  assert.deepEqual(ran, ["cue"]);
  assert.equal(steps.settled(), null);
});

test("a board that failed to start runs nothing and holds nothing", async () => {
  const steps = makeSteps(Promise.resolve(false), quiet);
  const ran = [];
  await steps.run(() => ran.push("sync"));
  assert.deepEqual(ran, []);
  assert.equal(steps.settled(), null);
});

test("a step that never ends is let go after its cap", async () => {
  const steps = makeSteps(Promise.resolve(true), quiet);
  const ran = [];
  steps.run(() => new Promise(() => {}), 20);
  steps.run(() => ran.push("after"));
  await pause(60);
  assert.deepEqual(ran, ["after"]);
  assert.equal(steps.settled(), null);
});

test("a step that throws does not stop the next", async () => {
  const steps = makeSteps(Promise.resolve(true), quiet);
  const ran = [];
  steps.run(() => {
    throw new Error("no zone");
  });
  await steps.run(() => ran.push("next"));
  assert.deepEqual(ran, ["next"]);
});
