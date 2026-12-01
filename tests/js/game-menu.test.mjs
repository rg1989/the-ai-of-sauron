// The game menu (web/js/ui/game-menu.js, docs/SPEC.md 5b): Esc or the menu button opens it in a lobby and in play.
// Resume closes it; Settings and Key bindings open the settings panel on the Sound and the Keys tab; Sound turns
// the page's sound on and off (the mute button's own click); Leave game, the host's only, takes the tab to the title.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makeGameMenu } from "../../web/js/ui/game-menu.js";

let root;
let list;
let opened;
let mainMenu;
let muted;
let told;

function made(host) {
  told = [];
  root = el();
  list = el();
  opened = [];
  mainMenu = 0;
  muted = false;
  const mute = el("button");
  mute.addEventListener("click", () => (muted = !muted));
  const buttons = [el("button"), el("button")];
  const menu = makeGameMenu({
    root,
    list,
    buttons,
    settings: {
      open: (tab) => {
        opened.push(tab);
        told.push(`settings ${tab}`);
      },
    },
    onChange: (open) => told.push(open ? "open" : "closed"),
    mute,
    muted: () => muted,
    isHost: () => host,
    onMainMenu: () => {
      mainMenu++;
      told.push("main menu");
    },
  });
  return { menu, buttons };
}

beforeEach(() => installDom());

const items = () => list.querySelectorAll(".mm");
const labels = () => items().map((b) => b.querySelector("b").textContent);
const pick = (label) => items().find((b) => b.querySelector("b").textContent === label);

test("closed at first; a menu button opens it with Resume chosen", () => {
  const { menu, buttons } = made(true);
  assert.equal(root.hidden, true);
  assert.equal(menu.isOpen(), false);
  buttons[1].click();
  assert.equal(menu.isOpen(), true);
  assert.equal(root.hidden, false);
  assert.ok(items()[0].classList.contains("on"));
});

test("the host's menu has Leave game; a guest's has not", () => {
  const host = made(true);
  host.menu.open();
  assert.deepEqual(labels(), ["Resume", "Load game", "Settings", "Key bindings", "Sound: on", "Leave game"]);
  assert.match(pick("Leave game").textContent, /To the main menu\. Your game is saved\./);
  const guest = made(false);
  guest.menu.open();
  assert.deepEqual(labels(), ["Resume", "Settings", "Key bindings", "Sound: on"]);
});

test("Resume closes it", () => {
  const { menu } = made(false);
  menu.open();
  pick("Resume").click();
  assert.equal(menu.isOpen(), false);
});

test("Settings opens the Sound tab, Key bindings the Keys tab; the menu closes for the panel", () => {
  const { menu } = made(false);
  menu.open();
  pick("Settings").click();
  assert.deepEqual(opened, ["sound"]);
  assert.equal(menu.isOpen(), false);
  menu.open();
  pick("Key bindings").click();
  assert.deepEqual(opened, ["sound", "keys"]);
});

test("Sound turns the sound off and on, with the mute button's own click, and stays open", () => {
  const { menu } = made(false);
  menu.open();
  pick("Sound: on").click();
  assert.equal(muted, true);
  assert.equal(menu.isOpen(), true);
  assert.ok(pick("Sound: off"), "the entry says what the sound is now");
  pick("Sound: off").click();
  assert.equal(muted, false);
  assert.ok(pick("Sound: on"));
});

test("Leave game takes the tab to the title, then closes the menu (the pause never lets go between)", () => {
  const { menu } = made(true);
  menu.open();
  pick("Leave game").click();
  assert.equal(mainMenu, 1);
  assert.equal(menu.isOpen(), false);
  assert.deepEqual(told, ["open", "main menu", "closed"]);
});

test("the arrows and Enter work the open menu; a click beside the box closes it", () => {
  const { menu } = made(false);
  menu.open();
  menu.act("down");
  menu.act("down");
  assert.ok(items()[2].classList.contains("on"));
  menu.act("enter");
  assert.deepEqual(opened, ["keys"]);
  menu.open();
  root.dispatch("click", { target: root });
  assert.equal(menu.isOpen(), false);
});

test("Esc closes it (the keys' close)", () => {
  const { menu } = made(false);
  menu.open();
  menu.act("close");
  assert.equal(menu.isOpen(), false);
});

// The pause (docs/SPEC.md 5b): the page pauses while the menu or the settings opened from it are open.
test("the menu tells every open and close", () => {
  const { menu } = made(false);
  menu.open();
  pick("Resume").click();
  assert.deepEqual(told, ["open", "closed"]);
});

test("Settings opens the panel before the menu closes, so the screen never unpauses between them", () => {
  const { menu } = made(false);
  menu.open();
  pick("Settings").click();
  assert.deepEqual(told, ["open", "settings sound", "closed"]);
});
