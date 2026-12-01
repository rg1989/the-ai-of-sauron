// This screen's side of the table's pause (docs/SPEC.md 5b, Pause): its game menu (or the settings opened from it)
// in play holds the play clock and asks the server to pause; closing the last of them releases it and sends the
// pause off; another player's pause holds this screen too and shows who; the host may resume for everyone.
import { test } from "node:test";
import assert from "node:assert/strict";
import { makePause } from "../../web/js/play/pause.js";
import { fakeClock, flush } from "./fake-clock.mjs";

function setup({ host = false, name = "Roman" } = {}) {
  const { clock } = fakeClock();
  const sent = [];
  const views = [];
  let closed = 0;
  let v = 10;
  const pause = makePause({
    clock,
    post: async (kind, body) => {
      sent.push([kind, body]);
      v += 1;
      return { ok: true, status: 200, data: { ok: true, v } };
    },
    me: { id: "me", name },
    isHost: () => host,
    onView: (view) => views.push(view),
    closeMenus: () => (closed += 1),
  });
  pause.take({ phase: "play", v: 10, paused: null });
  return { pause, clock, sent, views, closed: () => closed, lastV: () => v };
}

test("opening the menu in play holds this screen at once and asks the server to pause", async () => {
  const { pause, clock, sent } = setup();
  pause.menus(true);
  assert.equal(clock.held(), true);
  await flush();
  assert.deepEqual(sent, [["pause", { on: true }]]);
});

test("closing the menu (or the settings opened from it) releases it and sends the pause off", async () => {
  const { pause, clock, sent } = setup();
  pause.menus(true);
  pause.menus(true); // the menu closed into the settings: still open, nothing sent again
  await flush();
  pause.take({ phase: "play", v: 11, paused: { by: ["Roman"] } });
  pause.menus(false);
  await pause.whenSent();
  assert.deepEqual(sent, [
    ["pause", { on: true }],
    ["pause", { on: false }],
  ]);
  pause.take({ phase: "play", v: 12, paused: null });
  assert.equal(clock.held(), false);
});

test("another player's pause holds this screen and shows who, without a resume for a guest", () => {
  const { pause, clock, views } = setup();
  pause.take({ phase: "play", v: 11, paused: { by: ["Nina"] } });
  assert.equal(clock.held(), true);
  assert.deepEqual(views.at(-1), { show: true, text: "Paused: Nina opened the menu", resume: false });
  pause.take({ phase: "play", v: 12, paused: null });
  assert.equal(clock.held(), false);
  assert.equal(views.at(-1).show, false);
});

test("the host's screen offers Resume for everyone, which sends it", async () => {
  const { pause, sent, views } = setup({ host: true });
  pause.take({ phase: "play", v: 11, paused: { by: ["Nina", "Gil"] } });
  assert.deepEqual(views.at(-1), { show: true, text: "Paused: Nina and Gil opened the menu", resume: true });
  pause.resumeAll();
  await flush();
  assert.deepEqual(sent.at(-1), ["pause", { on: false, all: true }]);
});

test("while my own menu is open the overlay stays away (the menu covers the board)", () => {
  const { pause, views } = setup();
  pause.menus(true);
  pause.take({ phase: "play", v: 11, paused: { by: ["Roman"] } });
  assert.equal(views.at(-1).show, false);
});

test("the host resuming for everyone closes my menu", async () => {
  const { pause, closed, lastV } = setup({ name: "Nina" });
  pause.menus(true);
  await pause.whenSent();
  pause.take({ phase: "play", v: lastV(), paused: { by: ["Nina"] } });
  assert.equal(closed(), 0);
  pause.take({ phase: "play", v: lastV() + 1, paused: null });
  assert.equal(closed(), 1);
});

test("a state older than my pause does not close my menu", async () => {
  const { pause, closed } = setup({ name: "Nina" });
  pause.menus(true);
  pause.take({ phase: "play", v: 10, paused: null }); // published before the server took my pause
  await pause.whenSent();
  assert.equal(closed(), 0);
});

test("outside play nothing pauses and nothing is sent", async () => {
  const { pause, clock, sent } = setup();
  pause.take({ phase: "lobby", v: 11, paused: null });
  pause.menus(true);
  await flush();
  assert.equal(clock.held(), false);
  assert.deepEqual(sent, []);
});

test("a pause still naming me after I closed my menu is sent off again", async () => {
  const { pause, sent } = setup();
  pause.menus(true);
  pause.menus(false);
  await pause.whenSent();
  pause.take({ phase: "play", v: 20, paused: { by: ["Roman"] } });
  await pause.whenSent();
  assert.deepEqual(sent.at(-1), ["pause", { on: false }]);
  assert.equal(sent.length, 3);
});

test("the host's resume closes my menu even when this page does not know my name", async () => {
  const { pause, closed, lastV } = setup({ name: "" });
  pause.menus(true);
  await pause.whenSent();
  pause.take({ phase: "play", v: lastV() + 1, paused: { by: ["Nina"] } });
  assert.equal(closed(), 0);
  pause.take({ phase: "play", v: lastV() + 2, paused: null });
  assert.equal(closed(), 1);
});
