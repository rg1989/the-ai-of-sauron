// The one menu of the right click (web/js/ui/context-menu.js, docs/action-panel.md section 5.2): its head and rows,
// a dim row with its reason, a click on a row does it and closes the menu, and the menu stays inside the window.
// And what was right-clicked on the page (web/js/ui/menu-targets.js): a tile, the Sneak tile, a spell in the
// book, the panel's portrait, a party card; a text box keeps the browser's own menu.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { fakeTime } from "./fake-clock.mjs";
import { makeContextMenu, placeMenu } from "../../web/js/ui/context-menu.js";
import { keepsBrowserMenu, targetOf } from "../../web/js/ui/menu-targets.js";

const VIEW = { w: 1600, h: 1000 };
const SIZE = { w: 230, h: 300 };

test("the menu opens at the pointer; near the right or the bottom edge it opens the other way, inside the window", () => {
  assert.deepEqual(placeMenu({ x: 400, y: 300 }, SIZE, VIEW), { left: 400, top: 300 });
  assert.deepEqual(placeMenu({ x: 1590, y: 300 }, SIZE, VIEW), { left: 1360, top: 300 });
  assert.deepEqual(placeMenu({ x: 400, y: 990 }, SIZE, VIEW), { left: 400, top: 690 });
  assert.deepEqual(placeMenu({ x: 1590, y: 990 }, SIZE, VIEW), { left: 1360, top: 690 });
});

test("a menu taller than the room above and below is kept inside the window all the same", () => {
  const spot = placeMenu({ x: 100, y: 400 }, { w: 230, h: 700 }, { w: 1280, h: 720 });
  assert.deepEqual(spot, { left: 100, top: 8 }); // 8 to 708 of 720
  const tiny = placeMenu({ x: 2, y: 2 }, SIZE, VIEW);
  assert.deepEqual(tiny, { left: 8, top: 8 });
});

let root;
let ran;
let menu;

const ROWS = [
  { label: "Attack", icon: "crossed-swords", do: { post: "attack", body: { seat: 1, target: "nib" } } },
  {
    label: "Fire Bolt",
    icon: "fireball",
    tint: "#ff8a4c",
    do: { post: "attack" },
    dim: true,
    why: "Action used",
  },
  { label: "Examine", icon: "magnifying-glass", do: { say: "I take a close look at Nib." } },
];

beforeEach(() => {
  installDom();
  root = el();
  ran = [];
  menu = makeContextMenu(root, { run: (row, at) => ran.push([row.label, at]) });
});

const rows = () => root.querySelectorAll(".cm-row");

test("closed at first; open shows the thing's name and one row a deed, each with its glyph", () => {
  assert.equal(root.hidden, true);
  assert.equal(menu.isOpen(), false);
  menu.open({ head: "Nib", rows: ROWS }, { x: 300, y: 200 });
  assert.equal(menu.isOpen(), true);
  assert.equal(root.querySelector(".cm-head").textContent, "Nib");
  assert.deepEqual(
    rows().map((node) => node.querySelector(".cm-label").textContent),
    ["Attack", "Fire Bolt", "Examine"],
  );
  assert.equal(rows()[0].querySelector(".cm-glyph").style["--icon"], 'url("/icons/gi/crossed-swords.svg")');
  assert.equal(rows()[1].querySelector(".cm-glyph").style["--tint"], "#ff8a4c");
  assert.equal(root.style.left, "300px");
  assert.equal(root.style.top, "200px");
});

test("a dim row shows its reason and does nothing; the menu stays open", () => {
  menu.open({ head: "Nib", rows: ROWS }, { x: 300, y: 200 });
  const dim = rows()[1];
  assert.ok(dim.classList.contains("dim"));
  assert.equal(dim.attributes["aria-disabled"], "true");
  assert.equal(dim.querySelector(".cm-why").textContent, "Action used");
  assert.equal(rows()[0].querySelector(".cm-why"), null); // never the word "null" (LESSONS R38)
  dim.click();
  assert.deepEqual(ran, []);
  assert.equal(menu.isOpen(), true);
});

test("a click on a row closes the menu and does it, at the place the menu was opened", () => {
  menu.open({ head: "Nib", rows: ROWS }, { x: 300, y: 200 });
  rows()[2].click();
  assert.deepEqual(ran, [["Examine", { x: 300, y: 200 }]]);
  assert.equal(menu.isOpen(), false);
  assert.equal(rows().length, 0);
});

