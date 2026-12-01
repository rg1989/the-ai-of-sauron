// The music does not flicker (web/js/play/music-mood.js): the snapshot's word goes up at once (a foe in sight, a
// fight, a boss), but the music follows it down only once the lower word has held for HOLD game events: shown
// states with a new version or beat (v, seq). The same state shown again is no event. The end of a fight is the
// event itself: the music comes down with it, even when nothing happens after (docs/notes/loose-ends.md, piece 5).
// Seeded events, no clock.
import { test } from "node:test";
import assert from "node:assert/strict";
import { HOLD, makeMoodHold } from "../../web/js/play/music-mood.js";

function feed(hold, words) {
  return words.map((word, n) => hold(word, { v: n + 1, seq: n + 1 }));
}

test("the music goes up at once", () => {
  const hold = makeMoodHold();
  assert.deepEqual(feed(hold, ["explore", "danger", "fight", "boss"]), [
    "explore",
    "danger",
    "fight",
    "boss",
  ]);
});

test("the end of a fight brings the music down at once, though nothing happens after it", () => {
  const hold = makeMoodHold();
  assert.deepEqual(feed(hold, ["explore", "fight", "fight", "explore"]), [
    "explore",
    "fight",
    "fight",
    "explore",
  ]);
  const boss = makeMoodHold();
  assert.deepEqual(feed(boss, ["boss", "explore"]), ["boss", "explore"]);
});

test("a fight that ends with a foe still in sight comes down to danger at once, then holds it", () => {
  assert.equal(HOLD, 3);
  const hold = makeMoodHold();
  const heard = feed(hold, ["fight", "danger", "explore", "explore", "explore"]);
  assert.deepEqual(heard, ["fight", "danger", "danger", "danger", "explore"]);
});

test("the end of a fight shown again is still the one event: it does not come down without a new state", () => {
  const hold = makeMoodHold();
  hold("fight", { v: 1, seq: 1 });
  assert.equal(hold("explore", { v: 1, seq: 1 }), "fight"); // the same state: no event
  assert.equal(hold("explore", { v: 2, seq: 2 }), "explore");
});

test("a foe that steps in and out of sight does not flicker the music", () => {
  const hold = makeMoodHold();
  const heard = feed(hold, ["explore", "danger", "explore", "danger", "explore", "explore", "explore"]);
  assert.deepEqual(heard, ["explore", "danger", "danger", "danger", "danger", "danger", "explore"]);
});

test("going down it lands on the latest word, not on the one in between", () => {
  const again = makeMoodHold();
  assert.deepEqual(feed(again, ["boss", "fight", "fight", "fight"]), ["boss", "boss", "boss", "fight"]);
  const ended = makeMoodHold();
  assert.deepEqual(feed(ended, ["boss", "fight", "danger"]), ["boss", "boss", "danger"]); // the fight ended
});

test("the same state shown again is no game event", () => {
  const hold = makeMoodHold();
  hold("danger", { v: 1, seq: 1 });
  const same = { v: 2, seq: 2 };
  assert.equal(hold("explore", same), "danger");
  assert.equal(hold("explore", same), "danger");
  assert.equal(hold("explore", same), "danger");
  assert.equal(hold("explore", { v: 2, seq: 3 }), "danger"); // a new beat is an event
  assert.equal(hold("explore", { v: 3, seq: 3 }), "explore");
});

test("no word (the menus, a new game) starts again from explore at once", () => {
  const hold = makeMoodHold();
  hold("fight", { v: 1, seq: 1 });
  assert.equal(hold(null, { v: 2, seq: 2 }), "explore");
  assert.equal(hold(undefined, { v: 3, seq: 3 }), "explore");
});
