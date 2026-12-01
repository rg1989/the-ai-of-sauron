// What the pointer is on, between a figure and a thing lying on the ground (web/js/board/figures/pointed.js).
// play-3 slice step 12: a click on Nib (magic missile chosen) became "pick up the pie": the ray through Nib also hit
// the pie behind him, and any hit on a pie's model won. play-3 hand: Nina standing on her own dagger could not
// point at it at all (hover read "Nina", the no cursor).
import assert from "node:assert/strict";
import test from "node:test";

import { choosePointed } from "../../web/js/board/figures/pointed.js";

const pie = { id: "g1", item: "pie", distance: 12 };
const nib = { id: "nib", distance: 10, side: "foe" };

test("a thing behind the figure under the pointer does not win", () => {
  assert.deepEqual(choosePointed({ item: pie, figure: nib }), { id: "nib", lying: null });
});

test("a thing in front of the figure, pointed at itself, wins outside a fight", () => {
  const near = { ...pie, distance: 8 };
  assert.deepEqual(choosePointed({ item: near, figure: nib }), { id: null, lying: near });
});

test("in a fight a foe wins over the thing at its feet", () => {
  const near = { ...pie, distance: 8 };
  assert.deepEqual(choosePointed({ item: near, figure: nib, fight: true }), { id: "nib", lying: null });
});

test("my own hero standing on a thing gives the pointer to the thing", () => {
  const nina = { id: "nina", distance: 10, side: "hero", mine: true };
  const dagger = { id: "g2", item: "dagger" };
  assert.deepEqual(choosePointed({ item: null, figure: nina, atFeet: dagger }), { id: null, lying: dagger });
});

test("another figure standing on a thing keeps the pointer", () => {
  const roman = { id: "roman", distance: 10, side: "hero" };
  const dagger = { id: "g2", item: "dagger" };
  assert.deepEqual(choosePointed({ item: null, figure: roman, atFeet: dagger }), {
    id: "roman",
    lying: null,
  });
});

test("with no figure, a thing near the pointer is pointed at", () => {
  const near = { id: "g1", item: "pie" };
  assert.deepEqual(choosePointed({ item: near, figure: null }), { id: null, lying: near });
  assert.deepEqual(choosePointed({ item: null, figure: null }), { id: null, lying: null });
});
