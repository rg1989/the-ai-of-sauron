// The action panel's icon table (docs/action-panel.md section 3): which game-icons.net glyph (CC BY 3.0,
// docs/CREDITS.md; the files in web/icons/gi/) each entry shows. Spells by their id, with their school from
// content/rules/spells.json (made from that file; a node test fails when a spell of it has no row here); class
// features and the common moves by their id; weapons by their id first, then by their item's `use`.
//
//   SPELL_ICONS     {"<spell id>": [icon, school]}
//   FEATURE_ICONS   {"<feature id>": icon}        COMMON_ICONS {"<move id>": icon}
//   WEAPON_ICONS    {"<item id>": icon}           USE_ICONS    {"<use>": icon}
//   FALLBACK_ICONS  {"<group>": icon}             a new entry the table does not know yet
//   UI_ICONS        {endTurn, sneak, story, sound, menu}   the panel's own buttons and the top right corner's
//   MENU_ICONS      the right click's menu rows that are no entry (ui/menu-rows.js): attack, talk, steal, ...

export const SPELL_ICONS = {
  "acid-splash": ["acid-blob", "evocation"],
  "chill-touch": ["skeletal-hand", "necromancy"],
  "fire-bolt": ["fireball", "evocation"],
  "poison-spray": ["poison-gas", "necromancy"],
  "ray-of-frost": ["ice-bolt", "evocation"],
  "shocking-grasp": ["focused-lightning", "evocation"],
  "sacred-flame": ["sunbeams", "evocation"],
  "vicious-mockery": ["imp-laugh", "enchantment"],
  "starry-wisp": ["falling-star", "evocation"],
  "guidance": ["enlightenment", "divination"],
  "light": ["candle-light", "evocation"],
  "mending": ["sewing-needle", "transmutation"],
  "resistance": ["shield-reflect", "abjuration"],
  "spare-the-dying": ["heart-beats", "necromancy"],
  "thaumaturgy": ["magick-trick", "transmutation"],
  "mage-hand": ["magic-palm", "conjuration"],
  "minor-illusion": ["mirror-mirror", "illusion"],
  "prestidigitation": ["sparkles", "transmutation"],
  "message": ["chat-bubble", "transmutation"],
  "dancing-lights": ["ball-glow", "illusion"],
  "true-strike": ["on-target", "divination"],
  "druidcraft": ["sprout", "transmutation"],
  "magic-missile": ["energy-arrow", "evocation"],
  "mage-armor": ["armor-upgrade", "abjuration"],
  "longstrider": ["wingfoot", "transmutation"],
  "ice-knife": ["ice-spell-cast", "conjuration"],
  "cure-wounds": ["heart-plus", "abjuration"],
  "healing-word": ["healing", "abjuration"],
  "guiding-bolt": ["bolt-spell-cast", "evocation"],
  "inflict-wounds": ["evil-hand", "necromancy"],
  "bless": ["prayer", "enchantment"],
  "bane": ["cursed-star", "enchantment"],
  "shield-of-faith": ["winged-shield", "abjuration"],
  "hunters-mark": ["hunter-eyes", "divination"],
  "divine-favor": ["shining-sword", "transmutation"],
  "divine-smite": ["hand-of-god", "evocation"],
  "shield": ["magic-shield", "abjuration"],
  "sleep": ["night-sleep", "enchantment"],
  "thunderwave": ["sonic-boom", "evocation"],
  "burning-hands": ["fire-wave", "evocation"],
  "detect-magic": ["third-eye", "divination"],
  "feather-fall": ["feather", "transmutation"],
  "command": ["shouting", "enchantment"],
  "protection-from-evil-and-good": ["cross-shield", "abjuration"],
  "heroism": ["crowned-heart", "enchantment"],
  "dissonant-whispers": ["psychic-waves", "enchantment"],
  "speak-with-animals": ["paw", "divination"],
  "faerie-fire": ["fairy-wand", "evocation"],
  "searing-smite": ["flame", "evocation"],
  "ensnaring-strike": ["thorny-vine", "conjuration"],
  "goodberry": ["berry-bush", "conjuration"],
  "hellish-rebuke": ["fire-ring", "evocation"],
  "ray-of-sickness": ["vomiting", "necromancy"],
  "false-life": ["life-tap", "necromancy"],
  "aid": ["heart-wings", "abjuration"],
  "scorching-ray": ["fire-ray", "evocation"],
  "shatter": ["shatter", "evocation"],
  "mind-spike": ["brain", "divination"],
  "magic-weapon": ["rune-sword", "transmutation"],
  "blur": ["two-shadows", "illusion"],
  "lesser-restoration": ["regeneration", "abjuration"],
  "spiritual-weapon": ["winged-sword", "evocation"],
  "hold-person": ["manacles", "enchantment"],
  "misty-step": ["teleport", "conjuration"],
  "invisibility": ["invisible", "illusion"],
};

export const FEATURE_ICONS = {
  "second-wind": "energy-breath",
  "action-surge": "extra-time",
  "lay-on-hands": "glowing-hands",
  "bardic-inspiration": "music-spell",
  "steady-aim": "crosshair",
  "cunning-action": "running-ninja",
};

export const COMMON_ICONS = {
  "dash": "sprint",
  "disengage": "return-arrow",
  "dodge": "dodge",
  "hide": "hooded-figure",
  "help": "shaking-hands",
  "shove": "push",
  "cunning-dash": "running-ninja",
  "cunning-disengage": "return-arrow",
  "cunning-hide": "hooded-assassin",
  "sneak": "footprint", // the Sneak toggle outside a fight (docs/sight-and-sneak.md section 5): a bare tip-toe
};

export const WEAPON_ICONS = {
  "handaxe": "hatchet",
  "dagger-thrown": "thrown-knife",
  "mace": "flanged-mace",
  "flail": "flail",
  "unarmed-strike": "fist",
};

export const USE_ICONS = {
  blade: "broadsword",
  axe: "battle-axe",
  bow: "bow-arrow",
  dagger: "plain-dagger",
  spear: "barbed-spear",
  staff: "wizard-staff",
  thrown: "thrown-spear",
  unarmed: "fist",
};

export const FALLBACK_ICONS = {
  weapon: "crossed-swords",
  cantrip: "spell-book",
  spell: "spell-book",
  feature: "star-medal",
  common: "star-medal",
};

// The top right buttons (docs/action-panel.md section 5.4): the story so far, the sound, the game's menu.
export const UI_ICONS = {
  endTurn: "hourglass",
  sneak: "footprint",
  story: "scroll-quill",
  sound: "lyre",
  menu: "visored-helm",
};

// The rows of the right click's menu that are no entry of the hero (docs/action-panel.md section 5.2).
export const MENU_ICONS = {
  attack: "crossed-swords",
  attacks: "sword-array", // the groups: the weapon attacks, the spells, the features (ui/menu-groups.js)
  spells: "magic-swirl",
  features: "star-medal",
  talk: "conversation",
  steal: "snatch",
  examine: "magnifying-glass",
  pickup: "grab",
  walk: "walking-boot",
  door: "wooden-door",
  go: "exit-door",
  look: "eyeball",
  sheet: "scroll-unfurled",
  inventory: "knapsack",
  spellbook: "spell-book",
  sneak: "footprint",
};
