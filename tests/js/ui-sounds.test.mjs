// Which interface sound an element makes (web/js/ui/ui-sounds.js): a button clicks by itself, data-sfx names
// another sound or "none", a disabled button is silent, and a menu entry ticks as the pointer comes over it.
import assert from "node:assert/strict";
import test from "node:test";

import { soundOf, wireUiSounds } from "../../web/js/ui/ui-sounds.js";

const button = (extra = {}) => ({ dataset: {}, disabled: false, ...extra });

test("a button clicks; data-sfx names another sound, or none", () => {
  assert.equal(soundOf(button()), "click");
  assert.equal(soundOf(button({ dataset: { sfx: "begin" } })), "begin");
  assert.equal(soundOf(button({ dataset: { sfx: "none" } })), null);
});

test("nothing clickable, or a disabled button, makes no sound", () => {
  assert.equal(soundOf(null), null);
  assert.equal(soundOf(button({ disabled: true })), null);
  assert.equal(soundOf(button({ ariaDisabled: "true" })), null);
});

function page() {
  const heard = {};
  const played = [];
  const target = { addEventListener: (type, fn) => (heard[type] ||= []).push(fn) };
  const sfx = { play: (name) => played.push(name), unlock: () => played.push("unlock") };
  wireUiSounds({ target, sfx });
  const send = (type, event) => heard[type].forEach((fn) => fn(event));
  return { send, played };
}

test("the first press unlocks the sound; a click on a button plays its sound", () => {
  const { send, played } = page();
  send("pointerdown", {});
  send("click", { target: { closest: () => button({ dataset: { sfx: "confirm" } }) } });
  send("click", { target: { closest: () => null } });
  assert.deepEqual(played, ["unlock", "confirm"]);
});

test("a menu entry ticks when the pointer comes over it, not while it moves inside it", () => {
  const { send, played } = page();
  const entry = { disabled: false, contains: (node) => node === "inside" };
  send("pointerover", { target: { closest: () => entry }, relatedTarget: "outside" });
  send("pointerover", { target: { closest: () => entry }, relatedTarget: "inside" });
  send("pointerover", { target: { closest: () => null }, relatedTarget: null });
  assert.deepEqual(played, ["hover"]);
});
