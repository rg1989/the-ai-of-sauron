// The DM's patience on the party cards (docs/notes/patience-design.md section 5): a small mood mark by the player's
// name from the snapshot's seat (none at calm), and a jinxed hero's "Bad luck" mark. Every screen reads the same seat.
import { test } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { jinxMarks, moodMark } from "../../web/js/ui/moods.js";
import { partyCards } from "../../web/js/ui/seats.js";
import { renderParty, whoBeside } from "../../web/js/ui/party.js";

function state(roman = {}, nina = {}) {
  return {
    phase: "play",
    host: "host",
    seats: [
      { id: 1, hero: "roman", owner: "host", owner_name: "Roman", online: true, played_by: "host", ...roman },
      { id: 2, hero: "nina", owner: "p2", owner_name: "Nina", online: true, played_by: "p2", ...nina },
    ],
    figures: [
      { id: "roman", name: "Roman", hp: 9, max_hp: 9, holds: {} },
      { id: "nina", name: "Nina", hp: 8, max_hp: 8, holds: {} },
    ],
  };
}

test("no mark at calm, and one word for each mood after", () => {
  assert.equal(moodMark("calm", "Roman"), null);
  assert.equal(moodMark(undefined, "Roman"), null);
  const shorts = ["amused", "irritated", "angry", "fed_up"].map((mood) => moodMark(mood, "Roman").short);
  assert.deepEqual(shorts, ["amused", "irritated", "angry", "fed up"]);
  assert.equal(
    moodMark("angry", "Roman").title,
    "The DM is angry with Roman: one more and the world pushes back",
  );
  assert.equal(
    moodMark("fed_up", "you").title,
    "The DM is fed up with you: more fooling around brings mishaps",
  );
});

test("a jinx is a bad mark that says how many rolls are left", () => {
  assert.deepEqual(jinxMarks({ jinx: 0 }), []);
  assert.deepEqual(jinxMarks({ jinx: 2 }), [
    {
      key: "jinx",
      short: "Bad luck",
      title: "Bad luck: the next 2 rolls at a disadvantage (a mishap)",
      kind: "bad",
    },
  ]);
  assert.equal(jinxMarks({ jinx: 1 })[0].title, "Bad luck: the next roll at a disadvantage (a mishap)");
});

test("the party card carries its player's mood and its hero's bad luck", () => {
  const cards = partyCards(state({ mood: "irritated", jinx: 3 }, { mood: "calm", jinx: 0 }), "p2");
  assert.equal(cards[0].mood, "irritated");
  assert.deepEqual(
    cards[0].marks.map((m) => m.key),
    ["jinx"],
  );
  assert.equal(cards[1].mood, "calm");
  assert.deepEqual(cards[1].marks, []);
  assert.equal(partyCards(state(), "host")[0].mood, "calm"); // an old server sends no mood
});

test("the card shows the mark by the player's name, and none at calm", () => {
  installDom();
  const root = el();
  renderParty(root, partyCards(state({ mood: "angry" }), "p2"), (id) => id);
  const marks = root.querySelectorAll(".mood");
  assert.equal(marks.length, 1);
  assert.equal(marks[0].textContent, "angry");
  assert.ok(marks[0].classList.contains("angry"));
  assert.equal(marks[0].attributes.title, "The DM is angry with Roman: one more and the world pushes back");
  const who = root.querySelectorAll(".who")[0];
  assert.ok(who.textContent.endsWith("Roman") && !who.textContent.includes("played by")); // narrow beside a mark
  renderParty(root, partyCards(state({ mood: "calm" }), "p2"), (id) => id);
  assert.equal(root.querySelectorAll(".mood").length, 0);
  assert.ok(root.querySelectorAll(".who")[0].textContent.includes("played by Roman"));
});

test("my own card names me", () => {
  installDom();
  const root = el();
  renderParty(root, partyCards(state({ mood: "fed_up" }), "host"), (id) => id);
  assert.equal(root.querySelectorAll(".mood")[0].attributes.title, moodMark("fed_up", "you").title);
});

test("beside a mark the card names only the player", () => {
  assert.equal(whoBeside({ owner: "Roman" }), "Roman");
  assert.equal(whoBeside({ owner: "Roman", away: true }), "Roman · away");
  assert.equal(whoBeside({ owner: "" }), "another player");
  assert.equal(whoBeside({ mine: true, owner: "Roman" }), "you");
});
