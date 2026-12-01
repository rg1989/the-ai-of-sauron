// A repaint held back while a button is down on the open menu (LESSONS R40: a row replaced under a held button loses
// its click). A new snapshot's menu waits; after the release it is applied once the click that follows has been
// done (a timer of 0 runs after it); a click that closed the menu meanwhile leaves nothing to apply.
//
//   makePressHold({root, doc, timers, isOpen(), apply(menu)}) -> {holds(menu) -> bool, reset()}
//     holds: true when a button is down (the menu is kept for later); reset: the menu closed, nothing waits

export function makePressHold({ root, doc, timers, isOpen, apply }) {
  let down = false;
  let waiting; // the newest menu held back (undefined: none)

  function released() {
    if (!down) return;
    down = false;
    timers.set(() => {
      const menu = waiting;
      waiting = undefined;
      if (menu !== undefined) apply(menu);
    }, 0);
  }

  root.addEventListener("pointerdown", () => (down = isOpen()));
  if (doc && doc.addEventListener) {
    doc.addEventListener("pointerup", released, true);
    doc.addEventListener("pointercancel", released, true);
  }

  return {
    holds(menu) {
      if (!down) return false;
      waiting = menu;
      return true;
    },
    reset() {
      down = false;
      waiting = undefined;
    },
  };
}
