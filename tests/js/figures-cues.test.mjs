import assert from "node:assert/strict";
import test from "node:test";

import { makeCues } from "../../web/js/board/figures/cues.js";

// A board with no scene: it knows the figures by id and records what the cues ask of it.
function fakeBoard({ figures = {}, syncFails = false } = {}) {
  const seen = { synced: [], turns: [], busy: new Map() };
  const board = {
    seen,
    now: () => 0,
    figure: (id) => figures[id],
    async ready(id) {
      if (!figures[id]) throw new Error(`no figure "${id}" on the board`);
      return figures[id];
    },
    async sync(state) {
      seen.synced.push(state);
      if (syncFails) throw new Error("a model did not load");
    },
    setTurn: (id) => seen.turns.push(id),
    hold: (ids) => ids.forEach((id) => seen.busy.set(id, (seen.busy.get(id) || 0) + 1)),
    release: (ids) => ids.forEach((id) => seen.busy.set(id, seen.busy.get(id) - 1)),
  };
  return board;
}

const state = { v: 9, zone: "dev", figures: [], ground: [] };

test("a played cue takes its beat's state after it", async () => {
  const board = fakeBoard();
  await makeCues(board)({ kind: "cue", cue: "turn", who: "nib", state });
  assert.deepEqual(board.seen.turns, ["nib"]);
  assert.deepEqual(board.seen.synced, [state]);
});

test("a cue the board cannot play still takes its beat's state, then rejects", async () => {
  const board = fakeBoard();
  const cue = makeCues(board);
  await assert.rejects(cue({ kind: "cue", cue: "dance", who: "nib", state }), /no cue "dance"/);
  await assert.rejects(cue({ kind: "cue", cue: "hit", who: "ghost", state }), /no figure "ghost"/);
  assert.deepEqual(board.seen.synced, [state, state]);
  assert.equal(board.seen.busy.get("ghost"), 0); // the figure is free again
});

test("after a failed cue its figures are armed again from the state", async () => {
  const roman = { id: "roman", armed: "[{}]" };
  const maple = { id: "maple", armed: "[{}]", motion: {} };
  const board = fakeBoard({ figures: { roman, maple } });
  const beat = { kind: "cue", cue: "walk", who: "maple", to: "roman", path: [], state };
  await assert.rejects(makeCues(board)(beat), /no path/);
  assert.equal(maple.armed, null);
  assert.equal(roman.armed, null);
});

test("a state that fails to sync does not hide the cue's own error", async () => {
  const board = fakeBoard({ syncFails: true });
  const cue = makeCues(board);
  await assert.rejects(cue({ kind: "cue", cue: "hit", who: "ghost", state }), /no figure "ghost"/);
  await assert.rejects(cue({ kind: "cue", cue: "turn", who: null, state }), /did not load/);
});

test("a beat with no state syncs nothing", async () => {
  const board = fakeBoard();
  await assert.rejects(makeCues(board)({ kind: "cue", cue: "hit", who: "ghost" }), /no figure/);
  assert.deepEqual(board.seen.synced, []);
});
