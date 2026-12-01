// The spellbook's pure view (docs/action-panel.md section 5.3): every spell of a caster in shelves (Cantrips, each
// level with its slots, Not prepared), each with what a click does now for the hero's own player (choose it as
// the panel's tile does, cast it at once, or ask "On whom?" outside a fight) or why it cannot be cast now; anyone
// else's book is read only; a hero with no spellcasting has no book.
import { test } from "node:test";
import assert from "node:assert/strict";
import { bookCard, bookView, hasBook } from "../../web/js/ui/heroes/spellbook.js";

const ME = "ana";

const spell = (id, name, level, roll, more = {}) => ({
  id,
  name,
  level,
  school: "Evocation",
  cost: "action",
  range: "24 squares",
  roll,
  text: `${name}: what it does.`,
  ...more,
});

const entry = (id, group, aim, roll, more = {}) => ({
  id,
  name: id.replace("-", " "),
  group,
  kind: "spell",
  cost: "action",
  level: group === "cantrip" ? 0 : 1,
  aim,
  roll,
  left: null,
  ...more,
});

function roman() {
  return {
    id: "roman",
    name: "Roman",
    hp: 6,
    max_hp: 8,
    attacks: [
      {
        id: "quarterstaff",
        name: "Quarterstaff",
        group: "weapon",
        kind: "melee",
        aim: "foe",
        roll: "attack",
      },
      entry("fire-bolt", "cantrip", "foe", "attack", { to_hit: 5, damage: "1d10", type: "fire" }),
      entry("magic-missile", "spell", "foe", "auto", {
        left: 2,
        slots: [1],
        damage: "3 x 1d4+1",
        type: "force",
      }),
      entry("mage-armor", "spell", "self", "buff", { left: 2, slots: [1] }),
      entry("healing-word", "spell", "friend", "heal", { left: 2, slots: [1], cost: "bonus" }),
      entry("misty-step", "spell", "self", "buff", { level: 2, left: 1, slots: [2], cost: "bonus" }),
    ],
    sheet: {
      class: { id: "wizard", name: "Wizard" },
      species: "Elf",
      spellcasting: {
        ability: "int",
        dc: 13,
        attack: 5,
        slots: [
          { level: 1, max: 3, left: 2 },
          { level: 2, max: 2, left: 1 },
        ],
        cantrips: [
          spell("fire-bolt", "Fire Bolt", 0, "attack"),
          spell("light", "Light", 0, "buff", { play: false }),
        ],
        prepared: [
          spell("magic-missile", "Magic Missile", 1, "auto"),
          spell("mage-armor", "Mage Armor", 1, "buff", { range: "self", school: "Abjuration" }),
          spell("healing-word", "Healing Word", 1, "heal", { cost: "bonus" }),
          spell("misty-step", "Misty Step", 2, "buff", { cost: "bonus", school: "Conjuration" }),
        ],
        known: [spell("burning-hands", "Burning Hands", 1, "save", { range: "self" })],
        can_prepare: 4,
        changes: "long",
        concentrating: null,
      },
    },
  };
}

const gorp = { id: "gorp", name: "Gorp", hp: 7, max_hp: 7 };

function stateWith(hero, { fight = null, playedBy = ME } = {}) {
  return {
    phase: "play",
    fight,
    seats: [{ id: 1, hero: "roman", owner: "sam", owner_name: "Sam", played_by: playedBy }],
    figures: [hero, gorp],
  };
}

const fightOn = (current, more = {}) => ({ round: 1, order: ["roman", "gorp"], at: 0, current, ...more });

function spellOf(view, id) {
  for (const shelf of view.shelves) {
    const found = shelf.spells.find((one) => one.id === id);
    if (found) return found;
  }
  return null;
}

// The spellbook critic, 2026-11-18: a player named like the hero read "Only Roman casts Roman's spells."
test("the read-only line never names the hero twice: a player named like the hero is its own player", () => {
  const state = stateWith(roman(), { playedBy: "sam" });
  state.seats[0].owner_name = "Roman";
  const view = bookView(state, "roman", ME);
  assert.equal(view.readOnly, "Only its own player casts Roman's spells.");
  state.seats[0].owner_name = "";
  assert.equal(bookView(state, "roman", ME).readOnly, "Only its own player casts Roman's spells.");
});

test("a hero with no spellcasting has no book", () => {
  const fighter = { id: "roman", name: "Roman", attacks: [], sheet: { spellcasting: null } };
  assert.equal(hasBook(fighter), false);
  assert.equal(hasBook(roman()), true);
  assert.equal(bookView(stateWith(fighter), "roman", ME), null);
  assert.equal(bookView(stateWith(roman()), "nobody", ME), null);
});

test("the shelves: cantrips, each level with its slots, then the spells not prepared", () => {
  const view = bookView(stateWith(roman()), "roman", ME);
  assert.deepEqual(
    view.shelves.map((s) => s.key),
    ["cantrips", "level-1", "level-2", "unprepared"],
  );
  assert.deepEqual(
    view.shelves.map((s) => s.title),
    ["Cantrips", "Level 1", "Level 2", "Not prepared"],
  );
  const [cantrips, one, two, later] = view.shelves;
  assert.equal(cantrips.sub, "at will");
  assert.equal(cantrips.pips, null);
  assert.deepEqual(one.pips, { left: 2, max: 3 });
  assert.equal(one.sub, "2 of 3 slots");
  assert.equal(two.sub, "1 of 2 slots");
  assert.deepEqual(
    one.spells.map((s) => s.id),
    ["magic-missile", "mage-armor", "healing-word"],
  );
  assert.equal(later.sub, "changed after a long rest");
  assert.deepEqual(view.head, { ability: "int", dc: 13, attack: 5, concentrating: "" });
  assert.equal(view.readOnly, "");
});

