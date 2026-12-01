// The panel's chosen entry (web/js/ui/attacks.js makeAttackChoice, docs/action-panel.md section 5.1): nothing is
// chosen until the player chooses; one entry is chosen at a time; a second click on it lets go of it, and so do
// another hero, an entry that is spent or gone, and a new moment of the game (the end of my turn, a fight
// beginning or ending). A right click, Esc and a use let go by hand (play/right-click.js, play/controls.js).
import { test } from "node:test";
import assert from "node:assert/strict";
import { attackItems, makeAttackChoice } from "../../web/js/ui/attacks.js";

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
  attacks: [{ id: "dagger", name: "dagger", kind: "melee", roll: "attack", uses: 0, left: null }],
};

test("the choice starts empty, takes a pick and comes back as the item", () => {
  const choice = makeAttackChoice();
  const items = attackItems(roman);
  assert.equal(choice.chosen("roman", items), null);
  choice.pick("roman", "fire-bolt");
  assert.equal(choice.chosen("roman", items).id, "fire-bolt");
  choice.pick("roman", "quarterstaff");
  assert.equal(choice.chosen("roman", items).id, "quarterstaff");
});

test("a click on the chosen tile lets go of it; a click on another chooses that one", () => {
  const choice = makeAttackChoice();
  const items = attackItems(roman);
  assert.equal(choice.toggle("roman", "fire-bolt"), true);
  assert.equal(choice.chosen("roman", items).id, "fire-bolt");
  assert.equal(choice.toggle("roman", "magic-missile"), true);
  assert.equal(choice.chosen("roman", items).id, "magic-missile");
  assert.equal(choice.toggle("roman", "magic-missile"), false);
  assert.equal(choice.chosen("roman", items), null);
});

test("letting go: by hand, by another hero showing, by an entry that is spent or gone", () => {
  const choice = makeAttackChoice();
  const items = attackItems(roman);
  choice.pick("roman", "fire-bolt");
  choice.letGo();
  assert.equal(choice.chosen("roman", items), null);
  choice.pick("roman", "fire-bolt");
  assert.equal(choice.chosen("nina", attackItems(nina)), null); // the hero changed
  assert.equal(choice.chosen("roman", items), null); // and it stays let go
  choice.pick("roman", "fire-bolt");
  const used = attackItems(roman, { action_used: true });
  assert.equal(choice.chosen("roman", used), null); // spent now
  assert.equal(choice.chosen("roman", items), null); // not chosen again by itself next turn
  choice.pick("roman", "fire-bolt");
  assert.equal(choice.chosen("roman", []), null);
  assert.equal(choice.held(), null);
});

test("the choice is let go when its moment passes: the end of my turn, a fight beginning or ending", () => {
  const choice = makeAttackChoice();
  const items = attackItems(roman);
  choice.scope("turn:1");
  choice.pick("roman", "fire-bolt");
  choice.scope("turn:1"); // the same moment: kept
  assert.equal(choice.chosen("roman", items).id, "fire-bolt");
  choice.scope("wait:1");
  assert.equal(choice.chosen("roman", items), null);
  choice.scope("calm:");
  choice.pick("roman", "fire-bolt");
  choice.scope("turn:1");
  assert.equal(choice.chosen("roman", items), null);
});
