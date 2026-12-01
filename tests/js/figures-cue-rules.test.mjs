import assert from "node:assert/strict";
import test from "node:test";

import {
  CUES,
  checkBeat,
  droppedSlot,
  equipMoves,
  figureIn,
  gaveSlot,
  givenHeld,
  groundIn,
  leaves,
  receivedSlot,
  slotsCame,
  slotsGone,
  targetOf,
  whoList,
} from "../../web/js/board/figures/cue-rules.js";

const pie = { item: "pie", skin: "pie-berry" };
const staff = { item: "quarterstaff", skin: "staff-wizard" };

test("the cues the board plays are the contract's", () => {
  assert.deepEqual(
    [...CUES].sort(),
    [
      "attack",
      "burst",
      "chat",
      "slain",
      "rested",
      "fade",
      "down",
      "drop",
      "emote",
      "equip",
      "feature",
      "flee",
      "give",
      "heal",
      "hit",
      "join_party",
      "leave_party",
      "level_up",
      "miss",
      "rise",
      "pick_up",
      "spawn",
      "travel",
      "turn",
      "walk",
    ].sort(),
  );
});

test("a beat names one figure or several", () => {
  assert.deepEqual(whoList({ who: "nib" }), ["nib"]);
  assert.deepEqual(whoList({ who: ["roman", "nina"] }), ["roman", "nina"]);
  assert.deepEqual(whoList({ who: null }), []);
});

test("a beat with an unknown cue, or with nobody for a cue that needs someone, is an error", () => {
  assert.throws(() => checkBeat({ kind: "cue", cue: "dance", who: "nib" }), /cue/);
  assert.throws(() => checkBeat({ kind: "cue", cue: "hit" }), /who/);
  assert.throws(() => checkBeat({ kind: "line", who: "nib" }), /cue/);
  checkBeat({ kind: "cue", cue: "turn", who: null });
  checkBeat({ kind: "cue", cue: "walk", who: "gorp", path: [[1, 1]] });
});

test("which hand let go, and which hand took something", () => {
  const before = { right: pie, left: pie };
  assert.deepEqual(slotsGone(before, { left: pie }), ["right"]);
  assert.deepEqual(slotsGone(before, {}), ["right", "left"]);
  assert.deepEqual(slotsGone(before, before), []);
  assert.deepEqual(slotsCame({}, { right: staff }), ["right"]);
  assert.deepEqual(slotsCame({ right: pie }, { right: staff }), ["right"]);
  assert.deepEqual(slotsCame(undefined, undefined), []);
});

test("a drop is the hand that let go of that item, the right hand first", () => {
  const before = { right: pie, left: pie };
  assert.equal(droppedSlot(before, { left: pie }, { item: "pie", skin: "pie-berry" }), "right");
  assert.equal(droppedSlot(before, { right: pie }, { item: "pie" }), "left");
  assert.equal(droppedSlot({ right: staff, left: pie }, { right: staff }, { item: "pie" }), "left");
  assert.equal(droppedSlot({ right: staff }, { right: staff }, { item: "pie" }), null);
});

test("a pick-up lands in the hand that now holds that item", () => {
  assert.equal(receivedSlot({}, { left: pie }, "pie"), "left");
  assert.equal(receivedSlot({ right: staff }, { right: staff, left: pie }, "pie"), "left");
  assert.equal(receivedSlot({}, {}, "pie"), null);
});

test("figures and ground items of a beat's state, by id", () => {
  const state = { figures: [{ id: "nib" }], ground: [{ id: "g3", item: "pie" }] };
  assert.equal(figureIn(state, "nib").id, "nib");
  assert.equal(figureIn(state, "gorp"), null);
  assert.equal(groundIn(state, "g3").item, "pie");
  assert.equal(groundIn({}, "g3"), null);
  assert.equal(figureIn(null, "nib"), null);
});

