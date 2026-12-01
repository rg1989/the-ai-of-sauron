// The mark of a menu list follows the focus, and Tab moves the mark like the arrows (menus fix: Tab put the focus
// ring on "Multiplayer" while the mark stayed on "New Adventure", and Enter opened New Adventure).
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makeMenuList } from "../../web/js/ui/menu-list.js";
import { menuKey } from "../../web/js/ui/views.js";
import { wireMenuKeys } from "../../web/js/ui/menu-keys.js";

const ENTRIES = [
  { id: "new", label: "New Adventure", sub: "" },
  { id: "multi", label: "Multiplayer", sub: "" },
  { id: "settings", label: "Settings", sub: "" },
];

beforeEach(() => installDom());

function listOf() {
  const root = el();
  const chosen = [];
  const list = makeMenuList(root, (id) => chosen.push(id));
  list.render(ENTRIES);
  return { root, list, chosen };
}

test("a focused entry is the marked one, so Enter picks what has the focus ring", () => {
  const { root, list, chosen } = listOf();
  const buttons = root.querySelectorAll(".mm");
  buttons[1].dispatch("focus");
  assert.ok(buttons[1].classList.contains("on"));
  assert.equal(buttons[0].classList.contains("on"), false);
  list.pick();
  assert.deepEqual(chosen, ["multi"]);
});

test("Tab moves the mark down and Shift+Tab up, on the title and in the open game menu", () => {
  const title = { view: "title", typing: false };
  assert.equal(menuKey("Tab", title), "down");
  assert.equal(menuKey("Tab", { ...title, shift: true }), "up");
  assert.equal(menuKey("Tab", { view: "play", menuOpen: true }), "down");
  assert.equal(menuKey("Tab", { view: "play", menuOpen: true, shift: true }), "up");
});

test("Tab then Enter on the title picks the second entry, and the browser does not move the focus", () => {
  const { list, chosen } = listOf();
  const target = el();
  const menus = { view: () => "title", act: (action) => (action === "down" ? list.step(1) : list.pick()) };
  wireMenuKeys({
    target,
    menus,
    gameMenu: { isOpen: () => false, open() {}, close() {}, act() {} },
    settings: { isOpen: () => false },
    confirmOpen: () => false,
    drawer: { isOpen: () => false, close() {} },
  });
  let prevented = 0;
  const press = (key) =>
    target.dispatch("keydown", {
      key,
      target: el("body"),
      stopImmediatePropagation() {},
      preventDefault: () => prevented++,
    });
  press("Tab");
  assert.equal(prevented, 1, "Tab does not take the focus out of the list");
  press("Enter");
  assert.deepEqual(chosen, ["multi"]);
});

// Menu playtest: back on the title from a game in play, the mark stayed on New Adventure under a new Continue, so
// Enter began a new story instead of going back into the game.
test("a new first entry (Continue) takes the mark; a snapshot that changes nothing else keeps it", () => {
  const { root, list } = listOf();
  list.step(1);
  list.render([{ id: "continue", label: "Continue", sub: "where you left it" }, ...ENTRIES]);
  const marked = () => root.querySelector(".on").dataset.entry;
  assert.equal(marked(), "continue");
  list.step(2);
  list.render([{ id: "continue", label: "Continue", sub: "the party is gathering" }, ...ENTRIES]);
  assert.equal(marked(), "multi");
});
