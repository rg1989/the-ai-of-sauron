// A chosen entry and the board (web/js/ui/targeting.js, docs/action-panel.md section 5.1): which figures it may be
// used on, which reticle the pointer becomes, and what the cursor (ui/cursors.js), the click (ui/clicks.js) and the
// hover label (ui/hover-text.js) make of it.
import assert from "node:assert/strict";
import test from "node:test";

import { LET_GO_HINT, mayTarget, reticleOf, targeting } from "../../web/js/ui/targeting.js";
import { ACTIONS, actionOf, cursorOf, iconOf } from "../../web/js/ui/cursors.js";
import { clickIntent } from "../../web/js/ui/clicks.js";
import { hoverText } from "../../web/js/ui/hover-text.js";

const state = (extra = {}) => ({
  phase: "play",
  seats: [{ id: 1, hero: "roman", played_by: "host" }],
  figures: [
    { id: "roman", name: "Roman", side: "hero", cell: [10, 20] },
    { id: "nina", name: "Nina", side: "hero", cell: [12, 20] },
    { id: "maple", name: "Maple", side: "neutral", cell: [14, 20] },
    { id: "folio", name: "Folio", side: "friend", cell: [9, 20] },
    { id: "nib", name: "Nib", side: "foe", cell: [11, 22] },
    { id: "gorp", name: "Gorp", side: "foe", cell: [13, 22] },
  ],
  ground: [{ id: "g1", item: "pie", cell: [11, 21] }],
  fight: null,
  ...extra,
});
const fig = (id) => ({ kind: "figure", id, name: id.charAt(0).toUpperCase() + id.slice(1) });
const GROUND = { kind: "ground", cell: [5, 6], walkable: true };
const MINE = { fight: { current: "roman", order: ["roman", "nib"] } };
const THEIRS = { fight: { current: "nib", order: ["roman", "nib"] } };

const fireBolt = { id: "fire-bolt", name: "fire bolt", title: "Fire Bolt", group: "cantrip", aim: "foe" };
const dagger = { id: "dagger", name: "dagger", title: "Dagger Stab", group: "weapon", aim: "foe" };
const shove = { id: "shove", name: "Shove", title: "Shove", group: "common", kind: "move", aim: "foe" };
const cure = {
  id: "cure-wounds",
  name: "cure wounds",
  title: "Cure Wounds",
  group: "spell",
  aim: "friend",
  heals: true,
};
const bless = { id: "bless", name: "bless", title: "Bless", group: "spell", aim: "friend" };
const cone = { ...fireBolt, id: "burning-hands", title: "Burning Hands", shape: { kind: "cone", size: 3 } };
const reaching = { ...cone, areas: { nib: [[11, 21]] } };

const cursor = (found, attack, extra = {}) => actionOf(found, { state: state(extra), seat: 1, attack });
const click = (pick, attack, extra = {}) => clickIntent(state(extra), 1, pick, [], attack);
const hint = (found, attack, extra = {}) => hoverText(found, { state: state(extra), seat: 1, attack }).hint;

test("an entry is being aimed when it is usable and aims at somebody", () => {
  assert.equal(targeting(fireBolt), true);
  assert.equal(targeting({ ...fireBolt, spent: true }), false);
  assert.equal(targeting({ id: "second-wind", aim: "self" }), false);
  assert.equal(targeting(null), false);
});

test("a spell's reticle is cast; a weapon attack's, a common move's and a feature's is aim", () => {
  assert.equal(reticleOf(fireBolt), "cast");
  assert.equal(reticleOf(cure), "cast");
  assert.equal(reticleOf({ id: "x", kind: "spell" }), "cast");
  assert.equal(reticleOf(dagger), "aim");
  assert.equal(reticleOf(shove), "aim");
  assert.equal(reticleOf({ id: "lay-on-hands", group: "feature", aim: "friend" }), "aim");
});

