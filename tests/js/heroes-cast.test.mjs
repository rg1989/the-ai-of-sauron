// Casting and using outside a fight from the character sheet (the old game's spellcast, on the sheet): a heal or a
// buff aimed at a friend or the hero itself gets a Cast or Use button, never in a fight; a friend's spell asks "On
// whom?" with the party's heroes; the slot is sent only when the player chose among several.
import { test } from "node:test";
import assert from "node:assert/strict";
import { castables, castBody, castTargets, castWho } from "../../web/js/ui/heroes/cast.js";

const entry = (id, more = {}) => ({ id, name: id, cost: "action", level: 0, ...more });

const nina = {
  id: "nina",
  name: "Nina",
  hp: 4,
  max_hp: 9,
  attacks: [
    entry("vicious-mockery", { group: "cantrip", kind: "spell", roll: "save", aim: "foe", left: null }),
    entry("healing-word", {
      group: "spell",
      kind: "spell",
      roll: "heal",
      aim: "friend",
      level: 1,
      left: 2,
      slots: [1],
      cost: "bonus",
    }),
    entry("bless", {
      group: "spell",
      kind: "spell",
      roll: "buff",
      aim: "friend",
      level: 1,
      left: 3,
      free: 1,
      slots: [1],
    }),
    entry("cure-wounds", {
      group: "spell",
      kind: "spell",
      roll: "heal",
      aim: "friend",
      level: 1,
      left: 0,
      slots: [],
    }),
    entry("aid", {
      group: "spell",
      kind: "spell",
      roll: "buff",
      aim: "friend",
      level: 2,
      left: 2,
      slots: [2, 3],
    }),
    entry("mage-armor", {
      group: "spell",
      kind: "spell",
      roll: "buff",
      aim: "self",
      level: 1,
      left: 1,
      slots: [1],
    }),
    entry("bardic-inspiration", { group: "feature", kind: "feature", roll: "buff", aim: "friend", left: 3 }),
  ],
};

const dottie = {
  id: "dottie-ironmuffin",
  name: "Dottie Ironmuffin",
  hp: 20,
  max_hp: 22,
  attacks: [
    entry("greatsword", { group: "weapon", kind: "weapon", roll: "attack" }),
    entry("second-wind", {
      group: "feature",
      kind: "feature",
      roll: "heal",
      aim: "self",
      left: 2,
      cost: "bonus",
    }),
    entry("action-surge", {
      group: "feature",
      kind: "feature",
      roll: "buff",
      aim: "self",
      left: 1,
      cost: "free",
    }),
  ],
};

const state = (fight = null) => ({
  fight,
  seats: [
    { id: 1, hero: "nina", owner: "host" },
    { id: 2, hero: "dottie-ironmuffin", owner: "guest-1" },
  ],
  figures: [nina, dottie, { id: "nib", name: "Nib", side: "foe", hp: 5, max_hp: 5 }],
});

test("a heal or a buff aimed at a friend or the hero is cast outside a fight; a foe's spell and a weapon are not", () => {
  const ids = [...castables(nina, state()).keys()];
  assert.deepEqual(ids, ["healing-word", "bless", "cure-wounds", "aid", "mage-armor", "bardic-inspiration"]);
  assert.equal(castables(nina, state()).get("healing-word").verb, "Cast");
  assert.equal(castables(nina, state()).get("bardic-inspiration").verb, "Use");
});

test("in a fight the sheet casts nothing: the turn bar does", () => {
  assert.equal(castables(nina, state({ round: 1 })).size, 0);
});

test("Second Wind is used from the sheet; Action Surge, which is only for a turn, is not offered", () => {
  const ids = [...castables(dottie, state()).keys()];
  assert.deepEqual(ids, ["second-wind"]);
  assert.equal(castables(dottie, state()).get("second-wind").verb, "Use");
});

test("a spell with nothing left is shown spent with the reason", () => {
  const cure = castables(nina, state()).get("cure-wounds");
  assert.equal(cure.spent, true);
  assert.equal(cure.why, "None left");
  assert.equal(castables(nina, state()).get("healing-word").spent, false);
});

test("On whom? lists the party's heroes with their hit points, never a foe", () => {
  assert.deepEqual(castTargets(state()), [
    { id: "nina", name: "Nina", hp: 4, max: 9 },
    { id: "dottie-ironmuffin", name: "Dottie Ironmuffin", hp: 20, max: 22 },
  ]);
});

test("a self spell or feature with one way to cast goes at once to the hero; a friend's asks", () => {
  const casts = castables(nina, state());
  assert.equal(castWho(casts.get("mage-armor"), nina), "nina");
  assert.equal(castWho(casts.get("healing-word"), nina), null);
  assert.equal(castWho(castables(dottie, state()).get("second-wind"), dottie), "dottie-ironmuffin");
});

test("the slot goes with the command only when the player chose among several levels", () => {
  const casts = castables(nina, state());
  assert.deepEqual(castBody(casts.get("healing-word"), "dottie-ironmuffin", 1), {
    attack: "healing-word",
    target: "dottie-ironmuffin",
  });
  assert.deepEqual(castBody(casts.get("aid"), "nina", 3), { attack: "aid", target: "nina", slot: 3 });
  assert.deepEqual(castBody(casts.get("bless"), "nina", "free"), { attack: "bless", target: "nina" });
  assert.deepEqual(casts.get("bless").slots, ["free", 1]);
});
