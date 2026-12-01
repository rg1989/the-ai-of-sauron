// An entry's icon on the action panel, pure (docs/action-panel.md section 3): the game-icons.net glyph from the
// table (ui/icon-names.js: by id first, then a weapon by its item's `use`) and the colour of its kind: a spell by
// its school (the snapshot's `school`, else the table's), a weapon steel, a class feature gold, a common move
// parchment. A tile shows the white SVG through a CSS mask in that colour, so one file serves every colour.
//
//   iconOf(item) -> {name, tint}     item: an attack entry ({id, group, kind?, use?, school?})
//   iconUrl(name) -> "/icons/gi/<name>.svg"
//   TINTS        {<school>, weapon, feature, common, spell}
//   ICON_NAMES   every glyph the table names (each must be on disk: tests/js/icons.test.mjs)

import {
  COMMON_ICONS,
  FALLBACK_ICONS,
  FEATURE_ICONS,
  MENU_ICONS,
  SPELL_ICONS,
  UI_ICONS,
  USE_ICONS,
  WEAPON_ICONS,
} from "./icon-names.js";

const ICON_DIR = "/icons/gi";

export const TINTS = {
  abjuration: "#7fb2ff",
  conjuration: "#ffd76a",
  divination: "#eef0ff",
  enchantment: "#ff9bd6",
  evocation: "#ff8a4c",
  illusion: "#b996ff",
  necromancy: "#a8e06a",
  transmutation: "#5fd8c4",
  spell: "#d8c8ff",
  weapon: "#d3dae2",
  feature: "#f2c25a",
  common: "#eadcbc",
};

export const ICON_NAMES = new Set([
  ...Object.values(SPELL_ICONS).map(([name]) => name),
  ...Object.values(FEATURE_ICONS),
  ...Object.values(COMMON_ICONS),
  ...Object.values(WEAPON_ICONS),
  ...Object.values(USE_ICONS),
  ...Object.values(FALLBACK_ICONS),
  ...Object.values(UI_ICONS),
  ...Object.values(MENU_ICONS),
]);

export function iconUrl(name) {
  return `${ICON_DIR}/${name}.svg`;
}

// A weapon: its own id, then its item's ("handaxe-thrown" is a handaxe, "dagger-offhand" a dagger), a throw of
// any other ("javelin-thrown") as thrown, then its item's use.
function weaponIcon(item) {
  const id = String(item.id || "");
  const base = id.replace(/-(offhand|thrown)$/, "");
  if (WEAPON_ICONS[id] || WEAPON_ICONS[base]) return WEAPON_ICONS[id] || WEAPON_ICONS[base];
  if (id.endsWith("-thrown")) return USE_ICONS.thrown;
  if (USE_ICONS[item.use]) return USE_ICONS[item.use];
  return item.kind === "ranged" ? USE_ICONS.bow : FALLBACK_ICONS.weapon;
}

function spellOf(item) {
  const row = SPELL_ICONS[item.id];
  const school = item.school || (row && row[1]);
  return { name: row ? row[0] : FALLBACK_ICONS.spell, tint: TINTS[school] || TINTS.spell };
}

function groupOf(item) {
  if (item.group) return item.group;
  if (item.kind === "move") return "common";
  return item.kind === "spell" ? "spell" : "weapon";
}

export function iconOf(item) {
  const group = groupOf(item);
  if (SPELL_ICONS[item.id] || group === "spell" || group === "cantrip") return spellOf(item);
  if (COMMON_ICONS[item.id]) return { name: COMMON_ICONS[item.id], tint: TINTS.common };
  if (FEATURE_ICONS[item.id]) return { name: FEATURE_ICONS[item.id], tint: TINTS.feature };
  if (group === "weapon") return { name: weaponIcon(item), tint: TINTS.weapon };
  const tint = TINTS[group] || TINTS.feature;
  return { name: FALLBACK_ICONS[group] || FALLBACK_ICONS.feature, tint };
}
