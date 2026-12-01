// The action panel's icons (docs/action-panel.md section 3): every spell of the rules, every class feature the
// board plays, every common move and every weapon a hero can hold has a game-icons.net glyph on disk, tinted by
// its kind (spells by school, weapons steel, features gold, common moves parchment). A new spell, feature, move or
// weapon with no icon fails here, never silently on screen.
import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { FALLBACK_ICONS, UI_ICONS } from "../../web/js/ui/icon-names.js";
import { ICON_NAMES, TINTS, iconOf, iconUrl } from "../../web/js/ui/icons.js";

const root = (path) => fileURLToPath(new URL(`../../${path}`, import.meta.url));
const onDisk = (name) => existsSync(root(`web/icons/gi/${name}.svg`));
const fallbacks = new Set(Object.values(FALLBACK_ICONS));

const spells = JSON.parse(readFileSync(root("content/rules/spells.json"), "utf8")).spells;
const items = JSON.parse(readFileSync(root("content/catalog/items.json"), "utf8"));
const featureCode = readFileSync(root("game/rules/feature_use.py"), "utf8");

// The features the board plays: game/rules/feature_use.py entries(): _entry("<id>", ...).
const FEATURES = [...featureCode.matchAll(/_entry\("([a-z-]+)"/g)].map((m) => m[1]);
const MOVES = [
  "dash",
  "disengage",
  "dodge",
  "hide",
  "help",
  "shove",
  "cunning-dash",
  "cunning-disengage",
  "cunning-hide",
];
const WEAPONS = Object.entries(items.items || items).filter(([, item]) =>
  ["melee", "ranged"].includes(item && item.stats && item.stats.kind),
);

function ownIcon(entry) {
  const icon = iconOf(entry);
  assert.ok(!fallbacks.has(icon.name), `${entry.id} has no icon of its own (shows ${icon.name})`);
  assert.ok(onDisk(icon.name), `${entry.id}: web/icons/gi/${icon.name}.svg is missing`);
  return icon;
}

test("every spell of the rules has its own icon, tinted by its school", () => {
  const list = Array.isArray(spells) ? spells : Object.entries(spells).map(([id, s]) => ({ id, ...s }));
  assert.ok(list.length >= 65);
  for (const spell of list) {
    const group = spell.level ? "spell" : "cantrip";
    const icon = ownIcon({ id: spell.id, group });
    assert.equal(icon.tint, TINTS[spell.school], `${spell.id} is ${spell.school}`);
  }
});

test("every class feature the board plays has its own gold icon", () => {
  assert.ok(FEATURES.length >= 5, "feature_use.py lists the features");
  for (const id of FEATURES) assert.equal(ownIcon({ id, group: "feature" }).tint, TINTS.feature);
});

test("every common move has its own parchment icon", () => {
  for (const id of MOVES) assert.equal(ownIcon({ id, group: "common", kind: "move" }).tint, TINTS.common);
});

test("every weapon of the catalogue, its throw, its off-hand blow and the Unarmed Strike have a steel icon", () => {
  assert.ok(WEAPONS.length >= 10);
  for (const [id, item] of WEAPONS) {
    const kind = item.stats.kind;
    assert.equal(ownIcon({ id, group: "weapon", use: item.use, kind }).tint, TINTS.weapon);
    ownIcon({ id: `${id}-offhand`, group: "weapon", use: item.use, kind });
  }
  assert.equal(ownIcon({ id: "javelin-thrown", group: "weapon", use: "thrown" }).name, "thrown-spear");
  assert.equal(ownIcon({ id: "unarmed-strike", group: "weapon", use: "unarmed" }).name, "fist");
});

test("a snapshot's own school wins over the table, and an unknown entry falls back to its group's glyph", () => {
  assert.equal(iconOf({ id: "fire-bolt", group: "cantrip", school: "illusion" }).tint, TINTS.illusion);
  const unknown = iconOf({ id: "wish", group: "spell" });
  assert.equal(unknown.name, FALLBACK_ICONS.spell);
  assert.ok(onDisk(unknown.name));
  assert.equal(iconOf({ id: "pike", group: "weapon", kind: "melee" }).name, FALLBACK_ICONS.weapon);
});

test("every icon the table names is on disk, the End turn hourglass too", () => {
  for (const name of ICON_NAMES) assert.ok(onDisk(name), `web/icons/gi/${name}.svg is missing`);
  assert.ok(onDisk(UI_ICONS.endTurn));
  assert.equal(iconUrl("hourglass"), "/icons/gi/hourglass.svg");
});
