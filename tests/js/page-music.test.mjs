// The page's music (web/js/play/page-music.js): the zone music added to the title music's object, so the backdrop,
// Settings > Sound and the probe reach both. Fakes only: no sound, no network.
import { test } from "node:test";
import assert from "node:assert/strict";
import { addZoneMusic } from "../../web/js/play/page-music.js";

function fakeTitle() {
  const said = [];
  let volume = 0.18;
  return {
    said,
    want: (on) => said.push(["want", on]),
    unlock: () => said.push(["unlock"]),
    setSoundOn: (on) => said.push(["sound", on]),
    volume: () => volume,
    setVolume: (value) => (volume = value),
    state: () => ({ wanted: false, soundOn: true, never: false, paused: true }),
  };
}

function rig() {
  const title = fakeTitle();
  const muted = [];
  const voice = { playLine: async () => null, onMuted: (fn) => muted.push(fn) };
  const states = { onShown() {} };
  const made = [];
  const makeAudio = () => {
    const audio = {
      volume: 0,
      paused: true,
      play: async () => (audio.paused = false),
      pause() {},
      addEventListener() {},
    };
    made.push(audio);
    return audio;
  };
  const music = addZoneMusic(title, null, {
    voice,
    states,
    getJson: async () => null,
    makeAudio,
    watchCard() {},
  });
  return { title, music, mute: (on) => muted.forEach((fn) => fn(on)) };
}

test("the same object: the backdrop's want reaches the title music, and the zone music is hushed on the menus", () => {
  const { title, music } = rig();
  assert.equal(music, title);
  music.want(true);
  assert.deepEqual(title.said.at(-1), ["want", true]);
  assert.equal(music.state().zone.hushed, true);
  music.want(false); // play
  assert.equal(music.state().zone.hushed, false);
});

test("the voice's mute reaches both; the volume and the first click too", () => {
  const { title, music, mute } = rig();
  mute(true);
  assert.deepEqual(title.said.at(-1), ["sound", false]);
  assert.equal(music.state().zone.soundOn, false);
  music.setVolume(0.4);
  assert.equal(music.volume(), 0.4);
  music.unlock();
  assert.deepEqual(title.said.at(-1), ["unlock"]);
});
