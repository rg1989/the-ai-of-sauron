// The story drawer's button glows quietly when a new quest is pinned, as the old game's quest book did (archive
// web/css/play/quests.css `#questsBtn.fresh`, web/js/play/quests.js), until the drawer is opened
// (web/js/ui/quest-fresh.js, docs/notes/loose-ends.md piece 4h). The quests a page loads with, a quest that is
// done, or the same quests again bring no glow; a new game starts again.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makeQuestFresh } from "../../web/js/ui/quest-fresh.js";

const state = (quests, game = "g-1") => ({
  game,
  quests: quests.map(([id, done]) => ({ id, name: id, state: done ? "done" : "open" })),
});

let button;
let fresh;
beforeEach(() => {
  installDom();
  button = el("button");
  fresh = makeQuestFresh(button);
});

test("the quests a page loads with bring no glow", () => {
  fresh.render(state([["tools"], ["church"]]));
  assert.equal(button.classList.contains("fresh"), false);
});

test("a quest newly pinned makes the button glow until the drawer is opened", () => {
  fresh.render(state([["tools"]]));
  fresh.render(state([["tools"], ["crypt"]]));
  assert.equal(button.classList.contains("fresh"), true);
  fresh.render(state([["tools"], ["crypt"]])); // the same quests again: still glowing, not again
  assert.equal(button.classList.contains("fresh"), true);
  fresh.seen();
  assert.equal(button.classList.contains("fresh"), false);
  fresh.render(state([["tools"], ["crypt"]]));
  assert.equal(button.classList.contains("fresh"), false);
});

test("a quest that is done is no new quest", () => {
  fresh.render(state([["tools"]]));
  fresh.render(state([["tools", true]]));
  assert.equal(button.classList.contains("fresh"), false);
});

test("the first quests of a game that begins after the lobby glow; a new game starts again", () => {
  fresh.render(state([]));
  fresh.render(state([["tools"]]));
  assert.equal(button.classList.contains("fresh"), true);
  fresh.seen();
  fresh.render(state([], "g-2"));
  fresh.render(state([["tools"]], "g-2"));
  assert.equal(button.classList.contains("fresh"), true);
});

test("no state changes nothing; a state without quests knows none", () => {
  fresh.render(null);
  fresh.render({ game: "g-1" });
  fresh.render(state([["tools"]]));
  assert.equal(button.classList.contains("fresh"), true);
});