test("a flee, a burst and a travel take the figure off the board", () => {
  assert.ok(leaves("flee") && leaves("burst") && leaves("travel"));
  assert.ok(!leaves("walk") && !leaves("hit") && !leaves("spawn"));
});

test("the other figure of a cue: its target, or whom it gives to", () => {
  assert.equal(targetOf({ target: "nib" }), "nib");
  assert.equal(targetOf({ to: "nina" }), "nina");
  assert.equal(targetOf({ by: "roman" }), null);
});

test("a give comes from the hand that let go of that item", () => {
  assert.equal(gaveSlot({ right: staff, left: pie }, { right: staff }, "pie"), "left");
  assert.equal(gaveSlot({ right: pie }, {}, "pie"), "right");
  assert.equal(gaveSlot({ right: pie }, {}, undefined), "right");
});

test("a give from a pack or a stock is no hand of the giver's", () => {
  // Maple hands over a gooseberry pie from her stock: her hands do not change.
  assert.equal(gaveSlot({ right: pie }, { right: pie }, "gooseberry-pie"), null);
  assert.equal(gaveSlot({}, {}, "gooseberry-pie"), null);
  assert.equal(gaveSlot({ right: staff }, {}, "pie"), null); // the hand let go of something else
});

test("what is handed over: what the taker now holds of it, else the item itself", () => {
  const goose = { item: "gooseberry-pie", skin: "pie-gooseberry" };
  assert.deepEqual(givenHeld("gooseberry-pie", { right: staff }, { right: staff, left: goose }), goose);
  assert.deepEqual(givenHeld("gooseberry-pie", { right: staff, left: pie }, { right: staff, left: pie }), {
    item: "gooseberry-pie",
  }); // a hero with full hands: into the pack
  assert.deepEqual(givenHeld(undefined, {}, { left: pie }), pie);
  assert.equal(givenHeld(undefined, {}, {}), null);
});

test("a thing that goes into a full-handed taker's pack keeps its skin", () => {
  const bard = { item: "dagger", skin: "dagger-bard" };
  const full = { right: staff, left: pie };
  const packs = { takerBefore: [], takerAfter: [bard], giver: [] };
  assert.deepEqual(givenHeld("dagger", full, full, packs), bard); // the taker's new pack entry
  const fromGiver = { takerBefore: [], takerAfter: [], giver: [{ item: "rope" }, bard] };
  assert.deepEqual(givenHeld("dagger", full, full, fromGiver), bard); // no taker's pack: the giver's own
  const already = { takerBefore: [bard], takerAfter: [bard, { item: "dagger", skin: "dagger-steel" }] };
  assert.deepEqual(givenHeld("dagger", full, full, already), { item: "dagger", skin: "dagger-steel" });
  assert.deepEqual(givenHeld("dagger", full, full), { item: "dagger" }); // nothing known of the packs
});

// docs/heroes.md section 4: an equip shows what left a hand go into the pack and what came to a hand come out of
// it; a weapon moved from one hand to the other does both; worn armour is on the model (the state shows it).
test("an equip: the hands whose item left, the hands that took one, and whether what is worn changed", () => {
  const sword = { item: "longsword", skin: "longsword-paladin" };
  const shield = { item: "shield", skin: "shield-paladin" };
  assert.deepEqual(equipMoves({ holds: { right: staff } }, { holds: { right: sword } }), {
    gone: ["right"],
    came: ["right"],
    worn: false,
  });
  assert.deepEqual(equipMoves({ holds: { right: sword } }, { holds: { right: sword, left: shield } }), {
    gone: [],
    came: ["left"],
    worn: false,
  });
  assert.deepEqual(equipMoves({ holds: { right: sword } }, { holds: { left: sword } }), {
    gone: ["right"],
    came: ["left"],
    worn: false,
  });
  assert.deepEqual(
    equipMoves({ holds: {}, wears: {} }, { holds: {}, wears: { body: { item: "chain-mail" } } }),
    {
      gone: [],
      came: [],
      worn: true,
    },
  );
});
