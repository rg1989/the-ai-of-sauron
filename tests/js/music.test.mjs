// The title music (web/js/play/music.js, docs/SPEC.md 5b): the old game's theme on the menu screens, looped, from the
// first click or key; it fades out when the game begins and comes back on the title. Its volume is this browser's
// ("music-volume", 0.18 at first). Sound off silences it; a page opened with ?mute=1 never plays it. A theme that
// does not load is a fault the page shows.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";

import { TITLE_MUSIC, makeMusic, neverFrom } from "../../web/js/play/music.js";
import { el } from "./fake-dom.mjs";
import { fakeStorage, useStorage } from "./settings-fakes.mjs";

let storage;
beforeEach(() => {
  storage = useStorage(fakeStorage());
});

// An <audio> element: play() is refused until the page was clicked (blocked), as a browser does.
function fakeAudio({ blocked = false } = {}) {
  const audio = el("audio");
  audio.paused = true;
  audio.volume = 1;
  audio.plays = 0;
  audio.blocked = blocked;
  audio.play = () => {
    audio.plays += 1;
    if (audio.blocked) return Promise.reject(new Error("NotAllowedError"));
    audio.paused = false;
    return Promise.resolve();
  };
  audio.pause = () => {
    audio.paused = true;
  };
  return audio;
}

// A timer the test turns by hand: run() calls every waiting step once per call.
function fakeTimers() {
  const live = new Set();
  return {
    every(fn) {
      const entry = { fn };
      live.add(entry);
      return () => live.delete(entry);
    },
    run(times = 100) {
      for (let i = 0; i < times; i++) for (const entry of [...live]) entry.fn();
    },
    live: () => live.size,
  };
}

const flush = () => new Promise((resolve) => setImmediate(resolve));

function music(options = {}) {
  const audio = options.audio || fakeAudio();
  const timers = fakeTimers();
  const faults = [];
  const made = makeMusic(audio, {
    never: false,
    soundOn: true,
    onFault: (text) => faults.push(text),
    every: timers.every,
    ...options,
  });
  return { audio, timers, faults, music: made };
}

test("the element is ready with the theme, looped, and silent until a menu screen wants it", () => {
  const { audio } = music();
  assert.equal(audio.src, TITLE_MUSIC);
  assert.equal(TITLE_MUSIC, "/music/title/title-theme.mp3");
  assert.equal(audio.loop, true);
  assert.equal(audio.paused, true);
  assert.equal(audio.plays, 0);
});

test("a menu screen plays it and it rises to the volume, 0.18 at first", async () => {
  const { audio, timers, music: m } = music();
  m.want(true);
  await flush();
  assert.equal(audio.paused, false);
  timers.run();
  assert.equal(audio.volume, 0.18);
});

test("before the first click the browser refuses; the first click or key starts it", async () => {
  const audio = fakeAudio({ blocked: true });
  const { timers, music: m } = music({ audio });
  m.want(true);
  await flush();
  assert.equal(audio.paused, true);
  audio.blocked = false;
  m.unlock();
  await flush();
  timers.run();
  assert.equal(audio.paused, false);
  assert.equal(audio.volume, 0.18);
});

test("the game begins: it fades out and stops; the title brings it back", async () => {
  const { audio, timers, music: m } = music();
  m.want(true);
  await flush();
  timers.run();
  m.want(false);
  timers.run(2);
  assert.equal(audio.paused, false, "it fades, it does not stop at once");
  assert.ok(audio.volume < 0.18 && audio.volume > 0);
  timers.run();
  assert.equal(audio.paused, true);
  assert.equal(audio.volume, 0);
  m.want(true);
  await flush();
  timers.run();
  assert.equal(audio.paused, false);
  assert.equal(audio.volume, 0.18);
});

test("a page opened with ?mute=1 never plays it, not even after a click or Sound on", async () => {
  assert.equal(neverFrom("?mute=1&speed=6"), true);
  assert.equal(neverFrom("?speed=6"), false);
  assert.equal(neverFrom(""), false);
  const { audio, music: m } = music({ never: true });
  m.want(true);
  m.unlock();
  m.setSoundOn(true);
  await flush();
  assert.equal(audio.plays, 0);
  assert.equal(audio.paused, true);
  assert.equal(m.state().never, true);
});

test("sound off silences it at once; sound on plays it again on a menu screen", async () => {
  const { audio, timers, music: m } = music();
  m.want(true);
  await flush();
  timers.run();
  m.setSoundOn(false);
  assert.equal(audio.paused, true);
  m.setSoundOn(true);
  await flush();
  timers.run();
  assert.equal(audio.paused, false);
  assert.equal(audio.volume, 0.18);
});

test("a page whose sound is off does not start it", async () => {
  const { audio, music: m } = music({ soundOn: false });
  m.want(true);
  await flush();
  assert.equal(audio.plays, 0);
});

test("the volume is this browser's: kept, read back by the next page, and heard at once", async () => {
  const { audio, timers, music: m } = music();
  m.want(true);
  await flush();
  timers.run();
  m.setVolume(0.5);
  assert.equal(audio.volume, 0.5);
  assert.equal(storage.getItem("music-volume"), "0.5");
  assert.equal(music().music.volume(), 0.5);
  m.setVolume(7);
  assert.equal(m.volume(), 0.5, "a value out of 0..1 is not taken");
});

test("a stored volume that is not a number gives the default", () => {
  storage.setItem("music-volume", "loud");
  assert.equal(music().music.volume(), 0.18);
});

test("a theme that does not load is a fault the page shows", () => {
  const { audio, faults } = music();
  audio.dispatch("error");
  assert.equal(faults.length, 1);
  assert.match(faults[0], /title music did not load/);
  assert.match(faults[0], /title-theme\.mp3/);
});
