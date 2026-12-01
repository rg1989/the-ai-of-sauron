// The key map of this browser (web/js/core/keymap.js, docs/SPEC.md 5b "Keys"): every action with its key, the
// defaults, a change with the swap, back to the defaults, kept in localStorage "keys", a broken stored value
// falling back, and Esc and Enter fixed.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";

import {
  ACTIONS,
  actionOf,
  current,
  defaults,
  keyName,
  keyOf,
  onKeysChange,
  rebind,
  reset,
} from "../../web/js/core/keymap.js";
import { fakeStorage, keyEvent, useStorage } from "./settings-fakes.mjs";

let storage;
beforeEach(() => {
  storage = useStorage(fakeStorage());
});

test("the defaults: W A S D move the map, Q E turn it, N skips, V talks, end my turn has no key, Z sneaks, C, I and K open the sheet, the inventory and the spellbook", () => {
  assert.deepEqual(defaults(), {
    panUp: "w",
    panLeft: "a",
    panDown: "s",
    panRight: "d",
    turnLeft: "q",
    turnRight: "e",
    skip: "n",
    talk: "v",
    endTurn: null,
    sneak: "z",
    sheet: "c",
    inventory: "i",
    spellbook: "k",
  });
  assert.deepEqual(
    ACTIONS.map((a) => a.id),
    Object.keys(defaults()),
  );
  for (const action of ACTIONS) assert.ok(action.label, `${action.id} has a label`);
});

test("a key event names its action; with a modifier it is the browser's", () => {
  assert.equal(actionOf(keyEvent("w")), "panUp");
  assert.equal(actionOf(keyEvent("W")), "panUp");
  assert.equal(actionOf(keyEvent("n")), "skip");
  assert.equal(actionOf(keyEvent("x")), null);
  assert.equal(actionOf(keyEvent("w", { metaKey: true })), null);
  assert.equal(actionOf(keyEvent("v", { ctrlKey: true })), null);
});

test("another keyboard layout: the key's place on the keyboard counts when its letter is not bound", () => {
  assert.equal(actionOf(keyEvent("ש", { code: "KeyA" })), "panLeft");
});

test("rebind moves an action to a new key and keeps it in localStorage", () => {
  assert.equal(rebind("skip", "j"), true);
  assert.equal(keyOf("skip"), "j");
  assert.equal(actionOf(keyEvent("j")), "skip");
  assert.equal(actionOf(keyEvent("n")), null);
  assert.equal(JSON.parse(storage.getItem("keys")).skip, "j");
});

test("two actions on one key swap", () => {
  rebind("skip", "w");
  assert.equal(keyOf("skip"), "w");
  assert.equal(keyOf("panUp"), "n");
  assert.equal(actionOf(keyEvent("w")), "skip");
  assert.equal(actionOf(keyEvent("n")), "panUp");
});

test("an action with no key takes one; the action that had it is left with none", () => {
  rebind("endTurn", "v");
  assert.equal(keyOf("endTurn"), "v");
  assert.equal(keyOf("talk"), null);
  assert.equal(actionOf(keyEvent("v")), "endTurn");
});

test("Esc and Enter are fixed, and a modifier alone is no key", () => {
  for (const key of ["Escape", "Enter", "Shift", "Control", "Alt", "Meta", "Tab"]) {
    assert.equal(rebind("skip", key.toLowerCase()), false, key);
  }
  assert.equal(keyOf("skip"), "n");
  assert.equal(rebind("nothing", "k"), false);
});

test("back to the defaults", () => {
  rebind("skip", "k");
  rebind("panUp", "arrowup");
  reset();
  assert.deepEqual(current(), defaults());
  assert.equal(keyOf("skip"), "n");
});

test("a reload reads the stored keys back", () => {
  storage.setItem("keys", JSON.stringify({ ...defaults(), talk: "t" }));
  assert.equal(keyOf("talk"), "t");
  assert.equal(actionOf(keyEvent("t")), "talk");
});

test("a broken stored value falls back to the defaults", () => {
  for (const broken of ["{not json", "null", "[1,2]", '"w"', JSON.stringify({ skip: "w" })]) {
    storage.setItem("keys", broken);
    assert.deepEqual(current(), defaults(), broken);
  }
  storage.setItem("keys", JSON.stringify({ skip: 5, talk: "escape", panUp: "x" }));
  assert.equal(keyOf("skip"), "n");
  assert.equal(keyOf("talk"), "v");
  assert.equal(keyOf("panUp"), "x");
});

test("a page without storage keeps the defaults and does not throw", () => {
  useStorage({
    getItem() {
      throw new Error("blocked");
    },
    setItem() {
      throw new Error("blocked");
    },
  });
  assert.deepEqual(current(), defaults());
  assert.doesNotThrow(() => rebind("skip", "k"));
});

test("a change is heard, and the listener can stop listening", () => {
  const heard = [];
  const off = onKeysChange((keys) => heard.push(keys.skip));
  rebind("skip", "k");
  reset();
  off();
  rebind("skip", "j");
  assert.deepEqual(heard, ["k", "n"]);
});

test("key names on screen", () => {
  assert.equal(keyName("w"), "W");
  assert.equal(keyName(" "), "Space");
  assert.equal(keyName("arrowup"), "Up arrow");
  assert.equal(keyName(null), "None");
  assert.equal(keyName(","), ",");
});
