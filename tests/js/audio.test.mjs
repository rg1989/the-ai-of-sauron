// The one voice of the page: a line ends when its audio ends; after its ms when muted, before the first click, or
// when the audio fails; at 20 s when the audio never starts; a little after its length when the end never comes.
// N (skip) ends the line at once. Timers are node's mock timers; the <audio> element is a fake.
import { test, mock } from "node:test";
import assert from "node:assert/strict";
import { makeVoice } from "../../web/js/play/audio.js";
import { SEAM } from "../../web/js/play/clips.js";
import { VOICE_START_MS } from "../../web/js/play/timing.js";

function fakeAudio({ plays = true } = {}) {
  return {
    src: "",
    muted: false,
    duration: NaN,
    paused: 0,
    play() {
      return plays ? Promise.resolve() : Promise.reject(new Error("NotAllowedError"));
    },
    pause() {
      this.paused += 1;
    },
  };
}

function watch(promise) {
  const seen = { ended: false };
  promise.then(() => (seen.ended = true));
  return seen;
}

const flush = async () => {
  for (let i = 0; i < 5; i++) await Promise.resolve();
};

async function after(ms) {
  mock.timers.tick(ms);
  await flush();
}

const line = {
  seq: 1,
  kind: "line",
  by: "nib",
  text: "Unhand that crust!",
  ms: 2000,
  audio: "/audio/g/1.wav",
};

function voiceOf(audio, flags = { muted: false, speed: 1 }) {
  const voice = makeVoice(audio, flags);
  voice.unlock();
  return voice;
}

test.beforeEach(() => mock.timers.enable({ apis: ["setTimeout"] }));
test.afterEach(() => mock.timers.reset());

test("a voiced line ends when its audio ends, not at its ms", async () => {
  const audio = fakeAudio();
  const seen = watch(voiceOf(audio).playLine(line));
  audio.onplaying();
  await after(5000);
  assert.equal(seen.ended, false);
  audio.onended();
  await flush();
  assert.equal(seen.ended, true);
});

test("a muted line ends after its ms, divided by ?speed", async () => {
  const seen = watch(voiceOf(fakeAudio(), { muted: true, speed: 4 }).playLine(line));
  await after(499);
  assert.equal(seen.ended, false);
  await after(1);
  assert.equal(seen.ended, true);
});

test("before the first click an unmuted page plays the line as text, for its ms", async () => {
  const voice = makeVoice(fakeAudio(), { muted: false, speed: 1 });
  const seen = watch(voice.playLine(line));
  await after(2000);
  assert.equal(seen.ended, true);
});

test("audio that fails ends the line after the rest of its ms", async () => {
  const audio = fakeAudio();
  const seen = watch(voiceOf(audio).playLine(line));
  audio.onerror();
  await after(1999);
  assert.equal(seen.ended, false);
  await after(1);
  assert.equal(seen.ended, true);
});

test("a long line whose audio fails keeps its full ms instead of being cut off at VOICE_START_MS", async () => {
  const audio = fakeAudio();
  const longLine = { ...line, ms: VOICE_START_MS + 10000 };
  const seen = watch(voiceOf(audio).playLine(longLine));
  audio.onerror();
  await after(VOICE_START_MS + 5000);
  assert.equal(seen.ended, false, "startLimit must be cleared by giveUp");
  await after(5000);
  assert.equal(seen.ended, true);
});

test("audio the browser will not play ends the line after its ms", async () => {
  const seen = watch(voiceOf(fakeAudio({ plays: false })).playLine(line));
  await flush();
  await after(2000);
  assert.equal(seen.ended, true);
});

test("audio that never starts is given up at 20 s", async () => {
  const seen = watch(voiceOf(fakeAudio()).playLine({ ...line, ms: 60000 }));
  await after(VOICE_START_MS - 1);
  assert.equal(seen.ended, false);
  await after(1);
  assert.equal(seen.ended, true);
});

test("audio that starts late then speaks plays to its end", async () => {
  const audio = fakeAudio();
  audio.duration = 12;
  const seen = watch(voiceOf(audio).playLine(line));
  await after(15000);
  audio.onplaying();
  await after(11000); // 26 s in: past the start limit, still speaking
  assert.equal(seen.ended, false);
  audio.onended();
  await flush();
  assert.equal(seen.ended, true);
});

test("audio that plays but never reports its end stops a little after its length", async () => {
  const audio = fakeAudio();
  audio.duration = 3;
  const seen = watch(voiceOf(audio).playLine(line));
  audio.onplaying();
  await after(3000);
  assert.equal(seen.ended, false);
  await after(5000);
  assert.equal(seen.ended, true);
});

test("skip (N) ends the line being spoken at once and stops the audio", async () => {
  const audio = fakeAudio();
  const voice = voiceOf(audio);
  const seen = watch(voice.playLine(line));
  audio.onplaying();
  voice.skip();
  await flush();
  assert.equal(seen.ended, true);
  assert.ok(audio.paused >= 1);
});

test("a new line ends the one before it", async () => {
  const voice = voiceOf(fakeAudio(), { muted: true, speed: 1 });
  const first = watch(voice.playLine(line));
  voice.playLine({ ...line, seq: 2 });
  await flush();
  assert.equal(first.ended, true);
});

const clipped = { ...line, ms: 6000, clips: ["/audio/g/1.wav", "/audio/g/1-1.wav"] };

test("without Web Audio the clips play one after the other on the <audio> element", async () => {
  const audio = fakeAudio();
  const seen = watch(voiceOf(audio).playLine(clipped));
  assert.equal(audio.src, "/audio/g/1.wav");
  audio.onplaying();
  audio.onended();
  await flush();
  assert.equal(audio.src, "/audio/g/1-1.wav");
  assert.equal(seen.ended, false);
  audio.onended();
  await flush();
  assert.equal(seen.ended, true);
});

test("a later clip lost on the <audio> element ends the line without a fault", async () => {
  const audio = fakeAudio();
  const seen = watch(voiceOf(audio).playLine(clipped));
  audio.onplaying();
  audio.onended();
  audio.onerror();
  await flush();
  assert.equal(seen.ended, true);
});

test("once clicked, a running Web Audio clock plays the clips (fetched, decoded, scheduled)", async () => {
  const fetched = [];
  globalThis.fetch = async (url) => {
    fetched.push(url);
    return { ok: true, arrayBuffer: async () => new ArrayBuffer(8) };
  };
  const started = [];
  const ctx = {
    state: "running",
    currentTime: 0,
    destination: {},
    createGain: () => ({ gain: { value: 1 }, connect() {} }),
    decodeAudioData: async () => ({ duration: 1 }),
    createBufferSource: () => ({ connect() {}, start: (at) => started.push(at), stop() {} }),
  };
  const voice = makeVoice(fakeAudio(), { muted: false, speed: 1 }, { makeContext: () => ctx });
  voice.unlock();
  voice.playLine(clipped);
  await flush();
  await flush();
  assert.deepEqual(fetched, clipped.clips);
  assert.equal(started.length, 2);
  assert.equal(started[1] - started[0], 1 + SEAM); // the first clip's length and a sentence pause
  delete globalThis.fetch;
});
