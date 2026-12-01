// The ends of a creature in an act whose defeat is slay (game/rules/defeat.py; docs/contracts.md section 3): the
// `slain` cue (it falls, lies a moment, fades out and is gone) and the `rested` cue (a pale light rises through
// it, it fades out and is gone). No paper pages, nothing flies anywhere.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import { LIE_MS, fallMs, slain } from "../../web/js/board/figures/cue-end.js";
import { TIP } from "../../web/js/board/figures/motion.js";
import { CUES, leaves } from "../../web/js/board/figures/cue-rules.js";
import { CUE_NAMES } from "../../web/js/board/figures/cues.js";
import { FADE_AT, REST_MS, restAt } from "../../web/js/board/figures/rest-looks.js";

const list = JSON.parse(
  readFileSync(new URL("../../web/js/board/figures/cues.json", import.meta.url), "utf8"),
);
const tick = () => new Promise((done) => setTimeout(done, 10));

function fakeBoard() {
  const f = { id: "nib", snap: { id: "nib", holds: {} }, motion: { down: false } };
  const board = {
    removed: [],
    ground: new Map(),
    now: () => 5000,
    ready: async () => f,
    where: () => ({ x: 1, z: 1, h: 1 }),
    remove: (id) => board.removed.push(id),
  };
  return { board, f };
}

test("slain and rested are cues of the list, with handlers, and take the figure off the board", () => {
  for (const cue of ["slain", "rested"]) {
    assert.ok(list.cues[cue] && CUES.includes(cue) && CUE_NAMES.includes(cue) && leaves(cue), cue);
    assert.ok(!/page/i.test(list.cues[cue]), `${cue} says nothing of pages`);
  }
});

test("a slain creature falls at once, lies a moment, then fades out and is gone", async () => {
  const { board, f } = fakeBoard();
  const played = slain(board, { cue: "slain", who: "nib", ms: 0, state: { figures: [], ground: [] } });
  await tick();
  assert.equal(f.motion.down, true);
  assert.equal(f.motion.downStart, 5000);
  assert.equal(board.removed.length, 0); // still lying there while it falls
  for (let i = 0; i < 200 && !f.fade; i++) await tick();
  assert.equal(f.fade?.kind, "fade");
  f.fade.done();
  await played;
  assert.deepEqual(board.removed, ["nib"]);
  assert.ok(LIE_MS >= 800 && LIE_MS <= 1500); // "lies about a second"
});

test("a slain creature lies once its fall clip is over, or after the tip when it has none", () => {
  assert.equal(fallMs({}), TIP);
  assert.equal(fallMs({ body: { template: { rig: { lengths: { fall: 1800 } } } } }), 1800);
});

test("the pale light of a creature laid to rest rises from its feet up through it and goes out", () => {
  assert.ok(restAt(0).y <= 0.05 && restAt(0).glow === 0);
  assert.ok(restAt(0.5).y > 0.4 && restAt(0.5).y < 1 && restAt(0.5).glow === 1);
  assert.ok(restAt(1).y > 1.1 && restAt(1).glow < 1e-9);
  for (let p = 0; p < 0.9; p += 0.1) assert.ok(restAt(p + 0.1).y > restAt(p).y);
  assert.ok(FADE_AT > 0.3 && FADE_AT < 0.8 && REST_MS >= 1500); // it fades while the light is in it
});
