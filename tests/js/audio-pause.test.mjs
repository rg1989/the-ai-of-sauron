// The voice pauses with the table (docs/SPEC.md 5b, Pause): it stops mid-word and goes on from there, on the <audio>
// element (pause, then play) and on the Web Audio clock (suspend, then resume); a line without voice keeps the rest
// of its time; a line asked for while paused starts at the release.
import { test } from "node:test";
import assert from "node:assert/strict";
import { makeVoice } from "../../web/js/play/audio.js";
import { fakeClock, flush } from "./fake-clock.mjs";

const line = {
  seq: 1,
  kind: "line",
  by: "nib",
  text: "Unhand that crust!",
  ms: 2000,
  audio: "/audio/g/1.wav",
};

function fakeAudio() {
  return {
    src: "",
    muted: false,
    duration: 2,
    plays: 0,
    pauses: 0,
    play() {
      this.plays += 1;
      return Promise.resolve();
    },
    pause() {
      this.pauses += 1;
    },
  };
}

function fakeContext() {
  return {
    state: "running",
    currentTime: 0,
    destination: {},
    suspended: 0,
    resumed: 0,
    createGain: () => ({ gain: { value: 1 }, connect() {} }),
    decodeAudioData: async () => ({ duration: 1 }),
    createBufferSource: () => ({ connect() {}, start() {}, stop() {} }),
    suspend() {
      this.suspended += 1;
      return Promise.resolve();
    },
    resume() {
      this.resumed += 1;
      return Promise.resolve();
    },
  };
}

function watch(promise) {
  const seen = { ended: false };
  promise.then(() => (seen.ended = true));
  return seen;
}

function voiceOn(audio, flags, makeContext = () => null) {
  const { clock, time } = fakeClock();
  const voice = makeVoice(audio, flags, { makeContext, clock });
  voice.unlock();
  return { voice, clock, time };
}

test("a line without voice keeps the rest of its time across a pause", async () => {
  const { voice, clock, time } = voiceOn(fakeAudio(), { muted: true, speed: 1 });
  const seen = watch(voice.playLine(line));
  time.advance(500);
  clock.hold();
  time.advance(60000);
  await flush();
  assert.equal(seen.ended, false);
  clock.release();
  time.advance(1499);
  await flush();
  assert.equal(seen.ended, false);
  time.advance(1);
  await flush();
  assert.equal(seen.ended, true);
});

test("on the <audio> element the voice pauses and plays on from the same place", async () => {
  const audio = fakeAudio();
  const { voice, clock, time } = voiceOn(audio, { muted: false, speed: 1 });
  const seen = watch(voice.playLine(line));
  audio.onplaying();
  const plays = audio.plays;
  const src = audio.src;
  clock.hold();
  assert.equal(audio.pauses, 1);
  time.advance(120000); // far past its stall limit
  await flush();
  assert.equal(seen.ended, false);
  clock.release();
  assert.equal(audio.plays, plays + 1);
  assert.equal(audio.src, src); // the same clip, not started again from its beginning
  audio.onended();
  await flush();
  assert.equal(seen.ended, true);
});

test("on the Web Audio clock the voice is suspended and resumed", async () => {
  globalThis.fetch = async () => ({ ok: true, arrayBuffer: async () => new ArrayBuffer(8) });
  const ctx = fakeContext();
  const { voice, clock } = voiceOn(fakeAudio(), { muted: false, speed: 1 }, () => ctx);
  voice.playLine({ ...line, clips: ["/audio/g/1.wav", "/audio/g/1-1.wav"] });
  await flush();
  clock.hold();
  assert.equal(ctx.suspended, 1);
  clock.release();
  assert.equal(ctx.resumed >= 1, true);
  delete globalThis.fetch;
});

test("a line asked for while paused starts only at the release", async () => {
  const audio = fakeAudio();
  const { voice, clock } = voiceOn(audio, { muted: false, speed: 1 });
  const plays = audio.plays;
  clock.hold();
  voice.playLine(line);
  assert.equal(audio.plays, plays);
  assert.notEqual(audio.src, line.audio);
  clock.release();
  assert.equal(audio.src, line.audio);
  assert.equal(audio.plays, plays + 1);
});

test("a voice stopped while paused does not start at the release", async () => {
  const audio = fakeAudio();
  const { voice, clock } = voiceOn(audio, { muted: false, speed: 1 });
  clock.hold();
  const seen = watch(voice.playLine(line));
  voice.stop();
  await flush();
  assert.equal(seen.ended, true);
  clock.release();
  assert.notEqual(audio.src, line.audio);
});

test("a second pause during a delayed line pauses and resumes audio instead of hanging", async () => {
  const audio = fakeAudio();
  const { voice, clock } = voiceOn(audio, { muted: false, speed: 1 });
  const before = audio.plays;
  clock.hold();
  const seen = watch(voice.playLine(line));
  clock.release();
  assert.equal(audio.plays, before + 1);
  audio.onplaying();
  clock.hold();
  assert.equal(audio.pauses, 1);
  clock.release();
  assert.equal(audio.plays, before + 2, "second release resumes the delayed line's audio");
  audio.onended();
  await flush();
  assert.equal(seen.ended, true);
});
