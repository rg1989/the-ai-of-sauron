// A hint that a level waits (the final play of The Invitation: level 3 came only after each player had made the
// level-2 choices, with nothing on the screen saying so). The sheet's `waiting` (game/rules/levels.py) shows on the
// hero's sheet (sheet-lists.js waitingPart) and as a calm note on the screen of the player who plays the hero, once
// for each text (web/js/ui/heroes/level-wait.js).
import { test } from "node:test";
import assert from "node:assert/strict";
import { installDom } from "./fake-dom.mjs";
import { makeLevelWait } from "../../web/js/ui/heroes/level-wait.js";
import { waitingPart } from "../../web/js/ui/heroes/sheet-lists.js";

const WAITS = "Level 3 is waiting: make your level 2 choices first";
const state = (nina, krug = null) => ({
  figures: [
    { id: "nina", sheet: { waiting: nina } },
    { id: "krug", sheet: { waiting: krug } },
    { id: "henrik" },
  ],
});

test("my hero's waiting level is told once, calmly", () => {
  const told = [];
  const wait = makeLevelWait(
    (text) => told.push(text),
    (id) => id === "nina",
  );
  wait.render(state(null));
  assert.deepEqual(told, []);
  wait.render(state(WAITS));
  wait.render(state(WAITS));
  assert.deepEqual(told, [WAITS]);
});

test("another player's hero is not told on my screen", () => {
  const told = [];
  const wait = makeLevelWait(
    (text) => told.push(text),
    (id) => id === "nina",
  );
  wait.render(state(null, WAITS));
  assert.deepEqual(told, []);
});

test("a level that waits again after it came is told again", () => {
  const told = [];
  const wait = makeLevelWait(
    (text) => told.push(text),
    () => true,
  );
  wait.render(state(WAITS));
  wait.render(state(null));
  wait.render(state("Level 4 is waiting: make your level 3 choices first"));
  assert.equal(told.length, 2);
});

test("the sheet says so at its top; nothing when no level waits", () => {
  installDom();
  assert.equal(waitingPart({ waiting: null }), null);
  const part = waitingPart({ waiting: WAITS });
  assert.equal(part.textContent, WAITS);
  assert.equal(part.attributes.role, "note");
});
