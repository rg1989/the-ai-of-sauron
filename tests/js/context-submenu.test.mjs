// The submenus of the right click's menu (web/js/ui/context-submenu.js with ui/context-menu.js; the owner,
// 2026-11-18: "group the spells and attacks (physical) into dropdowns that open on hover to make the main menu
// more lean"): a group row with a chevron; its rows open beside it when the pointer rests on it (or at once on a
// click), stay while the pointer is on the row or in the submenu, and one submenu is open at a time; a row of the
// submenu does its deed and closes everything; a dim group says why and still opens.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { fakeTime } from "./fake-clock.mjs";
import { makeContextMenu } from "../../web/js/ui/context-menu.js";
import { CLOSE_MS, OPEN_MS, opensLeft, placeSub } from "../../web/js/ui/context-submenu.js";

const VIEW = { w: 1600, h: 1000 };
const MENU_BOX = { left: 700, top: 300, right: 900, bottom: 560 };
const SIZE = { w: 220, h: 200 };

test("a submenu opens to the right of the menu, level with its row, a little over the menu's edge", () => {
  const spot = placeSub({ top: 380 }, MENU_BOX, SIZE, VIEW);
  assert.deepEqual(spot, { left: 896, top: 374 });
});

test("with no room at the right it opens to the left of the menu", () => {
  const near = { left: 1380, top: 300, right: 1580, bottom: 560 };
  assert.deepEqual(placeSub({ top: 380 }, near, SIZE, VIEW), { left: 1164, top: 374 });
});

test("near the bottom edge it is kept inside the page; near the top too", () => {
  assert.equal(placeSub({ top: 940 }, MENU_BOX, SIZE, VIEW).top, 792);
  assert.equal(placeSub({ top: 4 }, MENU_BOX, SIZE, VIEW).top, 8);
});

const deed = (label, more = {}) => ({
  label,
  icon: "fist",
  do: { post: "attack", body: { attack: label } },
  ...more,
});
const ATTACKS = { label: "Attacks", icon: "sword-array", rows: [deed("Dagger Stab"), deed("Punch")] };
const SPELLS = {
  label: "Spells",
  icon: "spell-book",
  rows: [{ head: "Cantrips" }, deed("Fire Bolt"), { head: "Level 1 · 2 slots" }, deed("Magic Missile")],
};
const MENU = { head: "Nib", rows: [deed("Attack"), ATTACKS, SPELLS, deed("Examine")] };

let root;
let ran;
let time;
let menu;

beforeEach(() => {
  installDom();
  root = el();
  ran = [];
  time = fakeTime();
  menu = makeContextMenu(root, {
    run: (row) => ran.push(row.label),
    timers: { set: time.set, clear: time.clear },
  });
});

const mainRows = () => root.children.filter((node) => node.classList.contains("cm-row"));
const mainRow = (label) => mainRows().find((node) => node.querySelector(".cm-label").textContent === label);
const sub = () => root.querySelector(".cm-sub");
const subOpen = () => Boolean(sub() && !sub().hidden);
const subLabels = () =>
  sub().children.map((node) =>
    node.classList.contains("cm-subhead")
      ? `# ${node.textContent}`
      : node.querySelector(".cm-label").textContent,
  );

test("a group is one row of the menu with a chevron; nothing is open at first", () => {
  menu.open(MENU, { x: 300, y: 200 });
  assert.deepEqual(
    mainRows().map((node) => node.querySelector(".cm-label").textContent),
    ["Attack", "Attacks", "Spells", "Examine"],
  );
  assert.ok(mainRow("Attacks").classList.contains("cm-group"));
  assert.ok(mainRow("Attacks").querySelector(".cm-chev"));
  assert.equal(mainRow("Attack").querySelector(".cm-chev"), null);
  assert.equal(subOpen(), false);
});

test("the submenu opens when the pointer has rested on the group row, not before", () => {
  menu.open(MENU, { x: 300, y: 200 });
  mainRow("Attacks").dispatch("pointerenter");
  time.advance(OPEN_MS - 10);
  assert.equal(subOpen(), false);
  time.advance(20);
  assert.equal(subOpen(), true);
  assert.deepEqual(subLabels(), ["Dagger Stab", "Punch"]);
  assert.ok(mainRow("Attacks").classList.contains("open"));
});

