import assert from "node:assert/strict";
import test from "node:test";

import { SPANS, USES, lookOf, moveOf, untilBlow } from "../../web/js/board/figures/attack-moves.js";
import { LUNGE } from "../../web/js/board/figures/motion.js";
import { blowOf } from "../../web/js/board/figures/weapon-moves.js";

const all = () => true;
const ownAttackOnly = (name) => name === "slash";

test("the item's use picks the move: a staff chops, a bow shoots, a dagger stabs, claws slash", () => {
  assert.equal(moveOf("staff", all), "chop");
  assert.equal(moveOf("bow", all), "shoot");
  assert.equal(moveOf("dagger", all), "box_01");
  assert.equal(moveOf("claws", all), "slash");
  assert.equal(moveOf("food", all), "pitch_baseball");
});

test("a blade always cuts in the hand: a body's own slash clip bends some rigs double", () => {
  assert.equal(moveOf("blade", all), null);
  assert.equal(moveOf("blade", ownAttackOnly), null);
  assert.equal(untilBlow(moveOf("blade", all), "blade"), blowOf("cut"));
});

test("a figure without the move's clip plays its own attack clip only for claws, a bite and a spell", () => {
  assert.equal(moveOf("claws", ownAttackOnly), "slash");
  assert.equal(moveOf("bite", ownAttackOnly), "slash");
  assert.equal(moveOf("spell", ownAttackOnly), "slash", "a spell keeps its look");
  for (const use of [
    "blade",
    "staff",
    "axe",
    "dagger",
    "spear",
    "bow",
    "thrown",
    "food",
    "shield",
    "unarmed",
  ]) {
    assert.equal(moveOf(use, ownAttackOnly), null, `${use}: the weapon moves in the hand`);
  }
  assert.equal(
    moveOf("blade", () => false),
    null,
  );
});

test("a spear thrusts: its own clip is the jab, its look the stab", () => {
  assert.equal(moveOf("spear", all), "box_01");
  assert.equal(lookOf("spear"), "stab");
});

test("with no clip the blow lands at the weapon's move; a figure with neither lunges", () => {
  assert.equal(untilBlow(null, "staff"), blowOf("chop"));
  assert.equal(untilBlow(null, "bow"), blowOf("draw"));
  assert.equal(untilBlow(null, "spell"), LUNGE * 0.45);
  assert.equal(untilBlow("slash", "staff"), untilBlow("slash"));
});

test("an unknown use is an error, never a guess", () => {
  assert.throws(() => moveOf("banana", all), /use/);
  assert.throws(() => lookOf("banana"), /use/);
});

test("every use of the catalogue but a blade has a clip: an axe chops, a spell is cast, a bite strikes", () => {
  for (const use of [
    "staff",
    "dagger",
    "axe",
    "bow",
    "thrown",
    "spell",
    "claws",
    "bite",
    "slam",
    "food",
    "shield",
    "spear",
  ]) {
    assert.ok(moveOf(use, all), use);
  }
  assert.equal(moveOf("axe", all), "chop");
  assert.equal(moveOf("spell", all), "cast_a_spell");
  assert.equal(lookOf("spell"), "bolt");
});

test("each use has its own look on the board", () => {
  assert.equal(lookOf("staff"), "smash");
  assert.equal(lookOf("blade"), "slash");
  assert.equal(lookOf("dagger"), "stab");
  assert.equal(lookOf("bow"), "shot");
  assert.equal(lookOf("claws"), "swipe");
  assert.equal(lookOf("food"), "throw");
  for (const [use, { move }] of Object.entries(USES)) assert.ok(move === null || SPANS[move], use);
  assert.equal(USES.blade.move, null, "a blade always moves in the hand");
});

test("the blow lands at the move's strike, played a little faster than the clip", () => {
  for (const [name, [start, strike, end]] of Object.entries(SPANS)) {
    assert.ok(start < strike && strike < end, name);
    assert.ok(untilBlow(name) > 0 && untilBlow(name) < 1000, name);
  }
  assert.ok(untilBlow(null) > 0 && untilBlow(null) < 200);
});
