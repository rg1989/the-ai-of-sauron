// The martial heroes' entries of the action panel's fixtures: Dottie (a fighter: Second Wind, Action Surge) and
// Nettle (a rogue: Steady Aim; her Cunning Action moves are in panel-entries.js). SRD 5.2.1 numbers.
//
//   DOTTIE, NETTLE    [attack]

import { UNARMED, dice, feature, hit, weapon } from "./panel-make.js";

export const DOTTIE = [
  weapon(
    "longsword",
    "Longsword",
    "blade",
    "melee",
    5,
    "1d8+3",
    "slashing",
    {
      to_hit: hit("Strength", 3),
      damage: dice("1d8", "Strength", 3),
    },
    "Versatile (1d10 in two hands). Mastery Sap: a hit gives the target disadvantage on its next attack roll.",
  ),
  weapon(
    "handaxe-thrown",
    "Handaxe (thrown)",
    "thrown",
    "ranged",
    5,
    "1d6+3",
    "slashing",
    {
      to_hit: hit("Strength", 3),
      damage: dice("1d6", "Strength", 3),
    },
    "Light, thrown (4 / 12 squares). Mastery Vex: a hit gives you advantage on your next attack at it.",
    {
      range: 4,
    },
  ),
  UNARMED(3),
  feature(
    "second-wind",
    "Second Wind",
    "bonus",
    "self",
    "heal",
    2,
    "1d10+1",
    "Regain 1d10 + your fighter level hit points.",
    {
      damage: [
        ["1d10", null],
        ["Fighter level", 1],
      ],
    },
  ),
  feature(
    "action-surge",
    "Action Surge",
    "free",
    "self",
    "buff",
    1,
    "",
    "On your turn, take one more action. Once until a rest.",
  ),
];

export const NETTLE = [
  weapon(
    "shortbow",
    "Shortbow",
    "bow",
    "ranged",
    5,
    "1d6+3",
    "piercing",
    {
      to_hit: hit("Dexterity", 3),
      damage: dice("1d6", "Dexterity", 3),
    },
    "Ammunition, two-handed (16 / 64 squares). Mastery Vex: a hit gives you advantage on your next attack at it.",
    {
      range: 16,
    },
  ),
  weapon(
    "dagger",
    "Dagger",
    "dagger",
    "melee",
    5,
    "1d4+3",
    "piercing",
    {
      to_hit: hit("Dexterity", 3),
      damage: dice("1d4", "Dexterity", 3),
    },
    "Finesse, light, thrown (4 / 12 squares). Mastery Nick.",
  ),
  UNARMED(0),
  feature(
    "steady-aim",
    "Steady Aim",
    "bonus",
    "self",
    "buff",
    null,
    "",
    "If you have not moved this turn: advantage on your next attack roll; your speed is 0 for the rest of the turn.",
  ),
];
