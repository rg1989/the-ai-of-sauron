// The voice player's sound settings (web/js/play/audio.js, Settings > Sound): the voices' volume and the speech
// speed, kept in localStorage and read back by a new page; mute keeps its own flag. A faster voice plays on the
// <audio> element with its pitch kept (no squeaky voices); at 1x the Web Audio clock plays the clips as before.
import { test, beforeEach, mock } from "node:test";
import assert from "node:assert/strict";

import { makeVoice } from "../../web/js/play/audio.js";
import { fakeStorage, flush, useStorage } from "./settings-fakes.mjs";

let storage;
beforeEach(() => {
  storage = useStorage(fakeStorage());
});

function fakeAudio() {
  return {
    src: "",
    muted: false,
    volume: 1,
    playbackRate: 1,
    duration: NaN,
    play: async () => {},
    pause() {},
  };
}

function fakeContext() {
  const gain = { gain: { value: 1 }, connect() {} };
  const started = [];
  return {
    gain,
    started,
    state: "running",
    currentTime: 0,
    destination: {},
    createGain: () => gain,
    decodeAudioData: async () => ({ duration: 1 }),
    createBufferSource: () => ({ connect() {}, start: (at) => started.push(at), stop() {} }),
  };
}

const line = {
  seq: 1,
  kind: "line",
  by: "nib",
  text: "Unhand that crust!",
  ms: 2000,
  audio: "/audio/g/1.wav",
};
const flags = { muted: false, speed: 1 };

test("the volume goes to the voice now and is kept", () => {
  const audio = fakeAudio();
  const ctx = fakeContext();
  const voice = makeVoice(audio, flags, { makeContext: () => ctx });
  voice.unlock();
  voice.setVolume(0.4);
  assert.equal(voice.volume(), 0.4);
  assert.equal(ctx.gain.gain.value, 0.4);
  assert.equal(audio.volume, 0.4);
  assert.equal(storage.getItem("voice-volume"), "0.4");
});

test("mute silences the voice and sound on brings back the chosen volume", () => {
  const ctx = fakeContext();
  const voice = makeVoice(fakeAudio(), flags, { makeContext: () => ctx });
  voice.setVolume(0.6);
  voice.unlock();
  assert.equal(ctx.gain.gain.value, 0.6);
  voice.setMuted(true);
  assert.equal(ctx.gain.gain.value, 0);
  assert.equal(storage.getItem("muted"), "true");
  voice.setMuted(false);
  assert.equal(ctx.gain.gain.value, 0.6);
});

test("a change of mute is heard (the mute button repaints)", () => {
  const voice = makeVoice(fakeAudio(), flags, { makeContext: () => null });
  const heard = [];
  const off = voice.onMuted((on) => heard.push(on));
  voice.setMuted(true);
  off();
  voice.setMuted(false);
  assert.deepEqual(heard, [true]);
});

test("the speech speed is kept and a new page reads volume and speed back", () => {
  const first = makeVoice(fakeAudio(), flags, { makeContext: () => null });
  first.setVolume(0.3);
  first.setSpeed(1.5);
  assert.equal(storage.getItem("voice-speed"), "1.5");
  const again = makeVoice(fakeAudio(), flags, { makeContext: () => null });
  assert.equal(again.volume(), 0.3);
  assert.equal(again.speed(), 1.5);
});

test("broken stored values fall back to full volume and 1x", () => {
  storage.setItem("voice-volume", "loud");
  storage.setItem("voice-speed", "-3");
  const voice = makeVoice(fakeAudio(), flags, { makeContext: () => null });
  assert.equal(voice.volume(), 1);
  assert.equal(voice.speed(), 1);
  voice.setVolume(7);
  voice.setSpeed(0);
  assert.equal(voice.volume(), 1);
  assert.equal(voice.speed(), 1);
});

test("a faster voice plays on the <audio> element at that rate with its pitch kept", async () => {
  const audio = fakeAudio();
  const ctx = fakeContext();
  globalThis.fetch = async () => ({ ok: true, arrayBuffer: async () => new ArrayBuffer(8) });
  const voice = makeVoice(audio, flags, { makeContext: () => ctx });
  voice.unlock();
  voice.setSpeed(2);
  voice.playLine(line);
  await flush();
  assert.equal(audio.src, "/audio/g/1.wav");
  assert.equal(audio.playbackRate, 2);
  assert.equal(audio.preservesPitch, true);
  assert.equal(ctx.started.length, 0);
  voice.stop();
  voice.setSpeed(1);
  voice.playLine(line);
  await flush();
  await flush();
  assert.equal(ctx.started.length, 1, "at 1x the Web Audio clock plays it");
  voice.stop();
  delete globalThis.fetch;
});

test("a muted line at 2x ends after half its ms; ?speed still counts on top", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  try {
    const voice = makeVoice(fakeAudio(), { muted: true, speed: 2 }, { makeContext: () => null });
    voice.setSpeed(2);
    let ended = false;
    voice.playLine(line).then(() => (ended = true));
    mock.timers.tick(499);
    await flush();
    assert.equal(ended, false);
    mock.timers.tick(2);
    await flush();
    assert.equal(ended, true);
  } finally {
    mock.timers.reset();
  }
});

test("muting in the middle of a line at 1.5x keeps its next clip muted", async () => {
  const audio = fakeAudio();
  const voice = makeVoice(audio, flags, { makeContext: () => null });
  voice.unlock();
  voice.setSpeed(1.5);
  voice.playLine({ ...line, clips: ["/audio/g/a.wav", "/audio/g/b.wav"] });
  await flush();
  audio.onplaying();
  voice.setMuted(true);
  audio.onended();
  assert.equal(audio.src, "/audio/g/b.wav");
  assert.equal(audio.muted, true);
  voice.setMuted(false);
  assert.equal(audio.muted, false, "unmuting mid-line is heard at once");
  voice.stop();
});
