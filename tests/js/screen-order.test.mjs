// The play screen's "shown" render (play/screen.js) paints the turn bar and the initiative strip before it tells the
// board a turn began: the fight's camera (ui/fight-camera.js) measures the page parts as they stand, so it must see
// the new turn's bar (on my own turn, the wide bar with its attacks), not the one before (after-slice critic finding
// 1: Nina's plate under her own turn bar at 1024 by 768).
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makeScreen } from "../../web/js/play/screen.js";

let calls;
let nodes;

beforeEach(() => {
  const doc = installDom();
  nodes = { lobby: el(), hud: el(), party: el(), menus: el() };
  doc.getElementById = (id) => nodes[id] || null;
  calls = [];
});

function parts() {
  return {
    lobby: { render: () => calls.push("lobby") },
    composer: { render: () => {}, seat: () => null },
    hud: { latest: () => {} },
    turnbar: {
      bar: (view) => calls.push(`bar:${view ? view.title : "none"}`),
      strip: () => calls.push("strip"),
    },
    boardView: {
      start: () => {},
      show: () => calls.push("show"),
      turn: (id) => calls.push(`turn:${id}`),
      items: {},
    },
  };
}

const fighting = (current) => ({
  phase: "play",
  seats: [{ seat: 1, player: "p1", hero: "nina" }],
  figures: [
    { id: "nina", name: "Nina", side: "hero", cell: [4, 9], hp: 6, max_hp: 8 },
    { id: "gorp", name: "Gorp", side: "foe", cell: [5, 8], hp: 5, max_hp: 5 },
  ],
  fight: { round: 1, at: current === "nina" ? 0 : 1, current, order: ["nina", "gorp"] },
});

test("a shown state paints the turn bar and the strip before the board hears the turn", () => {
  const screen = makeScreen({ parts: parts(), meId: () => "p1" });
  screen.latest(fighting("nina"));
  calls = [];
  screen.shown(fighting("nina"));
  const turn = calls.indexOf("turn:nina");
  const bar = calls.findLastIndex((c) => c.startsWith("bar:"));
  assert.ok(turn >= 0, `the board heard the turn: ${calls}`);
  assert.ok(bar >= 0 && bar < turn, `the bar is painted first: ${calls}`);
  assert.ok(calls.indexOf("strip") < turn, `the strip is painted first: ${calls}`);
});

// The page's view (web/js/ui/views.js) decides which section shows: the host on the title over a game in play sees
// the menus, not the play screen; the board does not start behind them (owner, 2026-11-22: nothing of a game loads
// before one is chosen); it starts when the play screen shows.
test("the view decides the section: the title over a game shows the menus, the board waits for play", () => {
  let view = "title";
  let started = 0;
  const all = parts();
  all.boardView.start = () => started++;
  const screen = makeScreen({ parts: all, meId: () => "p1", viewOf: () => view });
  screen.latest(fighting("nina"));
  assert.equal(nodes.menus.hidden, false);
  assert.equal(nodes.hud.hidden, true);
  assert.equal(nodes.lobby.hidden, true);
  assert.equal(document.body.dataset.view, "title");
  assert.equal(document.body.dataset.phase, "play");
  assert.equal(started, 0);
  view = "play";
  screen.latest(fighting("nina"));
  assert.equal(started, 1);
  assert.equal(nodes.menus.hidden, true);
  assert.equal(nodes.hud.hidden, false);
});

test("a guest's lobby renders the lobby; the menu phase renders no play part", () => {
  const screen = makeScreen({
    parts: parts(),
    meId: () => "p1",
    viewOf: (s) => (s.phase === "menu" ? "waiting" : s.phase),
  });
  screen.latest({ phase: "lobby", seats: [] });
  assert.deepEqual(calls, ["lobby"]);
  assert.equal(nodes.lobby.hidden, false);
  calls = [];
  screen.latest({ phase: "menu" });
  assert.deepEqual(calls, []);
  assert.equal(nodes.lobby.hidden, true);
  assert.equal(nodes.menus.hidden, false);
});

// A New game goes through the lobby: the panel is put away there, so it lets go of the entry chosen in the old game.
test("a game in play that goes back to the lobby puts the turn bar away", () => {
  const screen = makeScreen({ parts: parts(), meId: () => "p1" });
  screen.latest(fighting("nina"));
  calls = [];
  screen.latest({ phase: "lobby", seats: [] });
  assert.deepEqual(calls, ["bar:none", "lobby"]);
  calls = [];
  screen.shown(fighting("nina")); // a late beat of the old game paints no old bar
  assert.equal(calls.filter((c) => c.startsWith("bar:")).length, 0);
});
