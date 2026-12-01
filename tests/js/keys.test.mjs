// The play keys: N skips the line being spoken, V held talks. Neither steals a letter that is being typed.
import { test } from "node:test";
import assert from "node:assert/strict";
import { keyAction } from "../../web/js/play/keys.js";
import { rebind, reset } from "../../web/js/core/keymap.js";
import { fakeStorage, useStorage } from "./settings-fakes.mjs";

const key = (k, extra = {}) => ({
  key: k,
  repeat: false,
  ctrlKey: false,
  metaKey: false,
  altKey: false,
  ...extra,
});

test("N skips when not typing", () => {
  assert.equal(keyAction(key("n"), { typing: false, boxEmpty: true }), "skip");
  assert.equal(keyAction(key("N"), { typing: false, boxEmpty: false }), "skip");
});

test("N in the text box skips only while the box is empty and a line is speaking", () => {
  assert.equal(keyAction(key("n"), { typing: true, boxEmpty: true, speaking: true }), "skip");
  assert.equal(keyAction(key("n"), { typing: true, boxEmpty: false, speaking: true }), null);
  // an empty box and nothing speaking: "N" is the first letter of what I type ("Nina, ...")
  assert.equal(keyAction(key("n"), { typing: true, boxEmpty: true, speaking: false }), null);
});

test("V talks only when not typing, and not on key repeat", () => {
  assert.equal(keyAction(key("v"), { typing: false, boxEmpty: true }), "talk");
  assert.equal(keyAction(key("v"), { typing: true, boxEmpty: true }), null);
  assert.equal(keyAction(key("v", { repeat: true }), { typing: false, boxEmpty: true }), null);
});

test("with a modifier the key is the browser's", () => {
  assert.equal(keyAction(key("n", { metaKey: true }), { typing: false, boxEmpty: true }), null);
  assert.equal(keyAction(key("v", { ctrlKey: true }), { typing: false, boxEmpty: true }), null);
});

test("other keys do nothing", () => {
  assert.equal(keyAction(key("x"), { typing: false, boxEmpty: true }), null);
});

// ---- the key map (web/js/core/keymap.js, Settings > Keys): the play keys follow a rebind; End my turn

test("skip and talk follow a rebind", () => {
  useStorage(fakeStorage());
  rebind("skip", "k");
  rebind("talk", "t");
  assert.equal(keyAction(key("k"), { typing: false, boxEmpty: true }), "skip");
  assert.equal(keyAction(key("n"), { typing: false, boxEmpty: true }), null);
  assert.equal(keyAction(key("t"), { typing: false, boxEmpty: true }), "talk");
  assert.equal(keyAction(key("v"), { typing: false, boxEmpty: true }), null);
  reset();
});

test("End my turn has no key at first; once given one it fires, never while typing", () => {
  useStorage(fakeStorage());
  assert.equal(keyAction(key("x"), { typing: false, boxEmpty: true }), null);
  rebind("endTurn", "x");
  assert.equal(keyAction(key("x"), { typing: false, boxEmpty: true }), "endTurn");
  assert.equal(keyAction(key("x"), { typing: true, boxEmpty: true, speaking: true }), null);
  assert.equal(keyAction(key("x", { repeat: true }), { typing: false, boxEmpty: true }), null);
  reset();
});

test("Shift+N skips everything being told, N only the line", () => {
  assert.equal(keyAction(key("N", { shiftKey: true }), { typing: false, boxEmpty: true }), "skipAll");
  assert.equal(keyAction(key("n"), { typing: false, boxEmpty: true }), "skip");
});
