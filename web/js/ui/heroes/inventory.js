// The inventory (docs/heroes.md section 6), like the old game's (and Baldur's Gate): the hero's portrait in the
// middle with its armour class and attacks, the slots on both sides (the right hand on the viewer's left, as the
// hero faces you), the bag beside it. Items are tiles: hover for the card; for the hero's own player, drag between
// the slots and the bag, or click for the menu (gear-wiring.js). A free left hand beside a two-handed weapon shows
// that weapon faded: both hands are on it.
//
//   renderInventory(body, figure, {wiring, portrait})
//   sideOf(index) -> "left" | "right"     which column a slot of gear.slots stands in (in turn)
//   carried(sheet) -> pounds              what the hero carries, worn and held things too
//   heldAttacks(sheet) -> attacks         the ones shown on the portrait

import { make } from "../dom.js";
import { icon, signed } from "./parts.js";

const OUTLINES = { right: "slot-main", left: "slot-off", body: "slot-armor" };
const SVG = "http://www.w3.org/2000/svg";

export function sideOf(index) {
  return index % 2 === 0 ? "left" : "right";
}

export function carried(sheet) {
  const items = [...sheet.gear.slots.map((s) => s.item).filter(Boolean), ...sheet.gear.pack];
  const pounds = items.reduce((sum, item) => sum + (item.weight || 0), 0);
  return Math.round(pounds * 10) / 10;
}

function twoHanded(item) {
  return Boolean(item) && (item.lines || []).some((line) => /two-handed/i.test(line));
}

function bothHands(sheet, slot) {
  if (slot.slot !== "left" || slot.item) return null;
  const right = sheet.gear.slots.find((s) => s.slot === "right");
  return right && twoHanded(right.item) ? right.item : null;
}

function filledTile(item, from, wiring) {
  const tile = make("div", { className: "gt-i" }, [icon(item.icon)]);
  wiring.item(tile, item, from);
  return tile;
}

function slotTile(sheet, slot, wiring) {
  const both = bothHands(sheet, slot);
  const box = make("div", { className: "gt" });
  if (slot.item) box.append(filledTile(slot.item, slot.slot, wiring));
  else if (both) box.append(make("div", { className: "gt-i" }, [icon(both.icon)]));
  else box.append(icon(OUTLINES[slot.slot] || `slot-${slot.slot}`, "gt-o"));
  box.append(make("label", { text: both ? "Both hands" : slot.name }));
  box.append(
    make("small", { className: "gt-n", text: slot.item ? slot.item.name : both ? both.name : "Empty" }),
  );
  box.classList.toggle("full", Boolean(slot.item));
  box.classList.toggle("both", Boolean(both));
  wiring.zone(box, slot.slot);
  return box;
}

function acShield(ac) {
  const mark = make("div", { className: "inv-ac", attrs: { title: "Armour class" } });
  if (globalThis.document && document.createElementNS) {
    const svg = document.createElementNS(SVG, "svg");
    svg.setAttribute("viewBox", "0 0 24 28");
    const path = document.createElementNS(SVG, "path");
    path.setAttribute("d", "M12 1l10 4v8c0 7-5 12-10 14C7 25 2 20 2 13V5z");
    svg.append(path);
    mark.append(svg);
  }
  mark.append(make("b", { text: String(ac) }), make("span", { text: "AC" }));
  return mark;
}

// The attacks of what the hands hold (a thrown dagger too), three at most; with nothing held, the first attack.
export function heldAttacks(sheet) {
  const held = sheet.gear.slots.map((s) => s.item).filter(Boolean);
  const ofHands = (a) => held.some((item) => a.id === item.item || a.id.startsWith(`${item.item}-`));
  const found = sheet.attacks.filter(ofHands).slice(0, 3);
  return found.length ? found : sheet.attacks.slice(0, 1);
}

function attackLines(sheet) {
  return make(
    "div",
    { className: "inv-dmg" },
    heldAttacks(sheet).map((attack) =>
      make("span", {}, [
        make("b", { text: attack.damage }),
        make("span", { text: ` ${attack.name} · ${signed(attack.to_hit)} to hit` }),
      ]),
    ),
  );
}

function dollPart(figure, { wiring, portrait }) {
  const sheet = figure.sheet;
  const columns = {
    left: make("div", { className: "inv-col" }),
    right: make("div", { className: "inv-col" }),
  };
  sheet.gear.slots.forEach((slot, i) => columns[sideOf(i)].append(slotTile(sheet, slot, wiring)));
  const hero = make("div", { className: "inv-fig", style: { backgroundImage: `url("${portrait}")` } }, [
    acShield(sheet.ac),
    attackLines(sheet),
  ]);
  return make("section", { className: "inv-doll" }, [columns.left, hero, columns.right]);
}

function bagTile(item, wiring) {
  const tile = make("div", { className: "inv-it" }, [icon(item.icon), make("span", { text: item.name })]);
  wiring.item(tile, item, "pack");
  return tile;
}

function bagPart(sheet, wiring) {
  const pack = sheet.gear.pack;
  const count = `${pack.length} ${pack.length === 1 ? "thing" : "things"}`;
  const bag = make(
    "div",
    { className: "inv-bag" },
    pack.map((item) => bagTile(item, wiring)),
  );
  if (!pack.length) bag.append(make("p", { className: "sh-none", text: "The bag is empty." }));
  const zone = make("section", { className: "inv-pack" }, [
    make("h4", {}, [make("span", { text: "Bag" }), make("small", { text: count })]),
    bag,
  ]);
  wiring.zone(zone, "pack");
  return zone;
}

export function renderInventory(body, figure, context) {
  body.append(
    make("div", { className: "inv-wrap" }, [
      dollPart(figure, context),
      bagPart(figure.sheet, context.wiring),
    ]),
  );
}
