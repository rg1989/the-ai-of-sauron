// The quest list in the story drawer (web/js/ui/quest-list.js), as the old game's quest book showed it: the open
// quests with their name and summary, the done ones marked done below them; a quest the party does not know (a
// hidden one the server does not send, or any other state) is never shown. The same quests keep the same nodes.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { questRows, makeQuestList } from "../../web/js/ui/quest-list.js";

const QUESTS = [
  { id: "who-rose", name: "Who rose?", summary: "Three graves stand open.", state: "done" },
  {
    id: "tools",
    name: "The hunter's tools",
    summary: "Find the stake, the water and the mirror.",
    state: "open",
  },
  { id: "bargain", name: "The bargain", summary: "Nobody speaks of it.", state: "hidden" },
  { id: "crypt", name: "The Varga crypt", summary: "Under the churchyard.", state: "open" },
];

beforeEach(() => installDom());

test("the open quests come first in the act's order, then the done ones; nothing else is shown", () => {
  assert.deepEqual(questRows({ quests: QUESTS }), [
    {
      id: "tools",
      name: "The hunter's tools",
      summary: "Find the stake, the water and the mirror.",
      done: false,
    },
    { id: "crypt", name: "The Varga crypt", summary: "Under the churchyard.", done: false },
    { id: "who-rose", name: "Who rose?", summary: "Three graves stand open.", done: true },
  ]);
});

test("a state with no quests, or none at all, has no rows", () => {
  assert.deepEqual(questRows(null), []);
  assert.deepEqual(questRows({}), []);
  assert.deepEqual(questRows({ quests: [] }), []);
});

test("a quest without a summary or a name still reads", () => {
  assert.deepEqual(questRows({ quests: [{ id: "q", state: "open" }] }), [
    { id: "q", name: "q", summary: "", done: false },
  ]);
});

function notices(root) {
  return root.all().filter((node) => node.classList.contains("quest"));
}

test("the list shows one notice a quest, a done one stamped done", () => {
  const root = el();
  makeQuestList(root).render({ quests: QUESTS });
  const shown = notices(root);
  assert.equal(shown.length, 3);
  assert.equal(shown[0].textContent.includes("The hunter's tools"), true);
  assert.equal(shown[0].textContent.includes("Find the stake"), true);
  assert.equal(shown[2].classList.contains("done"), true);
  assert.equal(shown[2].textContent.includes("Done"), true);
  assert.equal(shown[0].classList.contains("done"), false);
  assert.equal(root.textContent.includes("The bargain"), false);
});

test("with no quest known the list says nothing is pinned up yet", () => {
  const root = el();
  makeQuestList(root).render({ quests: [] });
  assert.equal(notices(root).length, 0);
  assert.equal(root.textContent.includes("Nothing pinned up yet."), true);
});

test("the same quests keep the same nodes; a quest done is shown anew", () => {
  const root = el();
  const list = makeQuestList(root);
  list.render({ quests: QUESTS });
  const first = notices(root)[0];
  list.render({ quests: QUESTS.map((q) => ({ ...q })) });
  assert.equal(notices(root)[0], first);
  list.render({ quests: QUESTS.map((q) => (q.id === "tools" ? { ...q, state: "done" } : q)) });
  assert.equal(notices(root).filter((n) => n.classList.contains("done")).length, 2);
});
