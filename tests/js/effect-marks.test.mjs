// The marks a figure carries (docs/notes/heroes.md round 2 and 3: figure.effects, figure.concentrating and
// figure.inspired), in words: a short name for a small mark and a hover text that says who it is from.
import { test } from "node:test";
import assert from "node:assert/strict";
import { marksOf, marksLine } from "../../web/js/ui/effect-marks.js";

const nina = { id: "nina", name: "Nina", effects: [], concentrating: null, inspired: 0 };
const roman = {
  id: "roman",
  name: "Roman",
  effects: [{ spell: "bless", name: "Bless", by: "nina", kind: "bless" }],
  concentrating: null,
  inspired: 6,
};
const nib = { id: "nib", name: "Nib", effects: [{ spell: "bane", name: "Bane", by: "nina", kind: "bane" }] };
const state = { figures: [nina, roman, nib] };

test("a spell on a figure says whose it is; a die of Bardic Inspiration says its size", () => {
  assert.deepEqual(marksOf(roman, state), [
    { key: "bless", short: "Bless", title: "Bless, from Nina", kind: "good" },
    {
      key: "inspired",
      short: "Inspired",
      title: "Bardic Inspiration: a d6 to add to a failed roll",
      kind: "good",
    },
  ]);
});

test("a spell against a foe is a bad mark; a caster's own Concentration is a mark of its own", () => {
  assert.deepEqual(marksOf(nib, state), [
    { key: "bane", short: "Bane", title: "Bane, from Nina", kind: "bad" },
  ]);
  const busy = { ...nina, concentrating: "bless" };
  assert.deepEqual(marksOf(busy, { figures: [busy, roman, nib] }), [
    { key: "concentrating", short: "Concentrating", title: "Concentrating on Bless", kind: "conc" },
  ]);
});

test("a figure with none, or with no fields at all, has no marks; the line for a hover joins them", () => {
  assert.deepEqual(marksOf(nina, state), []);
  assert.deepEqual(marksOf({ id: "x", name: "X" }, state), []);
  assert.equal(
    marksLine(roman, state),
    "Bless, from Nina · Bardic Inspiration: a d6 to add to a failed roll",
  );
  assert.equal(marksLine(nina, state), "");
});

test("an effect by someone no longer on the board, or by the figure itself, still reads", () => {
  const self = {
    id: "krug",
    name: "Krug",
    effects: [{ spell: "longstrider", name: "Longstrider", by: "krug" }],
  };
  assert.equal(marksOf(self, { figures: [self] })[0].title, "Longstrider, from Krug");
  const gone = { id: "a", name: "A", effects: [{ spell: "aid", name: "Aid", by: "sister-marigold" }] };
  assert.equal(marksOf(gone, { figures: [gone] })[0].title, "Aid, from Sister Marigold");
});
