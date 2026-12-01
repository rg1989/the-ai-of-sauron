// The attack bar's rules, pure: the current hero's attacks from the snapshot (name, uses left for spells). Nothing
// is chosen until the player chooses (docs/action-panel.md section 5.1); a spent one is never chosen. The choice
// itself: tests/js/attack-choice.test.mjs.
import { test } from "node:test";
import assert from "node:assert/strict";
import { attackItems, chooseAttack, makeAttackChoice } from "../../web/js/ui/attacks.js";

const roman = {
  id: "roman",
  attacks: [
    { id: "quarterstaff", name: "quarterstaff", kind: "melee", roll: "attack", uses: 0, left: null },
    { id: "fire-bolt", name: "fire bolt", kind: "spell", roll: "attack", uses: 0, left: null },
    { id: "magic-missile", name: "magic missile", kind: "spell", roll: "auto", uses: 2, left: 2 },
  ],
};
const nina = {
  id: "nina",
  attacks: [
    { id: "dagger", name: "dagger", kind: "melee", roll: "attack", uses: 0, left: null },
    { id: "healing-word", name: "healing word", kind: "spell", roll: "heal", uses: 2, left: 0 },
  ],
};

test("each attack shows its name, and a spell with uses shows how many are left", () => {
  const items = attackItems(roman);
  assert.deepEqual(
    items.map((a) => a.label),
    ["quarterstaff", "fire bolt", "magic missile (2 left)"],
  );
  assert.equal(items[2].spent, false);
});

test("a heal is marked as one, and a spell with none left is spent", () => {
  const items = attackItems(nina);
  assert.equal(items[1].heals, true);
  assert.equal(items[1].spent, true);
  assert.equal(items[1].label, "healing word (none left)");
  assert.equal(items[0].heals, false);
});

test("a figure with no attacks has an empty bar", () => {
  assert.deepEqual(attackItems({ id: "x" }), []);
  assert.deepEqual(attackItems(null), []);
});

test("nothing is chosen until the player chooses; only a usable entry that aims at somebody can be", () => {
  const items = attackItems(roman);
  assert.equal(chooseAttack(items, null), null);
  assert.equal(chooseAttack(items, "magic-missile"), "magic-missile");
  assert.equal(chooseAttack(items, "gone"), null);
  assert.equal(chooseAttack(attackItems(nina), "healing-word"), null); // none left: spent
  assert.equal(chooseAttack([], null), null);
});

test("an entry keeps the server's title and whether it works outside a fight", () => {
  const hero = {
    id: "roman",
    attacks: [
      { id: "dagger", name: "dagger", title: "Dagger Stab", group: "weapon", aim: "foe" },
      { id: "dash", name: "Dash", title: "Dash", group: "common", kind: "move", aim: "self", calm: false },
      { id: "shove", name: "Shove", title: "Shove", group: "common", kind: "move", aim: "foe", calm: true },
      { id: "old", name: "old sword", group: "weapon", aim: "foe" },
    ],
  };
  const items = attackItems(hero);
  assert.deepEqual(
    items.map((i) => [i.title, i.calm]),
    [
      ["Dagger Stab", null],
      ["Dash", false],
      ["Shove", true],
      ["old sword", null],
    ],
  );
  assert.equal(items[1].spent, false); // a fight, or a snapshot that does not say: not the page's to refuse
});

test("outside a fight a common move that needs a fight is spent, with why; Shove is not", () => {
  const hero = {
    id: "roman",
    attacks: [
      { id: "dash", name: "Dash", group: "common", kind: "move", aim: "self", calm: false },
      { id: "shove", name: "Shove", group: "common", kind: "move", aim: "foe", calm: true },
      { id: "dagger", name: "dagger", group: "weapon", aim: "foe" },
    ],
  };
  const items = attackItems(hero, null, { calm: true });
  assert.deepEqual(
    items.map((i) => [i.id, i.spent, i.why]),
    [
      ["dash", true, "Only in a fight"],
      ["shove", false, ""],
      ["dagger", false, ""],
    ],
  );
});

// docs/heroes.md section 2: the entries' groups, what each costs, and what the fight has spent.
const fighter = {
  id: "dottie",
  attacks: [
    { id: "longsword", name: "Longsword", group: "weapon", cost: "action", level: 0, aim: "foe", left: null },
    {
      id: "second-wind",
      name: "Second Wind",
      group: "feature",
      cost: "bonus",
      level: 0,
      aim: "self",
      left: 1,
    },
    { id: "action-surge", name: "Action Surge", group: "feature", cost: "bonus", aim: "self", left: 0 },
  ],
};
const cleric = {
  id: "pip",
  sheet: {
    spellcasting: {
      slots: [
        { level: 1, max: 3, left: 0 },
        { level: 2, max: 2, left: 1 },
      ],
    },
  },
  attacks: [
    {
      id: "sacred-flame",
      name: "Sacred Flame",
      group: "cantrip",
      cost: "action",
      level: 0,
      aim: "foe",
      left: null,
    },
    {
      id: "bless",
      name: "Bless",
      group: "spell",
      cost: "action",
      level: 1,
      aim: "friend",
      roll: "buff",
      left: 1,
    },
    {
      id: "healing-word",
      name: "Healing Word",
      group: "spell",
      cost: "bonus",
      level: 1,
      roll: "heal",
      left: 1,
    },
  ],
};

