// The settings panel (web/js/ui/settings/index.js, docs/SPEC.md 5b "Settings"): one panel with tabs; the host sees
// Sound, Game, DM, Voices, Usage and Keys, a guest Sound, Game (the table's levels, read only) and Keys; open(tab), close(), the Close button and Esc;
// nothing on it reads "null" or "undefined".
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";

import { installDom } from "./fake-dom.mjs";
import {
  buttonNamed,
  fakeStorage,
  flush,
  keyEvent,
  panel,
  paneOn,
  snapshot,
  tabsShown,
  useStorage,
} from "./settings-fakes.mjs";

beforeEach(() => {
  installDom();
  useStorage(fakeStorage());
});

test("the host sees six tabs; open shows the panel on the tab asked for", async () => {
  const { root, settings } = panel();
  assert.equal(settings.isOpen(), false);
  settings.open("dm");
  await flush();
  assert.equal(root.hidden, false);
  assert.equal(settings.isOpen(), true);
  assert.deepEqual(tabsShown(root), ["Sound", "Game", "DM", "Voices", "Usage", "Keys"]);
  assert.ok(paneOn(root).classList.contains("pane-dm"));
});

test("a guest sees Sound, Game and Keys only, and a host tab asked for opens on Sound", async () => {
  const { root, settings, server } = panel({ host: false });
  settings.open("dm");
  await flush();
  assert.deepEqual(tabsShown(root), ["Sound", "Game", "Keys"]);
  assert.ok(paneOn(root).classList.contains("pane-sound"));
  assert.deepEqual(server.gets, [], "a guest never asks for the server's settings");
  settings.open("keys");
  assert.ok(paneOn(root).classList.contains("pane-keys"));
});

test("open with no tab opens Sound; a tab button switches tabs", () => {
  const { root, settings } = panel();
  settings.open();
  assert.ok(paneOn(root).classList.contains("pane-sound"));
  buttonNamed(root, "Keys").click();
  assert.ok(paneOn(root).classList.contains("pane-keys"));
  const keysTab = root.querySelectorAll(".tab").find((b) => b.textContent === "Keys");
  assert.equal(keysTab.attributes["aria-selected"], "true");
});

test("close, the Close button and Esc hide the panel", () => {
  const { root, settings, target } = panel();
  settings.open("sound");
  settings.close();
  assert.equal(root.hidden, true);
  settings.open("sound");
  buttonNamed(root, "Close").click();
  assert.equal(settings.isOpen(), false);
  settings.open("sound");
  const esc = target.fire("keydown", keyEvent("Escape"));
  assert.equal(settings.isOpen(), false);
  assert.equal(esc.stopped, true, "the menu behind does not also go back");
});

test("Esc with the panel shut is left to the page", () => {
  const { target } = panel();
  const esc = target.fire("keydown", keyEvent("Escape"));
  assert.equal(esc.stopped, false);
  assert.equal(esc.prevented, false);
});

test("a host who becomes a guest is moved off the host's tabs", async () => {
  const { root, settings, setHost } = panel();
  settings.open("voices");
  await flush();
  setHost(false);
  settings.render(snapshot);
  assert.deepEqual(tabsShown(root), ["Sound", "Game", "Keys"]);
  assert.ok(paneOn(root).classList.contains("pane-sound"));
});

test("no tab shows null or undefined", async () => {
  const { root, settings } = panel();
  for (const tab of ["sound", "game", "dm", "voices", "keys"]) {
    settings.open(tab);
    await flush();
    settings.render(snapshot);
    const text = paneOn(root).textContent;
    assert.ok(!/null|undefined|NaN/.test(text), `${tab}: ${text}`);
  }
});

test("the Game tab holds the difficulty for the host", async () => {
  const { root, settings, server } = panel();
  settings.open("game");
  settings.render(snapshot);
  const easy = buttonNamed(paneOn(root), "Easy");
  assert.ok(easy, "the level buttons are there");
  easy.click();
  await flush();
  assert.deepEqual(server.posts, [["difficulty", { level: "easy" }]]);
});

test("the Game tab says when there is no difficulty yet (no story chosen)", () => {
  const { root, settings } = panel();
  settings.open("game");
  settings.render({ phase: "menu", host: "host" });
  assert.match(paneOn(root).textContent, /story/i);
});

test("the panel tells every open and close (the play screen stays paused while it is open)", async () => {
  const told = [];
  const { root, target, settings } = panel({ onChange: (open) => told.push(open) });
  settings.open("sound");
  buttonNamed(root, "Close").click();
  settings.open("keys");
  target.fire("keydown", keyEvent("Escape"));
  await flush();
  assert.deepEqual(told, [true, false, true, false]);
});
