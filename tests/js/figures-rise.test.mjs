// A figure that comes round at the end of a fight (the "rise" cue, docs/contracts.md section 3) gets up on the
// board, with a green "+N" and its health arc at the new hp: never by a plain state sync (join review finding 6).
import assert from "node:assert/strict";
import test from "node:test";

import { rise } from "../../web/js/board/figures/cue-life.js";

function fakeBoard() {
  const f = { id: "roman", snap: { id: "roman", hp: 0 }, motion: { down: true, downStart: 0 } };
  const board = { pops: [], ready: async () => f, now: () => 1000 };
  board.pop = (id, what, n) => board.pops.push([id, what, n]);
  return { board, f };
}

test("a downed figure that comes round gets up, shows +1 and its arc reads the new hp", async () => {
  const { board, f } = fakeBoard();
  const state = { figures: [{ id: "roman", hp: 1, down: false }] };
  await rise(board, { cue: "rise", who: "roman", amount: 1, state, ms: 0 });
  assert.equal(f.motion.down, false);
  assert.equal(f.motion.upStart, 1000);
  assert.deepEqual(board.pops, [["roman", "heal", 1]]);
  assert.equal(f.snap.hp, 1);
});
