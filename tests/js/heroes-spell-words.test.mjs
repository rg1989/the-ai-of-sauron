// The words the sheet says about a spell and about the hero's spellcasting (docs/notes/heroes.md round 3): a spell
// the board cannot run is "not in play yet"; always prepared and where from; Concentration; casts with no slot; the
// spell concentrated on; when the prepared list may change; the prepared count leaves out the always-prepared ones.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  changesWords,
  concentratingLine,
  preparedCount,
  spellTags,
} from "../../web/js/ui/heroes/spell-words.js";

const spell = (extra) => ({ id: "bless", name: "Bless", level: 1, play: true, always: false, ...extra });

test("a spell the board cannot run is tagged first, and nothing else is said of a plain one", () => {
  assert.deepEqual(spellTags(spell({ play: false })), ["not in play yet"]);
  assert.deepEqual(spellTags(spell({})), []);
});

test("Concentration, always prepared with its source, and the free casts left", () => {
  const tags = spellTags(
    spell({ concentration: true, always: true, source: "initiate", free: { left: 1, max: 1 } }),
    {
      species: "Wood elf",
    },
  );
  assert.deepEqual(tags, ["Concentration", "always prepared (Magic Initiate)", "1 free cast left"]);
  assert.deepEqual(spellTags(spell({ always: true, source: "species" }), { species: "Wood elf" }), [
    "always prepared (Wood elf)",
  ]);
  assert.deepEqual(spellTags(spell({ always: true, source: "feature" })), [
    "always prepared (class feature)",
  ]);
  assert.deepEqual(spellTags(spell({ free: { left: 0, max: 2 } })), ["no free cast left (2 a long rest)"]);
  assert.deepEqual(spellTags(spell({ free: { left: 2, max: 2 } })), ["2 free casts left"]);
});

test("a cantrip is never 'always prepared' (cantrips are known, not prepared)", () => {
  assert.deepEqual(spellTags(spell({ level: 0, always: true, source: "species" }), { species: "Wood elf" }), [
    "from Wood elf",
  ]);
  assert.deepEqual(spellTags(spell({ level: 0, always: false, source: "initiate" })), [
    "from Magic Initiate",
  ]);
});

test("when the prepared list changes, in words", () => {
  assert.equal(changesWords("long"), "changed after a long rest");
  assert.equal(changesWords("one"), "one may be swapped after a long rest");
  assert.equal(changesWords("level"), "one may be swapped at a new level");
  assert.equal(changesWords(undefined), "");
});

test("the spell concentrated on, by its name", () => {
  const casting = { concentrating: "bless", prepared: [spell({})], cantrips: [], known: [] };
  assert.equal(concentratingLine(casting), "Concentrating on Bless");
  assert.equal(concentratingLine({ ...casting, concentrating: null }), "");
  assert.equal(
    concentratingLine({ ...casting, concentrating: "hunters-mark" }),
    "Concentrating on Hunters Mark",
  );
});

test("the prepared count leaves out the always-prepared spells", () => {
  const casting = {
    can_prepare: 4,
    prepared: [spell({}), spell({ id: "a", always: true }), spell({ id: "b" })],
  };
  assert.equal(preparedCount(casting), "2 of 4");
});

test("an attack row of the sheet says the spell's roll: to hit, a save's DC, a sure hit, healing or no roll", async () => {
  const { rollBox, damageBox } = await import("../../web/js/ui/heroes/spell-words.js");
  const casting = {
    dc: 13,
    cantrips: [
      { id: "fire-bolt", roll: "attack" },
      { id: "acid-splash", roll: "save" },
    ],
    prepared: [
      { id: "magic-missile", roll: "auto" },
      { id: "cure-wounds", roll: "heal" },
      { id: "bless", roll: "buff" },
    ],
    known: [],
  };
  const row = (id, extra) => ({ id, to_hit: 5, damage: "1d6", type: "acid", ...extra });
  assert.deepEqual(rollBox(row("fire-bolt"), casting), { value: "+5", label: "to hit" });
  assert.deepEqual(rollBox(row("acid-splash"), casting), { value: "DC 13", label: "save" });
  assert.deepEqual(rollBox(row("magic-missile"), casting), { value: "Sure", label: "hit" });
  assert.deepEqual(rollBox(row("cure-wounds"), casting), null);
  assert.deepEqual(rollBox(row("bless"), casting), null);
  assert.deepEqual(rollBox(row("dagger", { to_hit: 3 }), casting), { value: "+3", label: "to hit" });
  assert.deepEqual(rollBox(row("dagger", { to_hit: -1 }), null), { value: "-1", label: "to hit" });
  assert.deepEqual(damageBox(row("acid-splash"), casting), { value: "1d6", label: "acid" });
  assert.deepEqual(damageBox(row("cure-wounds", { damage: "2d8+3", type: "" }), casting), {
    value: "2d8+3",
    label: "healing",
  });
  assert.equal(damageBox(row("bless", { damage: "", type: "" }), casting), null);
});
