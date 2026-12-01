// The rests by the book (docs/heroes.md section 5), what the screens say about them, pure. Any seated player may
// ask for a short or a long rest (POST /api/rest {kind}); the server says where and when (not in a fight, not
// while a foe has noticed the party, a long rest only where the zone allows it), and a refusal shows in its words.
// While the snapshot's `rest` is set every screen shows that the party is resting; during a short rest a hero may
// spend Hit Dice (hit_die {seat}), during a long rest a caster may change the prepared spells (prepare {seat,
// spells}). The next thing anyone does ends the rest.
//
//   REST_KINDS -> [{kind, label, sub}]               the two rests, for the game menu and the sheet
//   restNote(state) -> null | {kind, title, line}    the note every screen shows while the party rests
//   hitDieLine(sheet) -> {label, left, can}          "Spend a Hit Die (d10 + 2)", "2 of 3 left"
//   preparePick(spellcasting) -> pick | null         the prepared-spell picker (picks.js): the prepared spells and
//                                                    the ones the hero could prepare, exactly `can_prepare` (the
//                                                    always-prepared ones take no place); changes "one": one swap
//                                                    (the server counts it); null for a bard ("level")
//   prepareWords(spellcasting) -> "" | words         why a bard has no picker at a rest

import { signed } from "./parts.js";

export const REST_KINDS = [
  { kind: "short", label: "Short rest", sub: "An hour: spend Hit Dice to heal; some features come back" },
  { kind: "long", label: "Long rest", sub: "Eight hours: everything comes back, where it is safe to sleep" },
];

const NOTES = {
  short: {
    title: "The party takes a short rest",
    line: "Spend Hit Dice on the character sheet (C). Whatever anyone does next ends the rest.",
  },
  long: {
    title: "The party takes a long rest",
    line:
      "Hit points, spell slots and features come back. Casters may change their prepared spells on the sheet " +
      "(C). Whatever anyone does next ends the rest.",
  },
};

export function restNote(state) {
  const kind = state && state.rest;
  return NOTES[kind] ? { kind, ...NOTES[kind] } : null;
}

function conOf(sheet) {
  const con = (sheet.abilities || []).find((a) => a.id === "con");
  return con ? con.mod : 0;
}

export function hitDieLine(sheet) {
  const dice = sheet.hit_dice || { die: 0, left: 0, max: 0 };
  const con = conOf(sheet);
  const plus = con ? ` ${signed(con).replace(/^([+-])/, "$1 ")}` : "";
  return {
    label: `Spend a Hit Die (d${dice.die}${plus})`,
    left: `${dice.left} of ${dice.max} left`,
    can: dice.left > 0,
  };
}

function option(spell) {
  const level = spell.level === 0 ? "Cantrip" : `Level ${spell.level}`;
  const later = spell.play === false ? " (not in play yet)" : "";
  return {
    id: spell.id,
    name: spell.name,
    text: `${level} · ${spell.text || ""}`.replace(/ · $/, "") + later,
  };
}

const CHANGES_WORDS = {
  long: "Choose the spells to have ready after the rest. Cantrips and always-prepared spells are always ready.",
  one: "One prepared spell may be swapped for another this long rest.",
};

// The words for a caster whose list does not change at a rest (a bard: at a new level).
export function prepareWords(casting) {
  if (!casting || casting.changes !== "level") return "";
  return "A bard changes a prepared spell only when gaining a level, not at a rest.";
}

export function preparePick(casting) {
  if (!casting || !CHANGES_WORDS[casting.changes] || !casting.can_prepare) return null;
  const chosen = (casting.prepared || []).filter((spell) => !spell.always);
  const spells = [...chosen, ...(casting.known || []).filter((spell) => !spell.always)];
  if (!spells.length) return null;
  return {
    id: "prepare",
    label: `Prepared spells (${casting.can_prepare})`,
    text: CHANGES_WORDS[casting.changes],
    count: casting.can_prepare,
    upTo: false,
    chosen: chosen.map((spell) => spell.id),
    options: spells.map(option),
  };
}
