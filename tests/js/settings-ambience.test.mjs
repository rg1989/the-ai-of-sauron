// Settings > Sound, the ambience (web/js/ui/settings/sound.js): an "Ambience volume" slider right after the music's,
// for this browser, when the page's music has an ambience layer (play/page-music.js); it sets the ambience's level at
// once and shows its own value each time the tab opens.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";

import { installDom } from "./fake-dom.mjs";
import { fakeStorage, panel, paneOn, useStorage } from "./settings-fakes.mjs";

beforeEach(() => {
  installDom();
  useStorage(fakeStorage());
});

function level(start) {
  const calls = [];
  let value = start;
  return { calls, volume: () => value, setVolume: (next) => calls.push((value = next)) };
}

function soundTab(music) {
  const made = panel({ music });
  made.settings.open("sound");
  return paneOn(made.root);
}

test("the Ambience volume slider stands right after the music's and moves the ambience at once", () => {
  const ambience = level(0.1);
  const pane = soundTab({ ...level(0.18), ambience });
  const labels = pane.querySelectorAll(".set-label").map((l) => l.textContent);
  assert.deepEqual(labels.slice(0, 3), ["Voices volume", "Music volume", "Ambience volume"]);
  const slider = pane.querySelector(".ambience-input");
  assert.equal(slider.value, "10");
  slider.value = "25";
  slider.dispatch("input");
  assert.deepEqual(ambience.calls, [0.25]);
});

test("a page whose music has no ambience shows no ambience slider", () => {
  const pane = soundTab(level(0.18));
  assert.equal(pane.querySelector(".ambience-input"), null);
});
