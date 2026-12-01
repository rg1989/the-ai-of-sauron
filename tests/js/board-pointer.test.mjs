// The pointer over the board (web/js/ui/board-pointer.js): the walk square is drawn on plain ground a hero can walk
// to, and none while an entry is chosen, for a click then walks nowhere (the critic on two screens).
import { test } from "node:test";
import assert from "node:assert/strict";
import { hoverAt } from "../../web/js/ui/board-pointer.js";

function live(aiming) {
  const drawn = [];
  const zone = { width: 10, height: 10, rows: Array(10).fill(".........."), legend: { ".": "floor-stone" } };
  return {
    drawn,
    shown: { map: {} },
    aiming: () => aiming,
    figures: { hover: () => null },
    board: {
      zone: () => zone,
      hover: () => null,
      cellAt: () => [4, 5],
      setHover: (cell) => drawn.push(cell),
      setArea: () => {},
    },
  };
}

test("plain ground under the pointer gets the walk square; with an entry chosen it gets none", () => {
  const free = live(false);
  assert.deepEqual(hoverAt(free, 100, 100), { kind: "ground", cell: [4, 5], walkable: true });
  assert.deepEqual(free.drawn, [[4, 5]]);
  const aiming = live(true);
  assert.equal(hoverAt(aiming, 100, 100).kind, "ground");
  assert.deepEqual(aiming.drawn, [null]);
});
