// The page's ambience (web/js/play/page-music.js): the ambience layer is added beside the zone music; the voice's
// mute (Sound off), the first click and the menus reach it; its level is its own (music.ambience, Settings >
// Sound) and kept in this browser. Fakes only: no sound, no network, no audio context.
import { test } from "node:test";
import assert from "node:assert/strict";
import { addZoneMusic } from "../../web/js/play/page-music.js";
import { AMBIENCE_LEVEL } from "../../web/js/play/music-levels.js";

function fakeTitle() {
  let volume = 0.18;
  return {
    want() {},
    unlock() {},
    setSoundOn() {},
    volume: () => volume,
    setVolume: (value) => (volume = value),
    state: () => ({ wanted: false, soundOn: true, never: false, paused: true }),
  };
}

function rig() {
  const muted = [];
  const voice = { playLine: async () => null, onMuted: (fn) => muted.push(fn) };
  const makeAudio = () => ({
    volume: 0,
    paused: true,
    play: async () => {},
    pause() {},
    addEventListener() {},
  });
  const music = addZoneMusic(fakeTitle(), null, {
    voice,
    states: { onShown() {} },
    getJson: async () => null,
    makeAudio,
    watchCard() {},
    audioContext: null,
  });
  return { music, mute: (on) => muted.forEach((fn) => fn(on)) };
}

test("the ambience has its own level, at AMBIENCE_LEVEL at first", () => {
  const { music } = rig();
  assert.equal(music.ambience.volume(), AMBIENCE_LEVEL);
  music.ambience.setVolume(0.3);
  assert.equal(music.ambience.volume(), 0.3);
  assert.equal(music.state().zone.ambience.level, 0.3);
  music.setVolume(0.5); // the music's slider leaves the ambience alone
  assert.equal(music.ambience.volume(), 0.3);
});

test("the menus hush it and Sound off silences it, as the music", () => {
  const { music, mute } = rig();
  assert.equal(music.state().zone.ambience.outdoor.hushed, true);
  music.want(false); // in play
  assert.equal(music.state().zone.ambience.outdoor.hushed, false);
  mute(true);
  assert.equal(music.state().zone.ambience.outdoor.soundOn, false);
  assert.equal(music.state().zone.ambience.muffle.graph, false);
});
