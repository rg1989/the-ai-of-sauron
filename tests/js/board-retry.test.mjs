// A file that fails to load (a model, a painting, a zone or kit file cut off on the way) is tried four times more,
// waiting longer each time (0.3, 1, 2.5 and 5 s), before it is an error; the last failure is the error, so a missing file is still an error at
// load (CLAUDE.md rule 2), never a silent fallback.
import { test } from "node:test";
import assert from "node:assert/strict";
import { RETRY_WAITS, TRY_LIMIT, retried, retrying } from "../../web/js/board/retry.js";

function loaderFailing(times) {
  const calls = [];
  const load = (url, onLoad, onProgress, onError) => {
    calls.push(url);
    if (calls.length <= times) onError(new Error(`cut off ${calls.length}`));
    else onLoad({ url });
  };
  return { calls, load };
}

const quiet = { warn() {} };

test("the waits grow: 0.3 s, 1 s, 2.5 s and 5 s", () => {
  assert.deepEqual(RETRY_WAITS, [300, 1000, 2500, 5000]);
});

test("a load that fails twice is tried a third time and then loads", async () => {
  const fake = loaderFailing(2);
  const load = retrying(fake.load, [0, 0], quiet);
  const got = await new Promise((resolve, reject) => load("/art/a.glb", resolve, null, reject));
  assert.deepEqual(got, { url: "/art/a.glb" });
  assert.deepEqual(fake.calls, ["/art/a.glb", "/art/a.glb", "/art/a.glb"]);
});

test("a load that fails three times is the error of the last try", async () => {
  const fake = loaderFailing(3);
  const load = retrying(fake.load, [0, 0], quiet);
  await assert.rejects(
    new Promise((resolve, reject) => load("/art/b.glb", resolve, null, reject)),
    /cut off 3/,
  );
  assert.equal(fake.calls.length, 3);
});

test("a load that works the first time is not tried again", async () => {
  const fake = loaderFailing(0);
  const load = retrying(fake.load, [0, 0], quiet);
  await new Promise((resolve, reject) => load("/art/c.glb", resolve, null, reject));
  assert.equal(fake.calls.length, 1);
});

test("a promise that fails is asked for again, up to three times in all", async () => {
  let calls = 0;
  const got = await retried(
    async () => {
      calls += 1;
      if (calls < 3) throw new Error(`no ${calls}`);
      return "yes";
    },
    "/content/x.json",
    [0, 0],
    quiet,
  );
  assert.equal(got, "yes");
  assert.equal(calls, 3);
  calls = 0;
  await assert.rejects(
    retried(
      async () => {
        calls += 1;
        throw new Error(`no ${calls}`);
      },
      "/content/y.json",
      [0, 0],
      quiet,
    ),
    /no 3/,
  );
});

// Twice a board stayed on "loading..." for ever: a request that never answered (round 5, item 9). Every try has a
// time limit; a try that runs out is a failure like any other (tried again, then the error names the file).
test("a try has about 20 s, then it is a failure", () => {
  assert.equal(TRY_LIMIT, 20000);
});

test("a promise that never ends is given up after the limit, tried again, and its error names the file", async () => {
  const signals = [];
  let calls = 0;
  const never = (signal) => {
    calls += 1;
    signals.push(signal);
    return new Promise(() => {});
  };
  await assert.rejects(retried(never, "/content/kit/index.json", [0], quiet, 20), (error) => {
    assert.match(error.message, /\/content\/kit\/index\.json did not answer in/);
    return true;
  });
  assert.equal(calls, 2);
  assert.ok(
    signals.every((signal) => signal.aborted),
    "the request of a try that ran out is stopped",
  );
});

test("a three loader that never calls back is given up, tried again, and fails naming the file", async () => {
  let calls = 0;
  const silent = () => {
    calls += 1;
  };
  const load = retrying(silent, [0], quiet, 20);
  await assert.rejects(
    new Promise((resolve, reject) => load("/art/kit/models/x.glb", resolve, null, reject)),
    /\/art\/kit\/models\/x\.glb did not answer in/,
  );
  assert.equal(calls, 2);
});

test("a late answer of a try that ran out is not taken: the next try's answer is", async () => {
  let calls = 0;
  const slowFirst = (url, onLoad) => {
    calls += 1;
    const n = calls;
    setTimeout(() => onLoad({ n }), n === 1 ? 60 : 5);
  };
  const load = retrying(slowFirst, [0], quiet, 30);
  const got = await new Promise((resolve, reject) => load("/art/y.png", resolve, null, reject));
  assert.deepEqual(got, { n: 2 });
  await new Promise((resolve) => setTimeout(resolve, 80));
});
