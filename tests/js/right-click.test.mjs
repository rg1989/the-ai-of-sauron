// The right click on the play page (web/js/play/right-click.js, docs/action-panel.md sections 5.1 and 5.2): the
// browser's own menu is off (a text box keeps it); a right click first lets go of a chosen entry, and with nothing
// chosen it opens the game's menu for what is under it; Esc closes the menu or lets go before the game menu opens;
// a new snapshot repaints the open menu or closes it. What a row does: tests/js/menu-run.test.mjs.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { fakeTarget, keyEvent } from "./settings-fakes.mjs";
import { wireRightClick } from "../../web/js/play/right-click.js";

let doc;
let keys;
let canvas;
let menu;
let chosen;
let built;
let blocked;
let active;
let rc;

function fakeMenu() {
  const state = { shown: null, at: null, updates: [] };
  return {
    state,
    open(shown, at) {
      state.shown = shown && shown.rows.length ? shown : null;
      state.at = state.shown ? at : null;
    },
    update(shown) {
      state.updates.push(shown);
      if (!shown) state.shown = null;
      else if (state.shown) state.shown = shown;
    },
    close() {
      state.shown = null;
    },
    isOpen: () => Boolean(state.shown),
  };
}

function rightClickOn(node, x = 100, y = 200) {
  const event = { target: node, clientX: x, clientY: y, prevented: false };
  event.preventDefault = () => (event.prevented = true);
  doc.fire("contextmenu", event);
  return event;
}

function tileNode(id) {
  const bar = el("div");
  const tile = el("button", "tile");
  tile.dataset.id = id;
  bar.append(tile);
  return tile;
}

beforeEach(() => {
  installDom();
  doc = fakeTarget();
  keys = fakeTarget();
  canvas = el("canvas");
  menu = fakeMenu();
  chosen = null;
  built = [];
  blocked = false;
  active = true;
  rc = wireRightClick({
    doc,
    target: keys,
    canvas,
    menu,
    build(target) {
      built.push(target);
      return target.kind === "gone" ? null : { head: "X", rows: [{ label: "Use", icon: "fist", do: {} }] };
    },
    chosen: () => chosen,
    letGo: () => (chosen = null),
    panelHero: () => "roman",
    blocked: () => blocked,
    active: () => active,
  });
});

test("the browser's own menu never opens on the play page: on a tile, on the board, on nothing at all", () => {
  assert.equal(rightClickOn(tileNode("dagger")).prevented, true);
  assert.equal(rightClickOn(canvas).prevented, true);
  assert.equal(rightClickOn(el("div")).prevented, true);
});

// The owner: "at the very least the right-click of the browser should be disabled": on every screen of the page.
test("a text box keeps the browser's menu; the title and the lobby have none, and no game menu either", () => {
  assert.equal(rightClickOn(el("textarea")).prevented, false);
  assert.equal(rightClickOn(el("input")).prevented, false);
  assert.equal(menu.isOpen(), false);
  active = false;
  assert.equal(rightClickOn(tileNode("dagger")).prevented, true);
  assert.equal(rightClickOn(el("div")).prevented, true);
  assert.equal(rightClickOn(el("input")).prevented, false);
  assert.equal(menu.isOpen(), false);
  assert.deepEqual(built, []);
});

test("a right click on a tile opens the game's menu for it, at the pointer", () => {
  rightClickOn(tileNode("dagger"), 640, 880);
  assert.deepEqual(built, [{ kind: "tile", id: "dagger" }]);
  assert.equal(menu.isOpen(), true);
  assert.deepEqual(menu.state.at, { x: 640, y: 880 });
});

test("a right click on the page where nothing has a menu closes the open one", () => {
  rightClickOn(tileNode("dagger"));
  rightClickOn(el("div"));
  assert.equal(menu.isOpen(), false);
});

test("the board's canvas is the board's: its right click comes as what is under the pointer", () => {
  rightClickOn(canvas);
  assert.deepEqual(built, []); // a right drag turns the camera: only a press that did not move is a click
  rc.board({ found: { kind: "figure", id: "nib" }, x: 500, y: 300 });
  assert.deepEqual(built, [{ kind: "figure", id: "nib" }]);
  assert.deepEqual(menu.state.at, { x: 500, y: 300 });
  rc.board({ found: null, x: 500, y: 300 });
  assert.equal(menu.isOpen(), false);
});

test("a right click first lets go of a chosen entry, on the board and on the page; no menu opens then", () => {
  chosen = { id: "fire-bolt" };
  rc.board({ found: { kind: "figure", id: "nib" }, x: 500, y: 300 });
  assert.equal(chosen, null);
  assert.equal(menu.isOpen(), false);
  chosen = { id: "fire-bolt" };
  const event = rightClickOn(tileNode("dagger"));
  assert.equal(chosen, null);
  assert.equal(event.prevented, true);
  assert.equal(menu.isOpen(), false);
  rc.board({ found: { kind: "figure", id: "nib" }, x: 500, y: 300 }); // the next one opens the menu
  assert.equal(menu.isOpen(), true);
});

test("a thing of the inventory keeps its own menu: the game's is not opened over it", () => {
  const item = el("div", "inv-it usable");
  const event = rightClickOn(item);
  assert.equal(event.prevented, true);
  assert.deepEqual(built, []);
});

test("Esc closes the open menu and nothing else hears it", () => {
  rightClickOn(tileNode("dagger"));
  const esc = keyEvent("Escape");
  keys.fire("keydown", esc);
  assert.equal(menu.isOpen(), false);
  assert.equal(esc.stopped, true);
  assert.equal(esc.prevented, true);
});

test("Esc lets go of a chosen entry before the game menu can open; with nothing chosen it passes on", () => {
  chosen = { id: "fire-bolt" };
  const esc = keyEvent("Escape");
  keys.fire("keydown", esc);
  assert.equal(chosen, null);
  assert.equal(esc.stopped, true);
  const again = keyEvent("Escape");
  keys.fire("keydown", again);
  assert.equal(again.stopped, false); // the game menu's own Esc
});

test("Esc is another's while a window, the game menu or a question is open, or while typing; other keys pass", () => {
  chosen = { id: "fire-bolt" };
  blocked = true;
  const esc = keyEvent("Escape");
  keys.fire("keydown", esc);
  assert.equal(esc.stopped, false);
  assert.deepEqual(chosen, { id: "fire-bolt" });
  blocked = false;
  const typing = keyEvent("Escape", { target: el("textarea") });
  keys.fire("keydown", typing);
  assert.equal(typing.stopped, false);
  const other = keyEvent("c");
  keys.fire("keydown", other);
  assert.equal(other.stopped, false);
  assert.deepEqual(chosen, { id: "fire-bolt" });
});

test("a new snapshot repaints the open menu; one that removes the thing closes it", () => {
  rc.board({ found: { kind: "figure", id: "nib" }, x: 500, y: 300 });
  rc.refresh();
  assert.equal(menu.state.updates.length, 1);
  assert.equal(menu.isOpen(), true);
  rc.board({ found: { kind: "gone" }, x: 1, y: 1 });
  assert.equal(menu.isOpen(), false);
  rc.refresh(); // nothing is open: nothing is built
  assert.equal(menu.state.updates.length, 1);
});

test("a menu closed by a press elsewhere is not opened again by the next snapshot", () => {
  rc.board({ found: { kind: "figure", id: "nib" }, x: 500, y: 300 });
  menu.close();
  const before = built.length;
  rc.refresh();
  assert.equal(built.length, before);
  assert.equal(menu.isOpen(), false);
});
