// Which screen a page shows (docs/SPEC.md 5b): the host sees the title in a fresh tab and stays in a lobby or a game
// once the tab entered it; a guest never sees the title and reads that the host is choosing a story. The title's
// entries, the game menu's entries and the keys of the menu screens are pure rules here (web/js/ui/views.js).
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  viewOf,
  titleEntries,
  gameMenuEntries,
  menuKey,
  makeEntered,
  enteredFromUrl,
} from "../../web/js/ui/views.js";

const state = (phase, extra = {}) => ({
  phase,
  host: "host",
  game: "g-1",
  campaign: phase === "menu" ? null : { id: "runaway-bestiary", name: "The Runaway Bestiary" },
  ...extra,
});

test("the host sees his own menu screen in a fresh tab in every phase", () => {
  for (const phase of ["menu", "lobby", "play"]) {
    assert.equal(viewOf(state(phase), { meId: "host", entered: false, local: "title" }), "title");
    assert.equal(viewOf(state(phase), { meId: "host", entered: false, local: "stories" }), "stories");
  }
});

test("a host tab that entered stays in the lobby or the game; in the menu phase it has the title", () => {
  const entered = { meId: "host", entered: true, local: "title" };
  assert.equal(viewOf(state("lobby"), entered), "lobby");
  assert.equal(viewOf(state("play"), entered), "play");
  assert.equal(viewOf(state("menu"), entered), "title");
});

test("a guest never sees the title: waiting in the menu phase, else the phase", () => {
  for (const entered of [true, false]) {
    const guest = { meId: "c-1", entered, local: "title" };
    assert.equal(viewOf(state("menu"), guest), "waiting");
    assert.equal(viewOf(state("lobby"), guest), "lobby");
    assert.equal(viewOf(state("play"), guest), "play");
  }
});

test("no state yet is the boot screen", () => {
  assert.equal(viewOf(null, { meId: "host", entered: false, local: "title" }), "boot");
});

test("the title without a game: New Adventure, Load Game, Multiplayer, Settings, each with its sub line", () => {
  const entries = titleEntries(state("menu"));
  assert.deepEqual(
    entries.map((e) => e.id),
    ["new", "load", "multi", "settings"],
  );
  assert.deepEqual(
    entries.map((e) => e.label),
    ["New Adventure", "Load Game", "Multiplayer", "Settings"],
  );
  assert.equal(entries[0].sub, "Choose a story");
  assert.equal(entries[1].sub, "Your saved games, by character");
  assert.equal(entries[2].sub, "Friends join from their own computer");
  assert.ok(entries.every((e) => e.sub));
});

test("with a game in play Continue is first and names the story", () => {
  const entries = titleEntries(state("play"));
  assert.equal(entries[0].id, "continue");
  assert.equal(entries[0].label, "Continue");
  assert.match(entries[0].sub, /The Runaway Bestiary/);
  assert.equal(entries.length, 5);
});

test("a lobby can be continued too: the party is still gathering", () => {
  const entries = titleEntries(state("lobby"));
  assert.equal(entries[0].id, "continue");
  assert.match(entries[0].sub, /party/);
});

test("the host's game menu in play: Save game and Load game after Resume (owner, 2026-11-22)", () => {
  const ids = gameMenuEntries({ host: true, muted: false, play: true }).map((e) => e.id);
  assert.deepEqual(ids.slice(0, 3), ["resume", "save", "load"]);
  assert.ok(!gameMenuEntries({ host: false, muted: false, play: true }).some((e) => e.id === "save"));
});

test("the game menu: Resume, Settings, Key bindings, Sound, and Leave game for the host only", () => {
  const host = gameMenuEntries({ host: true, muted: false });
  assert.deepEqual(
    host.map((e) => e.id),
    ["resume", "load", "settings", "keys", "sound", "main"],
  );
  assert.deepEqual(
    host.map((e) => e.label),
    ["Resume", "Load game", "Settings", "Key bindings", "Sound: on", "Leave game"],
  );
  assert.equal(host[5].sub, "To the main menu. Your game is saved.");
  const guest = gameMenuEntries({ host: false, muted: true });
  assert.deepEqual(
    guest.map((e) => e.id),
    ["resume", "settings", "keys", "sound"],
  );
  assert.equal(guest[3].label, "Sound: off");
});

