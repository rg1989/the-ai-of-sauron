// A walk of several figures at once (docs/contracts.md section 3: "moves"): the board holds and plays them all.
import assert from "node:assert/strict";
import test from "node:test";

import { checkBeat, movesOf, whoList } from "../../web/js/board/figures/cue-rules.js";

const together = {
  kind: "cue",
  cue: "walk",
  moves: [
    {
      who: "snikk",
      path: [
        [1, 1],
        [2, 1],
      ],
    },
    {
      who: "fizzwick",
      path: [
        [1, 2],
        [2, 2],
      ],
    },
  ],
};

test("a walk with moves names every figure that walks", () => {
  assert.deepEqual(whoList(together), ["snikk", "fizzwick"]);
  assert.doesNotThrow(() => checkBeat(together));
});

test("moves of a walk: its moves, or its one figure and path", () => {
  assert.equal(movesOf(together).length, 2);
  const one = { kind: "cue", cue: "walk", who: "nib", path: [[3, 3]] };
  assert.deepEqual(movesOf(one), [{ who: "nib", path: [[3, 3]] }]);
  assert.deepEqual(movesOf({ kind: "cue", cue: "turn" }), []);
});
