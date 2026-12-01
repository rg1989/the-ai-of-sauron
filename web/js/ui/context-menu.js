// The game's own menu of the right click (docs/action-panel.md section 5.2): one menu for every place, in
// #contextMenu, with the look of the hero windows' item menu: a dark bronze card, the thing's name as its head,
// one row a deed with a small game-icons.net glyph, a dim row with its reason for what cannot be done now. A click
// on a row closes the menu and does it; a dim row does nothing. A press anywhere else closes it (a left press does
// nothing more: no walk by mistake; a right press opens the next menu); Esc and a snapshot that removes the thing
// are the wiring's (play/right-click.js). It opens at the pointer and stays inside the window: near the right or
// the bottom edge it opens the other way. The rows come from pure functions (ui/menu-rows.js,
// ui/menu-tile-rows.js); this file only shows them. A row with
// rows of its own is a group (Attacks, Spells, Features: ui/menu-groups.js): it has a small gold chevron and its
// rows open beside it as a submenu (ui/context-submenu.js), so the menu on a figure stays short.
//
//   makeContextMenu(root, {run(row, at), doc?, timers?}) -> {open(menu, at), update(menu), close(), isOpen()}
//     menu: {head, rows: [{label, icon, tint?, do, dim?, why?} | {label, icon, rows, dim?, why?}]} | null;
//     at: {x, y} (the pointer); timers: {set(fn, ms) -> id, clear(id)} (setTimeout and clearTimeout by default)
//     update: the same menu from a newer snapshot: repainted in its place when it changed, closed when null
//   placeMenu(at, size, view) -> {left, top}     size: {w, h} of the menu; view: {w, h} of the window

import { make, clear } from "./dom.js";
import { iconUrl } from "./icons.js";
import { SUB_W, makeSubmenu, opensLeft } from "./context-submenu.js";
import { swallowClick } from "./swallow-click.js";
import { makePressHold } from "./press-hold.js";

const EDGE = 8; // px the menu keeps from the window's sides

function fit(at, size, room) {
  const flipped = at + size > room - EDGE ? at - size : at;
  return Math.round(Math.max(EDGE, Math.min(flipped, room - size - EDGE)));
}

export function placeMenu(at, size, view) {
  return { left: fit(at.x, size.w, view.w), top: fit(at.y, size.h, view.h) };
}

function glyphOf(row) {
  const glyph = make("i", { className: "cm-glyph" });
  glyph.style.setProperty("--icon", `url("${iconUrl(row.icon)}")`);
  if (row.tint) glyph.style.setProperty("--tint", row.tint);
  return glyph;
}

function partsOf(row) {
  const parts = [glyphOf(row), make("span", { className: "cm-label", text: row.label })];
  if (row.dim && row.why) parts.push(make("small", { className: "cm-why", text: row.why }));
  return parts;
}

function rowNode(row, onPick) {
  const node = make(
    "button",
    { className: "cm-row", attrs: { type: "button", role: "menuitem" } },
    partsOf(row),
  );
  node.classList.toggle("dim", Boolean(row.dim));
  node.setAttribute("aria-disabled", String(Boolean(row.dim)));
  node.addEventListener("click", (event) => {
    if (event.stopPropagation) event.stopPropagation();
    if (!row.dim) onPick(row);
  });
  return node;
}

// A group's row: its glyph and name, why it is dim when all its rows are, and the chevron; it only opens its rows.
function groupNode(group) {
  const parts = [...partsOf(group), make("i", { className: "cm-chev" })];
  const attrs = { "type": "button", "role": "menuitem", "aria-haspopup": "menu" };
  const node = make("button", { className: "cm-row cm-group", attrs }, parts);
  node.classList.toggle("dim", Boolean(group.dim));
  return node;
}

function sizeOf(root) {
  return { w: root.offsetWidth || 240, h: root.offsetHeight || 160 };
}

const CLOCK = { set: (fn, ms) => setTimeout(fn, ms), clear: (id) => clearTimeout(id) };

// The painted menu stands at the pointer, inside the window; its chevrons point where its submenus will open.
function stand(root, at) {
  const view = { w: globalThis.innerWidth || 1440, h: globalThis.innerHeight || 900 };
  const size = sizeOf(root);
  const spot = placeMenu(at, size, view);
  root.style.left = `${spot.left}px`;
  root.style.top = `${spot.top}px`;
  root.classList.toggle("sub-left", opensLeft(spot.left + size.w, SUB_W, view.w));
}

export function makeContextMenu(root, { run, doc = globalThis.document, timers = CLOCK }) {
  let at = null; // where it was opened; null while closed
  let shown = ""; // what it shows, to repaint only on a change
  const sub = makeSubmenu({ rowNode: (row) => rowNode(row, pick), timers });
  const isOpen = () => Boolean(at);
  const hold = makePressHold({ root, doc, timers, isOpen, apply: (menu) => update(menu) });
  root.hidden = true;

  function close() {
    at = null;
    shown = "";
    hold.reset();
    sub.hide();
    root.hidden = true;
    clear(root);
  }

  function pick(row) {
    const where = at;
    close();
    run(row, where);
  }

  function paint(menu) {
    shown = JSON.stringify(menu);
    clear(root);
    if (menu.head) root.append(make("h5", { className: "cm-head", text: menu.head }));
    const groups = menu.rows.filter((row) => row.rows).map((group) => [group, groupNode(group)]);
    for (const row of menu.rows) root.append(nodeOf(row, groups));
    root.hidden = false;
    stand(root, at);
    sub.attach(root, groups); // after the menu stands: a group that was open opens again beside it
  }

  // A row's element: a group opens its rows beside it; any other row does its deed and puts a submenu away.
  function nodeOf(row, groups) {
    const group = groups.find(([one]) => one === row);
    const node = group ? group[1] : rowNode(row, pick);
    if (group) sub.wire(node, row);
    else sub.away(node);
    return node;
  }

  function open(menu, where) {
    if (!menu || !menu.rows.length) return close();
    at = { x: where.x, y: where.y };
    paint(menu);
  }

  // A newer snapshot's menu: held while a button is down on the menu (ui/press-hold.js), else painted or closed.
  function update(menu) {
    if (!at || hold.holds(menu)) return;
    if (!menu || !menu.rows.length) return close();
    if (JSON.stringify(menu) !== shown) paint(menu);
  }

  // A press outside the menu closes it. A left press does nothing more: the board under it must not take it as a
  // walk (the press goes no further), and the click that follows it acts on no button of the page
  // (ui/swallow-click.js). A right press passes on: it opens the next menu.
  function pressed(event) {
    if (!at || (root.contains && root.contains(event.target))) return;
    close();
    if (event.button !== 0) return;
    if (event.stopPropagation) event.stopPropagation();
    swallowClick(doc, timers);
  }
  if (doc && doc.addEventListener) doc.addEventListener("pointerdown", pressed, true);

  return { open, update, close, isOpen };
}
