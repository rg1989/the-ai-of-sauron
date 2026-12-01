// Helpers of the hero fixtures: the six abilities and the 18 skills as the snapshot carries them (docs/heroes.md
// section 2), worked out by the book from scores, training and the proficiency bonus.
//
//   abilities(scores, saves, prof) -> [{id, name, score, mod, save, trained}]
//   skills(scores, trained, expertise, prof) -> [{id, name, ability, bonus, trained}]
//   gear(slots, pack) -> {slots: [{slot, name, item}], pack}

const NAMES = {
  str: "Strength",
  dex: "Dexterity",
  con: "Constitution",
  int: "Intelligence",
  wis: "Wisdom",
  cha: "Charisma",
};

const SKILLS = [
  ["acrobatics", "Acrobatics", "dex"],
  ["animal_handling", "Animal Handling", "wis"],
  ["arcana", "Arcana", "int"],
  ["athletics", "Athletics", "str"],
  ["deception", "Deception", "cha"],
  ["history", "History", "int"],
  ["insight", "Insight", "wis"],
  ["intimidation", "Intimidation", "cha"],
  ["investigation", "Investigation", "int"],
  ["medicine", "Medicine", "wis"],
  ["nature", "Nature", "int"],
  ["perception", "Perception", "wis"],
  ["performance", "Performance", "cha"],
  ["persuasion", "Persuasion", "cha"],
  ["religion", "Religion", "int"],
  ["sleight_of_hand", "Sleight of Hand", "dex"],
  ["stealth", "Stealth", "dex"],
  ["survival", "Survival", "wis"],
];

const SLOT_NAMES = { right: "Right hand", left: "Left hand", body: "Armour" };

export const modOf = (score) => Math.floor((score - 10) / 2);

export function abilities(scores, saves, prof) {
  return Object.keys(NAMES).map((id) => {
    const mod = modOf(scores[id]);
    const trained = saves.includes(id);
    return { id, name: NAMES[id], score: scores[id], mod, save: mod + (trained ? prof : 0), trained };
  });
}

function trainedOf(id, trained, expertise) {
  if (expertise.includes(id)) return "expertise";
  return trained.includes(id) ? "yes" : "no";
}

export function skills(scores, trained, expertise, prof) {
  return SKILLS.map(([id, name, ability]) => {
    const level = trainedOf(id, trained, expertise);
    const times = { no: 0, yes: 1, expertise: 2 }[level];
    return { id, name, ability, bonus: modOf(scores[ability]) + times * prof, trained: level };
  });
}

export function gear(slots, pack) {
  const list = ["right", "left", "body"].map((slot) => ({
    slot,
    name: SLOT_NAMES[slot],
    item: slots[slot] || null,
  }));
  return { slots: list, pack };
}