test("a pointer that only passes over the group row opens nothing", () => {
  menu.open(MENU, { x: 300, y: 200 });
  mainRow("Attacks").dispatch("pointerenter");
  time.advance(40);
  mainRow("Attacks").dispatch("pointerleave");
  time.advance(1000);
  assert.equal(subOpen(), false);
});

test("a click on the group row opens it at once, runs nothing and keeps the menu open", () => {
  menu.open(MENU, { x: 300, y: 200 });
  mainRow("Spells").click();
  assert.equal(subOpen(), true);
  assert.deepEqual(subLabels(), ["# Cantrips", "Fire Bolt", "# Level 1 · 2 slots", "Magic Missile"]);
  assert.deepEqual(ran, []);
  assert.equal(menu.isOpen(), true);
});

test("it stays open while the pointer crosses the gap into the submenu, and while it is in it", () => {
  menu.open(MENU, { x: 300, y: 200 });
  mainRow("Attacks").click();
  mainRow("Attacks").dispatch("pointerleave");
  time.advance(CLOSE_MS - 20);
  sub().dispatch("pointerenter");
  time.advance(2000);
  assert.equal(subOpen(), true);
  sub().dispatch("pointerleave");
  time.advance(CLOSE_MS + 10);
  assert.equal(subOpen(), false);
  assert.equal(menu.isOpen(), true); // only the submenu went
  assert.ok(!mainRow("Attacks").classList.contains("open"));
});

test("back on its own row from the submenu it stays open", () => {
  menu.open(MENU, { x: 300, y: 200 });
  mainRow("Attacks").click();
  sub().dispatch("pointerenter");
  sub().dispatch("pointerleave");
  mainRow("Attacks").dispatch("pointerenter");
  time.advance(2000);
  assert.equal(subOpen(), true);
});

test("only one submenu is open at a time: resting on another group swaps them", () => {
  menu.open(MENU, { x: 300, y: 200 });
  mainRow("Attacks").click();
  mainRow("Attacks").dispatch("pointerleave");
  mainRow("Spells").dispatch("pointerenter");
  time.advance(OPEN_MS + 10);
  assert.equal(root.querySelectorAll(".cm-sub").length, 1);
  assert.equal(subLabels()[1], "Fire Bolt");
  assert.ok(!mainRow("Attacks").classList.contains("open"));
  assert.ok(mainRow("Spells").classList.contains("open"));
});

test("resting on a plain row of the menu puts the submenu away", () => {
  menu.open(MENU, { x: 300, y: 200 });
  mainRow("Attacks").click();
  mainRow("Attacks").dispatch("pointerleave");
  mainRow("Examine").dispatch("pointerenter");
  time.advance(CLOSE_MS + 10);
  assert.equal(subOpen(), false);
});

test("a click on a row of the submenu does it and closes everything", () => {
  menu.open(MENU, { x: 300, y: 200 });
  mainRow("Attacks").click();
  sub().children[1].click();
  assert.deepEqual(ran, ["Punch"]);
  assert.equal(menu.isOpen(), false);
  assert.equal(subOpen(), false);
  assert.equal(time.pending(), 0); // no timer is left behind
});

test("closing the menu (Esc, a press elsewhere) closes the submenu too and forgets a pending hover", () => {
  menu.open(MENU, { x: 300, y: 200 });
  mainRow("Attacks").click();
  mainRow("Spells").dispatch("pointerenter");
  menu.close();
  time.advance(1000);
  assert.equal(subOpen(), false);
  assert.equal(menu.isOpen(), false);
});

test("a group whose rows are all dim says why, and still opens to show them", () => {
  const spent = (row) => (row.head ? row : { ...row, dim: true, why: "Action used" });
  const dimmed = { ...ATTACKS, rows: ATTACKS.rows.map(spent), dim: true, why: "Action used" };
  menu.open({ head: "Nib", rows: [dimmed] }, { x: 300, y: 200 });
  const group = mainRow("Attacks");
  assert.ok(group.classList.contains("dim"));
  assert.equal(group.querySelector(".cm-why").textContent, "Action used");
  assert.ok(group.querySelector(".cm-chev"));
  group.click();
  assert.equal(subOpen(), true);
  sub().children[0].click();
  assert.deepEqual(ran, []); // a dim row does nothing
  assert.equal(menu.isOpen(), true);
});

