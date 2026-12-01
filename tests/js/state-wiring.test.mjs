// The snapshots wired to the page (web/js/play/state-wiring.js): the newest state and the shown beat each repaint
// the open right-click menu, so a menu opened as my turn begins on the screen is no longer dim (review finding 4).
import { test } from "node:test";
import assert from "node:assert/strict";
import { wireStates } from "../../web/js/play/state-wiring.js";

function fakeStates() {
  const heard = { latest: [], shown: [] };
  return {
    heard,
    onLatest: (fn) => heard.latest.push(fn),
    onShown: (fn) => heard.shown.push(fn),
  };
}

function parts(calls) {
  const say = (name) => (state) => calls.push(`${name}:${state ? state.n : ""}`);
  return {
    pageMenus: { latest: say("menus") },
    screen: { latest: say("latest"), shown: say("shown") },
    settings: { render: say("settings") },
    heroes: { render: say("heroes") },
    rightClick: { refresh: () => calls.push("refresh") },
    restNote: { render: say("rest") },
  };
}

test("the newest state renders the page in order and repaints the open menu last but one", () => {
  const calls = [];
  const states = fakeStates();
  wireStates(states, parts(calls));
  for (const fn of states.heard.latest) fn({ n: 1 }, null);
  assert.deepEqual(calls, ["menus:1", "latest:1", "settings:1", "heroes:1", "refresh", "rest:1"]);
});

test("a shown beat repaints the open menu after the screen shows it (my turn begins on the screen)", () => {
  const calls = [];
  const states = fakeStates();
  wireStates(states, parts(calls));
  for (const fn of states.heard.shown) fn({ n: 2 });
  assert.deepEqual(calls, ["shown:2", "refresh"]);
});
