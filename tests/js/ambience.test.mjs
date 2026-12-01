// The ambience, a second quiet layer under the music: the zone's loop (music/ambience/<name>/) plays outdoors; while
// the party is inside a building (the board's open rule, the same as the music's place) it is hushed and muffled
// (lower gain and a low-pass filter in the page's audio graph), and the place's own loop, if it names one, plays.
// web/js/play/ambience-choice.js (pure), ambience-graph.js (the muffle), ambience.js (the two players).
// Fakes only: no sound, no audio context, no clock.
import { test } from "node:test";
import assert from "node:assert/strict";
import { ambienceFor } from "../../web/js/play/ambience-choice.js";
import { makeMuffle } from "../../web/js/play/ambience-graph.js";
import { makeAmbience } from "../../web/js/play/ambience.js";
import { AMBIENCE_LEVEL, INDOORS } from "../../web/js/play/music-levels.js";
import { buildingsOf } from "../../web/js/board/diorama/buildings.js";

const LIBRARY = {
  "ambience/winter-wind": ["/music/ambience/winter-wind/w.mp3"],
  "ambience/hearth": ["/music/ambience/hearth/h.mp3"],
};
const ZONE = {
  id: "hamlet",
  width: 12,
  height: 6,
  rows: ["............", ".####.####..", ".#__#.#__#..", ".#__+.#__+..", ".####.####..", "............"],
  legend: { ".": "grass", "#": "wall", "_": "floor-wood", "+": "door" },
  ambience: "winter-wind",
  places: [{ name: "The inn", at: "C3", ambience: "hearth" }],
  diorama: {
    buildings: [
      { id: "inn", recipe: "inn", box: [1, 1, 4, 4] },
      { id: "barn", recipe: "barn", box: [6, 1, 4, 4] },
    ],
  },
};
const buildings = buildingsOf(ZONE);

test("outdoors the zone's loop plays open", () => {
  const chosen = ambienceFor(LIBRARY, ZONE, buildings, [[0, 5]]);
  assert.equal(chosen.outdoor.folder, "ambience/winter-wind");
  assert.equal(chosen.muffled, false);
  assert.equal(chosen.indoor, null);
});

test("inside the inn the wind is muffled and the hearth plays", () => {
  const chosen = ambienceFor(LIBRARY, ZONE, buildings, [[2, 2]]);
  assert.equal(chosen.outdoor.folder, "ambience/winter-wind");
  assert.equal(chosen.muffled, true);
  assert.equal(chosen.indoor.folder, "ambience/hearth");
  assert.equal(chosen.place, "The inn");
});

test("inside a building with no loop of its own the wind is muffled and nothing else plays", () => {
  const chosen = ambienceFor(LIBRARY, ZONE, buildings, [[7, 2]]);
  assert.equal(chosen.muffled, true);
  assert.equal(chosen.indoor, null);
});

test("a zone whose ambience has no loop is silent (the first campaign's old words)", () => {
  const chosen = ambienceFor(LIBRARY, { ...ZONE, ambience: "meadow", places: [] }, buildings, [[0, 5]]);
  assert.equal(chosen.outdoor, null);
  assert.equal(ambienceFor(null, ZONE, buildings, [[0, 5]]).outdoor, null);
});

function fakeContext() {
  const made = [];
  const param = (value) => ({
    value,
    set: [],
    setTargetAtTime(v) {
      this.set.push(v);
      this.value = v;
    },
  });
  const node = (kind, extra = {}) => {
    const n = {
      kind,
      to: [],
      connect(next) {
        n.to.push(next);
        return next;
      },
      ...extra,
    };
    made.push(n);
    return n;
  };
  return {
    made,
    state: "suspended",
    currentTime: 0,
    destination: { kind: "destination" },
    createBiquadFilter: () => node("filter", { type: "", frequency: param(24000) }),
    createGain: () => node("gain", { gain: param(1) }),
    createMediaElementSource: (audio) => node("source", { audio }),
    resume() {
      this.state = "running";
      return Promise.resolve();
    },
  };
}

test("the muffle is a low-pass filter and a gain between the loop and the speakers", () => {
  const context = fakeContext();
  const muffle = makeMuffle(context);
  const audio = {};
  muffle.connect(audio);
  const [filter, gain, source] = context.made;
  assert.equal(filter.type, "lowpass");
  assert.deepEqual(source.to, [filter]);
  assert.deepEqual(filter.to, [gain]);
  assert.deepEqual(gain.to, [context.destination]);
  muffle.set(true);
  assert.equal(filter.frequency.value, INDOORS.hz);
  assert.equal(gain.gain.value, INDOORS.gain);
  assert.equal(muffle.state().muffled, true);
  muffle.set(false);
  assert.equal(gain.gain.value, 1);
  assert.ok(filter.frequency.value > 10000);
});

test("without an audio graph (?mute=1, an old browser) the loop plays plain and says so", () => {
  const muffle = makeMuffle(null);
  muffle.connect({});
  muffle.set(true);
  assert.deepEqual(muffle.state(), { muffled: true, graph: false });
});

function fakeAudio() {
  return {
    volume: 1,
    paused: true,
    play() {
      this.paused = false;
      return Promise.resolve();
    },
    pause() {
      this.paused = true;
    },
    addEventListener() {},
  };
}

function rig() {
  const context = fakeContext();
  const timers = new Set();
  const every = (fn) => {
    const timer = { fn };
    timers.add(timer);
    return () => timers.delete(timer);
  };
  const run = () => {
    for (let n = 0; n < 100; n++) [...timers].forEach((timer) => timer.fn());
  };
  const ambience = makeAmbience({ makeAudio: fakeAudio, context, every });
  return { ambience, context, settle: async () => (await Promise.resolve(), run()) };
}

test("the two loops: the wind outdoors, then muffled under the hearth indoors, at the ambience's own level", async () => {
  const { ambience, settle } = rig();
  ambience.set(ambienceFor(LIBRARY, ZONE, buildings, [[0, 5]]), "zone hamlet");
  await settle();
  let state = ambience.state();
  assert.equal(state.outdoor.folder, "ambience/winter-wind");
  assert.equal(state.outdoor.volume, AMBIENCE_LEVEL);
  assert.equal(state.muffle.muffled, false);
  assert.equal(state.indoor.folder, null);
  ambience.set(ambienceFor(LIBRARY, ZONE, buildings, [[2, 2]]), "inside The inn");
  await settle();
  state = ambience.state();
  assert.equal(state.outdoor.folder, "ambience/winter-wind"); // the same loop goes on, only muffled
  assert.equal(state.muffle.muffled, true);
  assert.equal(state.indoor.folder, "ambience/hearth");
  assert.equal(state.indoor.volume, AMBIENCE_LEVEL);
});

test("the ambience obeys the same switches as the music and has its own volume", async () => {
  const { ambience, context, settle } = rig();
  ambience.set(ambienceFor(LIBRARY, ZONE, buildings, [[0, 5]]), "zone hamlet");
  await settle();
  ambience.setVolume(0.3);
  await settle();
  assert.equal(ambience.volume(), 0.3);
  assert.equal(ambience.state().outdoor.volume, 0.3);
  ambience.setSoundOn(false);
  assert.equal(ambience.state().outdoor.paused, true);
  ambience.setSoundOn(true);
  ambience.hush(true, "the menus");
  await settle();
  assert.equal(ambience.state().outdoor.paused, true);
  ambience.unlock();
  assert.equal(context.state, "running"); // the first click wakes the audio graph
});
