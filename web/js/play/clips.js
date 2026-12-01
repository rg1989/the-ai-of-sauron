// A line's sentence clips played back to back on the Web Audio clock (docs/contracts.md section 3, "clips";
// docs/notes/voice.md): every clip is fetched at once, and each starts on the audio clock a sentence pause (SEAM)
// after the one before ends, so there is no dropout and no click between them, and the sentences do not run together
// (a clip's own edges keep only about 0.1 s of silence; inside one file a sentence pause is about 0.36 s); the first
// starts as soon as it is there. A later clip that is late simply
// starts when it comes; one that is lost is left out. Nothing here shows a fault: the line's text is on screen.
//
//   playClips(ctx, load(url) -> Promise<AudioBuffer>, urls, {output, onStart, limit, slack, clock}) -> {done, stop()}
//     done resolves "played" (the last clip ended), "failed" (the first clip never came: play the line as text),
//     or "stopped". limit(i) -> ms to wait for clip i before going on without it (none: wait for it).
//     The line is played when its last scheduled clip has ended: also when that clip ended while a later one was
//     still awaited and then lost, and at the latest a few seconds after the clock should have reached its end
//     (a context that stopped running never reports the end). clock: the play clock its waits run on (play/clock.js;
//     the page's timers when none), so a paused table's suspended context is not given up on.

const LEAD = 0.03; // s: the first clip starts this far ahead of the clock, so its start is never in the past
const STALL_SLACK_S = 4;
export const SEAM = 0.25; // s of silence added between two clips // s past the scheduled end before the line is called played anyway

const PAGE_TIMERS = { setTimeout: (fn, ms) => setTimeout(fn, ms), clearTimeout: (id) => clearTimeout(id) };

function within(promise, ms, timers, waits) {
  if (!ms) return promise;
  return new Promise((resolve) => {
    let settled = false;
    let id = null;
    const finish = (value) => {
      if (settled) return;
      settled = true;
      if (waits.delete(id)) timers.clearTimeout(id);
      resolve(value);
    };
    id = timers.setTimeout(() => finish(null), ms);
    waits.add(id);
    promise.then(finish, () => finish(null));
  });
}

export function playClips(ctx, load, urls, opts = {}) {
  const output = opts.output || ctx.destination;
  const timers = opts.clock || PAGE_TIMERS;
  const loads = urls.map((url) => load(url).catch(() => null)); // all asked for now, in order
  const sources = [];
  const waits = new Set();
  let over = false;
  let allIn = false; // every clip has come, been left out, or been given up
  let guard = null;
  let finish;
  const done = new Promise((resolve) => (finish = resolve));

  function end(how) {
    if (over) return;
    over = true;
    timers.clearTimeout(guard);
    for (const id of waits) timers.clearTimeout(id);
    waits.clear();
    if (how === "stopped") sources.forEach((source) => source.stop?.());
    finish(how);
  }

  function schedule(buffer, at) {
    const source = ctx.createBufferSource();
    source.buffer = buffer;
    source.connect(output);
    const start = Math.max(sources.length ? at + SEAM : at, ctx.currentTime + LEAD);
    source.onended = () => {
      source.ended = true;
      if (allIn && source === sources[sources.length - 1]) end("played");
    };
    source.start(start);
    sources.push(source);
    return start + buffer.duration;
  }

  // Every clip is in: the line ends with the last scheduled one, at once if it has already played.
  function settle(lastEnd) {
    allIn = true;
    const last = sources[sources.length - 1];
    if (!last) return end("failed");
    if (last.ended) return end("played");
    const wait = Math.max(0, lastEnd - ctx.currentTime) + (opts.slack ?? STALL_SLACK_S);
    guard = timers.setTimeout(() => end("played"), wait * 1000);
    return undefined;
  }

  async function run() {
    let at = 0;
    for (let i = 0; i < loads.length; i++) {
      const buffer = await within(loads[i], opts.limit?.(i), timers, waits);
      if (over) return;
      if (!buffer) {
        if (!sources.length && i === 0) return end("failed");
        continue;
      }
      at = schedule(buffer, at);
      if (sources.length === 1) opts.onStart?.();
    }
    return settle(at);
  }

  run();
  return { done, stop: () => end("stopped") };
}