test("outside a fight: a foe spell is chosen, a heal or buff asks (sheet-cast), what is not castable is dim with why", () => {
  const view = bookView(stateWith(roman()), "roman", ME);
  const act = (id) => [spellOf(view, id).act, spellOf(view, id).why];
  assert.deepEqual(act("fire-bolt"), ["choose", ""]);
  assert.deepEqual(act("magic-missile"), ["choose", ""]);
  assert.deepEqual(act("mage-armor"), ["ask", ""]);
  assert.deepEqual(act("healing-word"), ["ask", ""]);
  assert.deepEqual(act("light"), [null, "Not in play yet"]);
  assert.deepEqual(act("burning-hands"), [null, "Not prepared"]);
  assert.equal(spellOf(view, "light").off, true);
  assert.deepEqual(spellOf(view, "light").tags, ["not in play yet"]);
  assert.deepEqual(spellOf(view, "burning-hands").tags, ["not prepared"]);
  assert.deepEqual(
    ["light", "burning-hands", "fire-bolt"].map((id) => spellOf(view, id).tag),
    ["not in play yet", "not prepared", ""],
  );
  assert.equal(spellOf(view, "fire-bolt").item.id, "fire-bolt");
  assert.equal(spellOf(view, "burning-hands").item, null);
});

test("a spell with no slot or cast left is dim: None left", () => {
  const hero = roman();
  hero.attacks.find((a) => a.id === "misty-step").left = 0;
  const found = spellOf(bookView(stateWith(hero), "roman", ME), "misty-step");
  assert.deepEqual([found.act, found.why, found.off], [null, "None left", true]);
});

test("on the hero's turn: self spells are cast at once, others chosen; what the turn has spent is dim", () => {
  const view = bookView(stateWith(roman(), { fight: fightOn("roman", { action_used: true }) }), "roman", ME);
  const act = (id) => [spellOf(view, id).act, spellOf(view, id).why];
  assert.deepEqual(act("fire-bolt"), [null, "Action used"]);
  assert.equal(spellOf(view, "fire-bolt").tag, "");
  assert.equal(view.hint, "Click a spell to cast it. Hover one for what it does.");
  assert.deepEqual(act("mage-armor"), [null, "Action used"]);
  assert.deepEqual(act("misty-step"), ["use", ""]);
  assert.deepEqual(act("healing-word"), ["choose", ""]);
});

test("on another's turn every spell waits: Gorp's turn", () => {
  const view = bookView(stateWith(roman(), { fight: fightOn("gorp") }), "roman", ME);
  assert.equal(view.hint, "Nothing to cast now: hover a spell for why.");
  for (const id of ["fire-bolt", "magic-missile", "misty-step"]) {
    assert.deepEqual([spellOf(view, id).act, spellOf(view, id).why], [null, "Gorp's turn"]);
  }
  assert.equal(spellOf(view, "burning-hands").why, "Not prepared");
});

test("anyone else's book is read only: no click, a line says who casts", () => {
  for (const meId of ["kit", null]) {
    const view = bookView(stateWith(roman(), { playedBy: "sam" }), "roman", meId);
    assert.equal(view.readOnly, "Only Sam casts Roman's spells.");
    assert.equal(view.hint, view.readOnly);
    const bolt = spellOf(view, "fire-bolt");
    assert.deepEqual([bolt.act, bolt.off, bolt.why], [null, false, ""]);
    assert.equal(spellOf(view, "light").off, true);
  }
});

test("the head says what the hero concentrates on", () => {
  const hero = roman();
  hero.sheet.spellcasting.concentrating = "mage-armor";
  assert.equal(bookView(stateWith(hero), "roman", ME).head.concentrating, "Concentrating on Mage Armor");
});

test("the card: the sheet's spell card with the panel entry's numbers, then how to cast it or why not", () => {
  const view = bookView(stateWith(roman()), "roman", ME);
  const sheet = roman().sheet;
  const missile = bookCard(spellOf(view, "magic-missile"), sheet);
  assert.equal(missile.title, "Magic Missile");
  assert.equal(missile.sub, "1st level Evocation");
  assert.ok(missile.lines.includes("3 x 1d4+1 force (6 to 15)"), missile.lines.join(" | "));
  assert.ok(missile.lines.includes("Level 1 · 2 slots"), missile.lines.join(" | "));
  assert.equal(missile.lines.at(-1), "Magic Missile: what it does.");
  assert.equal(missile.note, "Click to choose it, then click a foe.");
  const heal = bookCard(spellOf(view, "healing-word"), sheet);
  assert.equal(heal.note, "Click to cast it, then choose on whom.");
  const later = bookCard(spellOf(view, "burning-hands"), sheet);
  assert.equal(later.note, "Not prepared: changed after a long rest.");
  assert.equal(later.lines.at(-1), "Burning Hands: what it does.");
  const read = bookView(stateWith(roman(), { playedBy: "sam" }), "roman", "kit");
  assert.equal(bookCard(spellOf(read, "fire-bolt"), sheet).note, "Only Sam casts Roman's spells.");
});
