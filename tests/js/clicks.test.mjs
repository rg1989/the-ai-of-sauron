// What a click on the board asks the server: walk on the ground, attack a foe in a fight, travel through an exit
// (after a confirm). The screen never decides whether it is allowed: the server answers.
import { test } from "node:test";
import assert from "node:assert/strict";
import { NOT_YET, askFor, clickIntent, shutWhy } from "../../web/js/ui/clicks.js";

const base = {
  phase: "play",
  seats: [{ id: 1, hero: "roman", owner: "host", owner_name: "Roman", online: true, played_by: "host" }],
  figures: [
    { id: "roman", name: "Roman", side: "hero", cell: [8, 10] },
    { id: "gorp", name: "Gorp", side: "foe", cell: [12, 23] },
    { id: "maple", name: "Maple", side: "friend", cell: [14, 20] },
  ],
  fight: null,
  map: { zone: "thimblewick" },
};

// The exits come from the zone file (the board has it): the snapshot does not list them.
const exits = [{ cell: [9, 25], to: "The Underburrow (down the old well)", zone: "underburrow" }];

test("a click on the ground walks my hero there", () => {
  const intent = clickIntent(base, 1, { cell: [5, 6], figure: null }, exits);
  assert.deepEqual(intent, { route: "walk", body: { seat: 1, cell: [5, 6] } });
});

test("a click on a foe in a fight attacks it", () => {
  const fight = { ...base, fight: { order: ["roman", "gorp"], at: 0, current: "roman" } };
  const intent = clickIntent(fight, 1, { cell: [12, 23], figure: "gorp" }, exits);
  assert.deepEqual(intent, { route: "attack", body: { seat: 1, target: "gorp" } });
});

test("a click on a foe outside a fight attacks it: the blow starts the fight, the hero first (SPEC 8a)", () => {
  const intent = clickIntent(base, 1, { cell: [12, 23], figure: "gorp" }, exits);
  assert.deepEqual(intent, { route: "attack", body: { seat: 1, target: "gorp" } });
});

test("a click on a friend in a fight does not attack it", () => {
  const fight = { ...base, fight: { order: ["roman", "gorp"], at: 0, current: "roman" } };
  assert.equal(clickIntent(fight, 1, { cell: [14, 20], figure: "maple" }, exits).route, "walk");
});

test("a click on an exit square asks first, then travels the whole party", () => {
  const intent = clickIntent(base, 1, { cell: [9, 25], figure: null }, exits);
  assert.equal(intent.route, "travel");
  assert.deepEqual(intent.body, { seat: 1, exit: [9, 25] });
  assert.equal(intent.ask, "Go down the old well? The whole party goes.");
});

test("the question follows the exit's label: a way in brackets, or the place", () => {
  assert.equal(askFor({ to: "Thimblewick (up the old well)" }), "Go up the old well? The whole party goes.");
  assert.equal(
    askFor({ to: "The North Road to the Glimmerwood" }),
    "Go to The North Road to the Glimmerwood? The whole party goes.",
  );
  assert.equal(
    askFor({ to: "The Glimmerwood (the mine mouth)" }),
    "Go to The Glimmerwood (the mine mouth)? The whole party goes.",
  );
});

test("no seat or no cell: nothing to ask", () => {
  assert.equal(clickIntent(base, null, { cell: [5, 6] }, exits), null);
  assert.equal(clickIntent(base, 1, { cell: null, figure: null }, exits), null);
  assert.equal(clickIntent({ ...base, phase: "lobby" }, 1, { cell: [5, 6] }, exits), null);
});

test("a square that is no exit of the zone is a walk", () => {
  assert.equal(clickIntent(base, 1, { cell: [9, 25] }, []).route, "walk");
});

const fireBolt = { id: "fire-bolt", heals: false };
const heal = { id: "healing-word", heals: true };
const inFight = { ...base, fight: { order: ["roman", "gorp"], at: 0, current: "roman" } };

test("a click on a foe uses the chosen attack", () => {
  const intent = clickIntent(inFight, 1, { cell: [12, 23], figure: "gorp" }, exits, fireBolt);
  assert.deepEqual(intent.body, { seat: 1, target: "gorp", attack: "fire-bolt" });
  assert.equal(intent.uses, true); // one use lets go of the choice (play/controls.js)
});

test("with a heal chosen a click on a friend heals it; a foe is no target of it (targeting.test)", () => {
  const friend = clickIntent(inFight, 1, { cell: [14, 20], figure: "maple" }, exits, heal);
  assert.deepEqual(friend.body, { seat: 1, target: "maple", attack: "healing-word" });
  const self = clickIntent(inFight, 1, { cell: [8, 10], figure: "roman" }, exits, heal);
  assert.equal(self.body.target, "roman");
  const foe = clickIntent(inFight, 1, { cell: [12, 23], figure: "gorp" }, exits, heal);
  assert.equal(foe.route, undefined);
  assert.ok(foe.hint);
});

