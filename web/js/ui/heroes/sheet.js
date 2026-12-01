// The character sheet (docs/heroes.md section 6), the old game's sheet on the new page: the warnings first, the row
// of key numbers, the six abilities, then three columns: saving throws and senses | skills and features | attacks,
// spells and the equipment with the bag. The equipment and the bag work as in the inventory (gear-wiring.js).
//
//   renderSheet(body, figure, {wiring, cards, openInventory(), openBook?(), state, controls, ask(route, body)})   the
//     rest at the top (sheet-rest.js); outside a fight Cast and Use on the spells and features that heal or help
//     (sheet-cast.js); the Spells section's "Open spellbook (K)" (openBook)
//   attackIcon(sheet, attack, turnAttacks) -> icon name   the carried item's own icon (a thrown dagger's too), a
//                                              spell's for a cantrip or spell (figure.attacks "group"), else a
//                                              sword or a bow

import { make } from "../dom.js";
import { icon } from "./parts.js";
import { abilityBoxes, numbersRow, savesPart, sensesPart } from "./sheet-numbers.js";
import { attacksPart, featuresPart, skillsPart, waitingPart, warningsPart } from "./sheet-lists.js";
import { spellsPart } from "./sheet-spells.js";
import { restPart } from "./sheet-rest.js";
import { makeCastFor } from "./sheet-cast.js";

const SPELLS = new Set(["cantrip", "spell"]);

function carriedItem(sheet, attack) {
  const items = [...sheet.gear.slots.map((s) => s.item).filter(Boolean), ...sheet.gear.pack];
  return items.find((item) => attack.id === item.item || attack.id.startsWith(`${item.item}-`)) || null;
}

export function attackIcon(sheet, attack, turnAttacks = []) {
  const item = carriedItem(sheet, attack);
  if (item && item.icon) return item.icon;
  const turn = turnAttacks.find((a) => a.id === attack.id);
  if (turn && SPELLS.has(turn.group)) return "spell";
  return attack.reach === "melee" ? "sword" : "bow";
}

// What the panel's tiles call the attack ("Quarterstaff Strike": the snapshot entry's title), else its name.
function entryTitle(attack, turnAttacks) {
  const turn = turnAttacks.find((a) => a.id === attack.id);
  return (turn && turn.title) || attack.name;
}

function abilityNamer(sheet) {
  return (id) => {
    const found = sheet.abilities.find((a) => a.id === id);
    return found ? found.name : id;
  };
}

function itemRow(item, from, wiring) {
  const row = make("div", { className: "sh-item" }, [
    icon(item.icon),
    make("span", { text: item.name }),
    make("small", { text: item.lines && item.lines.length ? item.lines[0] : "" }),
  ]);
  wiring.item(row, item, from);
  return row;
}

function slotBox(slot, wiring) {
  const box = make("div", { className: "sh-slot" }, [make("label", { text: slot.name })]);
  box.append(
    slot.item ? itemRow(slot.item, slot.slot, wiring) : make("div", { className: "sh-empty", text: "Empty" }),
  );
  box.classList.toggle("empty", !slot.item);
  wiring.zone(box, slot.slot);
  return box;
}

function bagPart(pack, wiring) {
  const list = make(
    "div",
    { className: "sh-bag" },
    pack.map((item) => itemRow(item, "pack", wiring)),
  );
  if (!pack.length) list.append(make("p", { className: "sh-none", text: "The bag is empty." }));
  const zone = make("div", { className: "sh-packzone" }, [
    make("h5", { text: `Bag · ${pack.length} ${pack.length === 1 ? "thing" : "things"}` }),
    list,
  ]);
  wiring.zone(zone, "pack");
  return zone;
}

function equipmentPart(sheet, wiring, openInventory) {
  const open = make("button", {
    className: "linkbtn",
    text: "Open the inventory (I)",
    attrs: { type: "button" },
  });
  open.addEventListener("click", openInventory);
  const head = make("h4", {}, [make("span", { text: "Equipment" }), open]);
  const slots = make(
    "div",
    { className: "sh-slots" },
    sheet.gear.slots.map((slot) => slotBox(slot, wiring)),
  );
  return make("section", { className: "sh-equip" }, [head, slots, bagPart(sheet.gear.pack, wiring)]);
}

function columns(figure, { wiring, cards, openInventory, openBook, state, controls, ask, close }) {
  const sheet = figure.sheet;
  const castFor = makeCastFor(figure, { state, controls, ask, close });
  const magic = spellsPart(sheet.spellcasting, {
    abilityName: abilityNamer(sheet),
    wireCard: cards.wire,
    knownTitle: sheet.class.id === "wizard" ? "In the spellbook" : "Others to prepare",
    sheet,
    castFor,
    openBook,
  });
  return make("div", { className: "sh-cols" }, [
    make("div", { className: "sh-col" }, [savesPart(sheet), sensesPart(sheet)]),
    make("div", { className: "sh-col" }, [skillsPart(sheet), featuresPart(sheet, castFor)]),
    make("div", { className: "sh-col" }, [
      attacksPart(
        sheet,
        (attack) => attackIcon(sheet, attack, figure.attacks || []),
        (attack) => entryTitle(attack, figure.attacks || []),
      ),
      magic,
      equipmentPart(sheet, wiring, openInventory),
    ]),
  ]);
}

export function renderSheet(body, figure, context) {
  const sheet = figure.sheet;
  body.append(
    make("div", { className: "sh-body" }, [
      warningsPart(sheet),
      waitingPart(sheet),
      restPart(context.state, figure, context),
      numbersRow(sheet),
      abilityBoxes(sheet),
      columns(figure, context),
    ]),
  );
}
