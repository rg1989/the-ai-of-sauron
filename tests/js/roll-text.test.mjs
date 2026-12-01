// What the roll card says: the d20, the bonus, the total, what it had to beat, the verdict and the damage.
import { test } from "node:test";
import assert from "node:assert/strict";
import { rollCard } from "../../web/js/ui/roll-text.js";

const attack = {
  seq: 216,
  kind: "roll",
  who: "roman",
  what: "attack",
  label: "Roman attacks Nib",
  dice: [14],
  bonus: 5,
  total: 19,
  against: "AC 12",
  ok: true,
  crit: false,
  damage: 6,
};

test("a hit: HIT and the damage", () => {
  const card = rollCard(attack);
  assert.equal(card.title, "Roman attacks Nib");
  assert.deepEqual(card.dice, [14]);
  assert.equal(card.bonus, "+ 5");
  assert.equal(card.total, 19);
  assert.equal(card.against, "AC 12");
  assert.equal(card.verdict, "HIT");
  assert.equal(card.tone, "good");
  assert.equal(card.damage, "6 damage");
});

test("a miss: MISS and no damage", () => {
  const card = rollCard({ ...attack, dice: [3], total: 8, ok: false, damage: null });
  assert.equal(card.verdict, "MISS");
  assert.equal(card.tone, "bad");
  assert.equal(card.damage, null);
});

test("a critical hit says so", () => {
  const card = rollCard({ ...attack, dice: [20], total: 25, crit: true, damage: 11 });
  assert.equal(card.verdict, "CRITICAL HIT");
  assert.equal(card.tone, "crit");
});

test("a check: success or failure, against a DC, a negative bonus written with a minus", () => {
  const check = { kind: "roll", what: "check", label: "Nina · persuasion", dice: [12], bonus: -1, total: 11 };
  assert.equal(rollCard({ ...check, against: "DC 12", ok: false }).verdict, "Failure");
  const ok = rollCard({ ...check, against: "DC 10", ok: true });
  assert.equal(ok.verdict, "Success");
  assert.equal(ok.bonus, "− 1");
});

test("advantage shows both dice and no bonus at zero", () => {
  const card = rollCard({ ...attack, dice: [7, 15], bonus: 0, total: 15 });
  assert.deepEqual(card.dice, [7, 15]);
  assert.equal(card.bonus, null);
});

// docs/heroes.md section 4: a saving-throw spell's roll says who saves, the ability, the total against the DC,
// saved or not, and the damage (half on a save where the spell says so).
const save = {
  kind: "roll",
  what: "save",
  who: "nib",
  by: "pip",
  label: "Nib saves against Sacred Flame",
  ability: "dex",
  dice: [6],
  bonus: 2,
  total: 8,
  against: "DC 13",
  ok: false,
  damage: 5,
};

test("a failed save: the ability under the title, the total against the DC, FAILED and the damage", () => {
  const card = rollCard(save);
  assert.equal(card.title, "Nib saves against Sacred Flame");
  assert.equal(card.sub, "Dexterity saving throw");
  assert.equal(card.against, "DC 13");
  assert.equal(card.verdict, "FAILED");
  assert.equal(card.tone, "good");
  assert.equal(card.damage, "5 damage");
});

test("a save made: SAVED, and half the damage where the spell says so, else none", () => {
  const half = rollCard({ ...save, dice: [15], total: 17, ok: true, damage: 4, half: true });
  assert.equal(half.verdict, "SAVED");
  assert.equal(half.tone, "bad");
  assert.equal(half.damage, "4 damage (half, for the save)");
  const none = rollCard({ ...save, dice: [15], total: 17, ok: true, damage: 0 });
  assert.equal(none.damage, "No damage");
});

test("the words a feature adds to a roll are its notes", () => {
  const card = rollCard({
    ...attack,
    notes: ["Sneak Attack: +2d6 (7)", "Vex: advantage on the next attack", ""],
  });
  assert.deepEqual(card.notes, ["Sneak Attack: +2d6 (7)", "Vex: advantage on the next attack"]);
  assert.equal(card.sub, "");
  assert.deepEqual(rollCard(attack).notes, []);
});

test("round 3 beats: a sure hit, a heal, a slot spent, the server's ability name", () => {
  const missile = rollCard({
    what: "damage",
    label: "Roman's magic missile strikes Nib",
    dice: [3, 1, 4],
    bonus: 3,
    total: 11,
    damage: 11,
    slot: 1,
  });
  assert.equal(missile.verdict, "SURE HIT");
  assert.equal(missile.tone, "good");
  assert.equal(missile.damage, "11 damage");
  assert.equal(missile.sub, "With a 1st-level spell slot");
  const heal = rollCard({
    what: "heal",
    label: "Nina's healing word heals Nina",
    dice: [4, 2],
    bonus: 3,
    total: 9,
    heal: 9,
    slot: 1,
  });
  assert.equal(heal.verdict, "HEALED");
  assert.equal(heal.damage, "9 hit points back");
  const save = rollCard({
    what: "save",
    ability: "wis",
    ability_name: "Wisdom",
    ok: false,
    damage: 3,
    dice: [7],
    bonus: -2,
    total: 5,
  });
  assert.equal(save.sub, "Wisdom saving throw");
});

test("a Concentration save is the caster's own: KEPT is good, LOST is bad, and it says no damage line", () => {
  const kept = rollCard({
    what: "save",
    label: "Nina keeps Concentration on Bless",
    ability: "con",
    ok: true,
    concentration: "bless",
    damage: null,
  });
  assert.deepEqual(
    [kept.verdict, kept.tone, kept.damage, kept.sub],
    ["KEPT", "good", null, "Constitution saving throw"],
  );
  const lost = rollCard({
    what: "save",
    label: "Nina loses Concentration on Bless",
    ability: "con",
    ok: false,
    concentration: "bless",
    damage: null,
  });
  assert.deepEqual([lost.verdict, lost.tone, lost.damage], ["LOST", "bad", "Bless ends"]);
});

test("a shove's save names no damage: a made one says the foe stays put, a failed one leaves it to the push", () => {
  const shove = { what: "save", attack: "shove", label: "Gorp saves against Roman's shove", ability: "dex" };
  assert.equal(rollCard({ ...shove, dice: [9], total: 11, ok: true, damage: null }).damage, "Stays put");
  assert.equal(rollCard({ ...shove, dice: [3], total: 5, ok: false, damage: null }).damage, null);
});

test("a hit that deals 0 (a resistance, a defence) says No damage, and the server's note says why", () => {
  const card = rollCard({ ...attack, damage: 0, notes: ["Nib takes no damage"] });
  assert.equal(card.verdict, "HIT");
  assert.equal(card.damage, "No damage");
  assert.deepEqual(card.notes, ["Nib takes no damage"]);
});

test("a friend caught in a friend's spell: SAVED is the good news, FAILED the bad", () => {
  const saved = rollCard({ ...save, who: "nina", friendly: true, ok: true, damage: 4, half: true });
  assert.equal(saved.verdict, "SAVED");
  assert.equal(saved.tone, "good");
  assert.equal(rollCard({ ...save, who: "nina", friendly: true }).tone, "bad");
});
