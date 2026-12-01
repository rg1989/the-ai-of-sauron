// The makers of the action panel's fixtures (web/dev/fixtures/panel-entries.js): an entry of a hero's `attacks` as
// the server gives it, with its numbers and words (docs/action-panel.md section 2).
//
//   weapon(id, name, use, kind, toHit, damage, type, math, about, extra?)   spell(id, name, level, roll, numbers,
//   about, extra?)   feature(id, name, cost, aim, roll, left, damage, about, math?)   move(id, name, cost, aim,
//   about, extra?)   hit(ability, n)   dice(die, ability?, n?)   dc(ability, n)   UNARMED(strength)

export const hit = (ability, n, prof = 2) => [[ability, n], ...(prof ? [["Proficiency", prof]] : [])];
export const dice = (die, ability, n) =>
  n
    ? [
        [die, null],
        [ability, n],
      ]
    : [[die, null]];
export const dc = (ability, n) => [
  ["Base", 8],
  ["Proficiency", 2],
  [ability, n],
];

export function weapon(id, name, use, kind, toHit, damage, type, math, about, extra = {}) {
  const reach = kind === "melee" ? 1 : 0;
  const base = {
    id,
    name,
    group: "weapon",
    cost: "action",
    kind,
    use,
    reach,
    range: 0,
    aim: "foe",
    left: null,
  };
  return { ...base, roll: "attack", to_hit: toHit, damage, type, save: null, math, about, ...extra };
}

export function spell(id, name, level, roll, numbers, about, extra = {}) {
  const group = level ? "spell" : "cantrip";
  const base = { id, name, group, cost: "action", kind: "spell", level, aim: "foe", left: null, reach: 0 };
  return {
    ...base,
    roll,
    to_hit: null,
    damage: "",
    type: "",
    save: null,
    math: {},
    ...numbers,
    about,
    ...extra,
  };
}

export function feature(id, name, cost, aim, roll, left, damage, about, math = {}) {
  const base = { id, name, group: "feature", cost, kind: "feature", aim, roll, left, reach: 0, range: 0 };
  return { ...base, to_hit: null, damage, type: "", save: null, math, about };
}

export function move(id, name, cost, aim, about, extra = {}) {
  const base = {
    id,
    name,
    group: "common",
    cost,
    kind: "move",
    aim,
    left: null,
    reach: aim === "foe" ? 1 : 0,
  };
  return { ...base, range: 0, to_hit: null, damage: "", type: "", save: null, math: {}, about, ...extra };
}

export const UNARMED = (str) =>
  weapon(
    "unarmed-strike",
    "Unarmed Strike",
    "unarmed",
    "melee",
    str + 2,
    String(1 + str),
    "bludgeoning",
    {
      to_hit: hit("Strength", str),
      damage: [
        ["Base", 1],
        ["Strength", str],
      ],
    },
    "A punch, kick or headbutt: 1 + your Strength modifier bludgeoning damage.",
  );
