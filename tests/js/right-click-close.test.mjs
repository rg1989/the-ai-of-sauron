// When the open right-click menu goes by itself (web/js/play/right-click.js, review finding 8): the play screen is
// no longer shown (a guest's waiting screen, the title), a hero window opens over it (C, I, K, a party card), the
// party went to another zone (a ground menu's square is of the old zone).
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { fakeStorage, fakeTarget, keyEvent, useStorage } from "./settings-fakes.mjs";
import { wireRightClick } from "../../web/js/play/right-click.js";
import { makeHeroWindows } from "../../web/js/ui/heroes/hero-window.js";
import { ME, heroState } from "../../web/dev/fixtures/heroes.js";

let menu;
let active;
let zone;
let rc;

function fakeMenu() {
  let open = false;
  return {
    open: (shown) => (open = Boolean(shown)),
    update: (shown) => (open = open && Boolean(shown)),
    close: () => (open = false),
    isOpen: () => open,
  };
}

beforeEach(() => {
  installDom();
  menu = fakeMenu();
  active = true;
  zone = "thimblewick";
  rc = wireRightClick({
    doc: fakeTarget(),
    target: fakeTarget(),
    canvas: el("canvas"),
    menu,
    build: () => ({ head: "", rows: [{ label: "Walk here", icon: "walking-boot", do: {} }] }),
    chosen: () => null,
    letGo: () => {},
    panelHero: () => "roman",
    active: () => active,
    zone: () => zone,
  });
  rc.board({ found: { kind: "ground", cell: [5, 6], walkable: true }, x: 10, y: 10 });
});

test("a snapshot that takes the play screen away closes the open menu", () => {
  assert.equal(menu.isOpen(), true);
  active = false; // a guest's waiting screen, the title over the game
  rc.refresh();
  assert.equal(menu.isOpen(), false);
});

test("a snapshot in another zone closes the open menu: its square was of the old zone", () => {
  rc.refresh();
  assert.equal(menu.isOpen(), true);
  zone = "underburrow";
  rc.refresh();
  assert.equal(menu.isOpen(), false);
});

test("a hero window that opens tells its opener: the right click's menu closes under it", () => {
  useStorage(fakeStorage());
  const keys = fakeTarget();
  let opened = 0;
  const windows = makeHeroWindows({
    root: el(),
    latest: () => heroState(),
    meId: () => ME,
    post: async () => ({ ok: true }),
    toast: () => {},
    portraitOf: (id) => `/art/portraits/${id}.jpg`,
    canOpen: () => true,
    heroForKeys: () => "roman",
    target: keys,
    onOpen: () => opened++,
  });
  keys.fire("keydown", keyEvent("c"));
  assert.equal(windows.isOpen(), true);
  assert.equal(opened, 1);
  windows.open("roman", "inventory");
  assert.equal(opened, 2);
});
