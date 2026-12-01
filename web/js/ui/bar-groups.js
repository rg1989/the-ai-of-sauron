// The action panel's groups, pure (the old game's action bar grouped its slots under labels): Common (the moves
// any hero can make: Dash, Dodge, Shove, ...), Attacks (what the hero does with a weapon or a fist: "Dagger Stab",
// "Punch"; never a list of weapons: docs/action-panel.md section 5.5), Cantrips, then
// the spells level by level ("Level 1", with the slots of that level left: "2 slots", "no slot left"), then
// Features. On the bar a spell's own words are short (its free casts: "1 free"), as the level's head says the
// slots; the full note stays in the tile's tooltip (ui/panel-tip.js).
//
//   barGroups(items, slots) -> [{key, head, sub, items: [item + {short}]}]
//     items: ui/attacks.js attackItems; slots: the sheet's spellcasting.slots [{level, max, left}] (may be [])

const HEADS = { common: "Common", weapon: "Attacks", cantrip: "Cantrips", feature: "Features" };

function slotWords(slots, level) {
  const found = slots.find((s) => s.level === level);
  if (!found) return "";
  if (!found.left) return "no slot left";
  return `${found.left} ${found.left === 1 ? "slot" : "slots"}`;
}

function shortOf(item) {
  if (item.group !== "spell") return item.note;
  return item.free ? `${item.free} free` : "";
}

function group(key, head, sub, items) {
  return { key, head, sub, items: items.map((item) => ({ ...item, short: shortOf(item) })) };
}

export function barGroups(items, slots = []) {
  const groups = [];
  const of = (name) => items.filter((item) => item.group === name);
  for (const name of ["common", "weapon", "cantrip"]) {
    if (of(name).length) groups.push(group(name, HEADS[name], "", of(name)));
  }
  const levels = [...new Set(of("spell").map((item) => item.level || 1))].sort((a, b) => a - b);
  for (const level of levels) {
    const mine = of("spell").filter((item) => (item.level || 1) === level);
    groups.push(group(`spell-${level}`, `Level ${level}`, slotWords(slots, level), mine));
  }
  if (of("feature").length) groups.push(group("feature", HEADS.feature, "", of("feature")));
  return groups;
}
