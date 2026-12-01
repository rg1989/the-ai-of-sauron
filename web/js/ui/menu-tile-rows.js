// The rows of the right click's menu on the page, pure (docs/action-panel.md section 5.2): a tile of the action
// panel and a spell in the spellbook. A weapon attack's tile: Use (it chooses the tile, as a left click does), Open
// inventory. A spell's: Cast (with the ways to cast it as rows when there is a choice: its free cast, each slot
// level), Open spellbook. A feature's or a common move's: Use, Character sheet. An entry aimed at the hero itself is
// used by its row at once, as by its tile's click. A spent entry's first row is dim with its reason ("Action used",
// "Only in a fight"); on another's turn with whose turn it is. In the spellbook the Cast row does what a click on
// the spell does (spellbook.js says what). The board's rows: ui/menu-rows.js.
//
//   tileMenuOf(target, {state, meId, view}) -> {head, rows} | null
//     target  {kind: "tile", id} (a tile of the panel: the hero is the view's) | {kind: "sneak"} (the Sneak tile)
//             | {kind: "spell", hero, id} (a spell in that hero's spellbook)
//     rows    as ui/menu-rows.js, and for `do`:
//             {choose: {hero, id, slot?}}   the panel's chosen entry (slot: "free" or a slot level)
//             {sneak: {seat, on}}           POST /api/sneak
//             {press: {hero, id, slot?}}    the spell's own click in the book, after the slot level is kept

import { aimOf } from "./attacks.js";
import { MENU_ICONS } from "./icon-names.js";
import { entryRow, WINDOW_ROWS } from "./menu-rows.js";
import { bookView } from "./heroes/spellbook.js";

const SPELLS = ["cantrip", "spell"];
const ORDINAL = { 1: "1st", 2: "2nd", 3: "3rd" };
const NOT_MINE = "Not your hero";

function slotWords(level) {
  return level === "free" ? "free cast" : `${ORDINAL[level] || `${level}th`}-level slot`;
}

const verbOf = (item) => (SPELLS.includes(item.group) ? "Cast" : "Use");

// The row of the window an entry belongs to: the inventory for an attack, the book for a spell, else the sheet.
function windowRow(item, hero) {
  if (item.group === "weapon") return WINDOW_ROWS.inventory(hero, "Open inventory");
  if (SPELLS.includes(item.group)) return WINDOW_ROWS.spellbook(hero, "Open spellbook");
  return WINDOW_ROWS.sheet(hero);
}

function named(row, label) {
  return { ...row, label };
}

// The first rows of a tile: one, or one for each way to cast a spell that aims at somebody.
function useRows(item, view, wait) {
  const verb = verbOf(item);
  const row = (action, label = verb) => named(entryRow(item, action, { wait }), label);
  if (aimOf(item) === "self") return [row({ use: { seat: view.seat, attack: item.id } })];
  const choose = { hero: view.current, id: item.id };
  const slots = item.slots || [];
  if (slots.length < 2 || item.spent || wait) return [row({ choose })];
  return slots.map((slot) => row({ choose: { ...choose, slot } }, `${verb} · ${slotWords(slot)}`));
}

function entryMenu(target, view) {
  const item = (view.attacks || []).find((one) => one.id === target.id);
  if (!item) return null;
  const wait = view.active ? "" : view.title || "Not your turn";
  return { head: item.title, rows: [...useRows(item, view, wait), windowRow(item, view.current)] };
}

function sneakMenu(view) {
  if (!view.sneak) return null;
  const toggle = {
    label: view.sneak.on ? "Walk normally" : "Sneak",
    icon: MENU_ICONS.sneak,
    do: { sneak: { seat: view.sneak.seat, on: !view.sneak.on } },
  };
  return { head: "Sneak", rows: [toggle, WINDOW_ROWS.sheet(view.current)] };
}

function bookSpell(book, id) {
  for (const shelf of book.shelves) {
    const found = shelf.spells.find((spell) => spell.id === id);
    if (found) return found;
  }
  return null;
}

// The tile's entry for its glyph: the panel's own, else one drawn from the sheet's spell.
function glyphItem(entry) {
  const group = entry.level ? "spell" : "cantrip";
  return { id: entry.id, group, title: entry.name, level: entry.level, spent: false, ...(entry.item || {}) };
}

function castRows(entry, hero, why) {
  const item = glyphItem(entry);
  const row = (press, label = "Cast") =>
    named(entryRow({ ...item, spent: false }, { press }, { why }), label);
  const slots = (entry.item && entry.item.slots) || [];
  const press = { hero, id: entry.id };
  if (why || entry.act !== "choose" || slots.length < 2) return [row(press)];
  return slots.map((slot) => row({ ...press, slot }, `Cast · ${slotWords(slot)}`));
}

function spellMenu(target, ctx) {
  const book = bookView(ctx.state, target.hero, ctx.meId);
  const entry = book ? bookSpell(book, target.id) : null;
  if (!entry) return null;
  const why = entry.act ? "" : entry.why || (book.readOnly ? NOT_MINE : "Cannot be cast now");
  return { head: entry.name, rows: [...castRows(entry, target.hero, why), WINDOW_ROWS.sheet(target.hero)] };
}

export function tileMenuOf(target, ctx) {
  if (!target || !ctx.state) return null;
  if (target.kind === "spell") return spellMenu(target, ctx);
  if (!ctx.view) return null;
  if (target.kind === "sneak") return sneakMenu(ctx.view);
  return target.kind === "tile" ? entryMenu(target, ctx.view) : null;
}
