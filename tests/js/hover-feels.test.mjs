// How a person feels about the party, in plain words under its name (docs/decisions.md section 5): once its
// `feels` is not null, on every screen, a watching one too.
import assert from "node:assert/strict";
import test from "node:test";

import { feelsWords, hoverText } from "../../web/js/ui/hover-text.js";

const state = (feels) => ({
  seats: [{ id: 1, hero: "roman" }],
  figures: [
    { id: "roman", name: "Roman", side: "hero", cell: [10, 20], feels: null },
    { id: "maple", name: "Maple", side: "neutral", cell: [14, 20], feels },
  ],
  fight: null,
});
const maple = { kind: "figure", id: "maple", name: "Maple" };

test("a person with a view shows it in plain words", () => {
  assert.equal(hoverText(maple, { state: state(3), seat: 1 }).feels, "likes you");
  assert.equal(hoverText(maple, { state: state(3), seat: null }).feels, "likes you");
  assert.equal(hoverText(maple, { state: state(3), seat: 1 }).hint, "Talk to Maple");
});

test("no view yet: no line", () => {
  assert.equal("feels" in hoverText(maple, { state: state(null), seat: 1 }), false);
  assert.equal("feels" in hoverText(maple, { state: state(undefined), seat: 1 }), false);
});

test("every step has its words", () => {
  assert.deepEqual([0, 1, 2, 3, 4].map(feelsWords), [
    "hates you",
    "dislikes you",
    "neutral towards you",
    "likes you",
    "loves you",
  ]);
  assert.equal(feelsWords(null), "");
});
