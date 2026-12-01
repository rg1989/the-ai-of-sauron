// The spells of the character sheet (docs/heroes.md section 2 "spellcasting"), shown only for a caster: the
// spellcasting ability, save DC and spell attack; the spell slots of each level as pips (full: left, hollow:
// spent); the cantrips, the prepared spells ("Prepared 4 of 4") and the spells the hero could prepare and has not
// (a wizard's spellbook, a cleric's class list), with when they may be changed. Hover a spell for its card.
//
//   spellsPart(spellcasting, {abilityName(id), wireCard(node, card), knownTitle, sheet, castFor?, openBook?})
//     -> <section> | null
//     knownTitle: the heading of `known` ("In the spellbook" for a wizard); sheet: for the words of a spell's tags;
//     castFor(id) -> {button, panel} | null: a prepared spell's Cast button outside a fight (sheet-cast.js);
//     openBook(): the head's "Open spellbook (K)" (the spellbook window: spellbook-view.js)
//   spellCard(spell, sheet?) -> {title, sub, lines}
// A spell the board cannot run (play false) is dimmed and tagged "not in play yet" (spell-words.js).
//   ORDINAL[level]: "1st", "2nd"

import { make } from "../dom.js";
import { pips, section, signed } from "./parts.js";
import { changesWords, concentratingLine, preparedCount, spellTags } from "./spell-words.js";

export const ORDINAL = ["Cantrip", "1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th", "9th"];
const COSTS = { action: "an action", bonus: "a bonus action" };
const ROLLS = {
  attack: "spell attack",
  save: "saving throw",
  auto: "always hits",
  heal: "healing",
  buff: "no roll",
};

function levelWords(spell) {
  return spell.level === 0 ? `${spell.school} cantrip` : `${ORDINAL[spell.level]} level ${spell.school}`;
}

export function spellCard(spell, sheet = null) {
  const range = spell.range === "self" || spell.range === "touch" ? spell.range : `range ${spell.range}`;
  const how = `Takes ${COSTS[spell.cost] || spell.cost} · ${range} · ${ROLLS[spell.roll] || spell.roll}`;
  const tags = spellTags(spell, sheet).join(" · ");
  return { title: spell.name, sub: levelWords(spell), lines: [tags, how, spell.text].filter(Boolean) };
}

function spellRow(spell, wireCard, sheet) {
  const tags = spellTags(spell, sheet);
  const off = spell.play === false;
  const row = make("div", { className: `sh-spell${off ? " off" : ""}` }, [
    make("i", { className: "lv", text: spell.level === 0 ? "C" : String(spell.level) }),
    make("span", { className: "nm" }, [
      make("b", {}, [
        make("span", { text: spell.name }),
        off ? make("span", { className: "tag later", text: tags[0] }) : null,
      ]),
      tags.length && !off ? make("em", { text: tags.join(" · ") }) : null,
    ]),
    make("small", { text: spell.cost === "bonus" ? "bonus" : spell.range }),
  ]);
  wireCard(row, spellCard(spell, sheet));
  return row;
}

function slotsRow(slots) {
  const rows = slots.map((slot) =>
    make("div", { className: "sh-slotrow" }, [
      make("span", { text: `${ORDINAL[slot.level]} level slots` }),
      pips(slot.left, slot.max, "pips slot"),
      make("small", { text: `${slot.left} of ${slot.max}` }),
    ]),
  );
  return make("div", { className: "sh-slotrows" }, rows);
}

// A spell's row, and under it the box its Cast button opens (when it has one).
function castRows(spell, wireCard, sheet, castFor) {
  const row = spellRow(spell, wireCard, sheet);
  const cast = castFor(spell.id, spell.name);
  if (!cast) return [row];
  row.append(cast.button);
  return [row, cast.panel];
}

function group(title, spells, { wireCard, sheet, castFor }, extra = "") {
  if (!spells.length) return null;
  return make("div", { className: "sh-spells" }, [
    make("h5", {}, [make("span", { text: title }), extra ? make("small", { text: extra }) : null]),
    ...spells.flatMap((spell) => castRows(spell, wireCard, sheet, castFor)),
  ]);
}

function concentrating(casting) {
  const line = concentratingLine(casting);
  return line ? make("p", { className: "sh-conc", text: line }) : null;
}

export function castingLine(casting, abilityName) {
  return make("div", { className: "sh-cast" }, [
    make("span", { text: abilityName(casting.ability) }),
    make("b", { text: String(casting.dc) }),
    make("small", { text: "save DC" }),
    make("b", { text: signed(casting.attack) }),
    make("small", { text: "spell attack" }),
  ]);
}

const NO_CAST = () => null;

// The section's head: "Spells" and, when the window can show it, the button to the spellbook.
function bookButton(part, openBook) {
  if (!openBook) return part;
  const open = make("button", {
    className: "linkbtn sh-openbook",
    text: "Open spellbook (K)",
    attrs: { type: "button" },
  });
  open.addEventListener("click", openBook);
  const head = part.firstChild;
  head.textContent = "";
  head.append(make("span", { text: "Spells" }), open);
  return part;
}

export function spellsPart(casting, options) {
  const { abilityName, wireCard, knownTitle, sheet = null, castFor = NO_CAST, openBook = null } = options;
  if (!casting) return null;
  const rows = { wireCard, sheet, castFor };
  const listed = { wireCard, sheet, castFor: NO_CAST };
  const changes = changesWords(casting.changes);
  const head = `${preparedCount(casting)}${changes ? ` · ${changes}` : ""}`;
  const part = section(
    "Spells",
    [
      castingLine(casting, abilityName),
      concentrating(casting),
      casting.slots.length ? slotsRow(casting.slots) : null,
      group("Cantrips", casting.cantrips, rows),
      group("Prepared", casting.prepared, rows, head),
      group(knownTitle, casting.known, listed),
    ].filter(Boolean),
    "sh-magic",
  );
  return bookButton(part, openBook);
}
