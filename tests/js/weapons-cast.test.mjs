import assert from "node:assert/strict";
import test from "node:test";

import { holdsWith, kitOf, stateOf } from "../../web/dev/weapons-cast.js";

const catalog = {
  items: {
    dagger: { use: "dagger", skin: "dagger-steel", stats: { kind: "melee", props: ["light"] } },
    shortbow: { use: "bow", skin: "shortbow-rogue", stats: { kind: "ranged", props: ["two-handed"] } },
    shield: { use: "shield", skin: "shield-paladin", stats: { cat: "shield" } },
    longsword: { use: "blade", skin: "longsword-paladin", stats: { kind: "melee", props: [] } },
    arrow: { use: "trinket", skin: "arrow-wood", stats: {} },
  },
  skins: {
    "dagger-steel": { hand: "right" },
    "dagger-bard": { hand: "right" },
    "shortbow-rogue": { hand: "left" },
    "shield-paladin": { hand: "left" },
    "shield-cleric": { hand: "left" },
    "longsword-paladin": { hand: "right" },
    "arrow-wood": { hand: "right" },
  },
};

const bard = {
  id: "nina",
  name: "Nina",
  model: "runaway-bestiary/nina",
  hp: 9,
  holds: { right: { item: "dagger", skin: "dagger-bard" } },
  inventory: [{ item: "dagger", count: 2, skin: "dagger-bard" }, { item: "shortbow" }, { item: "arrow" }],
};
const paladin = {
  id: "vex",
  name: "Vex",
  model: "runaway-bestiary/vex",
  hp: 12,
  holds: { right: { item: "longsword" }, left: { item: "shield" } },
  inventory: [{ item: "longsword" }, { item: "shield" }],
};

test("a hero's kit is its weapons and shield, each look once, its own skin kept", () => {
  assert.deepEqual(kitOf(bard, catalog), [
    { item: "dagger", skin: "dagger-bard" },
    { item: "shortbow", skin: "shortbow-rogue" },
  ]);
  assert.deepEqual(kitOf(paladin, catalog), [
    { item: "longsword", skin: "longsword-paladin" },
    { item: "shield", skin: "shield-paladin" },
  ]);
});

test("a held weapon goes in its skin's hand; a bow or a two-handed weapon empties the other hand", () => {
  assert.deepEqual(holdsWith(paladin, catalog, { item: "dagger" }), {
    right: { item: "dagger", skin: "dagger-steel" },
    left: { item: "shield", skin: "shield-paladin" },
  });
  assert.deepEqual(holdsWith(paladin, catalog, { item: "shortbow" }), {
    left: { item: "shortbow", skin: "shortbow-rogue" },
  });
  assert.deepEqual(holdsWith(paladin, catalog, { item: "shield", skin: "shield-cleric" }).left, {
    item: "shield",
    skin: "shield-cleric",
  });
});

test("the snapshot puts the heroes on a diagonal, or one hero alone with the asked weapon", () => {
  const all = stateOf(catalog, [bard, paladin]);
  assert.deepEqual(
    all.figures.map((f) => f.id),
    ["nina", "vex"],
  );
  assert.deepEqual(all.figures[0].holds.right, { item: "dagger", skin: "dagger-bard" });
  assert.ok(all.figures[1].cell[0] > all.figures[0].cell[0]);
  // on a diagonal: a close view from the front or a side has no neighbour standing behind in line
  assert.ok(all.figures[1].cell[1] > all.figures[0].cell[1]);
  const one = stateOf(catalog, [bard, paladin], { hero: "vex", item: "dagger", skin: "dagger-bard" });
  assert.equal(one.figures.length, 1);
  assert.deepEqual(one.figures[0].holds.right, { item: "dagger", skin: "dagger-bard" });
  assert.throws(() => stateOf(catalog, [bard], { hero: "nobody" }), /nobody/);
});
