// The chat cue (docs/decisions.md section 2a): two figures face each other and trade their written exchange, one
// line at a time in a bubble over its speaker, for a time that fits its length; life's cues are ambient and never
// hold the beat queue.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import { GAP_MS, chatMs, chatScript, lineMs, wordsShown } from "../../web/js/board/figures/chat-bubbles.js";
import { makeEmoteTimers } from "../../web/js/board/figures/index.js";
import { makeCues } from "../../web/js/board/figures/cues.js";
import { whoList } from "../../web/js/board/figures/cue-rules.js";
import { fakeClock } from "./fake-clock.mjs";

const LINES = [
  "Twelve pies before breakfast, Gorp.",
  "Breakfast!",
  "That is a strategic asset, not a snack.",
];

test("each line goes over its speaker in turn, the first by who", () => {
  const script = chatScript(LINES);
  assert.deepEqual(
    script.map((line) => [line.side, line.text]),
    [
      [0, LINES[0]],
      [1, LINES[1]],
      [0, LINES[2]],
    ],
  );
});

test("a line shows for a time that fits its length, one after the other", () => {
  const script = chatScript(LINES);
  assert.ok(lineMs("Breakfast!") < lineMs(LINES[0]) && lineMs(LINES[0]) < lineMs(LINES[2]));
  assert.ok(lineMs("Hm.") >= 1800 && lineMs("x".repeat(60)) <= 5000);
  script.forEach((line, i) => {
    assert.equal(line.ms, lineMs(line.text));
    if (i) assert.equal(line.at, script[i - 1].at + script[i - 1].ms + GAP_MS);
  });
  assert.equal(script[0].at, 0);
  const last = script[script.length - 1];
  assert.equal(chatMs(LINES), last.at + last.ms);
});

test("a line comes in word by word, then stays whole until it fades", () => {
  const line = "That is a strategic asset, not a snack.";
  assert.equal(wordsShown(line, 0), 1);
  assert.equal(wordsShown(line, 1), 8);
  const counts = [0, 0.1, 0.2, 0.3, 0.4, 0.5].map((part) => wordsShown(line, part));
  counts.slice(1).forEach((n, i) => assert.ok(n >= counts[i]));
  assert.equal(wordsShown(line, 0.5), 8);
  assert.equal(wordsShown("Breakfast!", 0), 1);
});

test("the same beat makes the same chat on every screen", () => {
  assert.deepEqual(chatScript(LINES), chatScript([...LINES]));
});

test("a chat holds both figures", () => {
  assert.deepEqual(whoList({ cue: "chat", who: "nib", with: "gorp" }), ["nib", "gorp"]);
});

function fakeBoard(figures) {
  const seen = { bubbles: [], emotes: [], synced: [], busy: new Map(), caught: [] };
  return {
    seen,
    now: () => 0,
    figure: (id) => figures[id],
    async ready(id) {
      if (!figures[id]) throw new Error(`no figure "${id}" on the board`);
      return figures[id];
    },
    async sync(state) {
      seen.synced.push(state);
    },
    bubble: (id, text, at, ms) => seen.bubbles.push({ id, text, at, ms }),
    emoteAt: (who, emote, at) => seen.emotes.push({ who, emote, at }),
    catchUp: (ids) => seen.caught.push(...ids),
    hold: (ids) => ids.forEach((id) => seen.busy.set(id, (seen.busy.get(id) || 0) + 1)),
    release: (ids) => ids.forEach((id) => seen.busy.set(id, seen.busy.get(id) - 1)),
  };
}

const motion = (gx, gz) => ({ gx, gz, yawFrom: 0, yawTo: 0, turnStart: 0 });
const state = { v: 3, zone: "dev", figures: [], ground: [] };

test("a chat turns both to face each other and pops their lines", async () => {
  const nib = { id: "nib", motion: motion(1, 1) };
  const gorp = { id: "gorp", motion: motion(3, 1) };
  const board = fakeBoard({ nib, gorp });
  await makeCues(board)({
    kind: "cue",
    cue: "chat",
    who: "nib",
    with: "gorp",
    lines: LINES,
    seq: 5,
    state,
  });
  assert.notEqual(nib.motion.yawTo, gorp.motion.yawTo);
  assert.deepEqual(
    board.seen.bubbles.map((b) => [b.id, b.text, b.at, b.ms]),
    chatScript(LINES).map((line) => [line.side ? "gorp" : "nib", line.text, line.at, line.ms]),
  );
  assert.deepEqual(board.seen.synced, [state]);
});

