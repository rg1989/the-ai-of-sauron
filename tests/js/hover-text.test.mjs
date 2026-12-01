// The name and the hint under the pointer (web/js/ui/hover-text.js): one rule for figures, ground items, doors,
// ways out and named objects; a watching screen shows names only.
import assert from "node:assert/strict";
import test from "node:test";

import { hoverText } from "../../web/js/ui/hover-text.js";

const state = (extra = {}) => ({
  seats: [
    { id: 1, hero: "roman", played_by: "host" },
    { id: 2, hero: "nina", played_by: "guest" },
  ],
  figures: [
    { id: "roman", name: "Roman", side: "hero", cell: [10, 20] },
    { id: "nina", name: "Nina", side: "hero", cell: [12, 20] },
    { id: "maple", name: "Maple", side: "neutral", cell: [14, 20] },
    { id: "nib", name: "Nib", side: "foe", cell: [11, 22] },
  ],
  ground: [
    { id: "g1", item: "pie", cell: [11, 21] },
    { id: "g2", item: "pie", cell: [30, 30] },
  ],
  fight: null,
  ...extra,
});
const figure = (id, name) => ({ kind: "figure", id, name });
const item = (id) => ({ kind: "item", id, name: "pie" });

test("outside a fight a person or creature is someone to talk to", () => {
  assert.deepEqual(hoverText(figure("maple", "Maple"), { state: state(), seat: 1 }), {
    name: "Maple",
    hint: "Talk to Maple",
    action: "talk",
  });
  const nib = hoverText(figure("nib", "Nib"), { state: state(), seat: 1 });
  assert.deepEqual([nib.hint, nib.action], ["Attack Nib", "attack"]); // a foe: a click attacks (SPEC 8a)
});

test("my own hero has no label (its plate names it: play-3 'Roman' twice); another hero, where a click walks me", () => {
  const own = hoverText(figure("roman", "Roman"), { state: state(), seat: 1 });
  assert.equal(own.name, "");
  assert.equal(own.hint, "");
  assert.equal(hoverText(figure("nina", "Nina"), { state: state(), seat: 1 }).hint, "Walk over to Nina");
});

test("on my turn in a fight a foe is to attack and, with a heal chosen, a friend to heal", () => {
  const fighting = state({ fight: { current: "roman", order: ["roman", "nib", "nina"] } });
  assert.equal(hoverText(figure("nib", "Nib"), { state: fighting, seat: 1 }).hint, "Attack Nib");
  const heal = { id: "healing-word", heals: true };
  assert.equal(
    hoverText(figure("nina", "Nina"), { state: fighting, seat: 1, attack: heal }).hint,
    "Heal Nina",
  );
  assert.equal(hoverText(figure("nib", "Nib"), { state: fighting, seat: 2 }).hint, "");
});

test("a thing beside my hero is to pick up; farther, I walk over first", () => {
  assert.equal(hoverText(item("g1"), { state: state(), seat: 1 }).hint, "Pick up the pie");
  assert.equal(hoverText(item("g2"), { state: state(), seat: 1 }).hint, "Walk over and pick up the pie");
  const fighting = state({ fight: { current: "roman" } });
  assert.match(hoverText(item("g2"), { state: fighting, seat: 1 }).hint, /walk next to it first/);
});

test("a door, a way out or a named object brings its own hint from the board", () => {
  const door = { kind: "door", name: "the Inkwell Tower's door", hint: "Open the Inkwell Tower's door" };
  assert.deepEqual(hoverText(door, { state: state(), seat: 1 }), {
    name: "the Inkwell Tower's door",
    hint: "Open the Inkwell Tower's door",
    action: "door",
  });
});

test("a watching screen shows names only", () => {
  const door = { kind: "exit", name: "the old well", hint: "Go down the old well" };
  assert.equal(hoverText(door, { state: state(), seat: null }).hint, "");
  assert.equal(hoverText(figure("maple", "Maple"), { state: state(), seat: null }).hint, "");
  assert.equal(hoverText(item("g1"), { state: state(), seat: null }).name, "pie");
});

test("nothing under the pointer has no name: a click there does nothing", () => {
  assert.deepEqual(hoverText(null, { state: state(), seat: 1 }), { name: "", hint: "", action: "no" });
  assert.equal(hoverText(null, { state: null, seat: 1 }), null);
});

test("another player's hero outside a fight says a click walks over to them (play-1)", () => {
  const state = {
    phase: "play",
    fight: null,
    seats: [
      { id: 1, hero: "roman" },
      { id: 2, hero: "nina" },
    ],
    figures: [
      { id: "roman", name: "Roman", side: "hero", cell: [1, 1] },
      { id: "nina", name: "Nina", side: "hero", cell: [3, 1] },
    ],
  };
  const shown = hoverText({ kind: "figure", id: "nina", name: "Nina" }, { state, seat: 1 });
  assert.equal(shown.hint, "Walk over to Nina");
});

