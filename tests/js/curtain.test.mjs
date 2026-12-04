// The curtain (web/js/play/curtain.js; owner, 2026-12-01: "It should have been done in order, saving the resources
// for when they're needed ... throughout the whole game"): while it is down the board gets no state; when it rises
// the board takes the newest state it waited with, and the rise ends only when the board stands.
import assert from "node:assert/strict";
import test from "node:test";

import { makeCurtain, makePageCurtain } from "../../web/js/play/curtain.js";

function deferred() {
  let resolve;
  const promise = new Promise((r) => (resolve = r));
  return { promise, resolve };
}

function setup() {
  const events = [];
  const board = { busy: null };
  const curtain = makeCurtain({
    show(state) {
      events.push(`show ${state.v}`);
      return board.busy;
    },
    onChange: (down) => events.push(down ? "down" : "up"),
  });
  return { events, board, curtain };
}

test("an open curtain keeps nothing: the board takes each state as before", () => {
  const { events, curtain } = setup();
  assert.equal(curtain.isDown(), false);
  assert.equal(curtain.keep({ v: 1 }), false);
  assert.deepEqual(events, []);
});

test("while it is down the board gets no state; the rise gives it the newest one, once", async () => {
  const { events, curtain } = setup();
  curtain.down();
  assert.equal(curtain.keep({ v: 1 }), true);
  assert.equal(curtain.keep({ v: 2 }), true);
  assert.deepEqual(events, ["down"]);
  await curtain.rise();
  assert.deepEqual(events, ["down", "show 2", "up"]);
  assert.equal(curtain.isDown(), false);
});

test("the rise ends only when the board stands: until then the controls stay away", async () => {
  const { events, board, curtain } = setup();
  const loading = deferred();
  board.busy = loading.promise;
  curtain.down();
  curtain.keep({ v: 5 });
  let risen = false;
  const rise = curtain.rise().then(() => (risen = true));
  await Promise.resolve();
  assert.deepEqual(events, ["down", "show 5"]);
  assert.equal(risen, false);
  assert.equal(curtain.keep({ v: 6 }), false, "the board takes states again while it loads");
  loading.resolve();
  await rise;
  assert.deepEqual(events, ["down", "show 5", "up"]);
});

test("lowered again while the board still loads, it stays down", async () => {
  const { events, board, curtain } = setup();
  const loading = deferred();
  board.busy = loading.promise;
  curtain.down();
  curtain.keep({ v: 1 });
  const rise = curtain.rise();
  curtain.down(); // the next scene's painting is already up
  loading.resolve();
  await rise;
  assert.equal(curtain.isDown(), true);
  assert.equal(events.includes("up"), false);
});

test("down twice is down once; a rise with nothing kept, or of an open curtain, shows nothing", async () => {
  const { events, curtain } = setup();
  await curtain.rise();
  assert.deepEqual(events, []);
  curtain.down();
  curtain.down();
  await curtain.rise();
  assert.deepEqual(events, ["down", "up"]);
});

// The page's own curtain (main.js): the controls are put away by body.curtain, the board is held still under it,
// and when it is up the newest state is painted again, so the board runs again if the play view shows.
test("the page's curtain: body.curtain and a still board while it is down; the newest state painted when it is up", async () => {
  const told = [];
  const classes = new Set();
  const body = { classList: { toggle: (name, on) => (on ? classes.add(name) : classes.delete(name)) } };
  const screen = {
    showNow: (state) => void told.push(`show ${state.v}`),
    latest: (state) => told.push(`latest ${state.v}`),
  };
  const curtain = makePageCurtain({
    boardView: { setActive: (on) => told.push(`active ${on}`) },
    screen: () => screen,
    latest: () => ({ v: 9 }),
    body,
  });
  curtain.down();
  assert.equal(classes.has("curtain"), true);
  assert.deepEqual(told, ["active false"]);
  curtain.keep({ v: 8 });
  await curtain.rise();
  assert.equal(classes.has("curtain"), false);
  assert.deepEqual(told, ["active false", "show 8", "latest 9"]);
});

// The play view shows for the first time on this page (Continue on the title): what it paints comes with the board.
test("work done behind the curtain shows when the board stands; a curtain that is down already is left alone", async () => {
  const { events, curtain } = setup();
  await curtain.behind(() => {
    events.push("work");
    curtain.keep({ v: 3 });
  });
  assert.deepEqual(events, ["down", "work", "show 3", "up"]);
  events.length = 0;
  curtain.down();
  curtain.behind(() => events.push("work"));
  assert.deepEqual(events, ["down", "work"], "a scene's painting keeps its curtain");
  assert.equal(curtain.isDown(), true);
});
