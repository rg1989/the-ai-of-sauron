// The interface sounds (web/js/play/sfx.js, docs/SPEC.md 5b): made in the browser once the page was clicked,
// silent while the sound is off, never a burst of the same sound, and an unknown name is an error.
import assert from "node:assert/strict";
import test from "node:test";

import { SFX_NAMES, makeSfx } from "../../web/js/play/sfx.js";

function fakeContext() {
  const param = () => ({ value: 0, setValueAtTime() {}, exponentialRampToValueAtTime() {} });
  const ctx = { state: "running", currentTime: 0, sampleRate: 100, destination: {}, started: 0, out: null };
  const node = () => ({
    gain: param(),
    frequency: param(),
    Q: param(),
    connect: (to) => to,
    start: () => (ctx.started += 1),
    stop() {},
  });
  ctx.createGain = () => {
    const gain = node();
    ctx.out ||= gain; // the first gain is the output: its value is the volume
    return gain;
  };
  for (const make of ["createOscillator", "createBiquadFilter", "createBufferSource", "createConvolver"]) {
    ctx[make] = node;
  }
  ctx.createDynamicsCompressor = node;
  ctx.createBuffer = (channels, length) => ({ getChannelData: () => new Float32Array(length) });
  ctx.resume = () => (ctx.state = "running");
  return ctx;
}

function made(extra = {}) {
  const ctx = fakeContext();
  const kept = {};
  const clock = { ms: 1000 };
  const store = { getItem: (key) => kept[key] ?? null, setItem: (key, value) => (kept[key] = value) };
  const sfx = makeSfx({ makeContext: () => ctx, store, now: () => clock.ms, ...extra });
  return { sfx, ctx, kept, clock };
}

test("the sounds the old game had for its menus", () => {
  assert.deepEqual(SFX_NAMES, ["hover", "click", "pick", "open", "close", "page", "confirm", "begin"]);
});

test("nothing sounds before the page was clicked; after it every sound plays", () => {
  const { sfx, ctx } = made();
  sfx.play("click");
  assert.equal(ctx.started, 0);
  sfx.unlock();
  for (const name of SFX_NAMES) {
    const before = ctx.started;
    sfx.play(name);
    assert.ok(ctx.started > before, `${name} played`);
  }
});

test("with the sound off nothing plays, and it plays again when the sound is on", () => {
  const { sfx, ctx } = made();
  sfx.unlock();
  sfx.setSoundOn(false);
  sfx.play("click");
  assert.equal(ctx.started, 0);
  assert.equal(ctx.out.gain.value, 0);
  sfx.setSoundOn(true);
  sfx.play("click");
  assert.ok(ctx.started > 0);
});

test("the same sound twice within 40 ms plays once", () => {
  const { sfx, ctx, clock } = made();
  sfx.unlock();
  sfx.play("hover");
  const once = ctx.started;
  clock.ms += 10;
  sfx.play("hover");
  assert.equal(ctx.started, once);
  clock.ms += 50;
  sfx.play("hover");
  assert.ok(ctx.started > once);
});

test("the volume is kept in this browser and is the output's level", () => {
  const { sfx, ctx, kept } = made();
  assert.equal(sfx.volume(), 0.5);
  sfx.unlock();
  sfx.setVolume(0.2);
  assert.equal(ctx.out.gain.value, 0.2);
  assert.equal(kept["sfx-volume"], "0.2");
  const again = makeSfx({ makeContext: fakeContext, store: { getItem: () => "0.8", setItem() {} } });
  assert.equal(again.volume(), 0.8);
});

test("an unknown sound is an error; a page with no Web Audio stays silent", () => {
  const { sfx } = made();
  assert.throws(() => sfx.play("kazoo"), /no sound "kazoo"/);
  const mute = makeSfx({ makeContext: () => null });
  mute.unlock();
  assert.doesNotThrow(() => mute.play("click"));
});
