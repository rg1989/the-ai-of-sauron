// A long line comes as sentence clips (docs/contracts.md section 3, "clips"): the screen plays them back to back with
// no dropout (each clip starts on the audio clock a sentence pause after the one before ends), starts the first as soon as it
// is there, and a later clip that is late or lost shows no fault: the line goes on and ends after what it had.
import { test } from "node:test";
import assert from "node:assert/strict";
import { SEAM, playClips } from "../../web/js/play/clips.js";

function fakeContext() {
  const ctx = { currentTime: 0, started: [], destination: {} };
  ctx.createBufferSource = () => {
    const source = {
      connect() {},
      start(at) {
        source.at = at;
        ctx.started.push(source);
      },
      stop() {
        source.stopped = true;
      },
    };
    return source;
  };
  return ctx;
}

function later() {
  let resolve;
  let reject;
  const promise = new Promise((yes, no) => ([resolve, reject] = [yes, no]));
  return { promise, resolve, reject };
}

const flush = async () => {
  for (let i = 0; i < 8; i++) await Promise.resolve();
};

function loader(urls) {
  const waits = Object.fromEntries(urls.map((u) => [u, later()]));
  return { waits, load: (url) => waits[url].promise };
}

const URLS = ["/audio/g/9.wav", "/audio/g/9-1.wav", "/audio/g/9-2.wav"];

test("clips play back to back: each starts a sentence pause after the one before ends", async () => {
  const ctx = fakeContext();
  const { waits, load } = loader(URLS);
  const run = playClips(ctx, load, URLS);
  waits[URLS[1]].resolve({ duration: 2 }); // the second is ready first: it waits for the first
  waits[URLS[2]].resolve({ duration: 1 });
  await flush();
  assert.equal(ctx.started.length, 0);
  ctx.currentTime = 0.5;
  waits[URLS[0]].resolve({ duration: 3 });
  await flush();
  const [a, b, c] = ctx.started;
  assert.ok(Math.abs(a.at - 0.5) < 0.1);
  // a sentence pause at each seam: a clip's own edges keep only about 0.1 s of silence, one file has about 0.36 s
  assert.ok(SEAM >= 0.2 && SEAM <= 0.3);
  assert.equal(b.at, a.at + 3 + SEAM);
  assert.equal(c.at, b.at + 2 + SEAM);
  let ended = false;
  run.done.then((how) => (ended = how));
  c.onended();
  await flush();
  assert.equal(ended, "played");
});

test("a clip that comes after the one before has ended starts at once", async () => {
  const ctx = fakeContext();
  const { waits, load } = loader(URLS.slice(0, 2));
  const run = playClips(ctx, load, URLS.slice(0, 2));
  waits[URLS[0]].resolve({ duration: 1 });
  await flush();
  ctx.currentTime = 4;
  waits[URLS[1]].resolve({ duration: 1 });
  await flush();
  assert.ok(ctx.started[1].at >= 4 && ctx.started[1].at < 4.2);
  run.stop();
});

test("a last clip lost after the clip before it has ended ends the line at once", async () => {
  const ctx = fakeContext();
  const { waits, load } = loader(URLS.slice(0, 2));
  const run = playClips(ctx, load, URLS.slice(0, 2));
  waits[URLS[0]].resolve({ duration: 1 });
  await flush();
  ctx.currentTime = 2;
  ctx.started[0].onended(); // the browser: the first clip has played, the second is still awaited
  waits[URLS[1]].reject(new Error("404")); // then it is lost (or its late limit passes)
  assert.equal(await run.done, "played");
});

test("a last clip that never reports its end is called played a little after its end", async () => {
  const ctx = fakeContext();
  const { waits, load } = loader(URLS.slice(0, 1));
  const run = playClips(ctx, load, URLS.slice(0, 1), { slack: 0.02 });
  waits[URLS[0]].resolve({ duration: 0.01 });
  assert.equal(await run.done, "played"); // no onended: a context that stopped running
});

test("a later clip that fails is left out and the line ends after the others", async () => {
  const ctx = fakeContext();
  const { waits, load } = loader(URLS);
  const run = playClips(ctx, load, URLS);
  waits[URLS[0]].resolve({ duration: 1 });
  waits[URLS[1]].reject(new Error("404"));
  waits[URLS[2]].resolve({ duration: 1 });
  await flush();
  assert.equal(ctx.started.length, 2);
  ctx.started[1].onended();
  assert.equal(await run.done, "played");
});

test("a first clip that fails says so (the line then plays as text)", async () => {
  const ctx = fakeContext();
  const { waits, load } = loader(URLS.slice(0, 1));
  const run = playClips(ctx, load, URLS.slice(0, 1));
  waits[URLS[0]].reject(new Error("decode"));
  assert.equal(await run.done, "failed");
  assert.equal(ctx.started.length, 0);
});

test("stop ends the line at once and silences what was scheduled", async () => {
  const ctx = fakeContext();
  const { waits, load } = loader(URLS.slice(0, 2));
  const run = playClips(ctx, load, URLS.slice(0, 2));
  waits[URLS[0]].resolve({ duration: 1 });
  await flush();
  run.stop();
  assert.equal(await run.done, "stopped");
  assert.equal(ctx.started[0].stopped, true);
  waits[URLS[1]].resolve({ duration: 1 });
  await flush();
  assert.equal(ctx.started.length, 1);
});

test("onStart is told when the first clip starts", async () => {
  const ctx = fakeContext();
  const { waits, load } = loader(URLS.slice(0, 1));
  let started = 0;
  const run = playClips(ctx, load, URLS.slice(0, 1), { onStart: () => (started += 1) });
  waits[URLS[0]].resolve({ duration: 1 });
  await flush();
  assert.equal(started, 1);
  run.stop();
});
