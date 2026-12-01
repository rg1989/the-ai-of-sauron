// The board's work in order: a zone load, then a sync, then a cue. Nothing runs before the board has started (a
// beat that comes while it starts waits for it); a board that failed to start runs nothing. A step that has not
// ended after its cap is let go, so one stuck step (a walk whose frame loop is paused in a hidden tab) never
// freezes the board behind it; it is logged. The cap is play time (play/clock.js): it stands still while the table
// is paused.
//
//   makeSteps(ready, log = console) -> {run(step, capMs) -> Promise, settled() -> Promise | null}
//     ready: a promise of true (the board is up) or false
//     settled(): null when nothing waits, else a promise that resolves when all asked so far has run

import { playClock } from "../play/clock.js";

const STEP_CAP_MS = 15000;

function within(step, cap, log) {
  let timer = null;
  const late = new Promise((resolve) => {
    timer = playClock.setTimeout(() => {
      log.warn(`A board step took longer than ${cap} ms; the board goes on.`);
      resolve();
    }, cap);
  });
  const work = Promise.resolve()
    .then(step)
    .catch((error) => log.warn("The board failed a step.", error));
  return Promise.race([work, late]).finally(() => playClock.clearTimeout(timer));
}

export function makeSteps(ready, log = console) {
  let chain = Promise.resolve(ready).then(Boolean, () => false);
  let pending = 0;

  function run(step, cap = STEP_CAP_MS) {
    pending += 1;
    chain = chain.then(async (up) => {
      if (up) await within(step, cap, log);
      pending -= 1;
      return up;
    });
    return chain.then(() => undefined);
  }

  const settled = () => (pending ? chain.then(() => undefined) : null);
  return { run, settled };
}
