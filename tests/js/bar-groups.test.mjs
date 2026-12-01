// The turn bar's groups (the old game's action bar grouped its slots): the attacks with a weapon ("Attacks", not
// "Weapons": docs/action-panel.md section 5.5), cantrips, the spells by level with
// the slots left at that level, then the features; a spell's own words on the bar are short (its free casts), the
// full note stays on hover.
import { test } from "node:test";
import assert from "node:assert/strict";
import { attackItems } from "../../web/js/ui/attacks.js";
import { barGroups } from "../../web/js/ui/bar-groups.js";

const spell = (id, level, more = {}) => ({
  id,
  name: id,
  group: "spell",
  cost: "action",
  level,
  left: 3,
  ...more,
});

const marigold = {
  id: "marigold",
  attacks: [
    { id: "mace", name: "mace", group: "weapon", cost: "action" },
    { id: "sacred-flame", name: "sacred flame", group: "cantrip", cost: "action", left: null },
    spell("aid", 2, { slots: [2] }),
    spell("bless", 1, { slots: [1, 2], free: 1 }),
    spell("healing-word", 1, { slots: [1, 2], cost: "bonus" }),
    { id: "turn", name: "Turn", group: "feature", cost: "action", aim: "self", left: 2 },
  ],
};
const slots = [
  { level: 1, max: 4, left: 1 },
  { level: 2, max: 3, left: 0 },
];

test("attacks, cantrips, each spell level in turn with its slots left, then features", () => {
  const groups = barGroups(attackItems(marigold, {}), slots);
  assert.deepEqual(
    groups.map((g) => [g.head, g.sub, g.items.map((i) => i.id)]),
    [
      ["Attacks", "", ["mace"]],
      ["Cantrips", "", ["sacred-flame"]],
      ["Level 1", "1 slot", ["bless", "healing-word"]],
      ["Level 2", "no slot left", ["aid"]],
      ["Features", "", ["turn"]],
    ],
  );
});

test("on the bar a spell says only its free casts; a feature keeps its uses", () => {
  const groups = barGroups(attackItems(marigold, {}), slots);
  const level1 = groups.find((g) => g.head === "Level 1").items;
  assert.deepEqual(
    level1.map((i) => i.short),
    ["1 free", ""],
  );
  assert.equal(groups.find((g) => g.head === "Features").items[0].short, "2 uses left");
  assert.equal(groups.find((g) => g.head === "Attacks").items[0].short, "");
});

test("with no slot table (a hero with free casts only) a level has no slot words", () => {
  const groups = barGroups(attackItems(marigold, {}), []);
  assert.equal(groups.find((g) => g.head === "Level 1").sub, "");
});

test("Lay on Hands counts the hit points left in its pool, not uses", () => {
  const vex = {
    id: "vex",
    attacks: [
      { id: "lay-on-hands", name: "Lay on Hands", group: "feature", cost: "bonus", aim: "friend", left: 20 },
    ],
  };
  assert.equal(attackItems(vex, {})[0].note, "20 hit points left");
  vex.attacks[0].left = 1;
  assert.equal(attackItems(vex, {})[0].note, "1 hit point left");
});

test("in a fight the common moves come first, under Common", () => {
  const hero = {
    id: "nettle",
    attacks: [
      { id: "dagger", name: "Dagger", group: "weapon", cost: "action" },
      { id: "dash", name: "Dash", group: "common", kind: "move", cost: "action", aim: "self" },
      { id: "cunning-dash", name: "Cunning Action: Dash", group: "common", cost: "bonus", aim: "self" },
    ],
  };
  const groups = barGroups(attackItems(hero, {}), []);
  assert.deepEqual(
    groups.map((g) => [g.key, g.head, g.items.map((i) => i.id)]),
    [
      ["common", "Common", ["dash", "cunning-dash"]],
      ["weapon", "Attacks", ["dagger"]],
    ],
  );
});
