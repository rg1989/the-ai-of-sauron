// The words the character sheet says about a spell and about the hero's spellcasting (docs/notes/heroes.md round
// 3, "A spell on the sheet"). Pure: no DOM.
//
//   spellTags(spell, sheet?) -> ["not in play yet"] | ["Concentration", "always prepared (Magic Initiate)",
//                               "1 free cast left"]           sheet: for the species' name
//   changesWords("long" | "one" | "level") -> "changed after a long rest" | ...
//   concentratingLine(spellcasting) -> "Concentrating on Bless" | ""
//   preparedCount(spellcasting) -> "3 of 4" (the always-prepared spells are not counted, as in the book)

const SOURCES = { initiate: "Magic Initiate", feature: "class feature" };
const CHANGES = {
  long: "changed after a long rest",
  one: "one may be swapped after a long rest",
  level: "one may be swapped at a new level",
};

function titled(id) {
  return String(id)
    .split("-")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

function sourceWords(spell, sheet) {
  if (spell.source === "species") return sheet?.species || "species";
  return SOURCES[spell.source] || "";
}

function freeWords(free) {
  if (!free) return null;
  if (free.left === 0) return `no free cast left (${free.max} a long rest)`;
  return `${free.left} free cast${free.left === 1 ? "" : "s"} left`;
}

function originWords(spell, sheet) {
  const from = sourceWords(spell, sheet);
  if (spell.level === 0) return from ? `from ${from}` : null;
  if (!spell.always) return null;
  return from ? `always prepared (${from})` : "always prepared";
}

export function spellTags(spell, sheet = null) {
  if (spell.play === false) return ["not in play yet"];
  return [
    spell.concentration ? "Concentration" : null,
    originWords(spell, sheet),
    freeWords(spell.free),
  ].filter(Boolean);
}

export function changesWords(changes) {
  return CHANGES[changes] || "";
}

export function concentratingLine(casting) {
  const id = casting?.concentrating;
  if (!id) return "";
  const all = [...(casting.cantrips || []), ...(casting.prepared || []), ...(casting.known || [])];
  const spell = all.find((one) => one.id === id);
  return `Concentrating on ${spell ? spell.name : titled(id)}`;
}

export function preparedCount(casting) {
  const chosen = casting.prepared.filter((spell) => !spell.always).length;
  return `${chosen} of ${casting.can_prepare}`;
}

// The two boxes of an attack row of the sheet (docs/heroes.md section 2 "attacks"): a spell's own roll decides the
// first (a save spell has no attack roll, a sure hit no roll at all); a heal's dice are healing, not damage.
//   rollBox(attack, spellcasting) -> {value, label} | null      damageBox(attack, spellcasting) -> {value, label} | null

function spellOf(attack, casting) {
  if (!casting) return null;
  const all = [...(casting.cantrips || []), ...(casting.prepared || []), ...(casting.known || [])];
  return all.find((spell) => spell.id === attack.id) || null;
}

function signedNumber(n) {
  return n >= 0 ? `+${n}` : `${n}`;
}

export function rollBox(attack, casting) {
  const spell = spellOf(attack, casting);
  const roll = spell ? spell.roll : "attack";
  if (roll === "attack") return { value: signedNumber(attack.to_hit), label: "to hit" };
  if (roll === "save") return { value: `DC ${casting.dc}`, label: "save" };
  if (roll === "auto") return { value: "Sure", label: "hit" };
  return null;
}

export function damageBox(attack, casting) {
  if (!attack.damage) return null;
  const spell = spellOf(attack, casting);
  const label = spell?.roll === "heal" ? "healing" : attack.type;
  return { value: attack.damage, label };
}
