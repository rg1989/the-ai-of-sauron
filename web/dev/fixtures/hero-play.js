// The play fixtures of the hero windows' second round (docs/heroes.md sections 2 and 4) on top of heroState(): the
// level-up picks waiting (Roman: two spells for the spellbook and Scholar; Dottie: the Ability Score Improvement
// at level 4; Nina: Expertise, but she is Sam's), the level_up beats, a fight with the turn bar's entries for each
// hero, and roll beats (an attack with Sneak Attack, saving throws, Bardic Inspiration, a mastery). SRD 5.2.1.
//
//   withPicks(state) -> state        sets the three heroes' sheet.pending (and level)
//   LEVEL_BEATS                      level_up cues for Roman (2), Dottie (4), Nina (2)
//   inFight(state, current, used?) -> state     fight with order and the action / bonus action used or not; the
//                                                heroes' entries with the common moves (fixtures/panel-entries.js)
//   ROLL_BEATS                       roll beats for the roll card

import { entriesOf } from "./panel-entries.js";

const option = (id, name, text, most) => (most === undefined ? { id, name, text } : { id, name, text, most });

const ROMAN_PICKS = [
  {
    id: "spells",
    label: "Two spells for the spellbook",
    text: "A wizard copies two wizard spells of a level they can cast into the spellbook at each new level.",
    count: 2,
    options: [
      option("sleep", "Sleep", "Level 1 · creatures in a 1-square sphere fall unconscious on a failed save."),
      option(
        "thunderwave",
        "Thunderwave",
        "Level 1 · 2d8 thunder in a cube; a save halves it and stops the push.",
      ),
      option("chromatic-orb", "Chromatic Orb", "Level 1 · 3d8 of a damage type you choose, by spell attack."),
      option("false-life", "False Life", "Level 1 · you gain 2d4 + 4 temporary hit points."),
    ],
  },
  {
    id: "scholar",
    label: "Scholar",
    text: "Expertise in one of these skills you are trained in.",
    count: 1,
    options: [
      option("arcana", "Arcana", "+5 now, +7 with expertise"),
      option("history", "History", "+5 now, +7 with expertise"),
      option("investigation", "Investigation", "+5 now, +7 with expertise"),
    ],
  },
];

const DOTTIE_PICKS = [
  {
    id: "asi",
    label: "Ability Score Improvement",
    text: "Increase one ability score by 2, or two ability scores by 1 each. No score may go above 20.",
    points: 2,
    options: [
      option("str", "Strength", "17 now", 2),
      option("dex", "Dexterity", "13 now", 2),
      option("con", "Constitution", "15 now", 2),
      option("int", "Intelligence", "8 now", 2),
      option("wis", "Wisdom", "12 now", 2),
      option("cha", "Charisma", "10 now", 2),
    ],
  },
];

const NINA_PICKS = [
  {
    id: "expertise",
    label: "Expertise",
    text: "Two skills you are trained in: your proficiency bonus is doubled for them.",
    count: 2,
    options: [
      option("performance", "Performance", "+5"),
      option("persuasion", "Persuasion", "+5"),
      option("deception", "Deception", "+5"),
    ],
  },
];

function heroOf(state, id) {
  return state.figures.find((f) => f.id === id);
}

export function withPicks(state) {
  heroOf(state, "roman").sheet.pending = { level: 2, picks: ROMAN_PICKS };
  heroOf(state, "dottie-ironmuffin").sheet.pending = { level: 4, picks: DOTTIE_PICKS };
  heroOf(state, "nina").sheet.pending = { level: 2, picks: NINA_PICKS };
  return state;
}

const levelBeat = (who, level, gains, picks) => ({ kind: "cue", cue: "level_up", who, level, gains, picks });

export const LEVEL_BEATS = [
  levelBeat(
    "roman",
    2,
    ["Hit points +6 (now 14)", "Hit Dice: 2d6", "Spell slots: three of the 1st level", "Prepared spells: 5"],
    true,
  ),
  levelBeat(
    "dottie-ironmuffin",
    4,
    ["Hit points +8 (now 37)", "Hit Dice: 4d10", "Ability Score Improvement (choose below)"],
    true,
  ),
  levelBeat("nina", 2, ["Hit points +6 (now 15)", "Jack of All Trades", "Expertise in two skills"], true),
];

export function inFight(state, current, used = {}) {
  for (const figure of state.figures) figure.attacks = entriesOf(figure.id, true);
  const order = ["roman", "nina", "dottie-ironmuffin", "nettle-quickpocket"];
  state.fight = {
    round: 2,
    order,
    at: order.indexOf(current),
    current,
    action_used: Boolean(used.action),
    bonus_used: Boolean(used.bonus),
    move_left: 4,
    speed: 6,
  };
  state.v += 1;
  return state;
}

const roll = (extra) => ({ kind: "roll", dice: [12], bonus: 5, total: 17, ok: true, ...extra });

export const ROLL_BEATS = [
  roll({
    what: "attack",
    who: "nettle-quickpocket",
    label: "Nettle attacks Nib with her shortbow",
    against: "AC 12",
    damage: 11,
    notes: ["Sneak Attack: +1d6 (4)", "Vex: advantage on her next attack at Nib"],
  }),
  roll({
    what: "save",
    who: "nib",
    by: "nina",
    label: "Nib saves against Vicious Mockery",
    ability: "wis",
    dice: [7],
    bonus: 0,
    total: 7,
    against: "DC 13",
    ok: false,
    damage: 3,
    notes: ["Nib has disadvantage on its next attack roll."],
  }),
  roll({
    what: "save",
    who: "gorp",
    by: "roman",
    label: "Gorp saves against Thunderwave",
    ability: "con",
    dice: [16],
    bonus: 1,
    total: 17,
    against: "DC 13",
    ok: true,
    damage: 4,
    half: true,
  }),
  roll({
    what: "attack",
    who: "dottie-ironmuffin",
    label: "Dottie attacks Gorp with her longsword",
    dice: [9],
    bonus: 5,
    total: 18,
    against: "AC 13",
    damage: 9,
    notes: ["Bardic Inspiration: +4 (d6) from Nina", "Sap: Gorp has disadvantage on its next attack roll"],
  }),
];
