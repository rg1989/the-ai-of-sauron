// End turn on the action panel (docs/action-panel.md section 1): it asks once a turn, a turn that leaves the panel
// lets the next one ask again (LESSONS R40), and a state that arrives while the mouse is down on it keeps the very
// same button, so the click is never lost.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makePanel } from "../../web/js/ui/panel.js";
import { makeAttackChoice } from "../../web/js/ui/attacks.js";

const mine = (extra = {}) => ({
  mode: "turn",
  mine: true,
  active: true,
  round: 1,
  current: "roman",
  title: "Your turn: Roman",
  hero: { id: "roman", name: "Roman", portrait: "/p.jpg", hp: 7, max_hp: 9, ac: 12, marks: [] },
  economy: { action: "ready", bonus: "ready", moves: 4, speed: 6, slots: [] },
  attacks: [],
  slots: [],
  dash: null,
  endTurn: { seat: 1 },
  ...extra,
});
const theirs = () => ({ ...mine(), mode: "wait", mine: false, active: false, economy: null, endTurn: null });

let bar;
let ended;
let panel;

beforeEach(() => {
  installDom();
  bar = el();
  ended = [];
  const tip = { show: () => {}, hide: () => {} };
  panel = makePanel({ root: bar, choice: makeAttackChoice(), tip, onEndTurn: (seat) => ended.push(seat) });
});

const endButton = () => bar.querySelector(".end");

test("a new state between mouse down and up keeps the same End turn button", () => {
  panel.render(mine());
  const pressed = endButton();
  panel.render(mine({ title: "Your turn: Roman (2)" }));
  assert.equal(endButton(), pressed);
  pressed.click();
  assert.deepEqual(ended, [1]);
});

// play-3 h08: a second End turn press showed a red toast "It is Gorp's turn."; the panel asks once a turn.
test("a second End turn press in the same turn asks nothing", () => {
  panel.render(mine());
  endButton().click();
  endButton().click();
  assert.deepEqual(ended, [1]);
  panel.render(mine({ round: 2 }));
  endButton().click();
  assert.deepEqual(ended, [1, 1]);
});

// difficulty two-screen critic: after New game, End turn for the same hero in round 1 sent nothing.
test("after the fight ends or another's turn, the same hero in the same round can end the turn again", () => {
  panel.render(mine());
  endButton().click();
  panel.render(null);
  panel.render(mine());
  endButton().click();
  panel.render(theirs());
  panel.render(mine());
  endButton().click();
  assert.deepEqual(ended, [1, 1, 1]);
});

test("a failed or rejected End turn unlocks the button while blocking concurrent duplicate clicks", async () => {
  let resolveFirst;
  let calls = 0;
  const asyncBar = el();
  const tip = { show: () => {}, hide: () => {} };
  const asyncPanel = makePanel({
    root: asyncBar,
    choice: makeAttackChoice(),
    tip,
    onEndTurn: () => {
      calls += 1;
      if (calls === 1) return new Promise((r) => (resolveFirst = r));
      if (calls === 2) return Promise.reject(new Error("offline"));
      return Promise.resolve(true);
    },
  });
  asyncPanel.render(mine());
  const btn = asyncBar.querySelector(".end");
  btn.click();
  btn.click(); // concurrent duplicate click while in flight
  assert.equal(calls, 1);
  resolveFirst(false);
  await new Promise((r) => setTimeout(r, 0));
  btn.click(); // unlocked after false
  assert.equal(calls, 2);
  await new Promise((r) => setTimeout(r, 0));
  btn.click(); // unlocked after rejection
  assert.equal(calls, 3);
  await new Promise((r) => setTimeout(r, 0));
  btn.click(); // stays locked after ok
  assert.equal(calls, 3);
});