test("a menu with no head (bare ground) shows none; a menu with no rows does not open", () => {
  menu.open({ head: "", rows: [ROWS[0]] }, { x: 10, y: 10 });
  assert.equal(root.querySelector(".cm-head"), null);
  menu.open({ head: "Nib", rows: [] }, { x: 10, y: 10 });
  assert.equal(menu.isOpen(), false);
  menu.open(null, { x: 10, y: 10 });
  assert.equal(menu.isOpen(), false);
});

test("a new snapshot repaints the open menu in its place: a row goes dim; a thing that is gone closes it", () => {
  menu.open({ head: "Nib", rows: ROWS }, { x: 300, y: 200 });
  const before = rows()[0];
  menu.update({ head: "Nib", rows: ROWS });
  assert.equal(rows()[0], before); // nothing changed: the nodes are kept, a click in progress is not lost
  const spent = ROWS.map((row) => ({ ...row, dim: true, why: "Gorp's turn" }));
  menu.update({ head: "Nib", rows: spent });
  assert.ok(rows().every((node) => node.classList.contains("dim")));
  assert.equal(menu.isOpen(), true);
  menu.update(null);
  assert.equal(menu.isOpen(), false);
  menu.update({ head: "Nib", rows: ROWS }); // closed: an update opens nothing
  assert.equal(menu.isOpen(), false);
});

function inside(parent, node) {
  parent.append(node);
  return node;
}

test("what was right-clicked: a tile of the panel, its Sneak tile, the portrait, a party card", () => {
  const bar = el("div");
  bar.id = "turnbar";
  const tile = inside(bar, el("button", "tile"));
  tile.dataset.id = "dagger";
  const glyph = inside(tile, el("i", "glyph"));
  assert.deepEqual(targetOf(glyph, { hero: "roman" }), { kind: "tile", id: "dagger" });
  const sneak = inside(bar, el("button", "tile sneak"));
  sneak.dataset.id = "sneak";
  assert.deepEqual(targetOf(sneak, { hero: "roman" }), { kind: "sneak" });
  const note = inside(bar, el("button", "tile info"));
  note.dataset.id = "cunning-action";
  assert.equal(targetOf(note, { hero: "roman" }), null);
  const face = inside(inside(bar, el("button", "hero")), el("img", "face"));
  assert.deepEqual(targetOf(face, { hero: "roman" }), { kind: "hero", id: "roman" });
  assert.equal(targetOf(face, { hero: null }), null);
  const card = el("div", "pcard");
  card.dataset.hero = "nina";
  assert.deepEqual(targetOf(inside(card, el("b")), { hero: "roman" }), { kind: "hero", id: "nina" });
  assert.equal(targetOf(el("div"), { hero: "roman" }), null);
  assert.equal(targetOf(null, { hero: "roman" }), null);
});

test("a spell in the spellbook is that hero's spell; a tile of the book with no spell id is nothing", () => {
  const book = el("div", "sb-book");
  book.dataset.hero = "roman";
  const tile = inside(inside(book, el("div", "sb-spell")), el("button", "tile sb-tile"));
  tile.dataset.id = "fire-bolt";
  tile.dataset.spell = "fire-bolt";
  assert.deepEqual(targetOf(inside(tile, el("i", "glyph")), { hero: "nina" }), {
    kind: "spell",
    hero: "roman",
    id: "fire-bolt",
  });
});

test("a text box keeps the browser's own menu; nothing else on the play page does", () => {
  assert.equal(keepsBrowserMenu(el("textarea")), true);
  assert.equal(keepsBrowserMenu(el("input")), true);
  assert.equal(keepsBrowserMenu(el("div")), false);
  assert.equal(keepsBrowserMenu(el("canvas")), false);
  assert.equal(keepsBrowserMenu(null), false);
  const editable = el("div");
  editable.isContentEditable = true;
  assert.equal(keepsBrowserMenu(editable), true);
});

