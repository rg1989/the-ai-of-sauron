// The host's menu screens on the page (web/js/ui/menus.js, docs/SPEC.md 5b): the title with its entries, arrows,
// Enter and Esc; "Choose your story" with a card a campaign from the snapshot; what New Adventure and Multiplayer
// send; the name question; a new game over a game in play starts at once; the guest's waiting line; Settings opens the
// settings panel's Sound tab; the tab follows a new game started elsewhere.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom } from "./fake-dom.mjs";
import { makeMenus } from "../../web/js/ui/menus.js";
import {
  state,
  made,
  entries,
  labels,
  tick,
  playButton,
  nodes,
  posted,
  asked,
  opened,
  refreshed,
  toasts,
} from "./menus-setup.mjs";

beforeEach(() => installDom());

test("the title without a game: New Adventure, Load Game, Multiplayer, Settings; the first is chosen", () => {
  const { menus } = made();
  assert.equal(menus.view(), "title");
  assert.deepEqual(labels(), ["New Adventure", "Load Game", "Multiplayer", "Settings"]);
  assert.equal(entries()[0].querySelector("small").textContent, "Choose a story");
  assert.ok(entries()[0].classList.contains("on"));
  assert.equal(nodes.title.hidden, false);
  assert.equal(nodes.stories.hidden, true);
});

test("with a game in play Continue is first, and it takes the tab into the game", () => {
  const { menus, kept } = made({ current: state("play") });
  assert.deepEqual(labels(), ["Continue", "New Adventure", "Load Game", "Multiplayer", "Settings"]);
  entries()[0].click();
  assert.equal(kept.on, true);
  assert.equal(menus.view(), "play");
  assert.ok(refreshed > 0);
});

test("Down and Up move the mark, Enter chooses the marked entry", () => {
  const { menus } = made();
  menus.act("down");
  menus.act("down");
  menus.act("down");
  assert.ok(entries()[3].classList.contains("on"));
  menus.act("down");
  assert.ok(entries()[0].classList.contains("on"), "Down past the last comes round to the first");
  menus.act("up");
  menus.act("enter");
  assert.deepEqual(opened, ["sound"], "Settings opens the settings panel on its Sound tab");
});

test("New Adventure shows the stories, a card a campaign from the snapshot", () => {
  const { menus } = made();
  entries()[0].click();
  assert.equal(menus.view(), "stories");
  assert.equal(nodes.stories.hidden, false);
  assert.equal(nodes.title.hidden, true);
  const cards = nodes.storyCards.querySelectorAll(".story-card");
  assert.equal(cards.length, 1);
  assert.match(cards[0].textContent, /The Runaway Bestiary/);
  assert.match(cards[0].textContent, /Bright storybook comedy/);
  assert.match(cards[0].textContent, /Every page blew out/);
  assert.match(cards[0].querySelector(".cover").style.backgroundImage, /great-sneeze\.jpg/);
  assert.equal(playButton().textContent, "Play this story");
  assert.equal(nodes.storiesKicker.textContent, "New Adventure");
});

test("Play this story after New Adventure sends a solo game and enters the tab", async () => {
  const { kept, show } = made();
  entries()[0].click();
  playButton().click();
  await tick();
  assert.deepEqual(posted, [["new", { campaign: "runaway-bestiary", mode: "solo" }]]);
  assert.deepEqual(asked, [], "no game in play: nothing to ask");
  show(state("lobby", { game: "g-2" }));
  assert.equal(kept.on, true);
});

test("Multiplayer with a name goes straight to the stories and sends a multiplayer game", async () => {
  const { menus } = made();
  entries()[2].click();
  assert.equal(menus.view(), "stories");
  assert.equal(nodes.storiesKicker.textContent, "Multiplayer");
  playButton().click();
  await tick();
  assert.deepEqual(posted, [["new", { campaign: "runaway-bestiary", mode: "multiplayer" }]]);
});

test("Multiplayer without a name asks it first, sends it, then shows the stories", async () => {
  const { menus } = made({ name: "" });
  entries()[2].click();
  assert.equal(menus.view(), "name");
  assert.equal(nodes.name.hidden, false);
  nodes.nameInput.value = "  ";
  nodes.nameForm.dispatch("submit");
  await tick();
  assert.deepEqual(posted, [], "an empty name is not sent");
  assert.match(nodes.nameNote.textContent, /name/);
  nodes.nameInput.value = " Nina ";
  nodes.nameForm.dispatch("submit");
  await tick();
  assert.deepEqual(posted, [["name", { name: "Nina" }]]);
  assert.equal(menus.view(), "stories");
  playButton().click();
  await tick();
  assert.deepEqual(posted[1], ["new", { campaign: "runaway-bestiary", mode: "multiplayer" }]);
});

// Owner, 2026-11-22: "Play this story should play this story": no question, even over a game in play (it is kept
// as a save: game/table/choosing.py keep_old).
test("a new story over a game in play starts at once, asking nothing", async () => {
  made({ current: state("play"), answer: false });
  entries()[1].click();
  playButton().click();
  await tick();
  assert.deepEqual(asked, []);
  assert.deepEqual(posted, [["new", { campaign: "runaway-bestiary", mode: "solo" }]]);
});

test("a refused new game says why and the tab does not enter", async () => {
  const { menus } = made();
  const refusing = makeMenus({
    nodes,
    me: { id: "host", name: "Roman" },
    latest: () => state("menu"),
    post: async () => ({ ok: false, error: "Only the host can do that." }),
    ask: async () => true,
    toast: (text) => toasts.push(text),
    settings: { open: () => {}, isOpen: () => false },
    entered: { get: () => false, set: () => assert.fail("entered") },
    refresh: () => {},
  });
  refusing.latest(state("menu"), null);
  entries()[0].click();
  playButton().click();
  await tick();
  assert.deepEqual(toasts, ["Only the host can do that."]);
  assert.equal(menus.view(), "title");
});

test("Back and Esc go back one screen", () => {
  const { menus } = made();
  entries()[0].click();
  nodes.storiesBack.click();
  assert.equal(menus.view(), "title");
  entries()[0].click();
  menus.act("back");
  assert.equal(menus.view(), "title");
});

test("a guest never sees the title: the waiting line names the host", () => {
  const { menus } = made({ meId: "c-1" });
  assert.equal(menus.view(), "waiting");
  assert.equal(nodes.waiting.hidden, false);
  assert.equal(nodes.title.hidden, true);
  assert.equal(nodes.waitingLine.textContent, "Roman is choosing a story.");
  nodes.waitingSettings.click();
  assert.deepEqual(opened, ["sound"]);
});

test("the host's tab follows a new game started elsewhere, and the menu phase takes it to the title", () => {
  const { menus, show, kept } = made();
  entries()[0].click();
  show(state("lobby", { v: 2 }));
  assert.equal(kept.on, true);
  assert.equal(menus.view(), "lobby");
  show(state("menu", { v: 3 }));
  assert.equal(kept.on, false);
  assert.equal(menus.view(), "title", "Back from the lobby lands on the title, not the stories");
});

test("the same game in a new snapshot does not enter a tab that went to the main menu", () => {
  const { menus, show, kept } = made({ current: state("play") });
  show(state("play", { v: 2 }));
  assert.equal(kept.on, false);
  assert.equal(menus.view(), "title");
});

test("the main menu from the game menu takes the tab to the title; the game stays", () => {
  const { menus, kept } = made({ current: state("play") });
  kept.on = true;
  assert.equal(menus.view(), "play");
  menus.toTitle();
  assert.equal(kept.on, false);
  assert.equal(menus.view(), "title");
  assert.deepEqual(posted, []);
});
