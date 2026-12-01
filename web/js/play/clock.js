// The play clock: the time of the beats on this screen, which stands still while the table is paused (docs/SPEC.md
// 5b, Pause). Every timer of a beat runs on it (a line's time, a roll card, a board step's cap, the beat queue's
// last-resort limit, a cue's waits) and the figures read their time from it, so a pause freezes them all and they
// go on from where they stood. The camera, the menus and the notes keep the page's own time.
//
//   createPlayClock({realNow, set, clear}?) -> clock
//     realNow() -> ms, set(fn, ms) -> id, clear(id): the page's own time and timers (tests pass fakes)
//   clock.now() -> ms             play time: the page's time less every paused stretch
//   clock.setTimeout(fn, ms) -> id    ms of play time: a timer set or running while held waits for the release
//   clock.clearTimeout(id)
//   clock.wait(ms) -> Promise     resolves after ms of play time
//   clock.hold(), clock.release(), clock.held() -> bool
//   clock.onHold(fn(held)) -> off     told after every hold and release
//   playClock                      the page's one play clock

// The timers of play time on the page's own timers: each keeps what is left of it while they are stopped.
function makeTimers(realNow, set, clear) {
  const timers = new Map(); // id -> {fn, left, armedAt, real}
  let nextId = 1;

  function arm(id, timer) {
    timer.armedAt = realNow();
    timer.real = set(() => {
      timers.delete(id);
      timer.fn();
    }, timer.left);
  }

  return {
    add(fn, ms, running) {
      const id = nextId++;
      const timer = { fn, left: Math.max(0, Number(ms) || 0), armedAt: 0, real: null };
      timers.set(id, timer);
      if (running) arm(id, timer);
      return id;
    },
    remove(id) {
      const timer = timers.get(id);
      if (!timer) return;
      if (timer.real !== null) clear(timer.real);
      timers.delete(id);
    },
    stopAll(at) {
      for (const timer of timers.values()) {
        if (timer.real === null) continue;
        clear(timer.real);
        timer.real = null;
        timer.left = Math.max(0, timer.left - (at - timer.armedAt));
      }
    },
    startAll() {
      for (const [id, timer] of timers) arm(id, timer);
    },
  };
}

function tell(listeners, held) {
  for (const fn of [...listeners]) {
    try {
      fn(held);
    } catch (error) {
      console.error("a pause listener failed", error);
    }
  }
}

export function createPlayClock(options = {}) {
  const realNow = options.realNow || (() => performance.now());
  const set = options.set || ((fn, ms) => setTimeout(fn, ms));
  const clear = options.clear || ((id) => clearTimeout(id));
  const timers = makeTimers(realNow, set, clear);
  const listeners = new Set();
  let heldAt = null;
  let heldFor = 0;
  const setTimer = (fn, ms) => timers.add(fn, ms, heldAt === null);

  function hold() {
    if (heldAt !== null) return;
    heldAt = realNow();
    timers.stopAll(heldAt);
    tell(listeners, true);
  }

  function release() {
    if (heldAt === null) return;
    heldFor += realNow() - heldAt;
    heldAt = null;
    timers.startAll();
    tell(listeners, false);
  }

  return {
    now: () => (heldAt === null ? realNow() : heldAt) - heldFor,
    setTimeout: setTimer,
    clearTimeout: timers.remove,
    wait: (ms) => new Promise((resolve) => setTimer(resolve, ms)),
    hold,
    release,
    held: () => heldAt !== null,
    onHold(fn) {
      listeners.add(fn);
      return () => listeners.delete(fn);
    },
  };
}

export const playClock = createPlayClock();
