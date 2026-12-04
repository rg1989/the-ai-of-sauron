// What stands between a beat and the board (web/js/play/staging.js, through the player): a scene's painting and the
// curtain (web/js/play/curtain.js). Owner, 2026-12-01: "It should not have loaded the game before I went through the
// dialogue or skipped it ... It should have been done in order ... throughout the whole game. Always."
import { test } from "node:test";
import assert from "node:assert/strict";
import { createPlayer } from "../../web/js/play/player.js";

function deferred() {
  let resolve;
  const promise = new Promise((r) => (resolve = r));
  return { promise, resolve };
}

// The player's parts, as tests/js/player.test.mjs has them: what each was told goes into `events`.
function fakes() {
  const events = [];
  const voiceEnds = [];
  const cueEnds = [];
  const board = { busy: null };
  const held = (ends) => {
    const d = deferred();
    ends.push(d.resolve);
    return d.promise;
  };
  const deps = {
    voice: { playLine: (beat) => (events.push(`voice ${beat.seq}`), held(voiceEnds)), stop() {}, skip() {} },
    subtitles: { show: (beat, kind) => events.push(`subtitle ${beat.seq} ${kind}`), done() {} },
    log: { add() {} },
    dice: { show() {}, hide() {} },
    board: {
      settled: () => board.busy,
      frame: (beat) => events.push(`frame ${beat.seq}`),
      speaking() {},
      cue: (beat) => (events.push(`cue ${beat.seq}`), held(cueEnds)),
    },
    speakerKind: (by) => (by === "narrator" ? "narrator" : "figure"),
  };
  return { deps, events, voiceEnds, cueEnds, board };
}

const flush = async () => {
  for (let i = 0; i < 5; i++) await Promise.resolve();
};

function watch(promise) {
  const seen = { ended: false };
  Promise.resolve(promise).then(() => (seen.ended = true));
  return seen;
}

// ---- the curtain (play/curtain.js; owner, 2026-12-01: "It should not have loaded the game before I went through the
// dialogue or skipped it ... should be throughout the whole game"): under a cutscene's painting the board is not
// there, and the painting goes only when the board stands.
function staged() {
  const base = fakes();
  const stage = { painting: false, down: false, rises: [] };
  base.deps.cutscene = {
    open(beat) {
      stage.painting = true;
      base.events.push(`open ${beat.id}`);
      return Promise.resolve();
    },
    close({ until } = {}) {
      base.events.push("close");
      stage.painting = false;
      return until ? until() : undefined;
    },
    active: () => stage.painting,
    speak: () => {},
    quiet: () => {},
  };
  base.deps.curtain = {
    down() {
      stage.down = true;
      base.events.push("curtain down");
    },
    isDown: () => stage.down,
    rise() {
      base.events.push("curtain rise");
      stage.down = false;
      const d = deferred();
      stage.rises.push(d.resolve);
      return d.promise;
    },
  };
  return { ...base, stage, player: createPlayer(base.deps) };
}

const told = (events) => events.filter((event) => !event.startsWith("frame")); // the camera's aim is another test's
const sceneOn = (seq, id) => ({ seq, kind: "cutscene", on: true, id });
const sceneOff = (seq, id) => ({ seq, kind: "cutscene", on: false, id });

test("a cutscene's on beat lowers the curtain and opens its painting at once, whatever the board does", () => {
  const { player, events, board } = staged();
  board.busy = new Promise(() => {}); // a zone still loading must not hold the painting back
  player.play(sceneOn(1, "intro"));
  assert.deepEqual(events, ["curtain down", "open intro"]);
});

test("under the painting a line does not wait for the board, and a cue is not played on it", async () => {
  const { player, events, board } = staged();
  player.play(sceneOn(1, "intro"));
  board.busy = new Promise(() => {});
  player.play({ seq: 2, kind: "line", by: "narrator", text: "Dusk." });
  assert.ok(events.includes("voice 2"), `the line speaks at once: ${events}`);
  const held = player.play({ seq: 3, kind: "cue", cue: "walk", who: "luca" });
  assert.equal(
    held,
    undefined,
    "the cue holds nothing: its state stands on the board when the curtain rises",
  );
  assert.ok(!events.includes("cue 3"));
});