test("a click on a thing lying on the ground picks it up (the server walks up to it outside a fight)", () => {
  const intent = clickIntent(base, 1, { cell: [9, 10], figure: null, item: "g1" }, exits);
  assert.deepEqual(intent, { route: "pick_up", body: { seat: 1, item: "g1" } });
});

test("outside a fight a click on a person or creature starts my words to them", () => {
  assert.deepEqual(clickIntent(base, 1, { cell: [14, 20], figure: "maple" }, exits), { talk: "Maple, " });
});

test("a click on a hero outside a fight walks there, as before", () => {
  const intent = clickIntent(base, 1, { cell: [8, 10], figure: "roman" }, exits);
  assert.deepEqual(intent, { route: "walk", body: { seat: 1, cell: [8, 10] } });
});

test("in a fight a click on an exit asks nothing: the server says why not at once (play-1 finding 13)", () => {
  const fight = { ...base, fight: { order: ["roman", "gorp"], at: 0, current: "roman" } };
  const intent = clickIntent(fight, 1, { cell: [9, 25], figure: null }, exits);
  assert.equal(intent.route, "travel");
  assert.equal(intent.ask, undefined);
});

// play-2 finding 7: a click on the old well's shaft (J25, a square under the well's stones, beside the way out J26)
// walked the hero: in a fight it burned Nina's move under a "no" cursor; outside one it walked instead of asking.
const shaft = {
  ...base,
  map: {
    zone: "thimblewick",
    blocked: [
      [8, 24],
      [9, 24],
      [10, 24],
      [9, 26],
    ],
  },
};

test("a click on a blocked square of a way out's own stones is that way out: it asks", () => {
  const intent = clickIntent(shaft, 1, { cell: [9, 24], figure: null }, exits);
  assert.equal(intent.route, "travel");
  assert.deepEqual(intent.body, { seat: 1, exit: [9, 25] });
  assert.ok(intent.ask);
});

test("in a fight the well's stones never walk: the server says why not", () => {
  const fight = { ...shaft, fight: { order: ["roman", "gorp"], at: 0, current: "roman" } };
  const intent = clickIntent(fight, 1, { cell: [10, 24], figure: null }, exits);
  assert.equal(intent.route, "travel");
  assert.equal(intent.ask, undefined);
});

test("a free square beside a way out is still a walk", () => {
  assert.equal(clickIntent(shaft, 1, { cell: [8, 23], figure: null }, exits).route, "walk");
});

// docs/heroes.md section 2: an entry aims at a foe, a friend or the hero itself; a spell more than one slot level
// can cast sends the chosen level.
test("a buff aimed at a friend is cast on the friend clicked, never on a foe", () => {
  const bless = { id: "bless", aim: "friend", heals: false, slots: [1], slot: 1 };
  const friend = clickIntent(inFight, 1, { cell: [14, 20], figure: "maple" }, exits, bless);
  assert.deepEqual(friend.body, { seat: 1, target: "maple", attack: "bless" });
  const foe = clickIntent(inFight, 1, { cell: [12, 23], figure: "gorp" }, exits, bless);
  assert.equal(foe.route, undefined);
});

test("the chosen slot level goes with a spell only when more than one level could cast it", () => {
  const missile = { id: "magic-missile", aim: "foe", slots: [1, 2], slot: 2 };
  const intent = clickIntent(inFight, 1, { cell: [12, 23], figure: "gorp" }, exits, missile);
  assert.deepEqual(intent.body, { seat: 1, target: "gorp", attack: "magic-missile", slot: 2 });
  const one = clickIntent(inFight, 1, { cell: [12, 23], figure: "gorp" }, exits, { ...missile, slots: [2] });
  assert.deepEqual(one.body, { seat: 1, target: "gorp", attack: "magic-missile" });
});

// Owner, 2026-11-22: a way he cannot take must never ask "Go to ...?": it says why, and goes nowhere.
test("a shut way out asks nothing and goes nowhere: its reason, or 'not yet' while its zone is not open", () => {
  const shut = [{ cell: [9, 25], to: "The pass", zone: "pass", closed: "The rockfall has closed the pass." }];
  assert.deepEqual(clickIntent(base, 1, { cell: [9, 25] }, shut), {
    hint: "The rockfall has closed the pass.",
  });
  const later = { ...base, zones_open: ["thimblewick"] };
  assert.deepEqual(clickIntent(later, 1, { cell: [9, 25] }, exits), { hint: `${NOT_YET}.` });
  const open = { ...base, zones_open: ["thimblewick", "underburrow"] };
  assert.equal(clickIntent(open, 1, { cell: [9, 25] }, exits).route, "travel");
  assert.equal(shutWhy(exits[0], base), null); // a snapshot with no list: the server decides, as before
});
