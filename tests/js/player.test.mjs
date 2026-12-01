// One beat on the screen: a line shows its subtitle, marks its speaker and holds until its voice ends; a roll card
// holds for ROLL_MS; a cue waits for the board; a beat waits while the board is busy, and a beat the timeline gave
// up on never starts late (so two beats never play at once).
import { test, mock } from "node:test";
import assert from "node:assert/strict";
import { createPlayer } from "../../web/js/play/player.js";
import { ROLL_MS } from "../../web/js/play/timing.js";

function deferred() {
  let resolve;
  const promise = new Promise((r) => (resolve = r));
  return { promise, resolve };
}

function fakes() {
  const events = [];
  const voiceEnds = [];
  const cueEnds = [];
  const board = { busy: null };
  const deps = {
    voice: {
      playLine(beat) {
        events.push(`voice ${beat.seq}`);
        const d = deferred();
        voiceEnds.push(d.resolve);
        return d.promise;
      },
      stop: () => events.push("voice stop"),
      skip: () => events.push("voice skip"),
    },
    subtitles: {
      show: (beat, kind) => events.push(`subtitle ${beat.seq} ${kind}`),
      done: (beat) => events.push(`subtitle done ${beat.seq}`),
    },
    log: { add: (beat) => events.push(`log ${beat.seq}`) },
    dice: { show: (beat) => events.push(`roll ${beat.seq}`), hide: () => events.push("roll hide") },
    cutscene: { open: () => Promise.resolve(), close: () => undefined },
    board: {
      settled: () => board.busy,
      frame: (beat) => events.push(`frame ${beat.seq}`),
      speaking: (id) => events.push(`speaking ${id}`),
      cue(beat) {
        events.push(`cue ${beat.seq}`);
        const d = deferred();
        cueEnds.push(d.resolve);
        return d.promise;
      },
    },
    toast: (text) => events.push(`toast ${text}`),
    speakerKind: (by) => (by === "narrator" ? "narrator" : by === "roman" ? "player" : "figure"),
  };
  return { deps, events, voiceEnds, cueEnds, board, player: createPlayer(deps) };
}

const flush = async () => {
  for (let i = 0; i < 5; i++) await Promise.resolve();
};

function watch(promise) {
  const seen = { ended: false };
  Promise.resolve(promise).then(() => (seen.ended = true));
  return seen;
}

test("a line shows its subtitle, marks its speaker and ends when its voice ends", async () => {
  const { player, events, voiceEnds } = fakes();
  const seen = watch(player.play({ seq: 1, kind: "line", by: "nib", text: "Unhand that crust!" }));
  assert.deepEqual(events, ["frame 1", "subtitle 1 figure", "log 1", "speaking nib", "voice 1"]);
  await flush();
  assert.equal(seen.ended, false);
  voiceEnds[0]();
  await flush();
  assert.equal(seen.ended, true);
  assert.deepEqual(events.slice(-2), ["speaking null", "subtitle done 1"]);
});

test("the narrator marks nobody on the board", () => {
  const { player, events } = fakes();
  player.play({ seq: 1, kind: "line", by: "narrator", text: "Night falls." });
  assert.ok(events.includes("speaking null"));
  assert.ok(events.includes("subtitle 1 narrator"));
});

test("a roll card holds for ROLL_MS, then goes", async () => {
  mock.timers.enable({ apis: ["setTimeout"] });
  try {
    const { player, events } = fakes();
    const seen = watch(player.play({ seq: 2, kind: "roll", who: "roman", dice: [14], total: 19 }));
    assert.ok(events.includes("roll 2"));
    mock.timers.tick(ROLL_MS - 1);
    await flush();
    assert.equal(seen.ended, false);
    mock.timers.tick(1);
    await flush();
    assert.equal(seen.ended, true);
    assert.equal(events.at(-1), "roll hide");
  } finally {
    mock.timers.reset();
  }
});

test("a cue holds until the board has shown it", async () => {
  const { player, cueEnds } = fakes();
  const seen = watch(player.play({ seq: 3, kind: "cue", cue: "walk", who: "roman", path: [[1, 1]] }));
  await flush();
  assert.equal(seen.ended, false);
  cueEnds[0]();
  await flush();
  assert.equal(seen.ended, true);
});

test("a state beat plays nothing and holds nothing", () => {
  const { player } = fakes();
  assert.equal(player.play({ seq: 4, kind: "state", state: {} }), undefined);
});

test("a beat waits while the board is busy with the one before", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const { player, events, board } = fakes();
  const busy = deferred();
  board.busy = busy.promise;
  player.play({ seq: 5, kind: "roll", who: "roman", dice: [3], total: 3 });
  await flush();
  assert.ok(!events.includes("roll 5"));
  busy.resolve();
  await flush();
  assert.ok(events.includes("roll 5"));
});

