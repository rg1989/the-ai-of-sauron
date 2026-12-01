import assert from "node:assert/strict";
import test from "node:test";

import { EMOTES, clipFor, emoteMs, moveAt } from "../../web/js/board/figures/emote-moves.js";

test("every emote has clips to try, a figurine move and a longest time", () => {
  for (const id of Object.keys(EMOTES)) {
    const e = EMOTES[id];
    assert.ok(e.clips.length && e.ms > 0, id);
    assert.notDeepEqual(moveAt(e.move, 0.5), moveAt(null, 0), `${id} moves a figure with no clip`);
  }
  assert.ok(EMOTES.laugh && EMOTES.wave && EMOTES.bow && EMOTES.cheer && EMOTES.scared);
});

test("the seed picks one of the emote's clips the figure has, the same on every screen", () => {
  const roman = new Set(["laugh_01", "laugh_02", "cheer"]);
  assert.equal(clipFor("laugh", roman, 0), "laugh_01");
  assert.equal(clipFor("laugh", roman, 1), "laugh_02");
  assert.equal(clipFor("laugh", roman, 7), "laugh_02");
  assert.equal(clipFor("bow", roman, 0), null);
  assert.equal(clipFor("bow", null, 0), null);
  assert.equal(clipFor("nonsense", roman, 0), null);
});

test("a long clip is cut at the emote's length; a short one plays whole", () => {
  assert.equal(emoteMs("clap", 13667), EMOTES.clap.ms);
  assert.equal(emoteMs("laugh", 2000), 2000);
  assert.equal(emoteMs("laugh", 0), EMOTES.laugh.ms);
});

test("a figurine move rests at both ends and never jumps", () => {
  for (const id of Object.keys(EMOTES)) {
    const move = EMOTES[id].move;
    assert.deepEqual(moveAt(move, 0), moveAt(null, 0));
    assert.deepEqual(moveAt(move, 1), moveAt(null, 0));
    const near = moveAt(move, 0.995);
    assert.ok(Math.abs(near.up) < 0.03 && Math.abs(near.side) < 0.03 && Math.abs(near.pitch) < 0.03, id);
  }
  assert.ok(moveAt("jump", 0.25).up > 0.2);
  assert.ok(moveAt("bow", 0.4).pitch > 0.3);
  assert.ok(Math.abs(moveAt("spin", 0.5).spin - Math.PI) < 0.01);
});
