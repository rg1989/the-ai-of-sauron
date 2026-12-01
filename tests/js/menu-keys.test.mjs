// The menu keys on the page (web/js/ui/menu-keys.js): the title hears the arrows, Enter and Esc and the game
// hears none of them; Esc in play opens the game menu, never while the composer is typed in.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { wireMenuKeys } from "../../web/js/ui/menu-keys.js";
import { entries, made, state } from "./menus-setup.mjs";

beforeEach(() => installDom());

test("the keys: the title hears arrows and Enter, the game menu opens with Esc in play", () => {
  const { menus } = made();
  const target = el();
  const menu = { open: 0, isOpen: () => false, act: () => {} };
  menu.openMenu = () => menu.open++;
  wireMenuKeys({
    target,
    menus,
    gameMenu: { isOpen: menu.isOpen, open: menu.openMenu, close() {}, act: menu.act },
    settings: { isOpen: () => false },
    confirmOpen: () => false,
    drawer: { isOpen: () => false, close() {} },
  });
  let stopped = 0;
  const press = (key, extra = {}) =>
    target.dispatch("keydown", {
      key,
      target: el("body"),
      stopImmediatePropagation: () => stopped++,
      ...extra,
    });
  press("ArrowDown");
  assert.ok(entries()[1].classList.contains("on"));
  assert.equal(stopped, 1, "the game hears no key on the title");
  press("Enter");
  assert.equal(menus.view(), "saves", "the second entry is Load Game");
  press("Escape");
  assert.equal(menus.view(), "title");
});

test("Esc in play opens the game menu, but not while the composer is typed in", () => {
  const { menus, kept } = made({ current: state("play") });
  kept.on = true;
  const target = el();
  let open = 0;
  wireMenuKeys({
    target,
    menus,
    gameMenu: { isOpen: () => false, open: () => open++, close() {}, act() {} },
    settings: { isOpen: () => false },
    confirmOpen: () => false,
    drawer: { isOpen: () => false, close() {} },
  });
  target.dispatch("keydown", { key: "Escape", target: el("textarea"), stopImmediatePropagation() {} });
  assert.equal(open, 0);
  target.dispatch("keydown", { key: "Escape", target: el("body"), stopImmediatePropagation() {} });
  assert.equal(open, 1);
  target.dispatch("keydown", { key: "w", target: el("body"), stopImmediatePropagation: () => assert.fail() });
});
