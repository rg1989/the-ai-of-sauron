// The action cursors (web/js/ui/cursors.js): what a click on the thing under the pointer asks for picks the cursor
// and the label's icon; one registry, one entry an action. And the ground a click walks to (web/js/ui/walkable.js).
import assert from "node:assert/strict";
import test from "node:test";

import { ACTIONS, actionOf, cursorOf, iconOf } from "../../web/js/ui/cursors.js";
import { knownAt, knownThing, walkableAt } from "../../web/js/ui/walkable.js";
import { cursorFor } from "../../web/js/ui/hover-label.js";

const state = (extra = {}) => ({
  phase: "play",
  seats: [
    { id: 1, hero: "roman" },
    { id: 2, hero: "nina" },
  ],
  figures: [
    { id: "roman", side: "hero", cell: [10, 20] },
    { id: "nina", side: "hero", cell: [12, 20] },
    { id: "maple", side: "neutral", cell: [14, 20] },
    { id: "folio", side: "friend", cell: [9, 20] },
    { id: "nib", side: "foe", cell: [11, 22] },
  ],
  ground: [
    { id: "g1", item: "pie", cell: [11, 21] },
    { id: "g2", item: "pie", cell: [30, 30] },
  ],
  fight: null,
  ...extra,
});
const at = (found, extra = {}, seat = 1, attack = null) =>
  actionOf(found, { state: state(extra), seat, attack });
const fig = (id) => ({ kind: "figure", id });
const FIGHT = { fight: { current: "roman", order: ["roman", "nib"] } };
const THEIRS = { fight: { current: "nib", order: ["roman", "nib"] } };

test("the eight actions each have a picture, a hotspot inside 32 pixels and a fallback keyword", () => {
  for (const name of ["attack", "talk", "door", "pickup", "look", "go", "walk", "no"]) {
    const entry = ACTIONS[name];
    assert.equal(entry.icon, name);
    assert.ok(entry.hotspot.every((v) => v >= 0 && v < 32));
    assert.match(entry.fallback, /^[a-z-]+$/);
  }
  assert.equal(cursorOf("attack"), "url(/img/cursors/attack.png) 3 3, crosshair");
  assert.equal(iconOf("talk"), "/img/cursors/talk-48.png");
  assert.equal(cursorOf("nothing"), "");
});

test("a sword on a hostile, a speech bubble on a person or a friendly creature", () => {
  assert.equal(at(fig("nib")), "attack");
  assert.equal(at(fig("nib"), FIGHT), "attack");
  assert.equal(at(fig("maple")), "talk");
  assert.equal(at(fig("folio")), "talk");
});

test("in a fight on another's turn every click is no; my own hero is no", () => {
  assert.equal(at(fig("nib"), THEIRS), "no");
  assert.equal(at(fig("nib"), { fight: { ...FIGHT.fight, action_used: true } }), "no"); // my blow is spent
  assert.equal(at({ kind: "ground", cell: [1, 1], walkable: true }, THEIRS), "no");
  assert.equal(at(fig("roman")), "no");
  assert.equal(at(fig("maple"), FIGHT), "no");
  assert.equal(at(fig("folio"), FIGHT, 1, { id: "cure", group: "spell", heals: true }), "cast"); // targeting.test
});

test("a door opens, a way out goes, a named thing is looked at, a thing on the ground is picked up", () => {
  assert.equal(at({ kind: "door", cell: [8, 14] }), "door");
  assert.equal(at({ kind: "exit", cell: [9, 25] }), "go");
  assert.equal(at({ kind: "exit", cell: [9, 25] }, FIGHT), "no"); // nobody travels in a fight
  assert.equal(at({ kind: "exit", cell: [9, 25], shut: "The rockfall." }), "no"); // a shut way: the barred circle
  assert.equal(at({ kind: "object", cell: [6, 9] }), "look");
  assert.equal(at({ kind: "item", id: "g1" }), "pickup");
  assert.equal(at({ kind: "item", id: "g2" }), "pickup"); // outside a fight the hero walks up first
  assert.equal(at({ kind: "item", id: "g2" }, FIGHT), "no"); // in a fight it must lie beside
});

test("footsteps on ground I can walk to, a barred circle elsewhere; a watcher has the plain cursor", () => {
  assert.equal(at({ kind: "ground", cell: [1, 1], walkable: true }), "walk");
  assert.equal(at({ kind: "ground", cell: [1, 1], walkable: false }), "no");
  assert.equal(at(null), "no");
  assert.equal(at(fig("nib"), {}, null), null);
  assert.equal(actionOf(fig("nib"), { state: state({ phase: "lobby" }), seat: 1 }), null);
});

test("the label's cursor is the action's; without one a hint still points", () => {
  assert.equal(cursorFor({ name: "Nib", hint: "Attack Nib", action: "attack" }), cursorOf("attack"));
  assert.equal(cursorFor({ name: "x", hint: "y" }), "pointer");
  assert.equal(cursorFor(null), "");
});

const ZONE = {
  width: 4,
  height: 2,
  rows: ["..#+", ".T.."],
  legend: { ".": "grass", "#": "wall", "+": "door", "T": "tree" },
};

test("the ground a click walks to: on the map, not a wall or a set, and seen before", () => {
  const seen = { phase: "play", map: { blocked: [[2, 1]], fog: { seen: "", known: "f7" } } }; // 11110111
  assert.equal(walkableAt(ZONE, seen, [0, 0]), true);
  assert.equal(walkableAt(ZONE, seen, [2, 0]), false); // a wall
  assert.equal(walkableAt(ZONE, seen, [3, 0]), true); // a door
  assert.equal(walkableAt(ZONE, seen, [1, 1]), false); // a tree, and never seen
  assert.equal(walkableAt(ZONE, seen, [2, 1]), false); // under a set
  assert.equal(walkableAt(ZONE, seen, [9, 0]), false); // off the map
  assert.equal(knownAt(null, 4, [1, 1]), true); // no fog: everything is known
  assert.equal(knownAt({ known: "f7" }, 4, [0, 1]), false);
});

test("a door on never-seen ground is not hovered; one the party has seen, or stands beside, is (play-1)", () => {
  const zone = { width: 4, height: 4 };
  const state = { map: { fog: { known: "8000" } } }; // only square [0, 0] is known
  assert.equal(knownThing({ kind: "door", cell: [3, 3] }, zone, state), false);
  assert.equal(knownThing({ kind: "exit", cell: [1, 1] }, zone, state), true); // beside a known square
  assert.equal(knownThing({ kind: "door", cell: [3, 3] }, zone, {}), true); // no fog: all known
  assert.equal(knownThing(null, zone, state), false);
});

// play-3 finding 16: the heal cursor was a plain pointer.
test("a heal has its own icon", async () => {
  const { cursorOf, iconOf } = await import("../../web/js/ui/cursors.js");
  assert.match(cursorOf("heal"), /url\(\/img\/cursors\/heal\.png\)/);
  assert.equal(iconOf("heal"), "/img/cursors/heal-48.png");
});

test("a foe with a bonus-action entry chosen is still a target after the action, unless it is spent", () => {
  const used = { fight: { ...FIGHT.fight, action_used: true } };
  const bonus = { id: "flurry", group: "feature", aim: "foe", cost: "bonus", spent: false };
  assert.equal(at(fig("nib"), used, 1, bonus), "aim");
  assert.equal(at(fig("nib"), used, 1, { ...bonus, spent: true }), "no");
});
