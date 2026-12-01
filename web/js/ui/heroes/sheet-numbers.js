// The numbers of the character sheet (docs/heroes.md section 2 "sheet"), as the old game showed them: the row of
// key numbers (armour class with where it comes from, initiative, proficiency, speed, hit points with their bar
// and the Hit Dice), the six abilities as modifier boxes with the score below, the saving throws with a mark for
// the trained ones, and the passive Perception.
//
//   numbersRow(sheet) -> <div>     abilityBoxes(sheet) -> <div>
//   savesPart(sheet) -> <section>  sensesPart(sheet) -> <section>

import { make } from "../dom.js";
import { section, signed, stat } from "./parts.js";

const SHIELD = "M12 1l10 4v8c0 7-5 12-10 14C7 25 2 20 2 13V5z"; // the armour class's shield, as the old sheet drew it
const SVG = "http://www.w3.org/2000/svg";

function shieldPicture() {
  if (!globalThis.document || !document.createElementNS) return make("span", { className: "shield" });
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", "0 0 24 28");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS(SVG, "path");
  path.setAttribute("d", SHIELD);
  svg.append(path);
  return svg;
}

function acBox(sheet) {
  const box = make("div", { className: "sh-stat ac", attrs: { title: `Armour class: ${sheet.ac_from}` } }, [
    make("b", {}, [shieldPicture(), make("em", { text: String(sheet.ac) })]),
    make("span", { text: "Armour class" }),
  ]);
  box.append(make("small", { className: "from", text: sheet.ac_from }));
  return box;
}

function healthTone(part) {
  if (part > 0.6) return "good";
  return part > 0.3 ? "mid" : "low";
}

function hpBox(sheet) {
  const part = Math.max(0, Math.min(1, sheet.hp / (sheet.max_hp || 1)));
  const dice = sheet.hit_dice;
  return make("div", { className: "sh-hp" }, [
    make("div", { className: "sh-k", text: "Hit points" }),
    make("div", { className: "sh-hpn" }, [
      make("b", { text: String(Math.max(0, sheet.hp)) }),
      make("span", { text: `/ ${sheet.max_hp}` }),
    ]),
    make("div", { className: "sh-hpbar" }, [
      make("i", { className: healthTone(part), style: { width: `${Math.round(part * 100)}%` } }),
    ]),
    make("div", { className: "sh-dice", text: `Hit Dice: ${dice.left} of ${dice.max} (d${dice.die})` }),
  ]);
}

function speedBox(sheet) {
  const box = stat("", "Speed");
  const number = box.querySelector("b");
  number.textContent = String(sheet.speed);
  number.append(make("small", { text: sheet.speed === 1 ? "square" : "squares" }));
  box.setAttribute("title", `${sheet.speed * 5} feet`);
  return box;
}

export function numbersRow(sheet) {
  return make("div", { className: "sh-stats" }, [
    acBox(sheet),
    stat(signed(sheet.init), "Initiative"),
    stat(signed(sheet.prof), "Proficiency"),
    speedBox(sheet),
    hpBox(sheet),
  ]);
}

function abilityBox(ability) {
  return make(
    "div",
    {
      className: "sh-ab",
      attrs: { title: `${ability.name} ${ability.score}, modifier ${signed(ability.mod)}` },
    },
    [
      make("span", { text: ability.name }),
      make("b", { text: signed(ability.mod) }),
      make("i", { text: String(ability.score) }),
    ],
  );
}

export function abilityBoxes(sheet) {
  return make("div", { className: "sh-abil" }, sheet.abilities.map(abilityBox));
}

function saveRow(ability) {
  const row = make("div", { className: "sh-save" }, [
    make("i", { className: "pip" }),
    make("span", { text: ability.id.toUpperCase() }),
    make("b", { text: signed(ability.save) }),
  ]);
  row.classList.toggle("pro", Boolean(ability.trained));
  row.setAttribute("title", `${ability.name} saving throw${ability.trained ? ": trained" : ""}`);
  return row;
}

export function savesPart(sheet) {
  return section("Saving throws", [make("div", { className: "sh-saves" }, sheet.abilities.map(saveRow))]);
}

export function sensesPart(sheet) {
  return section("Senses", [
    make("div", { className: "sh-sense" }, [
      make("b", { text: String(sheet.passive) }),
      make("span", { text: "Passive Perception" }),
    ]),
  ]);
}
