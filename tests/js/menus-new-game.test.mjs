// "Play this story" waits for the new game's snapshot (menus fix: when the POST answer came before the new state,
// the page repainted from the old snapshot: the old game's play screen, or the title, flashed before the lobby).
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makeMenus } from "../../web/js/ui/menus.js";

const CAMPAIGN = { id: "runaway-bestiary", name: "The Runaway Bestiary", tone: "", overview: "" };

const state = (phase, game) => ({
  v: 1,
  phase,
  host: "host",
  game,
  campaign: game ? { id: CAMPAIGN.id, name: CAMPAIGN.name } : null,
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

beforeEach(() => installDom());

const tick = () => new Promise((resolve) => setImmediate(resolve));

// beat: "after" the snapshot of the new game comes after the POST answer, "before" it comes first.
function made(current, beat) {
  const nodes = nodeSet();
  const latest = { now: current };
  const kept = { on: current.phase !== "menu" };
  const views = [];
  const next = state("lobby", "g-2");
  let menus = null;
  const show = (s) => {
    const before = latest.now;
    latest.now = s;
    menus.latest(s, before);
  };
  menus = makeMenus({
    nodes,
    me: { id: "host", name: "Roman" },
    latest: () => latest.now,
    post: async () => {
      if (beat === "before") show(next);
      return { ok: true };
    },
    ask: async () => true,
    toast: () => assert.fail("no refusal"),
    settings: { open() {}, isOpen: () => false },
    entered: { get: () => kept.on, set: (on) => (kept.on = on) },
    refresh: () => views.push(menus.view()),
  });
  menus.latest(current, null);
  return { nodes, menus, kept, views, show: () => show(next) };
}

async function playFirstStory(nodes) {
  nodes.titleMenu
    .querySelectorAll(".mm")
    .find((b) => b.dataset.entry === "new")
    .click();
  nodes.storyCards.querySelector(".story-card").querySelector("button").click();
  await tick();
}

test("over a game in play, an early answer does not show the old game before the new lobby", async () => {
  const { nodes, menus, kept, views, show } = made(state("play", "g-1"), "after");
  kept.on = false;
  await playFirstStory(nodes);
  assert.ok(!views.includes("play"), `views were ${views.join(", ")}`);
  assert.equal(menus.view(), "stories");
  show();
  assert.equal(kept.on, true);
  assert.equal(menus.view(), "lobby");
});

test("from the menu, an early answer keeps the story cards until the new lobby comes", async () => {
  const { nodes, menus, views, show } = made(state("menu", null), "after");
  await playFirstStory(nodes);
  assert.equal(views.at(-1), "stories");
  assert.equal(menus.view(), "stories");
  show();
  assert.equal(menus.view(), "lobby");
});

test("when the new game's snapshot comes first, the tab enters it", async () => {
  const { nodes, menus, kept } = made(state("menu", null), "before");
  await playFirstStory(nodes);
  assert.equal(kept.on, true);
  assert.equal(menus.view(), "lobby");
});
