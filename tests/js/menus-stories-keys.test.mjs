// "Choose your story" by keyboard, and the question over a game in play kept clear of the button it came from (menu
// critic, 2026-11-15: Enter did nothing on the stories and Tab was swallowed there, so a keyboard player could not
// pick the story; the Stay/Go box stood on top of "Play this story").
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makeMenus } from "../../web/js/ui/menus.js";
import { menuKey } from "../../web/js/ui/views.js";

const CAMPAIGN = { id: "runaway-bestiary", name: "The Runaway Bestiary", tone: "", overview: "" };

const state = (phase) => ({
  v: 1,
  phase,
  host: "host",
  game: phase === "menu" ? null : "g-1",
  campaign: phase === "menu" ? null : { id: CAMPAIGN.id, name: CAMPAIGN.name },
  campaigns: [CAMPAIGN],
  players: [{ id: "host", name: "Roman", host: true, online: true }],
});

function nodeSet() {
  const names = [
    "root",
    "title",
    "titleMenu",
    "stories",
    "storiesBack",
    "storiesKicker",
    "storyCards",
    "saves",
    "savesBack",
    "savesList",
  ];
  names.push("name", "nameBack", "nameForm", "nameInput", "nameNote", "waiting", "waitingLine");
  names.push("waitingSettings");
  return Object.fromEntries(names.map((n) => [n, el(n === "nameInput" ? "input" : "div")]));
}

function made(current = state("menu")) {
  const nodes = nodeSet();
  const posted = [];
  const asked = [];
  const kept = { on: false };
  const menus = makeMenus({
    nodes,
    me: { id: "host", name: "Roman" },
    latest: () => current,
    post: async (route, body) => {
      posted.push([route, body]);
      return { ok: true };
    },
    ask: async (text, at) => {
      asked.push(at);
      return false;
    },
    toast: () => {},
    settings: { open() {}, isOpen: () => false },
    entered: { get: () => kept.on, set: (on) => (kept.on = on) },
    refresh: () => {},
  });
  menus.latest(current, null);
  return { nodes, menus, posted, asked };
}

const tick = () => new Promise((resolve) => setTimeout(resolve, 0));
const ctx = (view) => ({ view, typing: false, menuOpen: false, settingsOpen: false, confirmOpen: false });

beforeEach(() => installDom());

test("on the stories Enter chooses, the arrows and Tab move, and other keys go nowhere", () => {
  assert.equal(menuKey("Enter", ctx("stories")), "enter");
  assert.equal(menuKey("ArrowDown", ctx("stories")), "down");
  assert.equal(menuKey("ArrowUp", ctx("stories")), "up");
  assert.equal(menuKey("Tab", ctx("stories")), "down");
  assert.equal(menuKey("Tab", { ...ctx("stories"), shift: true }), "up");
  assert.equal(menuKey("w", ctx("stories")), "swallow");
  assert.equal(menuKey("Escape", ctx("stories")), "back");
});

test("New Adventure, then Enter plays the first story", async () => {
  const { menus, posted } = made();
  menus.act("enter");
  assert.equal(menus.view(), "stories");
  menus.act("enter");
  await tick();
  assert.deepEqual(posted, [["new", { campaign: "runaway-bestiary", mode: "solo" }]]);
});

test("on the stories Down reaches Back, and Enter there goes back to the title", () => {
  const { nodes, menus, posted } = made();
  menus.act("enter");
  const play = nodes.storyCards.querySelector("button");
  assert.ok(play.classList.contains("on"), "the first story has the keyboard's ring");
  menus.act("down");
  assert.ok(nodes.storiesBack.classList.contains("on"));
  assert.equal(play.classList.contains("on"), false);
  menus.act("enter");
  assert.equal(menus.view(), "title");
  assert.deepEqual(posted, []);
});
