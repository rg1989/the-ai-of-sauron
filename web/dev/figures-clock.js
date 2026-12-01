// The clock of the figures' dev page (web/dev/figures.html): the board's time (performance.now) and the page's
// timers (setTimeout) run on one clock that can stop, so a frozen frame shows one moment of a blow: the wind-up,
// the strike or the impact, with the cue that comes next waiting too. Thawed, it goes on from where it stopped.
// A timer set while the clock is stopped runs on real time (the screen tool's own wait for a drawn frame).
// Frozen, the clock still creeps by a hair at each reading: three.js's animation mixer writes a bone only when its
// value changed, so with a clock at a standstill the arms stayed where the frame's own resets put them (the bind
// pose), and a frozen shot showed a T-pose arm that never plays.
//   installClock(win) -> {freeze(), thaw(), frozen()}

/* global window */

const CREEP = 1e-6; // ms the frozen clock moves at each reading

export function installClock(win = window) {
  const realNow = win.performance.now.bind(win.performance);
  const realTimeout = win.setTimeout.bind(win);
  const realInterval = win.setInterval.bind(win);
  let paused = 0;
  let frozenAt = null;
  const now = () => (frozenAt === null ? realNow() - paused : (frozenAt += CREEP));
  win.performance.now = now;
  const due = new Map();
  let next = 1;
  win.setTimeout = (fn, ms = 0, ...args) => {
    if (typeof fn !== "function" || frozenAt !== null) return realTimeout(fn, ms, ...args);
    const id = `t${next++}`;
    due.set(id, { at: now() + (Number(ms) || 0), fn, args });
    return id;
  };
  const realClear = win.clearTimeout.bind(win);
  win.clearTimeout = (id) => (due.has(id) ? due.delete(id) : realClear(id));
  realInterval(() => {
    const t = now();
    for (const [id, d] of [...due]) {
      if (d.at > t) continue;
      due.delete(id);
      d.fn(...d.args);
    }
  }, 4);
  return {
    freeze: () => (frozenAt = frozenAt ?? now()),
    thaw() {
      if (frozenAt === null) return;
      paused = realNow() - frozenAt;
      frozenAt = null;
    },
    frozen: () => frozenAt !== null,
  };
}