// A click beside the open menu only closes it: the board under it must not take it as a walk, and no button of the
// page acts on the click that follows the press (the spellbook, a self-aimed tile, End turn, Send).
function fakeDoc() {
  const listeners = [];
  return {
    listeners,
    addEventListener: (type, fn) => listeners.push([type, fn]),
    removeEventListener: (type, fn) => {
      const at = listeners.findIndex(([t, f]) => t === type && f === fn);
      if (at >= 0) listeners.splice(at, 1);
    },
    fire(type, event) {
      for (const [t, fn] of [...listeners]) if (t === type) fn(event);
      return event;
    },
  };
}

function pointer(button, target) {
  const event = { button, target, stopped: false, prevented: false };
  event.stopPropagation = () => (event.stopped = true);
  event.preventDefault = () => (event.prevented = true);
  return event;
}

test("a left press outside closes the menu and goes no further; a right press closes it and passes on", () => {
  const doc = fakeDoc();
  const time = fakeTime();
  const local = makeContextMenu(el(), { run: () => {}, doc, timers: time });
  const press = (button, target) => doc.fire("pointerdown", pointer(button, target));
  const click = (target) => doc.fire("click", pointer(0, target));
  local.open({ head: "Nib", rows: ROWS }, { x: 300, y: 200 });
  const left = press(0, el("canvas"));
  assert.equal(local.isOpen(), false);
  assert.equal(left.stopped, true);
  const swallowed = click(el("button"));
  assert.equal(swallowed.stopped, true, "the click that follows the swallowed press acts on nothing");
  assert.equal(swallowed.prevented, true);
  assert.equal(click(el("button")).stopped, false, "only that one click");
  local.open({ head: "Nib", rows: ROWS }, { x: 300, y: 200 });
  const right = press(2, el("canvas"));
  assert.equal(local.isOpen(), false);
  assert.equal(right.stopped, false); // the board's right click opens the next menu
  const closed = press(0, el("canvas"));
  assert.equal(closed.stopped, false); // no menu is open: the press is the board's
  assert.equal(click(el("button")).stopped, false);
});

test("a swallowed press whose click never comes stops no later click", () => {
  const doc = fakeDoc();
  const time = fakeTime();
  const local = makeContextMenu(el(), { run: () => {}, doc, timers: time });
  local.open({ head: "Nib", rows: ROWS }, { x: 300, y: 200 });
  doc.fire("pointerdown", pointer(0, el("canvas"))); // the button is let go off the window: no click
  time.advance(1000);
  assert.equal(time.pending(), 0);
  assert.equal(doc.fire("click", pointer(0, el("button"))).stopped, false);
});

// LESSONS R40: a row replaced under a held mouse button loses its click. While a button is down on the menu, a new
// snapshot's repaint waits for the release, and for the click that follows it.
test("a snapshot that changes the menu while a row is pressed repaints only after the release and its click", () => {
  const doc = fakeDoc();
  const time = fakeTime();
  const done = [];
  const local = makeContextMenu(root, { run: (row) => done.push(row.label), doc, timers: time });
  local.open({ head: "Nib", rows: ROWS }, { x: 300, y: 200 });
  const examine = rows()[2];
  root.dispatch("pointerdown", { button: 0, target: examine });
  local.update({ head: "Nib", rows: [{ ...ROWS[0], dim: true, why: "Action used" }, ROWS[2]] });
  assert.equal(rows()[2], examine, "the pressed row is still there");
  doc.fire("pointerup", pointer(0, examine));
  assert.equal(rows()[2], examine, "still there for the click that follows the release");
  examine.click();
  assert.deepEqual(done, ["Examine"]);
  time.advance(10);
  assert.equal(local.isOpen(), false);
});

test("a press on the menu let go with no click repaints the held snapshot then", () => {
  const doc = fakeDoc();
  const time = fakeTime();
  const local = makeContextMenu(root, { run: () => {}, doc, timers: time });
  local.open({ head: "Nib", rows: ROWS }, { x: 300, y: 200 });
  root.dispatch("pointerdown", { button: 0, target: rows()[0] });
  local.update({ head: "Nib", rows: [ROWS[2]] });
  assert.equal(rows().length, 3);
  doc.fire("pointerup", pointer(0, el("canvas")));
  time.advance(10);
  assert.deepEqual(
    rows().map((node) => node.querySelector(".cm-label").textContent),
    ["Examine"],
  );
  local.update(null); // the thing is gone: it closes at once when no button is down
  assert.equal(local.isOpen(), false);
});
