// The hover card of the hero windows (docs/heroes.md section 6): an item's card is its name, what kind of thing it
// is and its weight, and the item's own "lines" from the server; a spell's comes from sheet-spells.js. The card
// stands under the thing hovered, kept inside the window. A spell's card in the spellbook stands beside its tile
// instead (under it, it covered the names of the shelf below; beside the window it stood 500 px from its tile): to
// the tile's right, to its left when there is no room, as the panel's tooltip does.
//
//   makeCards(root) -> {wire(node, card, where?), hide()}     card: {title, sub, lines, note?}; where: "aside"
//   itemCard(item) -> card
//   placeUnder(at, size, view) -> {left, top}        at: the hovered thing's box; size: the card's {w, h}
//   placeAside(at, size, view) -> {left, top}       beside the tile

import { make, clear } from "../dom.js";

const KINDS = { weapon: "Weapon", armour: "Armour", shield: "Shield", thing: "Thing" };
const GAP = 8;

function weightWords(weight) {
  if (!weight) return "";
  return ` · ${weight} lb`;
}

export function itemCard(item) {
  const note = item.slots && item.slots.length ? "" : "Stays in the bag: nowhere to hold or wear it now.";
  return {
    title: item.name,
    sub: `${KINDS[item.kind] || "Thing"}${weightWords(item.weight)}`,
    lines: item.lines || [],
    note,
  };
}

function fill(root, card) {
  clear(root);
  root.append(make("b", { text: card.title }));
  if (card.sub) root.append(make("small", { text: card.sub }));
  for (const line of card.lines) root.append(make("p", { text: line }));
  if (card.note) root.append(make("p", { className: "note", text: card.note }));
}

const clamp = (value, least, most) => Math.max(least, Math.min(most, value));

function middleOf(at, size, view) {
  return Math.round(clamp(at.left + at.width / 2 - size.w / 2, GAP, view.w - size.w - GAP));
}

export function placeUnder(at, size, view) {
  const below = at.bottom + GAP;
  const top = below + size.h > view.h - GAP ? Math.max(GAP, at.top - size.h - GAP) : below;
  return { left: middleOf(at, size, view), top: Math.round(top) };
}

// Beside the tile, as the panel's tooltip stands: to its right with a small gap, to its left when there is no room
// at the right, level with the tile; kept inside the page.
export function placeAside(at, size, view) {
  const right = at.left + at.width + GAP;
  const left = right + size.w > view.w - GAP ? at.left - GAP - size.w : right;
  return {
    left: Math.round(clamp(left, GAP, view.w - size.w - GAP)),
    top: Math.round(clamp(at.top, GAP, view.h - size.h - GAP)),
  };
}

function place(root, node, where) {
  if (!node.getBoundingClientRect) return;
  const at = node.getBoundingClientRect();
  const size = { w: root.offsetWidth || 270, h: root.offsetHeight || 120 };
  const view = { w: globalThis.innerWidth, h: globalThis.innerHeight };
  const spot = where === "aside" ? placeAside(at, size, view) : placeUnder(at, size, view);
  root.style.left = `${spot.left}px`;
  root.style.top = `${spot.top}px`;
}

export function makeCards(root) {
  root.hidden = true;

  function show(node, card, where) {
    fill(root, card);
    root.hidden = false;
    place(root, node, where);
  }

  function hide() {
    root.hidden = true;
  }

  function wire(node, card, where = "under") {
    node.addEventListener("mouseenter", () => show(node, card, where));
    node.addEventListener("mouseleave", hide);
  }

  return { wire, hide };
}