const ctx = (extra = {}) => ({
  view: "title",
  typing: false,
  menuOpen: false,
  settingsOpen: false,
  confirmOpen: false,
  drawerOpen: false,
  ...extra,
});

test("the title walks with the arrows and chooses with Enter; Esc does nothing there", () => {
  assert.equal(menuKey("ArrowDown", ctx()), "down");
  assert.equal(menuKey("ArrowUp", ctx()), "up");
  assert.equal(menuKey("Enter", ctx()), "enter");
  assert.equal(menuKey("Escape", ctx()), "swallow");
  assert.equal(menuKey("w", ctx()), "swallow");
});

test("Esc goes back one screen from the stories and the name question, even while typing the name", () => {
  assert.equal(menuKey("Escape", ctx({ view: "stories" })), "back");
  assert.equal(menuKey("Escape", ctx({ view: "name", typing: true })), "back");
  assert.equal(menuKey("Enter", ctx({ view: "name", typing: true })), null);
});

test("Esc opens the game menu in a lobby, in play and on the guest's waiting screen", () => {
  assert.equal(menuKey("Escape", ctx({ view: "lobby" })), "menu");
  assert.equal(menuKey("Escape", ctx({ view: "play" })), "menu");
  assert.equal(menuKey("Escape", ctx({ view: "waiting" })), "menu");
  assert.equal(menuKey("w", ctx({ view: "play" })), null);
});

test("Esc closes the story drawer first, and never opens the menu while typing", () => {
  assert.equal(menuKey("Escape", ctx({ view: "play", drawerOpen: true })), "drawer");
  assert.equal(menuKey("Escape", ctx({ view: "play", typing: true })), null);
});

test("the open game menu hears every key: arrows, Enter, Esc closes, the rest goes nowhere", () => {
  const open = ctx({ view: "play", menuOpen: true });
  assert.equal(menuKey("Escape", open), "close");
  assert.equal(menuKey("ArrowDown", open), "down");
  assert.equal(menuKey("Enter", open), "enter");
  assert.equal(menuKey("w", open), "swallow");
});

test("an open settings panel or question takes every key itself", () => {
  assert.equal(menuKey("Escape", ctx({ view: "play", settingsOpen: true })), null);
  assert.equal(menuKey("ArrowDown", ctx({ settingsOpen: true })), null);
  assert.equal(menuKey("Escape", ctx({ view: "play", confirmOpen: true })), null);
});

test("the entered mark lives in the tab's sessionStorage and survives a store that throws", () => {
  const kept = new Map();
  const store = { getItem: (k) => kept.get(k) ?? null, setItem: (k, v) => kept.set(k, v) };
  const entered = makeEntered(store);
  assert.equal(entered.get(), false);
  entered.set(true);
  assert.equal(makeEntered(store).get(), true);
  entered.set(false);
  assert.equal(makeEntered(store).get(), false);
  const broken = {
    getItem() {
      throw new Error("no");
    },
    setItem() {
      throw new Error("no");
    },
  };
  const loose = makeEntered(broken);
  loose.set(true);
  assert.equal(loose.get(), true);
  assert.equal(makeEntered(null).get(), false);
});

test("a scripted screen may enter at once with ?enter=1", () => {
  assert.equal(enteredFromUrl("?mute=1&enter=1"), true);
  assert.equal(enteredFromUrl("?mute=1"), false);
  assert.equal(enteredFromUrl(""), false);
});

// Owner, 2026-11-22: after a restart the game that was in play is the newest save; Continue loads it.
test("in the menu, Continue loads the newest save and names it", () => {
  const last = { id: "s1", name: "The Invitation - Karnholt - 2026-11-22 14:05:00" };
  const entries = titleEntries({ ...state("menu"), last_save: last });
  assert.equal(entries[0].id, "continue-save");
  assert.equal(entries[0].label, "Continue");
  assert.equal(entries[0].sub, last.name);
  assert.equal(titleEntries(state("menu"))[0].id, "new", "no save: no Continue");
});
