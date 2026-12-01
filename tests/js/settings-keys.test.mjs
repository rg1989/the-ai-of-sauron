// Settings > Keys (web/js/ui/settings/keys.js, docs/SPEC.md 5b): every action with its key; "Press a key..." takes
// the next key (Esc keeps the old one, Enter is fixed); two actions on one key swap; "Back to the defaults"; the
// mouse controls listed below. The game's own key handlers never hear the key that is being chosen.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";

import { keyOf } from "../../web/js/core/keymap.js";
import { installDom } from "./fake-dom.mjs";
import { buttonNamed, fakeStorage, keyEvent, panel, paneOn, useStorage } from "./settings-fakes.mjs";

beforeEach(() => {
  installDom();
  useStorage(fakeStorage());
});

function keysTab() {
  const made = panel();
  made.settings.open("keys");
  const pane = () => paneOn(made.root);
  const row = (label) =>
    pane()
      .querySelectorAll(".keyrow")
      .find((r) => r.textContent.startsWith(label));
  const keyButton = (label) => row(label).querySelector("button");
  const press = (key, extra) => made.target.fire("keydown", keyEvent(key, extra));
  return { ...made, pane, row, keyButton, press };
}

test("every action is listed with its key; End my turn has none", () => {
  const { pane, keyButton } = keysTab();
  assert.equal(pane().querySelectorAll(".keyrow").length, 13);
  assert.equal(keyButton("Move the map up").textContent, "W");
  assert.equal(keyButton("Turn the board left").textContent, "Q");
  assert.equal(keyButton("Skip the line").textContent, "N");
  assert.equal(keyButton("Hold to talk").textContent, "V");
  assert.equal(keyButton("Character sheet").textContent, "C");
  assert.equal(keyButton("Inventory").textContent, "I");
  assert.equal(keyButton("Spellbook").textContent, "K");
  assert.equal(keyButton("End my turn").textContent, "None");
});

test("Press a key... takes the next key, and the game does not hear it", () => {
  const { keyButton, press } = keysTab();
  keyButton("End my turn").click();
  assert.equal(keyButton("End my turn").textContent, "Press a key...");
  const event = press("x");
  assert.equal(event.stopped, true);
  assert.equal(event.prevented, true);
  assert.equal(keyOf("endTurn"), "x");
  assert.equal(keyButton("End my turn").textContent, "X");
});

test("two actions on one key swap, and the tab says so", () => {
  const { keyButton, press, pane } = keysTab();
  keyButton("Skip the line").click();
  press("w");
  assert.equal(keyButton("Skip the line").textContent, "W");
  assert.equal(keyButton("Move the map up").textContent, "N");
  assert.match(pane().textContent, /Move the map up is now on N/);
});

test("Esc keeps the old key and leaves the panel open; Enter is fixed", () => {
  const { keyButton, press, settings, pane } = keysTab();
  keyButton("Hold to talk").click();
  press("Enter");
  assert.match(pane().textContent, /Enter cannot be changed/);
  assert.equal(keyButton("Hold to talk").textContent, "Press a key...");
  press("Escape");
  assert.equal(settings.isOpen(), true);
  assert.equal(keyButton("Hold to talk").textContent, "V");
  assert.equal(keyOf("talk"), "v");
});

test("a key with Ctrl or Cmd is the browser's: the tab keeps listening", () => {
  const { keyButton, press } = keysTab();
  keyButton("Hold to talk").click();
  press("r", { metaKey: true });
  assert.equal(keyOf("talk"), "v");
  assert.equal(keyButton("Hold to talk").textContent, "Press a key...");
});

test("Back to the defaults", () => {
  const { keyButton, press, pane } = keysTab();
  keyButton("Skip the line").click();
  press("k");
  buttonNamed(pane(), "Back to the defaults").click();
  assert.equal(keyOf("skip"), "n");
  assert.equal(keyButton("Skip the line").textContent, "N");
});

test("closing the panel stops listening: the next key is the game's again", () => {
  const { keyButton, press, settings } = keysTab();
  keyButton("Skip the line").click();
  settings.close();
  const event = press("k");
  assert.equal(event.stopped, false);
  assert.equal(keyOf("skip"), "n");
});

test("the mouse controls are listed under the keys", () => {
  const { pane } = keysTab();
  const mouse = pane().querySelector(".mouse").textContent;
  for (const word of [/drag/i, /right/i, /wheel/i, /click/i]) assert.match(mouse, word);
  assert.match(pane().textContent, /Esc/);
});
