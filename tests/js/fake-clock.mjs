// A page time and timers that move only when a test moves them, for the play clock (web/js/play/clock.js).
import { createPlayClock } from "../../web/js/play/clock.js";

export function fakeTime() {
  let now = 0;
  let nextId = 1;
  const timers = new Map(); // id -> {fn, at}
  const time = {
    now: () => now,
    set(fn, ms) {
      const id = nextId++;
      timers.set(id, { fn, at: now + ms });
      return id;
    },
    clear: (id) => timers.delete(id),
    pending: () => timers.size,
    advance(ms) {
      const end = now + ms;
      for (;;) {
        const due = [...timers].filter(([, t]) => t.at <= end).sort((a, b) => a[1].at - b[1].at)[0];
        if (!due) break;
        const [id, timer] = due;
        timers.delete(id);
        now = Math.max(now, timer.at);
        timer.fn();
      }
      now = end;
    },
  };
  return time;
}

export function fakeClock() {
  const time = fakeTime();
  const clock = createPlayClock({ realNow: time.now, set: time.set, clear: time.clear });
  return { clock, time };
}

export const flush = async () => {
  for (let i = 0; i < 8; i++) await Promise.resolve();
};
