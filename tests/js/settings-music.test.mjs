// Settings > Sound, the music (web/js/ui/settings/sound.js, docs/SPEC.md 5b): a "Music volume" slider beside the
// voices' volume, for this browser; it sets the title music's volume at once and shows the music's own value each
// time the tab opens.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";

import { installDom } from "./fake-dom.mjs";
import { fakeStorage, panel, paneOn, useStorage } from "./settings-fakes.mjs";

beforeEach(() => {
  installDom();
  useStorage(fakeStorage());
});

function fakeMusic(level = 0.18) {
  const calls = [];
  return {
    calls,
    volume: () => level,
    setVolume(value) {
      level = value;
      calls.push(["volume", value]);
    },
  };
}

function soundTab(music) {
  const made = panel({ music });
  made.settings.open("sound");
  return { ...made, pane: paneOn(made.root) };
}

test("the Music volume slider stands right after the voices' volume and shows the music's value", () => {
  const { pane } = soundTab(fakeMusic());
  const labels = pane.querySelectorAll(".set-label").map((l) => l.textContent);
  assert.deepEqual(labels.slice(0, 2), ["Voices volume", "Music volume"]);
  const slider = pane.querySelector(".music-input");
  assert.equal(slider.value, "18");
  assert.match(pane.textContent, /18%/);
  assert.equal(slider.attributes["aria-label"], "Music volume");
});

test("moving it sets the music's volume at once", () => {
  const music = fakeMusic();
  const { pane } = soundTab(music);
  const slider = pane.querySelector(".music-input");
  slider.value = "40";
  slider.dispatch("input");
  assert.deepEqual(music.calls, [["volume", 0.4]]);
  assert.match(pane.textContent, /40%/);
});

test("the tab says it is about the voices and the music", () => {
  const { pane } = soundTab(fakeMusic());
  assert.match(pane.textContent, /voices and the music/);
});