test("each entry keeps its group, cost, level and aim; a spell says its level and slots", () => {
  const items = attackItems(cleric, { action_used: false, bonus_used: false });
  assert.deepEqual(
    items.map((i) => [i.group, i.cost, i.level, i.aim]),
    [
      ["cantrip", "action", 0, "foe"],
      ["spell", "action", 1, "friend"],
      ["spell", "bonus", 1, "friend"],
    ],
  );
  assert.equal(items[1].note, "Level 1 · 1 slot");
  assert.deepEqual(items[1].slots, [2]); // the 1st-level slots are spent: only a 2nd-level slot can cast it
  assert.deepEqual(items[0].slots, []);
});

test("the action used greys every action entry, the bonus action used every bonus one", () => {
  const acted = attackItems(fighter, { action_used: true, bonus_used: false });
  assert.deepEqual(
    acted.map((i) => [i.spent, i.why]),
    [
      [true, "Action used"],
      [false, ""],
      [true, "None left"],
    ],
  );
  const bonus = attackItems(fighter, { action_used: false, bonus_used: true });
  assert.deepEqual(
    bonus.map((i) => i.why),
    ["", "Bonus action used", "Bonus action used"],
  );
  assert.equal(bonus[1].note, "1 use left");
});

test("an entry aimed at the hero itself is never the chosen one", () => {
  const items = attackItems(fighter, { action_used: false });
  assert.equal(chooseAttack(items, "second-wind"), null);
  assert.equal(chooseAttack(items, "longsword"), "longsword");
});

test("the chosen spell takes the kept slot level, else the lowest that can cast it", () => {
  const two = {
    ...cleric,
    sheet: {
      spellcasting: {
        slots: [
          { level: 1, max: 3, left: 2 },
          { level: 2, max: 2, left: 1 },
        ],
      },
    },
  };
  const items = attackItems(two, {});
  const choice = makeAttackChoice();
  choice.pick("pip", "bless");
  assert.equal(choice.chosen("pip", items).slot, 1);
  choice.pickSlot("pip", "bless", 2);
  assert.equal(choice.chosen("pip", items).slot, 2);
  choice.pickSlot("pip", "bless", 3);
  assert.equal(choice.chosen("pip", items).slot, 1);
});

function slotSpell(id, aim, level, left, slots, free) {
  return { id, name: id, group: "spell", cost: "action", level, aim, left, slots, free };
}

test("the server's own slot levels and free casts (round 3): the note says both, the choice offers Free first", () => {
  const nina = {
    id: "nina",
    sheet: { spellcasting: { slots: [{ level: 1, max: 2, left: 2 }] } },
    attacks: [
      slotSpell("bless", "friend", 1, 3, [1], 1),
      slotSpell("bane", "foe", 1, 2, [1], 0),
      slotSpell("aid", "friend", 2, 1, [], 1),
      slotSpell("shatter", "foe", 2, 0, [], 0),
    ],
  };
  const items = attackItems(nina, { action_used: false });
  assert.deepEqual(
    items.map((i) => i.note),
    ["Level 1 · 2 slots · 1 free", "Level 1 · 2 slots", "Level 2 · 1 free cast", "Level 2 · none left"],
  );
  assert.deepEqual(
    items.map((i) => i.slots),
    [["free", 1], [1], ["free"], []],
  );
  assert.equal(items[3].spent, true);
  const choice = makeAttackChoice();
  choice.pick("nina", "bless");
  assert.equal(choice.chosen("nina", items).slot, "free");
  choice.pickSlot("nina", "bless", 1);
  assert.equal(choice.chosen("nina", items).slot, 1);
});

test("the slot goes with the attack only for a chosen slot level, never for a free cast", async () => {
  const { slotOfBody } = await import("../../web/js/ui/attacks.js");
  assert.equal(slotOfBody({ slots: ["free", 1], slot: 1 }), 1);
  assert.equal(slotOfBody({ slots: ["free", 1], slot: "free" }), null);
  assert.equal(slotOfBody({ slots: [1], slot: 1 }), null);
  assert.equal(slotOfBody({ slots: [1, 2], slot: 2 }), 2);
  assert.equal(slotOfBody({ slots: [], slot: null }), null);
});

test("one spell slot a turn (the book): after a slot, a slotted spell is greyed; a free cast is not", () => {
  const nina = {
    id: "nina",
    attacks: [
      { id: "bless", name: "Bless", group: "spell", cost: "action", level: 1, left: 2, slots: [1], free: 1 },
      { id: "bane", name: "Bane", group: "spell", cost: "action", level: 1, left: 1, slots: [1], free: 0 },
      { id: "sacred-flame", name: "Sacred Flame", group: "cantrip", cost: "action", left: null },
    ],
  };
  const items = attackItems(nina, { action_used: false, bonus_used: true, slotted: true });
  assert.deepEqual(
    items.map((i) => i.why),
    ["", "A spell slot was used this turn", ""],
  );
  assert.deepEqual(items[0].slots, ["free"]);
});