test("an entry aimed at a foe may be used on a foe; one aimed at a friend on the party, the hero itself too", () => {
  const s = state();
  const of = (id) => s.figures.find((f) => f.id === id);
  assert.equal(mayTarget(fireBolt, of("nib")), true);
  assert.equal(mayTarget(fireBolt, of("maple")), false);
  assert.equal(mayTarget(fireBolt, of("roman")), false);
  assert.equal(mayTarget(cure, of("nina")), true);
  assert.equal(mayTarget(cure, of("folio")), true);
  assert.equal(mayTarget(cure, of("roman")), true);
  assert.equal(mayTarget(cure, of("nib")), false);
  assert.equal(mayTarget(reaching, of("nib")), true);
  assert.equal(mayTarget(reaching, of("gorp")), false); // the cone cannot reach it
  assert.equal(mayTarget(fireBolt, null), false);
});

test("the four reticles are in the cursor registry, each with its picture", () => {
  assert.equal(cursorOf("cast"), "url(/img/cursors/cast.png) 16 16, crosshair");
  assert.equal(cursorOf("aim"), "url(/img/cursors/aim.png) 16 16, crosshair");
  assert.equal(cursorOf("castIdle"), "url(/img/cursors/cast-dim.png) 16 16, crosshair");
  assert.equal(cursorOf("aimIdle"), "url(/img/cursors/aim-dim.png) 16 16, crosshair");
  assert.equal(iconOf("cast"), "/img/cursors/cast-48.png");
  assert.equal(iconOf("aim"), "/img/cursors/aim-48.png");
  for (const name of ["cast", "aim", "castIdle", "aimIdle"]) assert.ok(ACTIONS[name]);
});

test("with a spell chosen: cast over a foe, no over a friend, a person or my own hero, dim over the ground", () => {
  assert.equal(cursor(fig("nib"), fireBolt), "cast");
  assert.equal(cursor(fig("nina"), fireBolt), "no");
  assert.equal(cursor(fig("maple"), fireBolt), "no");
  assert.equal(cursor(fig("roman"), fireBolt), "no");
  assert.equal(cursor(GROUND, fireBolt), "castIdle");
  assert.equal(cursor({ ...GROUND, walkable: false }, fireBolt), "castIdle");
  assert.equal(cursor({ kind: "item", id: "g1" }, fireBolt), "castIdle");
  assert.equal(cursor({ kind: "door", cell: [8, 14] }, fireBolt), "castIdle");
  assert.equal(cursor(null, fireBolt), "no");
});

test("with a weapon attack or a common move chosen the reticle is aim", () => {
  assert.equal(cursor(fig("nib"), dagger), "aim");
  assert.equal(cursor(fig("nib"), shove, MINE), "aim");
  assert.equal(cursor(GROUND, dagger), "aimIdle");
  assert.equal(cursor(fig("maple"), shove), "no");
});

test("with a heal or a buff chosen: cast over the party and my own hero, no over a foe; outside a fight too", () => {
  for (const extra of [{}, MINE]) {
    assert.equal(cursor(fig("nina"), cure, extra), "cast");
    assert.equal(cursor(fig("folio"), bless, extra), "cast");
    assert.equal(cursor(fig("roman"), cure, extra), "cast");
    assert.equal(cursor(fig("nib"), cure, extra), "no");
    assert.equal(cursor(fig("maple"), cure, extra), "no");
  }
});

test("a cone that cannot reach the foe under the pointer is no; one that can is cast", () => {
  assert.equal(cursor(fig("nib"), reaching, MINE), "cast");
  assert.equal(cursor(fig("gorp"), reaching, MINE), "no");
});

test("on another's turn the pointer is no, whatever was chosen; a spent entry is as if none were chosen", () => {
  assert.equal(cursor(fig("nib"), fireBolt, THEIRS), "no");
  assert.equal(cursor(GROUND, fireBolt, THEIRS), "no");
  assert.equal(cursor(fig("nib"), { ...fireBolt, spent: true }), "attack");
  assert.equal(cursor(GROUND, { ...fireBolt, spent: true }), "walk");
});

test("with nothing chosen the pointer says the default action, as before", () => {
  assert.equal(cursor(fig("nib"), null), "attack");
  assert.equal(cursor(fig("maple"), null), "talk");
  assert.equal(cursor(fig("nina"), null), "walk");
  assert.equal(cursor(GROUND, null), "walk");
  assert.equal(cursor({ kind: "item", id: "g1" }, null), "pickup");
});

