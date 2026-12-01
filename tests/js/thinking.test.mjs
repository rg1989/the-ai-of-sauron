// The DM's typing bubble (web/js/ui/thinking.js): while the floor is the DM's, the bubble shows the name of whoever it
// answers (else "The DM") and the board puts typing dots on that figure's plate; anything else hides both.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";

import { installDom, el } from "./fake-dom.mjs";
import { makeThinking } from "../../web/js/ui/thinking.js";

let marked;

beforeEach(() => {
  installDom();
  marked = [];
});

function setup() {
  const bubble = el("div");
  const who = el("span", "who");
  bubble.append(who);
  const thinking = makeThinking({ bubble, board: { thinking: (id) => marked.push(id) } });
  return { bubble, who, thinking };
}

const figures = [{ id: "dorka", name: "Dorka" }];
const play = (floor) => ({ phase: "play", figures, floor });

test("the DM answering someone: the bubble names them and their plate types", () => {
  const { bubble, who, thinking } = setup();
  thinking.render(play({ open: false, busy: "dm", who: "dorka" }));
  assert.equal(bubble.hidden, false);
  assert.equal(who.textContent, "Dorka");
  assert.deepEqual(marked, ["dorka"]);
});

test("the DM answering nobody in particular: the bubble says The DM, no plate types", () => {
  const { bubble, who, thinking } = setup();
  thinking.render(play({ open: false, busy: "dm", who: null }));
  assert.equal(bubble.hidden, false);
  assert.equal(who.textContent, "The DM");
  assert.deepEqual(marked, [null]);
});

test("an open floor, a creature's turn or the menu hide it", () => {
  const { bubble, thinking } = setup();
  for (const state of [
    play({ open: true, busy: null }),
    play({ open: false, busy: "turn" }),
    { phase: "menu" },
  ]) {
    thinking.render(state);
    assert.equal(bubble.hidden, true);
  }
  assert.deepEqual(marked, [null, null, null]);
});
