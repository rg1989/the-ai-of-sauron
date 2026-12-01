// The gear choices of an item (docs/heroes.md sections 3 and 6): the menu is built from the item's "slots" (where
// the server says this hero may put it now) and where it is; a drag between slots and the bag is the same
// command. The window only asks: it sends {seat, do, item, slot} and the server decides.
import { test } from "node:test";
import assert from "node:assert/strict";
import { choicesFor, dropIntent, gearBody } from "../../web/js/ui/heroes/gear.js";
import { item } from "../../web/dev/fixtures/hero-items.js";

const NAMES = { right: "Right hand", left: "Left hand", body: "Armour" };

test("an item in the bag: Equip into each slot it may go to, then Drop", () => {
  const choices = choicesFor(item("dagger"), "pack", NAMES);
  assert.deepEqual(
    choices.map((c) => [c.do, c.slot, c.label]),
    [
      ["equip", "right", "Equip in the right hand"],
      ["equip", "left", "Equip in the left hand"],
      ["drop", null, "Drop"],
    ],
  );
});

test("armour is worn; a thing with no slot can only be dropped", () => {
  assert.deepEqual(
    choicesFor(item("chain-mail"), "pack", NAMES).map((c) => c.label),
    ["Wear", "Drop"],
  );
  assert.deepEqual(
    choicesFor(item("spellbook"), "pack", NAMES).map((c) => c.label),
    ["Drop"],
  );
  assert.deepEqual(
    choicesFor(item("chain-mail", []), "pack", NAMES).map((c) => c.label),
    ["Drop"],
  );
});

test("an item in a slot: Stow it, move it to another slot it may go to, or Drop it from there", () => {
  const choices = choicesFor(item("dagger"), "right", NAMES);
  assert.deepEqual(
    choices.map((c) => [c.do, c.slot, c.label]),
    [
      ["stow", "right", "Stow in the bag"],
      ["equip", "left", "Equip in the left hand"],
      ["drop", "right", "Drop"],
    ],
  );
  assert.deepEqual(
    choicesFor(item("chain-mail"), "body", NAMES).map((c) => c.label),
    ["Take off", "Drop"],
  );
});

test("a drag: bag to a slot equips, a slot to the bag stows, a slot to another slot equips there", () => {
  assert.deepEqual(dropIntent({ item: "dagger", from: "pack" }, "left"), {
    do: "equip",
    item: "dagger",
    slot: "left",
  });
  assert.deepEqual(dropIntent({ item: "dagger", from: "right" }, "pack"), {
    do: "stow",
    item: "dagger",
    slot: "right",
  });
  assert.deepEqual(dropIntent({ item: "dagger", from: "right" }, "left"), {
    do: "equip",
    item: "dagger",
    slot: "left",
  });
  assert.equal(dropIntent({ item: "dagger", from: "pack" }, "pack"), null);
  assert.equal(dropIntent({ item: "dagger", from: "left" }, "left"), null);
  assert.equal(dropIntent(null, "left"), null);
});

test("the command body is {seat, do, item, slot}; a drop from the bag names no slot", () => {
  assert.deepEqual(gearBody(3, { do: "equip", item: "dagger", slot: "left" }), {
    seat: 3,
    do: "equip",
    item: "dagger",
    slot: "left",
  });
  assert.deepEqual(gearBody(3, { do: "drop", item: "rope", slot: null }), {
    seat: 3,
    do: "drop",
    item: "rope",
  });
});
