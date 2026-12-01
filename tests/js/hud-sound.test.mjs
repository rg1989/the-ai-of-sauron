// The corner sound button follows the voice's mute, whoever changes it (menus fix: Settings > Sound > Off left the
// button reading "Sound is on", and its next click turned the sound back on).
import { test, beforeEach, afterEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makeHud } from "../../web/js/ui/hud.js";

function fakeVoice(muted) {
  const heard = new Set();
  let on = muted;
  return {
    muted: () => on,
    setMuted(next) {
      on = next;
      for (const fn of heard) fn(next);
    },
    onMuted(fn) {
      heard.add(fn);
      return () => heard.delete(fn);
    },
    unlock() {},
  };
}

const saved = {};

beforeEach(() => {
  installDom();
  for (const name of ["setInterval", "addEventListener", "removeEventListener"])
    saved[name] = globalThis[name];
  globalThis.setInterval = () => 0;
  globalThis.addEventListener = () => {};
  globalThis.removeEventListener = () => {};
});

afterEach(() => {
  for (const [name, fn] of Object.entries(saved)) globalThis[name] = fn;
});

function hudWith(voice) {
  const mute = el("button");
  const thinking = el();
  thinking.append(el("span", "words"));
  makeHud({ zone: el(), thinking, mute, gate: el(), fault: el(), voice });
  return mute;
}

test("the settings' Sound Off repaints the corner button", () => {
  const voice = fakeVoice(false);
  const mute = hudWith(voice);
  assert.equal(mute.dataset.tip, "Sound is on");
  voice.setMuted(true);
  assert.equal(mute.dataset.tip, "Sound is off");
  assert.ok(mute.classList.contains("muted"));
});

test("after the settings mute it, a click on the corner button turns the sound on", () => {
  const voice = fakeVoice(false);
  const mute = hudWith(voice);
  voice.setMuted(true);
  mute.click();
  assert.equal(voice.muted(), false);
  assert.equal(mute.dataset.tip, "Sound is on");
  assert.equal(mute.classList.contains("muted"), false);
});