test("a left click on a figure the chosen entry may be used on uses it, and says so (one use lets go)", () => {
  const blow = click({ cell: [11, 22], figure: "nib" }, fireBolt);
  assert.deepEqual(blow, {
    route: "attack",
    body: { seat: 1, target: "nib", attack: "fire-bolt" },
    uses: true,
  });
  const heal = click({ cell: [12, 20], figure: "nina" }, cure);
  assert.deepEqual(heal.body, { seat: 1, target: "nina", attack: "cure-wounds" }); // outside a fight too
  const self = click({ cell: [10, 20], figure: "roman" }, cure, MINE);
  assert.equal(self.body.target, "roman");
  assert.equal(self.uses, true);
});

test("a left click on bare ground with an entry chosen never walks: it only says how to go on", () => {
  assert.deepEqual(click({ cell: [5, 6], figure: null }, fireBolt), { hint: LET_GO_HINT });
  assert.deepEqual(click({ cell: [5, 6], figure: null }, dagger, MINE), { hint: LET_GO_HINT });
  assert.equal(LET_GO_HINT, "Choose a target, or right-click to let go.");
});

test("nor does it pick up, talk, travel or strike with another weapon while an entry is chosen", () => {
  assert.deepEqual(click({ cell: [11, 21], figure: null, item: "g1" }, fireBolt), { hint: LET_GO_HINT });
  assert.deepEqual(click({ cell: [14, 20], figure: "maple" }, fireBolt), { hint: LET_GO_HINT });
  assert.deepEqual(click({ cell: [11, 22], figure: "nib" }, cure), { hint: LET_GO_HINT });
  assert.deepEqual(click({ cell: [10, 20], figure: "roman" }, fireBolt), { hint: LET_GO_HINT });
  const exits = [{ cell: [5, 6], to: "The Underburrow (down the old well)", zone: "underburrow" }];
  assert.deepEqual(clickIntent(state(), 1, { cell: [5, 6], figure: null }, exits, fireBolt), {
    hint: LET_GO_HINT,
  });
});

test("with nothing chosen a left click is the default action: a foe is struck, the ground walked", () => {
  assert.deepEqual(click({ cell: [11, 22], figure: "nib" }, null), {
    route: "attack",
    body: { seat: 1, target: "nib" },
  });
  assert.deepEqual(click({ cell: [5, 6], figure: null }, null), {
    route: "walk",
    body: { seat: 1, cell: [5, 6] },
  });
  assert.deepEqual(click({ cell: [14, 20], figure: "maple" }, null), { talk: "Maple, " });
  assert.equal(click({ cell: [5, 6], figure: null }, { ...fireBolt, spent: true }).route, "walk");
});

test("the label names the chosen entry on a figure it may be used on, and says nothing on one it may not", () => {
  assert.equal(hint(fig("nib"), fireBolt), "Fire Bolt on Nib");
  assert.equal(hint(fig("nib"), dagger, MINE), "Dagger Stab on Nib");
  assert.equal(hint(fig("nina"), cure), "Heal Nina");
  assert.equal(hint(fig("nina"), bless, MINE), "Bless on Nina");
  assert.equal(hint(fig("maple"), fireBolt), "");
  assert.equal(hint(fig("nina"), fireBolt), "");
  assert.equal(hint(fig("gorp"), reaching, MINE), "Out of reach of Burning Hands");
  assert.equal(hint(fig("nib"), null), "Attack Nib");
});

test("a thing, a door or a way out under the pointer keeps its name but promises nothing while an entry is chosen", () => {
  const item = hoverText(
    { kind: "item", id: "g1", name: "pie" },
    { state: state(), seat: 1, attack: fireBolt },
  );
  assert.deepEqual([item.name, item.hint, item.action], ["pie", "", "castIdle"]);
  const door = { kind: "door", name: "The tower door", hint: "Open the tower door", cell: [8, 14] };
  const shown = hoverText(door, { state: state(), seat: 1, attack: dagger });
  assert.deepEqual([shown.name, shown.hint, shown.action], ["The tower door", "", "aimIdle"]);
});
