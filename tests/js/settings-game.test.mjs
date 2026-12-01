// Settings > Game (web/js/ui/settings/game.js, docs/notes/loose-ends.md pieces 4b and 4c, docs/notes/dm-style.md):
// its lead line says what the settings on it are (the difficulty, and in a game the DM's style, a mature act's scenes
// in it) and when each holds; every player has the tab, and a guest reads the difficulty as a line ("Difficulty:
// Easy") and the DM's sliders locked, not the host's buttons.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";

import { installDom } from "./fake-dom.mjs";
import { LEVELS, fakeStorage, flush, panel, paneOn, tabsShown, useStorage } from "./settings-fakes.mjs";

const HEATS = [
  { id: "veiled", name: "Veiled", about: "A scene of sex is one line, then it cuts away." },
  { id: "explicit", name: "Explicit", about: "A scene of sex is played openly, in plain words." },
];
const mature = { rating: "mature", heat: "explicit", heats: HEATS, agreed: [], bonds: {}, interlude: null };
const plain = { phase: "play", host: "host", difficulty: { level: "easy", levels: LEVELS } };
const steps = ["None", "Flirting", "Romance", "Veiled", "Explicit"];
const style = { sliders: [{ id: "adult", name: "Adult content", level: 4, top: 4, steps }] };
const adult = { ...plain, mature, style };

beforeEach(() => {
  installDom();
  useStorage(fakeStorage());
});

const leadOf = (root) => paneOn(root).querySelector(".set-lead").textContent;

test("the lead line of a plain act names the difficulty and when a change holds", () => {
  const { root, settings } = panel();
  settings.open("game");
  settings.render(plain);
  assert.match(leadOf(root), /difficulty/i);
  assert.match(leadOf(root), /next roll/);
  assert.doesNotMatch(leadOf(root), /scenes/i);
});

test("the lead line of a game names the difficulty and the DM's style and when each holds", () => {
  const { root, settings } = panel();
  settings.open("game");
  settings.render(adult);
  const said = leadOf(root);
  assert.match(said, /two settings/i);
  assert.match(said, /difficulty/i);
  assert.match(said, /next roll/);
  assert.match(said, /DM's style/);
  assert.match(said, /intimate scenes/);
  assert.match(said, /next answer/);
});

test("a guest has the Game tab, reads the difficulty and sees the DM's sliders locked, with no buttons", async () => {
  const { root, settings, server } = panel({ host: false });
  settings.open("game");
  await flush();
  settings.render(adult);
  assert.deepEqual(tabsShown(root), ["Sound", "Game", "Keys"]);
  const pane = paneOn(root);
  assert.ok(pane.classList.contains("pane-game"));
  const lines = pane.querySelectorAll(".line").map((node) => node.textContent);
  assert.deepEqual(lines, ["Difficulty: Easy"]);
  const ranges = pane.all().filter((node) => node.tagName === "INPUT");
  assert.equal(ranges.length, 1);
  assert.ok(ranges[0].disabled);
  assert.equal(pane.querySelectorAll("button").length, 0);
  assert.deepEqual(server.gets, [], "the tab reads the snapshot, never the server's settings");
});