// play-3 h10: in a fight the well's label still read "Go down the old well to the Underburrow" beside a no icon.
test("in a fight a way out says it is shut until the fight is over", () => {
  const way = { kind: "exit", name: "The old well", hint: "Go down the old well to the Underburrow" };
  const fight = { fight: { order: ["roman", "nib"], at: 0, current: "roman", round: 1 } };
  const shown = hoverText(way, { state: state(fight), seat: 1 });
  assert.equal(shown.action, "no");
  assert.equal(shown.hint, "Not while a fight is on");
});

test("with a buff aimed at a friend chosen, a friend under the pointer names the spell", () => {
  const fighting = state({ fight: { current: "roman", order: ["roman", "nib", "nina"] } });
  const bless = { id: "bless", name: "Bless", aim: "friend", heals: false };
  const nina = hoverText(figure("nina", "Nina"), { state: fighting, seat: 1, attack: bless });
  assert.deepEqual([nina.hint, nina.action], ["Bless on Nina", "aim"]); // no group given: not a spell's reticle
});

test("a figure's spells and dice are said under its name, for a foe too, and on a watching screen", () => {
  const s = state();
  s.figures[3].effects = [{ spell: "bane", name: "Bane", by: "nina", kind: "bane" }];
  s.figures[0].concentrating = "bless";
  s.figures[0].effects = [{ spell: "bless", name: "Bless", by: "roman", kind: "bless" }];
  assert.equal(hoverText(figure("nib", "Nib"), { state: s, seat: 1 }).marks, "Bane, from Nina");
  assert.equal(hoverText(figure("nib", "Nib"), { state: s, seat: null }).marks, "Bane, from Nina");
  assert.equal(
    hoverText(figure("roman", "Roman"), { state: s, seat: 2 }).marks,
    "Bless, from Roman · Concentrating on Bless",
  );
  assert.equal(hoverText(figure("maple", "Maple"), { state: s, seat: 1 }).marks, undefined);
});

// docs/sight-and-sneak.md section 5: Shift over a foe shows what it watches; its label says so.
test("a hostile's label adds a line: hold Shift to see what it sees; nobody else's does", () => {
  const nib = hoverText(figure("nib", "Nib"), { state: state(), seat: 1 });
  assert.equal(nib.watch, "Hold Shift: what it sees");
  const fighting = state({ fight: { current: "nina", order: ["roman", "nib", "nina"] } });
  assert.equal(
    hoverText(figure("nib", "Nib"), { state: fighting, seat: 1 }).watch,
    "Hold Shift: what it sees",
  );
  assert.equal(hoverText(figure("maple", "Maple"), { state: state(), seat: 1 }).watch, undefined);
  assert.equal(hoverText(figure("nina", "Nina"), { state: state(), seat: 1 }).watch, undefined);
  assert.equal(hoverText(figure("nib", "Nib"), { state: state(), seat: null }).watch, undefined); // watching
});

test("while Shift is held the line goes: the overlay is the answer", () => {
  const held = hoverText(figure("nib", "Nib"), { state: state(), seat: 1, shift: true });
  assert.equal(held.watch, undefined);
  assert.equal(held.name, "Nib");
});

// Review finding 11: a heal or buff may be used on my own hero (decision 19), so the label says so, as over a friend.
test("with a heal or a buff chosen, my own hero is named and says what a click does", () => {
  const fighting = state({ fight: { current: "roman", order: ["roman", "nib", "nina"] } });
  const heal = { id: "cure-wounds", title: "Cure Wounds", aim: "friend", heals: true };
  const own = hoverText(figure("roman", "Roman"), { state: fighting, seat: 1, attack: heal });
  assert.deepEqual([own.name, own.hint], ["Roman", "Heal Roman"]);
  const armor = { id: "mage-armor", title: "Mage Armor", aim: "friend" };
  const calm = hoverText(figure("roman", "Roman"), { state: state(), seat: 1, attack: armor });
  assert.deepEqual([calm.name, calm.hint], ["Roman", "Mage Armor on Roman"]);
  const bolt = { id: "fire-bolt", title: "Fire Bolt", aim: "foe" };
  const none = hoverText(figure("roman", "Roman"), { state: fighting, seat: 1, attack: bolt });
  assert.deepEqual([none.name, none.hint], ["", ""]); // a foe entry is not for my hero: its plate names it
});

// Owner, 2026-11-22: a way he cannot take shows the barred circle and says so under its name.
test("a shut way out shows the no icon and says it cannot be taken yet", () => {
  const way = { kind: "exit", name: "The Carrow Pass road", hint: "Go to the pass", shut: "The rockfall." };
  const shown = hoverText(way, { state: state(), seat: 1 });
  assert.equal(shown.action, "no");
  assert.equal(shown.hint, "You can't go this way yet");
});
