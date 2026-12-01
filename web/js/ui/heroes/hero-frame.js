// The frame of the hero windows (hero-window.js): the head with the hero's portrait, name, "Elf Wizard · Level 1 ·
// Sage", the marks of the spells on it ("Bless", hover: "Bless, from Nina"), a line on who may change it (or, in
// the inventory, what the hero carries), the buttons to the other views (Spellbook only for a caster) and Close;
// the body that scrolls; the line for a refusal; the hover card and the item menu.
//
//   makeFrame(root) -> parts {face, name, sub, marks, who, levelUp, toSheet, toInventory, toBook, close, body, msg,
//                             card, menu, box}
//   paintHead(parts, {state, figure, hero, view, controls, portrait})   "Level up" shows while the hero's picks wait
//                                                                     (sheet.pending) on the screen that plays it
//   wireFrame(root, parts, {view(name), close(), menu, levelUp()})   the buttons; a click beside the window closes it

import { make, clear } from "../dom.js";
import { marksOf } from "../effect-marks.js";
import { marksRow } from "../party.js";
import { carried } from "./inventory.js";

export function makeFrame(root) {
  clear(root);
  const parts = {
    face: make("div", { className: "hw-face" }),
    name: make("div", { className: "hw-name" }),
    sub: make("div", { className: "hw-sub" }),
    who: make("div", { className: "hw-who" }),
    marks: make("div", { className: "hw-marks" }),
    toSheet: make("button", {
      className: "plain hw-tab",
      text: "Character sheet (C)",
      attrs: { type: "button" },
    }),
    toInventory: make("button", {
      className: "plain hw-tab",
      text: "Inventory (I)",
      attrs: { type: "button" },
    }),
    toBook: make("button", {
      className: "plain hw-tab",
      text: "Spellbook (K)",
      attrs: { type: "button" },
    }),
    levelUp: make("button", { className: "gold hw-level", text: "Level up", attrs: { type: "button" } }),
    close: make("button", { className: "plain hw-close", text: "Close", attrs: { type: "button" } }),
    body: make("div", { className: "hw-body" }),
    msg: make("p", { className: "hw-msg", attrs: { "role": "status", "aria-live": "polite" } }),
    card: make("div", { className: "hw-card" }),
    menu: make("div", { className: "hw-menu", attrs: { role: "menu" } }),
  };
  const head = make("header", { className: "hw-head" }, [
    parts.face,
    make("div", { className: "hw-title" }, [parts.name, parts.sub, parts.marks, parts.who]),
    make("div", { className: "hw-tabs" }, [
      parts.levelUp,
      parts.toSheet,
      parts.toInventory,
      parts.toBook,
      parts.close,
    ]),
  ]);
  parts.box = make("div", { className: "hw-box", attrs: { "role": "dialog", "aria-label": "Hero" } }, [
    head,
    parts.body,
    parts.msg,
  ]);
  root.append(parts.box, parts.card, parts.menu);
  return parts;
}

function subLine(sheet) {
  const sub = sheet.subclass && (sheet.subclass.name || sheet.subclass);
  const what = [sheet.species, sheet.class.name, sub ? `(${sub})` : ""];
  return [what.filter(Boolean).join(" "), `Level ${sheet.level}`, sheet.background]
    .filter(Boolean)
    .join(" · ");
}

function whoLine(state, heroId, controls, view, sheet) {
  if (view === "spellbook") return "";
  if (view === "inventory") {
    const lb = carried(sheet);
    const tail = controls ? " · drag between the slots and the bag, or click a thing" : "";
    return `${lb} lb carried${tail}`;
  }
  if (controls) return "";
  const seat = ((state && state.seats) || []).find((s) => s.hero === heroId);
  const owner = seat && seat.owner_name ? seat.owner_name : "its player";
  return `Only ${owner} can change this hero.`;
}

export function paintHead(parts, { state, figure, hero, view, controls, portrait }) {
  const sheet = figure.sheet;
  parts.face.style.backgroundImage = `url("${portrait}")`;
  parts.name.textContent = figure.name;
  parts.sub.textContent = subLine(sheet);
  parts.who.textContent = whoLine(state, hero, controls, view, sheet);
  clear(parts.marks);
  const marks = marksOf(figure, state);
  if (marks.length) parts.marks.append(...marksRow(marks).children);
  parts.levelUp.hidden = !(controls && sheet.pending);
  parts.levelUp.title =
    sheet.waiting || (sheet.pending ? `Choices for level ${sheet.pending.level} wait` : "");
  parts.toSheet.classList.toggle("chosen", view === "sheet");
  parts.toInventory.classList.toggle("chosen", view === "inventory");
  parts.toBook.hidden = !sheet.spellcasting;
  parts.toBook.classList.toggle("chosen", view === "spellbook");
  parts.box.dataset.view = view;
}

export function wireFrame(root, parts, { view, close, menu, levelUp = () => {} }) {
  parts.levelUp.addEventListener("click", levelUp);
  parts.toSheet.addEventListener("click", () => view("sheet"));
  parts.toInventory.addEventListener("click", () => view("inventory"));
  parts.toBook.addEventListener("click", () => view("spellbook"));
  parts.close.addEventListener("click", close);
  root.addEventListener("click", (event) => {
    if (event.target === root) return close();
    if (menu.isOpen()) menu.close();
  });
}
