// The casters' entries of the action panel's fixtures: Roman (a wizard, lifted to level 3 for the Level 2 group)
// and Nina (a bard). SRD 5.2.1 numbers for their sheets.
//
//   ROMAN, NINA    [attack]

import { UNARMED, dc, dice, feature, hit, spell, weapon } from "./panel-make.js";

const STAFF = weapon(
  "quarterstaff",
  "Quarterstaff",
  "staff",
  "melee",
  2,
  "1d6",
  "bludgeoning",
  {
    to_hit: hit("Strength", 0),
    damage: dice("1d6"),
  },
  "Versatile (1d8 in two hands). Mastery Topple: a hit makes the target save (Constitution) or fall prone.",
);

export const ROMAN = [
  STAFF,
  weapon(
    "dagger",
    "Dagger",
    "dagger",
    "melee",
    4,
    "1d4+2",
    "piercing",
    {
      to_hit: hit("Dexterity", 2),
      damage: dice("1d4", "Dexterity", 2),
    },
    "Finesse, light, thrown (4 / 12 squares). Mastery Nick: the extra attack of a light weapon is part of the action.",
  ),
  UNARMED(0),
  spell(
    "fire-bolt",
    "Fire Bolt",
    0,
    "attack",
    {
      range: 24,
      to_hit: 5,
      damage: "1d10",
      type: "fire",
      math: { to_hit: hit("Intelligence", 3), damage: dice("1d10") },
    },
    "A mote of fire at a creature or object in range. A flammable object it hits ignites.",
  ),
  spell(
    "ray-of-frost",
    "Ray of Frost",
    0,
    "attack",
    {
      range: 12,
      to_hit: 5,
      damage: "1d8",
      type: "cold",
      math: { to_hit: hit("Intelligence", 3), damage: dice("1d8") },
    },
    "A frigid beam: on a hit the target's speed drops by 2 squares until the start of your next turn.",
  ),
  spell(
    "magic-missile",
    "Magic Missile",
    1,
    "auto",
    {
      range: 24,
      damage: "3 x 1d4+1",
      type: "force",
      math: { damage: [["3 x 1d4+1", null]] },
    },
    "Three darts of force, each 1d4 + 1 force damage to a creature you can see. They never miss.",
    {
      left: 5,
      slots: [1, 2],
    },
  ),
  spell(
    "burning-hands",
    "Burning Hands",
    1,
    "save",
    {
      damage: "3d6",
      type: "fire",
      save: { ability: "dex", dc: 13 },
      math: { dc: dc("Intelligence", 3), damage: dice("3d6") },
    },
    "Flames from your fingertips: each creature in the cone saves (Dexterity), 3d6 fire on a failure, half on a success.",
    {
      left: 5,
      slots: [1, 2],
      shape: { kind: "cone", size: 3 },
      areas: {},
    },
  ),
  spell(
    "mage-armor",
    "Mage Armor",
    1,
    "buff",
    { reach: 1 },
    "Your base AC becomes 13 + your Dexterity modifier for 8 hours.",
    {
      aim: "self",
      left: 5,
      slots: [1, 2],
    },
  ),
  spell(
    "scorching-ray",
    "Scorching Ray",
    2,
    "attack",
    {
      range: 24,
      to_hit: 5,
      damage: "2d6",
      type: "fire",
      math: { to_hit: hit("Intelligence", 3), damage: dice("2d6") },
    },
    "Three rays of fire, each its own attack roll: 2d6 fire on a hit.",
    { left: 2, slots: [2] },
  ),
  spell(
    "misty-step",
    "Misty Step",
    2,
    "buff",
    {},
    "Silver mist: you teleport up to 6 squares to a free square you can see.",
    {
      aim: "self",
      cost: "bonus",
      left: 2,
      slots: [2],
    },
  ),
];

export const NINA = [
  weapon(
    "dagger",
    "Dagger",
    "dagger",
    "melee",
    4,
    "1d4+2",
    "piercing",
    {
      to_hit: hit("Dexterity", 2),
      damage: dice("1d4", "Dexterity", 2),
    },
    "Finesse, light, thrown (4 / 12 squares). Mastery Nick.",
  ),
  spell(
    "vicious-mockery",
    "Vicious Mockery",
    0,
    "save",
    {
      range: 12,
      damage: "1d6",
      type: "psychic",
      save: { ability: "wis", dc: 13 },
      math: { dc: dc("Charisma", 3), damage: dice("1d6") },
    },
    "Insults laced with magic: on a failed Wisdom save, 1d6 psychic and disadvantage on its next attack roll.",
  ),
  spell(
    "healing-word",
    "Healing Word",
    1,
    "heal",
    {
      range: 12,
      damage: "1d4+3",
      math: { damage: dice("1d4", "Charisma", 3) },
    },
    "A creature you can see in range regains 1d4 + your spellcasting modifier hit points.",
    {
      aim: "friend",
      cost: "bonus",
      left: 2,
      slots: [1],
    },
  ),
  spell(
    "dissonant-whispers",
    "Dissonant Whispers",
    1,
    "save",
    {
      range: 12,
      damage: "3d6",
      type: "psychic",
      save: { ability: "wis", dc: 13 },
      math: { dc: dc("Charisma", 3), damage: dice("3d6") },
    },
    "A discordant melody: on a failed Wisdom save, 3d6 psychic and it must use its reaction to move away from you.",
    {
      left: 2,
      slots: [1],
    },
  ),
  feature(
    "bardic-inspiration",
    "Bardic Inspiration",
    "bonus",
    "friend",
    "buff",
    3,
    "1d6",
    "Another creature within 12 squares gains a d6 to add to a d20 test it fails, once.",
  ),
];