test("an ambient cue does not hold the queue, and its figures catch up when it ends", async () => {
  const maple = { id: "maple", motion: motion(1, 1) };
  const board = fakeBoard({ maple });
  let ended = false;
  const slow = {
    kind: "cue",
    cue: "chat",
    who: "maple",
    with: "ghost",
    lines: ["Hello?", "Boo."],
    ambient: true,
    state,
  };
  const played = makeCues(board)(slow).then(() => (ended = true));
  await played;
  assert.ok(ended);
  assert.deepEqual(board.seen.synced, [state]);
  await new Promise((done) => setTimeout(done, 10));
  assert.equal(board.seen.busy.get("maple"), 0);
});

test("a chat with no lines is an error, never empty bubbles", async () => {
  const board = fakeBoard({
    nib: { id: "nib", motion: motion(1, 1) },
    gorp: { id: "gorp", motion: motion(2, 1) },
  });
  const beat = { kind: "cue", cue: "chat", who: "nib", with: "gorp", lines: [], state };
  await assert.rejects(makeCues(board)(beat), /no lines/);
  assert.deepEqual(board.seen.bubbles, []);
});

test("the bubbles are hidden on every screen but play (a line showed over the host's title)", () => {
  const base = readFileSync(new URL("../../web/css/base.css", import.meta.url), "utf8");
  assert.match(base, /body:not\(\[data-view="play"\]\) \.fig-bubbles \{\s*visibility: hidden;/);
});

test("a brush-off names each line's speaker, and the starter's emote comes with its last line", async () => {
  const nib = { id: "nib", motion: motion(1, 1) };
  const gorp = { id: "gorp", motion: motion(3, 1) };
  const board = fakeBoard({ nib, gorp });
  const lines = ["Gorp. Status of the strategic assets?", "Busy. Busy!", "Rude. Noted in the ledger."];
  const beat = {
    kind: "cue",
    cue: "chat",
    who: "nib",
    with: "gorp",
    lines,
    by: ["nib", "gorp", "nib"],
    emote: "angry",
  };
  await makeCues(board)({ ...beat, state });
  const script = chatScript(lines);
  assert.deepEqual(
    board.seen.bubbles.map((b) => [b.id, b.text]),
    [
      ["nib", lines[0]],
      ["gorp", lines[1]],
      ["nib", lines[2]],
    ],
  );
  assert.deepEqual(board.seen.emotes, [{ who: "nib", emote: "angry", at: script[2].at }]);
});

test("a snub with nobody to talk to stays over the starter and turns nobody", async () => {
  const nib = { id: "nib", motion: motion(1, 1) };
  const board = fakeBoard({ nib });
  const lines = ["Gorp. Status of the strategic assets?", "Hmph. Gone to acquire, I suppose."];
  await makeCues(board)({
    kind: "cue",
    cue: "chat",
    who: "nib",
    lines,
    by: ["nib", "nib"],
    emote: "think",
    state,
  });
  assert.deepEqual(
    board.seen.bubbles.map((b) => b.id),
    ["nib", "nib"],
  );
  assert.equal(nib.motion.yawTo, 0);
  assert.equal(board.seen.emotes[0].at, chatScript(lines)[1].at);
});

test("chat emote timers pause with the play clock and cancel on clear (dispose)", () => {
  const { clock, time } = fakeClock();
  const fired = [];
  const timers = makeEmoteTimers((who, name) => fired.push([who, name]), { clock });
  timers.schedule("nib", "angry", 1000);
  time.advance(400);
  clock.hold();
  time.advance(60000);
  assert.deepEqual(fired, [], "emote must not fire while table is paused");
  clock.release();
  time.advance(599);
  assert.deepEqual(fired, []);
  time.advance(1);
  assert.deepEqual(fired, [["nib", "angry"]]);

  timers.schedule("gorp", "think", clock.now() + 500);
  timers.clear();
  time.advance(1000);
  assert.deepEqual(fired, [["nib", "angry"]], "cleared timers do not fire after dispose");
});
