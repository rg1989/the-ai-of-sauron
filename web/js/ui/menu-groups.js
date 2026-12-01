// The groups of the right click's menu, pure (the owner, 2026-11-18: "instead of a huge list group the spells and
// attacks (physical) into dropdowns that open on hover to make the main menu more lean"). The hero's entries that
// may be used on the figure go into three groups, each a row of the main menu whose own rows open beside it
// (ui/context-menu.js): Attacks (the weapon attacks), Spells (the cantrips, then each level under a small head with
// the slots left, in the panel's order: ui/bar-groups.js), Features. A group with no row is not there; a group with
// exactly one row shows that row itself. When every row of a group is dim for one same reason ("Action used",
// "Gorp's turn") the group's row is dim with that reason, and still opens.
//
//   entryGroups(items, make, slots) -> rows     the main menu's rows for those entries, in the order Attacks,
//     Spells, Features. items: ui/attacks.js entries; make(item, {plain}) -> the entry's row ({plain}: its title
//     alone, the level is in the head above it); slots: the sheet's spell slots [{level, max, left}]
//   a group row: {label, icon, rows: [row | {head}], dim?, why?}   {head}: a small head inside the submenu

import { barGroups } from "./bar-groups.js";
import { MENU_ICONS } from "./icon-names.js";

const SPELLS = ["cantrip", "spell"];

// The one reason every row is dim for, or "" (some row can be used, or the reasons differ).
function sharedReason(rows) {
  const entries = rows.filter((row) => !row.head);
  const first = entries[0];
  if (!first || !entries.every((row) => row.dim && row.why === first.why)) return "";
  return first.why || "";
}

function groupRow(label, icon, rows) {
  const why = sharedReason(rows);
  const group = { label, icon, rows };
  return why ? { ...group, dim: true, why } : group;
}

function plainGroup(label, icon, items, make) {
  if (items.length < 2) return items.map((item) => make(item, { plain: false }));
  return [
    groupRow(
      label,
      icon,
      items.map((item) => make(item, { plain: true })),
    ),
  ];
}

// The spells as the panel shows them: the cantrips, then level by level, each under its head.
function spellGroup(items, make, slots) {
  if (items.length < 2) return items.map((item) => make(item, { plain: false }));
  const rows = [];
  for (const section of barGroups(items, slots)) {
    rows.push({ head: section.sub ? `${section.head} · ${section.sub}` : section.head });
    for (const item of section.items) rows.push(make(item, { plain: true }));
  }
  return [groupRow("Spells", MENU_ICONS.spells, rows)];
}

export function entryGroups(items, make, slots = []) {
  const of = (test) => items.filter(test);
  return [
    ...plainGroup(
      "Attacks",
      MENU_ICONS.attacks,
      of((item) => item.group === "weapon"),
      make,
    ),
    ...spellGroup(
      of((item) => SPELLS.includes(item.group)),
      make,
      slots,
    ),
    ...plainGroup(
      "Features",
      MENU_ICONS.features,
      of((item) => item.group === "feature"),
      make,
    ),
  ];
}
