// A mature act on the page (docs/notes/mature.md): the story card says so; the lobby's agreement box (the notice,
// my own tick, who has agreed); the heat's note (the scenes are the adult slider now: tests/js/dm-style.test.mjs) and
// its note; the interlude card from the shown state; a person's bonds on hover. An act with no rating (no mature
// block) shows none of it.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { makeHeatNote } from "../../web/js/ui/heat.js";
import { makeInterlude } from "../../web/js/ui/interlude.js";
import { bondWords } from "../../web/js/ui/bonds.js";
import { hoverText } from "../../web/js/ui/hover-text.js";
import { makeStories } from "../../web/js/ui/stories.js";

const NOTICE = "A story for adults: desire, nudity and sex are part of it.";
const HEATS = [
  { id: "veiled", name: "Veiled", about: "A scene of sex is one line, then it cuts away." },
  { id: "explicit", name: "Explicit", about: "A scene of sex may be played openly, in plain words." },
];
const mature = (extra = {}) => ({
  rating: "mature",
  notice: NOTICE,
  agreement: "I am an adult and I agree to a mature story. Veiled or Explicit.",
  heat: "veiled",
  heats: HEATS,
  agreed: [],
  bonds: {},
  interlude: null,
  ...extra,
});
const lobby = (block, extra = {}) => ({
  phase: "lobby",
  host: "host",
  mode: "multiplayer",
  seats: [
    { id: 1, hero: "roman", owner: "host", owner_name: "Anna" },
    { id: 2, hero: "nina", owner: "c-1", owner_name: "Ben" },
  ],
  players: [
    { id: "host", name: "Anna", host: true },
    { id: "c-1", name: "Ben", host: false },
  ],
  mature: block,
  ...extra,
});

beforeEach(() => {
  installDom();
});

test("the heat's note shows once for a change", () => {
  const notes = [];
  const note = makeHeatNote((text) => notes.push(text));
  note.hello({ state: { seq: 3 } });
  note.beat({ seq: 3, kind: "state", what: "heat", level: "explicit", state: lobby(mature()) });
  note.beat({
    seq: 4,
    kind: "state",
    what: "heat",
    level: "explicit",
    state: lobby(mature({ heat: "explicit" })),
  });
  note.beat({
    seq: 4,
    kind: "state",
    what: "heat",
    level: "explicit",
    state: lobby(mature({ heat: "explicit" })),
  });
  note.beat({ seq: 5, kind: "state", what: "difficulty", level: "hard", state: lobby(mature()) });
  assert.deepEqual(notes, ["Scenes: Explicit"]);
});

function interludeRoot() {
  const root = el();
  root.append(el("div", "il-back"));
  root.hidden = true;
  return root;
}

test("the interlude card covers the board while the shown state holds it, then goes", () => {
  const root = interludeRoot();
  const card = makeInterlude(root);
  const open = {
    hero: "roman",
    with: ["maple"],
    card: "/art/cutscenes/the-invitation/interlude-inn-room.jpg",
  };
  card.render({ mature: mature({ interlude: open }) });
  assert.equal(root.hidden, false);
  assert.ok(root.classList.contains("on"));
  assert.equal(root.querySelector(".il-back").style.backgroundImage, `url("${open.card}")`);
  assert.ok(document.body.classList.contains("interlude"));
  card.render({ mature: mature() });
  assert.equal(root.hidden, true);
  assert.ok(!document.body.classList.contains("interlude"));
  card.render({ mature: null });
  card.render(null);
  assert.equal(root.hidden, true);
});

const board = (bonds) => ({
  seats: [{ id: 1, hero: "roman" }],
  figures: [
    { id: "roman", name: "Roman", side: "hero", cell: [10, 20], feels: null },
    { id: "nina", name: "Nina", side: "hero", cell: [11, 20], feels: null },
    { id: "dorka", name: "Dorka", side: "neutral", cell: [14, 20], feels: 3 },
  ],
  fight: null,
  mature: bonds ? mature({ bonds }) : null,
});
const dorka = { kind: "figure", id: "dorka", name: "Dorka" };

test("a person's bonds show on hover beside how they feel", () => {
  assert.equal(
    bondWords(board({ dorka: { roman: "warm", nina: "lover" } }), "dorka"),
    "warm toward Roman, Nina's lover",
  );
  const shown = hoverText(dorka, { state: board({ dorka: { roman: "close" } }), seat: 1 });
  assert.equal(shown.feels, "likes you; close to Roman");
  assert.equal(hoverText(dorka, { state: board(null), seat: 1 }).feels, "likes you");
  assert.equal(bondWords(board(null), "dorka"), "");
});

test("a mature story card says so in plain words, a plain one does not", () => {
  const root = el();
  makeStories(root, () => {}, el("button")).render([
    { id: "the-invitation", name: "The Invitation", tone: "Gothic", overview: "A valley.", notice: NOTICE },
    { id: "runaway-bestiary", name: "The Runaway Bestiary", tone: "Cosy", overview: "A village." },
  ]);
  const ratings = root.querySelectorAll(".rating");
  assert.equal(ratings.length, 1);
  assert.equal(ratings[0].textContent, NOTICE);
});
