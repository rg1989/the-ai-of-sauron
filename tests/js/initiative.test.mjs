// The turn reel (ui/initiative.js): the current fighter in the middle; the two who really acted before it at the
// left, fading; at the right everyone still to act in a full round, then two of the round after, fading. No rounds
// are named. A fighter that left the board never comes again.
import { test } from "node:test";
import assert from "node:assert/strict";
import { reelOf, faceOf, rememberTurn } from "../../web/js/ui/initiative.js";

const entry = (id, current = false, gone = false) => ({
  id,
  name: id,
  side: "foe",
  current,
  gone,
  hero: false,
  model: `m/${id}`,
});

const ids = (list) => list.map((one) => (one ? [one.entry.id, one.fade] : null));

test("the current one is in the middle, a full round after it, then two of the next round fading", () => {
  const strip = [entry("roman"), entry("gorp"), entry("nina", true), entry("nib")];
  const reel = reelOf(strip, []);
  assert.equal(reel.current.id, "nina");
  assert.deepEqual(ids(reel.future), [
    ["nib", 0],
    ["roman", 0],
    ["gorp", 0],
    ["nina", 1],
    ["nib", 2],
  ]);
  // the left as long as the right: grey empty circles where nobody acted yet
  assert.deepEqual(reel.past, [null, null, null, null, null]);
});

test("a short round is padded at the right too, so both sides of the frame hold as many circles", () => {
  const strip = [entry("roman", true), entry("gorp")];
  const reel = reelOf(strip, ["gorp"]);
  assert.deepEqual(ids(reel.future), [
    ["gorp", 0],
    ["roman", 1],
    ["gorp", 2],
  ]);
  assert.deepEqual(ids(reel.past), [null, null, ["gorp", 1]]);
});

test("the left holds the two who really acted before, the older one fainter", () => {
  const strip = [entry("roman"), entry("gorp", true), entry("nina")];
  const reel = reelOf(strip, ["nina", "roman"]);
  assert.deepEqual(ids(reel.past), [null, null, ["nina", 2], ["roman", 1]]);
});

test("a fighter gone from the board never comes again; the queue is read anew every turn", () => {
  const strip = [entry("roman", true), entry("gorp", false, true), entry("nina")];
  assert.deepEqual(
    ids(reelOf(strip, []).future).map((one) => one[0]),
    ["nina", "roman", "nina"],
  );
});

test("the history keeps the last two currents, adds one only when the turn moved, and forgets a new fight", () => {
  let memory = rememberTurn({ fight: null, ids: [] }, "f1", 1, "roman");
  memory = rememberTurn(memory, "f1", 1, "roman");
  assert.deepEqual(memory.ids, []);
  memory = rememberTurn(memory, "f1", 1, "nina"); // "nina" sorts before "roman": still a later turn
  assert.deepEqual(memory.ids, ["roman"]);
  memory = rememberTurn(memory, "f1", 1, "gorp");
  memory = rememberTurn(memory, "f1", 2, "roman");
  assert.deepEqual(memory.ids, ["nina", "gorp"]);
  assert.equal(memory.moved, true);
  assert.deepEqual(rememberTurn(memory, "f2", 1, "roman").ids, []);
  assert.deepEqual(rememberTurn(memory, "f1", 1, "roman").ids, [], "a round going back is a new fight");
});

test("a hero shows its portrait, another figure the face of its model, one with no model none", () => {
  assert.equal(
    faceOf({ id: "roman", hero: true, model: "heroes/roman" }),
    "/art/portraits/runaway-bestiary/roman.jpg",
  );
  assert.equal(
    faceOf({ id: "nib", hero: false, model: "runaway-bestiary/nib" }),
    "/art/faces/runaway-bestiary/nib.jpg",
  );
  assert.equal(faceOf({ id: "nib", hero: false, model: null }), null);
});
