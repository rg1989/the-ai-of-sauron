// A file that fails to load is tried four times more, waiting longer each time, before it is an error: on a busy link
// a big file can be cut off on the way, and one lost file would stop the whole zone. A try that does not answer in
// TRY_LIMIT is a failure too (its request is stopped), so a load always ends: no board stays on "loading..." for
// ever. The last failure is the error, so a missing file is still an error at load (CLAUDE.md rule 2) that names it,
// never a silent fallback.
//
//   RETRY_WAITS                                  [300, 1000, 2500, 5000]: ms before each try after the first
//   TRY_LIMIT                                    20000: ms a try may take
//   retrying(load, waits, log, limit) -> load    load(url, onLoad, onProgress, onError) as three's loaders have it
//   retried(start, name, waits, log, limit) -> Promise   start(signal) -> Promise, asked for again while it fails;
//                                                signal: an AbortSignal that stops the try when it runs out of time

export const RETRY_WAITS = [300, 1000, 2500, 5000];
export const TRY_LIMIT = 20000;

const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const late = (name, limit) => new Error(`${name} did not answer in ${Math.round(limit / 100) / 10} s`);

// One try of a three loader: the first of its answers or the time limit, never two.
function tryOnce(load, url, limit, onProgress, settle) {
  let done = false;
  const once = (fn) => (value) => {
    if (done) return;
    done = true;
    clearTimeout(timer);
    fn(value);
  };
  const timer = setTimeout(once(settle.fail), limit, late(url, limit));
  load(url, once(settle.ok), onProgress, once(settle.fail));
}

export function retrying(load, waits = RETRY_WAITS, log = console, limit = TRY_LIMIT) {
  return (url, onLoad, onProgress, onError) => {
    const fail = (error) => (onError ? onError(error) : console.error(error));
    const attempt = (n) =>
      tryOnce(load, url, limit, onProgress, {
        ok: (value) => onLoad?.(value),
        fail: (error) => {
          if (n >= waits.length) return fail(error);
          log.warn(`${url} did not load (${error?.message}); trying again`);
          setTimeout(() => attempt(n + 1), waits[n]);
        },
      });
    attempt(0);
  };
}

// One try of a promise, with its time limit: on time out its request is stopped (the signal) and it fails.
function timed(start, name, limit) {
  const stop = new AbortController();
  let timer;
  const out = new Promise((resolve, reject) => {
    timer = setTimeout(() => {
      reject(late(name, limit));
      stop.abort();
    }, limit);
  });
  return Promise.race([Promise.resolve().then(() => start(stop.signal)), out]).finally(() =>
    clearTimeout(timer),
  );
}

export async function retried(start, name, waits = RETRY_WAITS, log = console, limit = TRY_LIMIT) {
  for (let n = 0; ; n++) {
    try {
      return await timed(start, name, limit);
    } catch (error) {
      if (n >= waits.length) throw error;
      log.warn(`${name} did not load (${error?.message}); trying again`);
      await pause(waits[n]);
    }
  }
}
