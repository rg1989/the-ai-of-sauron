// Wave 2A performance and resource-cleanup regressions: fading audio decks, muffle node disconnect, clip wait
// timers, keymap caching, and retryable model loads after transient failures.
import { test } from "node:test";
import assert from "node:assert/strict";
import { makeMusicPlayer } from "../../web/js/play/music-player.js";
import { makeMuffle } from "../../web/js/play/ambience-graph.js";
import { playClips } from "../../web/js/play/clips.js";
import { keyOf, rebind, reset } from "../../web/js/core/keymap.js";
import { loadTemplate } from "../../web/js/board/figures/models.js";

function fakeAudio() {
  const listeners = new Map();
  return {
    volume: 1,
    paused: true,
    src: "",
    loop: false,
    play() {
      this.paused = false;
      return Promise.resolve();
    },
    pause() {
      this.paused = true;
    },
    addEventListener(name, fn) {
      listeners.set(name, fn);
    },
    removeEventListener(name, fn) {
      if (listeners.get(name) === fn) listeners.delete(name);
    },
    listenerCount: () => listeners.size,
  };
}

test("music-player disposes faded-out decks and stops fading decks immediately on setSoundOn(false)", async () => {
  const made = [];
  const disposed = [];
  const timers = new Set();
  const every = (fn) => {
    const t = { fn };
    timers.add(t);
    return () => timers.delete(t);
  };
  const run = (steps = 40) => {
    for (let i = 0; i < steps; i++) [...timers].forEach((t) => t.fn());
  };
  const player = makeMusicPlayer({
    makeAudio: () => made[made.push(fakeAudio()) - 1],
    onDispose: (audio) => disposed.push(audio),
    every,
    volume: 0.2,
  });

  player.play({ folder: "a", tracks: ["/a.mp3"] }, "first");
  await Promise.resolve();
  run();
  player.play({ folder: "b", tracks: ["/b.mp3"] }, "second");
  await Promise.resolve();
  // While "a" is still mid-fade, turning sound off immediately disposes it and clears its timer
  player.setSoundOn(false);
  assert.equal(disposed.length, 1);
  assert.equal(disposed[0], made[0]);
  assert.equal(made[0].src, "");
  assert.equal(made[0].listenerCount(), 0);
  assert.equal(timers.size, 0);
});

test("ambience-graph disconnects MediaElementAudioSourceNode on disconnect()", () => {
  let disconnected = 0;
  const ctx = {
    state: "running",
    currentTime: 0,
    destination: {},
    createBiquadFilter: () => ({ type: "", frequency: { value: 0, setTargetAtTime() {} }, connect() {} }),
    createGain: () => ({ gain: { value: 1, setTargetAtTime() {} }, connect() {} }),
    createMediaElementSource: () => ({
      connect() {},
      disconnect() {
        disconnected += 1;
      },
    }),
  };
  const muffle = makeMuffle(ctx);
  const audio = {};
  muffle.connect(audio);
  muffle.disconnect(audio);
  muffle.disconnect(audio);
  assert.equal(disconnected, 1);
});

test("playClips clears wait timers once a clip loads or when stopped early", async () => {
  const active = new Set();
  let nextId = 1;
  const clock = {
    setTimeout(_fn) {
      const id = nextId++;
      active.add(id);
      return id;
    },
    clearTimeout(id) {
      active.delete(id);
    },
  };
  const ctx = {
    currentTime: 0,
    destination: {},
    createBufferSource: () => ({
      connect() {},
      start() {},
      stop() {},
      onended: null,
    }),
  };
  let release;
  const load = () => new Promise((r) => (release = r));
  const play = playClips(ctx, load, ["/one.mp3"], { clock, limit: () => 5000 });
  assert.equal(active.size, 1);
  play.stop();
  assert.equal(active.size, 0);
  release({ duration: 1 });
  assert.equal(await play.done, "stopped");
});

test("keymap caches parsed storage and invalidates when saved keymap changes", () => {
  const store = new Map();
  let reads = 0;
  const before = globalThis.localStorage;
  globalThis.localStorage = {
    getItem(k) {
      reads += 1;
      return store.has(k) ? store.get(k) : null;
    },
    setItem(k, v) {
      store.set(k, String(v));
    },
  };
  try {
    rebind("talk", "t");
    assert.equal(keyOf("talk"), "t");
    assert.equal(keyOf("talk"), "t");
    rebind("talk", "y");
    assert.equal(keyOf("talk"), "y");
    reset();
    assert.equal(keyOf("talk"), "v");
    assert.ok(reads >= 3);
  } finally {
    globalThis.localStorage = before;
  }
});

test("loadTemplate does not poison its cache after a transient failure", async () => {
  let tries = 0;
  const key = `retry-test-${Date.now()}`;
  const loader = async () => {
    tries += 1;
    if (tries === 1) throw new Error("network blip");
    return { key, entry: {}, h: 1, w: 1 };
  };
  await assert.rejects(() => loadTemplate(key, { file: "a.glb" }, loader), /network blip/);
  const ok = await loadTemplate(key, { file: "a.glb" }, loader);
  assert.equal(tries, 2);
  assert.equal(ok.key, key);
});
