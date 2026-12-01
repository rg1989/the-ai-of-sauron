// A tile's tooltip card (docs/action-panel.md section 1): the name; the cost and kind with its reach or range; the
// roll (to hit with its parts, or the save and its DC); the damage with its least and most, or the healing; the
// area of a cone or a cube; the entry's own words; what is left; how to use it; and for a spent one, why. The
// numbers are the server's: the card only says them. The card stays on screen.
import { test } from "node:test";
import assert from "node:assert/strict";
import { attackItems } from "../../web/js/ui/attacks.js";
import { diceSpan, placeTip, tipOf } from "../../web/js/ui/panel-tip.js";

const itemOf = (entry, fight = null) => attackItems({ id: "hero", attacks: [entry] }, fight)[0];
const text = (tip, key) => (tip.lines.find((line) => line.key === key) || {}).text;

const longsword = itemOf({
  id: "longsword",
  name: "Longsword",
  group: "weapon",
  cost: "action",
  kind: "melee",
  reach: 1,
  range: 0,
  aim: "foe",
  to_hit: 5,
  damage: "1d8+3",
  type: "slashing",
  math: {
    to_hit: [
      ["Strength", 3],
      ["Proficiency", 2],
    ],
    damage: [
      ["1d8", null],
      ["Strength", 3],
    ],
  },
  about: "Versatile (1d10 in two hands). Mastery Sap.",
});

test("a weapon: action and reach, to hit with its parts, damage with its least and most, its words", () => {
  const tip = tipOf(longsword);
  assert.equal(tip.name, "Longsword");
  assert.equal(text(tip, "cost"), "Action · Longsword · melee · reach 1 square");
  assert.equal(text(tip, "roll"), "To hit +5 (Strength +3, Proficiency +2)");
  assert.equal(text(tip, "damage"), "1d8+3 slashing (4 to 11)");
  assert.equal(text(tip, "math"), "Damage: 1d8, Strength +3");
  assert.equal(text(tip, "about"), "Versatile (1d10 in two hands). Mastery Sap.");
  assert.equal(text(tip, "aim"), "Click it, then click a foe");
  assert.equal(text(tip, "why"), undefined);
});

// docs/action-panel.md section 5.5: the card is called by the entry's title; its kind line names the weapon.
test("an attack's card has the attack's title and names its weapon: a stab, a throw, an off-hand stab, a punch", () => {
  const weapon = (id, name, title, more = {}) =>
    itemOf({
      id,
      name,
      title,
      group: "weapon",
      cost: "action",
      kind: "melee",
      reach: 1,
      aim: "foe",
      ...more,
    });
  const stab = tipOf(weapon("dagger", "dagger", "Dagger Stab"));
  assert.equal(stab.name, "Dagger Stab");
  assert.equal(text(stab, "cost"), "Action · Dagger · melee · reach 1 square");
  const thrown = tipOf(
    weapon("dagger-thrown", "thrown dagger", "Throw Dagger", { kind: "ranged", reach: 0, range: 4 }),
  );
  assert.equal(thrown.name, "Throw Dagger");
  assert.equal(text(thrown, "cost"), "Action · Dagger · ranged · range 4 squares");
  const off = tipOf(
    weapon("dagger-offhand", "dagger (off hand)", "Dagger Stab (off hand)", { cost: "bonus" }),
  );
  assert.equal(text(off, "cost"), "Bonus action · Dagger · melee · reach 1 square");
  const punch = tipOf(weapon("unarmed-strike", "unarmed strike", "Punch"));
  assert.equal(punch.name, "Punch");
  assert.equal(text(punch, "cost"), "Action · Unarmed Strike · melee · reach 1 square");
  const staff = tipOf(
    weapon("light-crossbow", "light crossbow", "Light Crossbow Shot", { kind: "ranged", range: 16 }),
  );
  assert.equal(text(staff, "cost"), "Action · Light Crossbow · ranged · range 16 squares");
});

test("a spell's card is called by its title; a common move outside a fight says it needs one", () => {
  const bolt = itemOf({
    id: "fire-bolt",
    name: "fire bolt",
    title: "Fire Bolt",
    group: "cantrip",
    aim: "foe",
  });
  assert.equal(tipOf(bolt).name, "Fire Bolt");
  const hero = {
    id: "hero",
    attacks: [{ id: "dash", name: "Dash", group: "common", aim: "self", calm: false }],
  };
  const dash = tipOf(attackItems(hero, null, { calm: true })[0]);
  assert.equal(text(dash, "why"), "Only in a fight.");
  assert.equal(text(dash, "aim"), undefined);
});

