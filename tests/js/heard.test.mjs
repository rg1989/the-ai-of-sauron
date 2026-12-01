// POST /api/heard: at most one in flight, and the last seq is always sent.
import { test } from "node:test";
import assert from "node:assert/strict";
import { makeHeard } from "../../web/js/net/heard.js";

function slowSender() {
  const sent = [];
  const waits = [];
  const send = (seq) => {
    sent.push(seq);
    return new Promise((resolve) => waits.push(resolve));
  };
  return { sent, waits, send };
}

const tick = () => new Promise((r) => setTimeout(r, 0));

test("one in flight; while it flies only the newest seq waits, and it is sent next", async () => {
  const { sent, waits, send } = slowSender();
  const heard = makeHeard(send);
  heard.report(1);
  heard.report(2);
  heard.report(3);
  assert.deepEqual(sent, [1]);
  waits.shift()();
  await tick();
  assert.deepEqual(sent, [1, 3]);
  waits.shift()();
  await tick();
  assert.deepEqual(sent, [1, 3]);
});

test("an older seq than one already sent is not sent", async () => {
  const { sent, waits, send } = slowSender();
  const heard = makeHeard(send);
  heard.report(5);
  waits.shift()();
  await tick();
  heard.report(4);
  assert.deepEqual(sent, [5]);
});

test("a failed send does not stop the next one, and the older one is not sent again", async () => {
  const sent = [];
  const retries = [];
  const heard = makeHeard(
    (seq) => {
      sent.push(seq);
      return seq === 1 ? Promise.reject(new Error("offline")) : Promise.resolve({ ok: true });
    },
    { later: (fn) => retries.push(fn) },
  );
  heard.report(1);
  await tick();
  heard.report(2);
  await tick();
  retries.forEach((fn) => fn());
  await tick();
  assert.deepEqual(sent, [1, 2]);
});

// A send that fails (no answer, a 5xx) resolves {ok: false}: the last seq is sent again until it lands, unless a
// newer one comes first.
function failingThen(okAfter) {
  const sent = [];
  const send = (seq) => {
    sent.push(seq);
    return Promise.resolve({ ok: sent.length > okAfter });
  };
  return { sent, send };
}

const instant = (fn) => setTimeout(fn, 0);

test("a failed send of the last seq is sent again until it lands", async () => {
  const { sent, send } = failingThen(2);
  const heard = makeHeard(send, { later: instant });
  heard.report(9);
  for (let i = 0; i < 6; i++) await tick();
  assert.deepEqual(sent, [9, 9, 9]);
});

test("a rejected send is retried too", async () => {
  const sent = [];
  const heard = makeHeard(
    (seq) => {
      sent.push(seq);
      return sent.length === 1 ? Promise.reject(new Error("offline")) : Promise.resolve({ ok: true });
    },
    { later: instant },
  );
  heard.report(4);
  for (let i = 0; i < 4; i++) await tick();
  assert.deepEqual(sent, [4, 4]);
});

test("a newer seq replaces the retry of an older one", async () => {
  const sent = [];
  const retries = [];
  const heard = makeHeard(
    (seq) => {
      sent.push(seq);
      return Promise.resolve({ ok: seq !== 3 });
    },
    { later: (fn) => retries.push(fn) },
  );
  heard.report(3);
  await tick();
  heard.report(5);
  await tick();
  retries.forEach((fn) => fn());
  await tick();
  assert.deepEqual(sent, [3, 5]);
});

test("it gives up after a few tries", async () => {
  const sent = [];
  const heard = makeHeard(
    (seq) => {
      sent.push(seq);
      return Promise.resolve({ ok: false });
    },
    { later: instant, tries: 3 },
  );
  heard.report(2);
  for (let i = 0; i < 12; i++) await tick();
  assert.deepEqual(sent, [2, 2, 2]);
});

test("reset clears watermark, cancels retry timer, and ignores stale in-flight responses", async () => {
  const { sent, waits, send } = slowSender();
  let cancelled = 0;
  const scheduled = [];
  const heard = makeHeard(send, {
    later: (fn) => {
      scheduled.push(fn);
      return scheduled.length;
    },
    cancel: () => {
      cancelled += 1;
    },
  });
  heard.report(120);
  assert.deepEqual(sent, [120]);
  heard.reset();
  // stale response from before reset must not raise landed back to 120
  waits.shift()({ ok: true });
  await tick();
  heard.report(0);
  assert.deepEqual(sent, [120, 0]);
  waits.shift()({ ok: false });
  await tick();
  assert.equal(scheduled.length, 1);
  heard.reset();
  assert.equal(cancelled, 1);
  scheduled[0]();
  await tick();
  assert.deepEqual(sent, [120, 0]);
});

test("online event retries an unlanded seq after tries are exhausted and backoff is capped", async () => {
  const sent = [];
  const delays = [];
  let onlineFn = null;
  const target = {
    addEventListener: (type, fn) => {
      if (type === "online") onlineFn = fn;
    },
    removeEventListener() {},
  };
  const heard = makeHeard(
    (seq) => {
      sent.push(seq);
      return Promise.resolve({ ok: sent.length >= 4 });
    },
    {
      later: (fn, ms) => {
        delays.push(ms);
        return setTimeout(fn, 0);
      },
      tries: 3,
      target,
    },
  );
  heard.report(7);
  for (let i = 0; i < 10; i++) await tick();
  assert.deepEqual(sent, [7, 7, 7]);
  assert.ok(delays.length === 2 && delays[1] >= delays[0] && delays[1] <= 30000);
  assert.ok(onlineFn);
  onlineFn();
  for (let i = 0; i < 4; i++) await tick();
  assert.deepEqual(sent, [7, 7, 7, 7]);
});
