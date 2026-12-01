// The lists of the character sheet (docs/heroes.md section 2 "sheet"): the 18 skills with their ability, icon and
// bonus (a mark for trained, a double mark and "Expertise" for expertise), the attacks of what is in the hands,
// the features with their uses and where they come from (one the board does not run yet is tagged "not in play
// yet"), and the warnings in words.
//
//   skillsPart(sheet) -> <section>            attacksPart(sheet, iconOf(attack), titleOf?(attack)) -> <section>
//     titleOf: what the row calls the attack (the panel's title, "Quarterstaff Strike"; its name by default)
//   featuresPart(sheet) -> <section>          warningsPart(sheet) -> <div> | null
//   waitingPart(sheet) -> <div> | null        the calm line "Level 3 is waiting: ..." (the sheet's `waiting`)

import { make } from "../dom.js";
import { damageBox, rollBox } from "./spell-words.js";
import { icon, pips, section, signed, usesLine } from "./parts.js";

const TRAINED_WORDS = { no: "", yes: ": trained", expertise: ": expertise (twice the proficiency bonus)" };

function skillRow(skill) {
  const row = make("div", { className: "sh-sk" }, [
    make("i", { className: "pip" }),
    make("em", { text: skill.ability.toUpperCase() }),
    icon(`skill-${skill.id}`),
    make("span", { text: skill.name }),
  ]);
  if (skill.trained === "expertise") row.append(make("small", { className: "tag ex", text: "×2" }));
  row.append(make("b", { text: signed(skill.bonus) }));
  row.classList.toggle("pro", skill.trained !== "no");
  row.classList.toggle("ex", skill.trained === "expertise");
  row.setAttribute(
    "title",
    `${skill.name} (${skill.ability.toUpperCase()})${TRAINED_WORDS[skill.trained] || ""}`,
  );
  return row;
}

export function skillsPart(sheet) {
  return section("Skills", [make("div", { className: "sh-skills" }, sheet.skills.map(skillRow))]);
}

const REACHES = { melee: "Melee", touch: "Touch", self: "Self" };

function box(shown, className) {
  if (!shown) return null;
  return make("div", { className }, [
    make("span", { text: shown.value }),
    make("small", { text: shown.label }),
  ]);
}

function attackRow(attack, looks, casting) {
  const reach = REACHES[attack.reach] || `Ranged ${attack.reach}`;
  const words = [reach, attack.notes].filter(Boolean).join(" · ");
  const name = make("b", { text: looks.titleOf(attack) });
  return make("div", { className: "sh-atk" }, [
    icon(looks.iconOf(attack)),
    make("div", { className: "sh-atkn" }, [name, make("small", { text: words })]),
    box(rollBox(attack, casting), "sh-box"),
    box(damageBox(attack, casting), "sh-box dmg"),
  ]);
}

export function attacksPart(sheet, iconOf, titleOf = (attack) => attack.name) {
  const looks = { iconOf, titleOf };
  const rows = sheet.attacks.map((attack) => attackRow(attack, looks, sheet.spellcasting));
  if (!rows.length)
    rows.push(make("p", { className: "sh-none", text: "Nothing in the hands to attack with." }));
  return section("Attacks", rows);
}

function usesPart(id, uses) {
  const line = usesLine(id, uses);
  return make("div", { className: "sh-uses" }, [
    line.pips ? pips(uses.left, uses.max) : null,
    make("small", { text: line.text }),
  ]);
}

function featureRow(feature, castFor) {
  const head = make("div", { className: "sh-fhead" }, [
    make("b", { text: feature.name }),
    make("small", { text: feature.source }),
  ]);
  if (!feature.play) head.append(make("span", { className: "tag later", text: "not in play yet" }));
  const cast = castFor(feature.id, feature.name);
  if (cast) head.append(cast.button);
  const row = make("div", { className: "sh-feat" }, [head]);
  if (feature.uses) row.append(usesPart(feature.id, feature.uses));
  if (feature.text) row.append(make("p", { text: feature.text }));
  if (cast) row.append(cast.panel);
  row.classList.toggle("later", !feature.play);
  return row;
}

// castFor(id) -> {button, panel} | null: a feature's Use button outside a fight (sheet-cast.js).
export function featuresPart(sheet, castFor = () => null) {
  const rows = sheet.features.map((feature) => featureRow(feature, castFor));
  if (!rows.length) rows.push(make("p", { className: "sh-none", text: "None" }));
  return section("Features", rows, "sh-features");
}

export function warningsPart(sheet) {
  if (!sheet.warnings || !sheet.warnings.length) return null;
  return make(
    "div",
    { className: "sh-warn", attrs: { role: "note" } },
    sheet.warnings.map((text) => make("p", { text })),
  );
}

export function waitingPart(sheet) {
  if (!sheet.waiting) return null;
  return make("div", { className: "sh-restrow sh-waiting", attrs: { role: "note" } }, [
    make("small", { text: sheet.waiting }),
  ]);
}
