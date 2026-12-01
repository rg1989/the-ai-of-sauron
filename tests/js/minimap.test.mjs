// The minimap (web/js/ui/minimap.js; owner, 2026-11-22: "we do need a minimap", with the compass on its corner): the
// whole zone fits in its round face, turned with the camera; it shows only what the party knows.
import { test } from "node:test";
import assert from "node:assert/strict";
import { dotsOf, exitMarks, fitScale } from "../../web/js/ui/minimap.js";

test("the whole zone fits the round face, even turned: its diagonal is the face's width", () => {
  assert.equal(fitScale(30, 40, 200), 4); // the diagonal is 50 squares
});

test("a dot for each figure the snapshot shows: my hero, the other heroes, foes and everybody else", () => {
  const state = {
    seats: [
      { id: 1, hero: "roman", played_by: "me" },
      { id: 2, hero: "nina", played_by: "you" },
    ],
    figures: [
      { id: "roman", side: "hero", cell: [3, 4] },
      { id: "nina", side: "hero", cell: [5, 4] },
      { id: "nib", side: "foe", cell: [9, 9] },
      { id: "maple", side: "neutral", cell: [1, 1] },
      { id: "nowhere", side: "foe" },
    ],
  };
  assert.deepEqual(dotsOf(state, "me"), [
    { x: 5, y: 4, kind: "hero" },
    { x: 9, y: 9, kind: "foe" },
    { x: 1, y: 1, kind: "other" },
    { x: 3, y: 4, kind: "me" }, // drawn last, on top
  ]);
});

test("a way out shows once the party knows its square; a shut one is marked shut", () => {
  const exits = [
    { cell: [0, 0], zone: "a", closed: "The rockfall." },
    { cell: [1, 0], zone: "b", closed: null },
    { cell: [7, 0], zone: "c", closed: null },
  ];
  const fog = { known: "c000" }; // squares 0 and 1 of an 8-wide row are known
  const state = { map: { fog }, zones_open: ["b", "c"] };
  assert.deepEqual(exitMarks(exits, state, 8), [
    { x: 0, y: 0, shut: true },
    { x: 1, y: 0, shut: false },
  ]);
});
