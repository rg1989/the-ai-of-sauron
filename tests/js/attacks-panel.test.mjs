// The attack bar's rules for the action panel (docs/action-panel.md section 2): an entry keeps the server's
// numbers and words for the tooltip, the common moves are a group of their own, and no entry is chosen by
// itself.
import { test } from "node:test";
import assert from "node:assert/strict";
import { attackItems, chooseAttack } from "../../web/js/ui/attacks.js";

// The action panel (docs/action-panel.md section 2): an entry carries its numbers for the tooltip as the server
// gives them, and the common moves are entries of their own group.
const longsword = {
  id: "longsword",
  name: "Longsword",
  group: "weapon",
  cost: "action",
  kind: "melee",
  use: "blade",
  reach: 1,
  range: 0,
  aim: "foe",
  left: null,
  to_hit: 5,
  damage: "1d8+3",
  type: "slashing",
  save: null,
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
  about: "Versatile (1d10 in two hands).",
};
const move = (id, cost = "action", aim = "self") => ({
  id,
  name: id,
  group: "common",
  kind: "move",
  cost,
  aim,
});

test("an entry keeps the server's numbers and words for the tooltip; missing ones read as none", () => {
  const [item] = attackItems({ id: "dottie", attacks: [longsword] });
  assert.equal(item.to_hit, 5);
  assert.equal(item.damage, "1d8+3");
  assert.equal(item.type, "slashing");
  assert.deepEqual(item.math.to_hit, longsword.math.to_hit);
  assert.equal(item.about, "Versatile (1d10 in two hands).");
  assert.equal(item.use, "blade");
  assert.equal(item.reach, 1);
  const [bare] = attackItems({ id: "x", attacks: [{ id: "claws", name: "claws" }] });
  assert.equal(bare.to_hit, null);
  assert.equal(bare.save, null);
  assert.deepEqual(bare.math, {});
  assert.equal(bare.about, "");
});

test("the common moves are their own group, greyed when the action or the bonus action they need is used", () => {
  const hero = {
    id: "nettle",
    attacks: [move("dodge"), move("shove", "action", "foe"), move("cunning-hide", "bonus")],
  };
  const items = attackItems(hero, { action_used: true, bonus_used: false });
  assert.deepEqual(
    items.map((i) => [i.id, i.group, i.spent]),
    [
      ["dodge", "common", true],
      ["shove", "common", true],
      ["cunning-hide", "common", false],
    ],
  );
});

test("no entry is chosen by itself; Help or Shove is chosen like any other, by the player", () => {
  const hero = {
    id: "dottie",
    attacks: [move("help", "action", "foe"), move("shove", "action", "foe"), longsword],
  };
  assert.equal(chooseAttack(attackItems(hero, {}), null), null);
  assert.equal(chooseAttack(attackItems(hero, {}), "shove"), "shove");
  assert.equal(chooseAttack(attackItems(hero, {}), "longsword"), "longsword");
});
