// Tells the server which beat this screen has finished playing (POST /api/heard {seq}). The floor reopens only
// when every online screen has played a reply's last beat, so the newest seq must always arrive; the ones in
// between do not matter. At most one request is in flight; while it flies only the newest seq waits. A send that
// fails (it rejects, or answers {ok: false}: offline, a 5xx) is sent again a little later, unless a newer seq came
// meanwhile, up to `tries` times.
//
//   makeHeard(send, {later, tries}) -> {report(seq)}
//     send(seq) -> Promise<{ok}>
//     later(fn) runs fn after the retry pause (default 1.5 s); tries: sends of one seq at most (default 6)

const RETRY_MS = 1500;
const MAX_RETRY_MS = 30000;
const TRIES = 6;

function attempt(send, seq) {
  try {
    return Promise.resolve(send(seq)).then(
      (answer) => !(answer && answer.ok === false),
      () => false,
    );
  } catch {
    return Promise.resolve(false);
  }
}

function freshState(seq = -Infinity) {
  return { landed: seq, flying: null, waiting: null, newest: seq, failures: 0, timer: null, epoch: 0 };
}

function clearRetry(state, cancel) {
  if (state.timer === null) return;
  cancel(state.timer);
  state.timer = null;
}

export function makeHeard(
  send,
  {
    later = (fn, ms) => setTimeout(fn, ms),
    cancel = (id) => clearTimeout(id),
    tries = TRIES,
    target = globalThis,
  } = {},
) {
  const s = freshState();

  function retry(seq, runEpoch) {
    s.failures += 1;
    if (s.failures >= tries) return;
    const delay = Math.min(MAX_RETRY_MS, RETRY_MS * 2 ** (s.failures - 1));
    clearRetry(s, cancel);
    s.timer = later(() => {
      s.timer = null;
      if (runEpoch !== s.epoch) return;
      if (seq === s.newest && s.waiting === null && s.flying === null && seq > s.landed) s.waiting = seq;
      next();
    }, delay);
  }

  function next() {
    if (s.flying !== null || s.waiting === null) return;
    const seq = s.waiting;
    s.waiting = null;
    s.flying = seq;
    const runEpoch = s.epoch;
    attempt(send, seq).then((ok) => {
      if (runEpoch !== s.epoch) return;
      s.flying = null;
      if (ok) {
        s.landed = Math.max(s.landed, seq);
        s.failures = 0;
      } else if (s.waiting === null) {
        return retry(seq, runEpoch);
      }
      next();
    });
  }

  function report(seq) {
    if (seq <= s.landed || (s.flying !== null && seq <= s.flying) || (s.waiting !== null && seq <= s.waiting))
      return;
    clearRetry(s, cancel);
    Object.assign(s, { waiting: seq, newest: seq, failures: 0 });
    next();
  }

  function reset(seq = -Infinity) {
    clearRetry(s, cancel);
    Object.assign(s, { ...freshState(seq), epoch: s.epoch + 1 });
  }

  target?.addEventListener?.("online", () => {
    if (s.newest > s.landed && s.flying === null && s.waiting === null) {
      clearRetry(s, cancel);
      Object.assign(s, { waiting: s.newest, failures: 0 });
      next();
    }
  });

  return { report, reset };
}
