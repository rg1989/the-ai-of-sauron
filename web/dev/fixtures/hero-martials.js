// Two heroes of the hero fixtures, in the snapshot shape of docs/heroes.md section 2: Dottie, a level 1 fighter
// in chain mail with a shield, and Nettle, a level 1 rogue with a full bag who wears a chain shirt she is not
// trained in (the warning). SRD 5.2.1.

import { abilities, gear, skills } from "./hero-build.js";
import { item } from "./hero-items.js";

const feature = (id, name, source, text, uses = null, play = true) => ({
  id,
  name,
  source,
  text,
  uses,
  play,
});
const DOTTIE = { str: 17, dex: 13, con: 15, int: 8, wis: 12, cha: 10 };
const NETTLE = { str: 8, dex: 17, con: 15, int: 13, wis: 12, cha: 10 };

export const dottie = {
  level: 1,
  class: { id: "fighter", name: "Fighter" },
  subclass: null,
  species: "Dwarf",
  background: "Soldier",
  prof: 2,
  abilities: abilities(DOTTIE, ["str", "con"], 2),
  skills: skills(DOTTIE, ["athletics", "intimidation", "perception", "survival"], [], 2),
  passive: 13,
  init: 1,
  speed: 6,
  ac: 18,
  ac_from: "chain mail, shield",
  hp: 13,
  max_hp: 13,
  hit_dice: { die: 10, left: 1, max: 1 },
  warnings: [],
  attacks: [
    {
      id: "longsword",
      name: "Longsword",
      to_hit: 5,
      damage: "1d8+5",
      type: "slashing",
      reach: "melee",
      notes: "Dueling +2 · Sap",
    },
  ],
  spellcasting: null,
  features: [
    feature(
      "fighting-style",
      "Fighting Style: Dueling",
      "Fighter 1",
      "+2 damage with a melee weapon in one hand.",
    ),
    feature(
      "second-wind",
      "Second Wind",
      "Fighter 1",
      "A bonus action: regain 1d10 + your fighter level hit points.",
      { left: 2, max: 2, back: "short" },
    ),
    feature(
      "weapon-mastery",
      "Weapon Mastery",
      "Fighter 1",
      "Sap (longsword), Slow (javelin), Push (warhammer).",
    ),
    feature("dwarven-resilience", "Dwarven Resilience", "Dwarf", "Resistance to poison damage."),
    feature("dwarven-toughness", "Dwarven Toughness", "Dwarf", "+1 hit point for every level."),
    feature(
      "stonecunning",
      "Stonecunning",
      "Dwarf",
      "Tremorsense for 10 minutes.",
      { left: 2, max: 2, back: "long" },
      false,
    ),
  ],
  gear: gear({ right: item("longsword"), left: item("shield"), body: item("chain-mail") }, [
    item("javelin"),
    item("javelin"),
    item("rations"),
  ]),
  pending: null,
};

export const nettle = {
  level: 1,
  class: { id: "rogue", name: "Rogue" },
  subclass: null,
  species: "Halfling",
  background: "Criminal",
  prof: 2,
  abilities: abilities(NETTLE, ["dex", "int"], 2),
  skills: skills(
    NETTLE,
    ["acrobatics", "deception", "investigation", "perception", "sleight_of_hand", "stealth"],
    ["sleight_of_hand", "stealth"],
    2,
  ),
  passive: 13,
  init: 3,
  speed: 6,
  ac: 15,
  ac_from: "chain shirt",
  hp: 4,
  max_hp: 10,
  hit_dice: { die: 8, left: 0, max: 1 },
  warnings: [
    "Nettle is not trained in the chain shirt: disadvantage on every Strength and Dexterity roll, and no spells.",
  ],
  attacks: [
    {
      id: "dagger",
      name: "Dagger",
      to_hit: 5,
      damage: "1d4+3",
      type: "piercing",
      reach: "melee",
      notes: "finesse · light · thrown 4/12 · Nick",
    },
    {
      id: "shortsword",
      name: "Shortsword",
      to_hit: 5,
      damage: "1d6",
      type: "piercing",
      reach: "melee",
      notes: "off hand, no modifier · Vex",
    },
  ],
  spellcasting: null,
  features: [
    feature(
      "sneak-attack",
      "Sneak Attack",
      "Rogue 1",
      "Once a turn, +1d6 damage with advantage or a friend beside the foe.",
    ),
    feature("expertise", "Expertise", "Rogue 1", "Sleight of Hand and Stealth: twice the proficiency bonus."),
    feature("thieves-cant", "Thieves' Cant", "Rogue 1", "The secret tongue of thieves.", null, false),
    feature(
      "weapon-mastery",
      "Weapon Mastery",
      "Rogue 1",
      "Vex (shortsword); Nick (dagger) is not in play yet.",
    ),
    feature("luck", "Luck", "Halfling", "Reroll a 1 on a d20 test.", null, false),
    feature(
      "naturally-stealthy",
      "Naturally Stealthy",
      "Halfling",
      "Hide behind a bigger creature.",
      null,
      false,
    ),
  ],
  gear: gear({ right: item("dagger"), left: item("shortsword"), body: item("chain-shirt") }, [
    item("dagger"),
    item("shortbow"),
    item("thieves-tools"),
    item("rope"),
    item("potion-of-healing"),
    item("potion-of-healing"),
    item("rations"),
    item("torch"),
    item("leather-armor"),
    item("shiny-button"),
    item("pie"),
    item("holy-symbol"),
  ]),
  pending: null,
};