test("a beat given up on while it waits for the board never starts late", async () => {
  const { player, events, board } = fakes();
  const stuck = deferred();
  board.busy = stuck.promise;
  const line = { seq: 6, kind: "line", by: "nib", text: "Mine!" };
  player.play(line);
  player.cancel(line);
  const roll = { seq: 7, kind: "roll", who: "roman", dice: [9], total: 9 };
  player.play(roll);
  player.cancel(roll);
  stuck.resolve();
  await flush();
  assert.ok(!events.includes("voice 6"));
  assert.ok(!events.includes("roll 7"));
});

test("cancel stops a line's voice and takes a roll card away", (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const { player, events } = fakes();
  const line = { seq: 8, kind: "line", by: "nib", text: "Mine!" };
  player.play(line);
  player.cancel(line);
  assert.equal(events.at(-1), "voice stop");
  const roll = { seq: 9, kind: "roll", who: "roman", dice: [9], total: 9 };
  player.play(roll);
  player.cancel(roll);
  assert.equal(events.at(-1), "roll hide");
});

test("skip (N) ends the line being spoken", () => {
  const { player, events } = fakes();
  player.skip();
  assert.equal(events.at(-1), "voice skip");
});

test("a toast beat shows its text as a toast and holds nothing", () => {
  const { player, events } = fakes();
  const held = player.play({ seq: 10, kind: "toast", text: "The DM lost the thread. Say that again." });
  assert.equal(held, undefined);
  assert.equal(events.at(-1), "toast The DM lost the thread. Say that again.");
});

test("a state beat's notes (a rest: Arcane Recovery) are calm notes at the top; it holds nothing", () => {
  const { deps, events } = fakes();
  const notes = [];
  const player = createPlayer({ ...deps, note: (text) => notes.push(text) });
  const beat = {
    seq: 9,
    kind: "state",
    what: "rest",
    rest: "short",
    notes: ["Roman: Arcane Recovery: a level 1 slot back"],
  };
  assert.equal(player.play(beat), undefined);
  assert.deepEqual(notes, ["Roman: Arcane Recovery: a level 1 slot back"]);
  player.play({ seq: 10, kind: "state", what: "rest", rest: null });
  assert.equal(notes.length, 1);
  assert.ok(!events.some((e) => e.startsWith("toast")));
});

test("a cue's notes (the first turn: what changed an initiative roll) are calm notes too, and the cue plays", () => {
  const { deps, events } = fakes();
  const notes = [];
  const player = createPlayer({ ...deps, note: (text) => notes.push(text) });
  player.play({
    seq: 11,
    kind: "cue",
    cue: "turn",
    who: "roman",
    notes: ["Roman: initiative with disadvantage"],
  });
  assert.deepEqual(notes, ["Roman: initiative with disadvantage"]);
  assert.ok(events.some((e) => e.startsWith("cue")));
});

test("reset clears live beat, stops voice, hides dice, clears held quest notes and resets cutscene", () => {
  const { deps, events } = fakes();
  const notes = [];
  let cutsceneReset = 0;
  deps.cutscene.reset = () => (cutsceneReset += 1);
  const player = createPlayer({ ...deps, note: (text) => notes.push(text) });
  player.play({ seq: 1, kind: "state", what: "quest_done", name: "The Well" });
  player.play({ seq: 2, kind: "line", by: "nib", text: "Wait!" });
  player.reset();
  player.drained();
  assert.deepEqual(notes, [], "held quest notes were cleared on reset");
  assert.equal(cutsceneReset, 1);
  assert.ok(events.includes("voice stop"));
  assert.ok(events.includes("roll hide"));
  assert.ok(events.includes("speaking null"));
});

test("rapid line transition: line 1's finally does not erase line 2's speaking indicator", async () => {
  const { player, events, voiceEnds } = fakes();
  player.play({ seq: 1, kind: "line", by: "nib", text: "First" });
  player.play({ seq: 2, kind: "line", by: "gorp", text: "Second" });
  events.length = 0;
  voiceEnds[0](); // line 1 finishes after line 2 already started
  await flush();
  assert.ok(!events.includes("speaking null"), "line 1 must not clear line 2's speaker");
  voiceEnds[1]();
  await flush();
  assert.ok(events.includes("speaking null"), "line 2 clears speaking when it finishes");
});

test("skip all ends the line speaking now and every line after it unvoiced, until the reply has played", async () => {
  const { player, events, voiceEnds } = fakes();
  player.play({ seq: 1, kind: "line", by: "nib", text: "One." });
  player.skipAll();
  assert.ok(events.includes("voice skip"));
  voiceEnds[0]();
  await flush();
  const next = watch(player.play({ seq: 2, kind: "line", by: "nib", text: "Two." }));
  await flush();
  assert.equal(next.ended, true);
  assert.ok(events.includes("log 2"), "a skipped line still goes to the story log");
  assert.ok(!events.includes("voice 2"));
  player.drained();
  player.play({ seq: 3, kind: "line", by: "nib", text: "Three." });
  assert.ok(events.includes("voice 3"), "the next reply is voiced again");
});