test("a save spell of a bonus action: its level, range, the save and DC, what is left", () => {
  const item = itemOf({
    id: "healing-word",
    name: "Healing Word",
    group: "spell",
    cost: "bonus",
    kind: "spell",
    level: 1,
    range: 12,
    aim: "friend",
    roll: "heal",
    left: 2,
    damage: "1d4+3",
    about: "A creature you can see regains hit points.",
  });
  const tip = tipOf(item);
  assert.equal(text(tip, "cost"), "Bonus action · Spell, level 1 · range 12 squares");
  assert.equal(text(tip, "damage"), "Heals 1d4+3 (4 to 7)");
  assert.equal(text(tip, "left"), "Level 1 · 2 slots");
  assert.equal(text(tip, "aim"), "Click it, then click a friend");
  const mockery = itemOf({
    id: "vicious-mockery",
    name: "Vicious Mockery",
    group: "cantrip",
    cost: "action",
    kind: "spell",
    range: 12,
    roll: "save",
    save: { ability: "wis", dc: 13 },
    damage: "1d6",
    type: "psychic",
  });
  assert.equal(text(tipOf(mockery), "save"), "Wisdom save, DC 13");
  assert.equal(text(tipOf(mockery), "roll"), undefined);
  const shove = itemOf({
    id: "shove",
    name: "Shove",
    group: "common",
    save: { ability: "str", or: "dex", dc: 9 },
  });
  assert.equal(text(tipOf(shove), "save"), "Strength or Dexterity (its better) save, DC 9");
  mockery.math = {
    dc: [
      ["Base", 8],
      ["Proficiency", 2],
      ["Charisma", 3],
    ],
  };
  assert.equal(text(tipOf(mockery), "save"), "Wisdom save, DC 13 (Base 8, Proficiency +2, Charisma +3)");
  assert.equal(text(tipOf(mockery), "cost"), "Action · Cantrip · range 12 squares");
});

test("darts and a plain number: '3 x 1d4+1' is 6 to 15; a flat 2 has no span", () => {
  assert.deepEqual(diceSpan("3 x 1d4+1"), [6, 15]);
  assert.deepEqual(diceSpan("2d6"), [2, 12]);
  assert.deepEqual(diceSpan("1d4-1"), [0, 3]);
  assert.equal(diceSpan("2"), null);
  assert.equal(diceSpan(""), null);
});

test("a self move: used by its own click; a spent one says why; another's turn says to wait", () => {
  const dodge = { id: "dodge", name: "Dodge", group: "common", kind: "move", cost: "action", aim: "self" };
  dodge.about = "Until your next turn attacks against you have disadvantage.";
  const ready = tipOf(itemOf(dodge, { action_used: false }));
  assert.equal(text(ready, "cost"), "Action · Common move");
  assert.equal(text(ready, "aim"), "Click to use it");
  const spent = tipOf(itemOf(dodge, { action_used: true }));
  assert.equal(text(spent, "why"), "Action used.");
  assert.equal(text(spent, "aim"), undefined);
  const waiting = tipOf(itemOf(dodge), { waiting: "Gorp's turn" });
  assert.equal(text(waiting, "why"), "Gorp's turn: wait for yours.");
  assert.equal(text(waiting, "aim"), undefined);
});

test("a cone says its shape and that friends are caught too; a free feature says Free", () => {
  const hands = itemOf({
    id: "burning-hands",
    name: "Burning Hands",
    group: "spell",
    level: 1,
    cost: "action",
    shape: { kind: "cone", size: 3 },
    areas: {},
  });
  assert.equal(
    text(tipOf(hands), "area"),
    "15-ft cone from you: everyone in the lit squares is caught, friends too",
  );
  const surge = itemOf({
    id: "action-surge",
    name: "Action Surge",
    group: "feature",
    cost: "free",
    aim: "self",
  });
  assert.equal(text(tipOf(surge), "cost"), "Free · Class feature");
  const old = itemOf({ id: "second-wind", name: "Second Wind", group: "feature", roll: "heal", to_hit: 0 });
  assert.equal(text(tipOf(old), "roll"), undefined); // an old snapshot's feature: no "To hit +0"
});

test("an old snapshot's entry with no numbers still makes a card: its name, cost and how to use it", () => {
  const tip = tipOf(itemOf({ id: "quarterstaff", name: "quarterstaff", group: "weapon", cost: "action" }));
  assert.equal(tip.name, "Quarterstaff");
  assert.deepEqual(
    tip.lines.map((line) => line.key),
    ["cost", "aim"],
  );
});

test("the card sits above its tile, kept inside the window, and goes under the tile when there is no room", () => {
  const view = { w: 1280, h: 720 };
  const size = { w: 300, h: 160 };
  const middle = placeTip({ left: 600, top: 560, width: 48, height: 48 }, size, view);
  assert.deepEqual(middle, { left: 474, top: 392 });
  const leftEdge = placeTip({ left: 2, top: 560, width: 48, height: 48 }, size, view);
  assert.equal(leftEdge.left, 8);
  const rightEdge = placeTip({ left: 1250, top: 560, width: 48, height: 48 }, size, view);
  assert.equal(rightEdge.left, 1280 - 300 - 8);
  const high = placeTip({ left: 600, top: 40, width: 48, height: 48 }, size, view);
  assert.equal(high.top, 40 + 48 + 8);
});
