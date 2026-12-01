// The `fade` cue (docs/notes/last-look.md piece 6): a creature that leaves by a bargain, or is let go, in an act
// whose defeat is slay drops everything and fades out where it stands: no pale light rises through it (that is the
// `rested` cue of the laid to rest), nothing falls, nothing flies.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import { fade } from "../../web/js/board/figures/cue-end.js";
import { CUES, leaves } from "../../web/js/board/figures/cue-rules.js";
import { CUE_NAMES } from "../../web/js/board/figures/cues.js";

const list = JSON.parse(
  readFileSync(new URL("../../web/js/board/figures/cues.json", import.meta.url), "utf8"),
);
const tick = () => new Promise((done) => setTimeout(done, 10));

test("fade is a cue of the list, with a handler, and takes the figure off the board", () => {
  assert.ok(list.cues.fade && CUES.includes("fade") && CUE_NAMES.includes("fade") && leaves("fade"));
  assert.ok(!/light|page/i.test(list.cues.fade), "it says nothing of a light or of pages");
});

test("a creature let go fades out where it stands: no light, no fall, then it is gone", async () => {
  const f = { id: "sabine", snap: { id: "sabine", holds: {} }, motion: { down: false } };
  const lights = [];
  const board = {
    removed: [],
    ground: new Map(),
    now: () => 5000,
    ready: async () => f,
    where: () => ({ x: 1, z: 1, h: 1 }),
    remove: (id) => board.removed.push(id),
    vfx: { add: (thing) => lights.push(thing) },
  };
  const played = fade(board, { cue: "fade", who: "sabine", state: { figures: [], ground: [] } });
  for (let i = 0; i < 200 && !f.fade; i++) await tick();
  assert.equal(f.fade?.kind, "fade");
  assert.equal(f.motion.down, false);
  assert.deepEqual(lights, []);
  f.fade.done();
  await played;
  assert.deepEqual(board.removed, ["sabine"]);
});
