// Settings > Sound (web/js/ui/settings/sound.js, docs/SPEC.md 5b): the voices' volume, the speech speed (1x, 1.25x,
// 1.5x, 2x) and sound on or off, for this browser. Each change goes to the page's voice player at once and is kept
// in localStorage; a new page (a reload) reads them back.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";

import { makeVoice } from "../../web/js/play/audio.js";
import { pageSfx } from "../../web/js/play/sfx.js";
import { installDom } from "./fake-dom.mjs";
import { buttonNamed, fakeStorage, fakeVoice, panel, paneOn, useStorage } from "./settings-fakes.mjs";

let storage;
beforeEach(() => {
  installDom();
  storage = useStorage(fakeStorage());
});

function soundTab(voice) {
  const made = panel({ voice });
  made.settings.open("sound");
  const pane = paneOn(made.root);
  const slider = pane.querySelector(".volume-input");
  const slide = (value) => {
    slider.value = String(value);
    slider.dispatch("input");
  };
  return { ...made, pane, slider, slide };
}

const realVoice = () =>
  makeVoice(
    { src: "", muted: false, play: async () => {}, pause() {} },
    { muted: false, speed: 1 },
    { makeContext: () => null },
  );

test("the slider sets the voices' volume on the player", () => {
  const voice = fakeVoice();
  const { slide, pane } = soundTab(voice);
  slide(40);
  assert.deepEqual(voice.calls, [["volume", 0.4]]);
  assert.match(pane.textContent, /40%/);
});

test("a speed button sets the speech speed; the chosen one is marked", () => {
  const voice = fakeVoice();
  const { pane } = soundTab(voice);
  assert.deepEqual(
    pane.querySelectorAll(".speed").map((b) => b.textContent),
    ["1x", "1.25x", "1.5x", "2x"],
  );
  buttonNamed(pane, "1.5x").click();
  assert.deepEqual(voice.calls, [["speed", 1.5]]);
  assert.ok(buttonNamed(pane, "1.5x").classList.contains("chosen"));
  assert.ok(!buttonNamed(pane, "1x").classList.contains("chosen"));
});

test("sound on and off is the mute button's flag; turning it on wakes the sound", () => {
  const voice = fakeVoice();
  const { pane } = soundTab(voice);
  buttonNamed(pane, "Off").click();
  buttonNamed(pane, "On").click();
  assert.deepEqual(voice.calls, [["muted", true], ["muted", false], ["unlock"]]);
});

test("the tab shows the player's values when it opens", () => {
  const voice = fakeVoice({ muted: true, volume: 0.25, speed: 2 });
  const { slider, pane } = soundTab(voice);
  assert.equal(slider.value, "25");
  assert.ok(buttonNamed(pane, "2x").classList.contains("chosen"));
  assert.ok(buttonNamed(pane, "Off").classList.contains("chosen"));
});

test("the choices are kept in localStorage and a reload reads them back", () => {
  const { slide, pane } = soundTab(realVoice());
  slide(30);
  buttonNamed(pane, "1.25x").click();
  buttonNamed(pane, "Off").click();
  assert.equal(storage.getItem("voice-volume"), "0.3");
  assert.equal(storage.getItem("voice-speed"), "1.25");
  assert.equal(storage.getItem("muted"), "true");
  installDom();
  const flags = { muted: storage.getItem("muted") === "true", speed: 1 }; // play/timing.js soundFlags
  const again = soundTab(
    makeVoice({ src: "", muted: false, play: async () => {}, pause() {} }, flags, {
      makeContext: () => null,
    }),
  );
  assert.equal(again.slider.value, "30");
  assert.ok(buttonNamed(again.pane, "1.25x").classList.contains("chosen"));
  assert.ok(buttonNamed(again.pane, "Off").classList.contains("chosen"));
});

test("the effects slider sets the volume of the interface sounds", () => {
  const { pane } = soundTab(fakeVoice());
  const slider = pane.querySelector(".sfx-input");
  slider.value = "30";
  slider.dispatch("input");
  assert.equal(pageSfx.volume(), 0.3);
  assert.match(pane.textContent, /30%/);
});