test("the off beat keeps the painting until the curtain has risen: the board loads behind it", async () => {
  const { player, events, stage } = staged();
  player.play(sceneOn(1, "intro"));
  const seen = watch(player.play(sceneOff(2, "intro"), () => []));
  assert.deepEqual(events.slice(-2), ["close", "curtain rise"]);
  await flush();
  assert.equal(seen.ended, false, "the beat holds while the board loads");
  stage.rises[0]();
  await flush();
  assert.equal(seen.ended, true);
});

test("an off beat with another scene's on next keeps the painting up: no board in between", () => {
  const { player, events, stage } = staged();
  player.play(sceneOn(1, "intro"));
  const next = [{ seq: 3, kind: "state" }, sceneOn(4, "pass-closes")];
  assert.equal(
    player.play(sceneOff(2, "intro"), () => next),
    undefined,
  );
  assert.ok(!events.includes("close") && !events.includes("curtain rise"), `${events}`);
  assert.equal(stage.painting, true);
  player.play(sceneOn(4, "pass-closes"));
  assert.equal(events.at(-1), "open pass-closes");
});

test("a game's first beats: a state beat leaves the curtain down, the first thing to show raises it first", async () => {
  const { player, events, stage } = staged();
  stage.down = true; // the session lowered it on the game's first beat
  player.play({ seq: 1, kind: "state" });
  assert.deepEqual(told(events), []);
  player.play({ seq: 2, kind: "line", by: "narrator", text: "Morning." });
  assert.deepEqual(told(events), ["curtain rise"], "nothing of the line shows before the board stands");
  stage.rises[0]();
  await flush();
  assert.ok(events.includes("voice 2"));
});

test("a reply that showed nothing (a loaded game) raises the curtain when it has played", () => {
  const { player, events, stage } = staged();
  stage.down = true;
  player.play({ seq: 1, kind: "state" });
  player.drained();
  assert.deepEqual(told(events), ["curtain rise"]);
});

test("drained leaves the curtain to a painting that is still up", () => {
  const { player, events } = staged();
  player.play(sceneOn(1, "intro"));
  player.drained();
  assert.ok(!events.includes("curtain rise"));
});

// 2026-12-01, found on screen: a page loaded behind the title had board steps waiting for a board that had not
// started; the new game's first state beats waited for them, and the curtain waited for those beats: a dark screen.
test("while the curtain is down no beat waits for the board: a state beat plays at once", () => {
  const { player, board, stage } = staged();
  stage.down = true;
  board.busy = new Promise(() => {}); // the board is busy, or not even started
  assert.equal(player.play({ seq: 1, kind: "state" }), undefined);
});

// A travel into a zone with an arrival scene (the toll gate): the new zone is not loaded only to be covered at once.
test("a beat whose next thing to show is a scene lowers the curtain as it ends, before its state reaches the board", async () => {
  const { player, events, cueEnds } = staged();
  const waiting = [];
  const seen = watch(player.play({ seq: 1, kind: "cue", cue: "travel" }, () => waiting));
  waiting.push({ seq: 2, kind: "state" }, sceneOn(3, "toll-gate")); // they came while the party walked off
  await flush();
  assert.ok(!events.includes("curtain down"), "the travel itself is seen");
  cueEnds[0]();
  await flush();
  assert.equal(seen.ended, true);
  assert.equal(events.at(-1), "curtain down");
});

test("a beat with no scene next leaves the curtain alone", async () => {
  const { player, events, voiceEnds } = staged();
  player.play({ seq: 1, kind: "line", by: "nib", text: "Hello." }, () => [
    { seq: 2, kind: "line", by: "nib" },
  ]);
  voiceEnds[0]();
  await flush();
  assert.ok(!events.includes("curtain down"));
  player.play({ seq: 3, kind: "state" }, () => [sceneOn(4, "grand-pie")]);
  assert.equal(events.at(-1), "curtain down", "a beat that holds nothing lowers it at once");
});