test("a new snapshot repaints the menu and keeps the open submenu open, with its new rows", () => {
  menu.open(MENU, { x: 300, y: 200 });
  mainRow("Attacks").click();
  const used = { ...ATTACKS, rows: ATTACKS.rows.map((row) => ({ ...row, dim: true, why: "Action used" })) };
  menu.update({ head: "Nib", rows: [deed("Attack"), used, SPELLS, deed("Examine")] });
  assert.equal(subOpen(), true);
  assert.ok(sub().children.every((node) => node.classList.contains("dim")));
  menu.update({ head: "Nib", rows: [deed("Attack"), deed("Examine")] }); // the group is gone
  assert.equal(subOpen(), false);
  assert.equal(menu.isOpen(), true);
});

test("a pointer that passes over another group on its way out still puts the open submenu away", () => {
  menu.open(MENU, { x: 300, y: 200 });
  mainRow("Attacks").click();
  mainRow("Attacks").dispatch("pointerleave");
  mainRow("Spells").dispatch("pointerenter");
  time.advance(OPEN_MS - 60);
  mainRow("Spells").dispatch("pointerleave"); // out of the menu before Spells opens
  time.advance(CLOSE_MS + 10);
  assert.equal(subOpen(), false);
  assert.equal(time.pending(), 0);
});

// Review finding 12: near the right edge the submenus open to the left, so the chevrons point left.
test("a menu near the right edge has its chevrons point left; elsewhere they point right", () => {
  menu.open(MENU, { x: 1300, y: 200 });
  assert.ok(root.classList.contains("sub-left"));
  menu.open(MENU, { x: 300, y: 200 });
  assert.equal(root.classList.contains("sub-left"), false);
  assert.equal(opensLeft(900, 220, 1600), false);
  assert.equal(opensLeft(1380, 220, 1600), true);
});

// The critic's slow hand: from Attacks down to its submenu's lowest row, across Spells and Examine (the safe corridor,
// ui/menu-corridor.js).
function slowHandToward() {
  menu.open(MENU, { x: 300, y: 200 });
  mainRow("Attacks").click();
  sub().getBoundingClientRect = () => ({ left: 400, right: 620, top: 100, bottom: 400 });
  const move = (x, y) => root.dispatch("pointermove", { clientX: x, clientY: y });
  move(300, 120);
  mainRow("Attacks").dispatch("pointerleave");
  move(306, 128);
  mainRow("Spells").dispatch("pointerenter");
  return move;
}

test("a pointer heading for the open submenu crosses other rows slowly and keeps it, opening no other", () => {
  const move = slowHandToward();
  time.advance(200);
  move(312, 136);
  mainRow("Spells").dispatch("pointerleave");
  mainRow("Examine").dispatch("pointerenter");
  time.advance(200);
  move(318, 144);
  time.advance(200);
  assert.equal(subOpen(), true);
  assert.deepEqual(subLabels(), ["Dagger Stab", "Punch"]);
  sub().dispatch("pointerenter");
  time.advance(2000);
  assert.equal(subOpen(), true);
});

test("a pointer that stops on another row on its way closes the submenu after the close delay, as before", () => {
  slowHandToward();
  mainRow("Spells").dispatch("pointerleave");
  mainRow("Examine").dispatch("pointerenter");
  time.advance(CLOSE_MS + 10);
  assert.equal(subOpen(), false);
});

test("a pointer that goes away from the submenu on another group opens that group as before", () => {
  menu.open(MENU, { x: 300, y: 200 });
  mainRow("Attacks").click();
  sub().getBoundingClientRect = () => ({ left: 400, right: 620, top: 100, bottom: 400 });
  root.dispatch("pointermove", { clientX: 300, clientY: 120 });
  root.dispatch("pointermove", { clientX: 290, clientY: 140 }); // down and to the left: away from it
  mainRow("Attacks").dispatch("pointerleave");
  mainRow("Spells").dispatch("pointerenter");
  time.advance(OPEN_MS + 10);
  assert.equal(subLabels()[1], "Fire Bolt");
});
