// The initiative strip on screen: nothing outside a fight; in a fight the order with the current fighter marked.
// The action panel under it (ui/panel.js) has its own tests (tests/js/panel.test.mjs); here only that the turn
// bar hands its view to the panel.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makeTurnbar } from "../../web/js/ui/turnbar.js";
import { makeAttackChoice } from "../../web/js/ui/attacks.js";

const fightView = () => ({
  round: 1,
  strip: [
    { id: "roman", name: "Roman", side: "hero", current: true, mine: true, gone: false },
    { id: "gorp", name: "Gorp", side: "foe", current: false, mine: false, gone: true },
  ],
});

const panelView = () => ({
  mode: "turn",
  mine: true,
  active: true,
  round: 1,
  current: "roman",
  title: "Your turn: Roman",
  hero: { id: "roman", name: "Roman", portrait: "/p.jpg", hp: 9, max_hp: 9, ac: 12, marks: [] },
  economy: { action: "ready", bonus: "ready", moves: 6, speed: 6, slots: [] },
  attacks: [],
  slots: [],
  dash: null,
  endTurn: { seat: 1 },
});

let strip;
let bar;
let ended;
let turnbar;

beforeEach(() => {
  installDom();
  strip = el();
  bar = el();
  ended = [];
  turnbar = makeTurnbar({ strip, bar, onEndTurn: (seat) => ended.push(seat), choice: makeAttackChoice() });
});

test("outside a fight the strip is hidden; no panel view hides the panel", () => {
  turnbar.strip(null);
  turnbar.bar(null);
  assert.equal(strip.hidden, true);
  assert.equal(bar.hidden, true);
});

test("the reel shows the current face in the middle and the rest of the round after it; no round named", () => {
  turnbar.strip(fightView());
  const slots = strip.querySelectorAll(".slot");
  assert.deepEqual(
    slots.map((s) => s.attributes["aria-label"] || "-"),
    ["-", "-", "Roman", "Roman", "Roman"], // Gorp is gone: the next round's two are Roman again
  );
  assert.ok(slots[2].classList.contains("now"));
  assert.equal(strip.querySelector(".who").textContent, "Roman");
  assert.doesNotMatch(strip.textContent, /Round/);
});

test("a fighter caught off the board keeps the face the reel saw while it stood there", () => {
  const seen = (gone, now) => ({
    round: 1,
    current: now,
    strip: [
      {
        id: "gorp",
        name: "Gorp",
        side: "foe",
        current: now === "gorp",
        gone,
        model: gone ? null : "runaway-bestiary/gorp",
      },
      { id: "roman", name: "Roman", side: "hero", current: now === "roman", hero: true, model: "h/roman" },
    ],
  });
  turnbar.strip(seen(false, "gorp"));
  turnbar.strip(seen(true, "roman")); // Gorp was caught on his turn: he is gone, and the last to act
  const gorp = strip.querySelectorAll(".slot").find((s) => s.attributes["aria-label"] === "Gorp");
  assert.equal(gorp.querySelector("img").attributes.src, "/art/faces/runaway-bestiary/gorp.jpg");
});

test("the bar is the action panel: my turn shows it with End turn, which ends my seat's turn", () => {
  turnbar.bar(panelView());
  assert.equal(bar.hidden, false);
  assert.ok(bar.classList.contains("mine"));
  bar.querySelector(".end").click();
  assert.deepEqual(ended, [1]);
});
