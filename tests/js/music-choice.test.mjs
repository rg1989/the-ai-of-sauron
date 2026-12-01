// Which track a zone plays (web/js/play/music-choice.js): one pure function over the music library, the zone's music,
// the music of the named place the party is inside, and the table's state ("explore" today).
import { test } from "node:test";
import assert from "node:assert/strict";
import { placeMusicOf, stateChain, trackFor } from "../../web/js/play/music-choice.js";
import { buildingsOf } from "../../web/js/board/diorama/buildings.js";

const LIBRARY = {
  "village/grim": ["/music/village/grim/a.mp3", "/music/village/grim/b.mp3"],
  "tavern/grim": ["/music/tavern/grim/t.mp3"],
};
const VILLAGE = { place: "village", explore: "grim" };
const TAVERN = { place: "tavern", explore: "grim" };

test("exploring a zone plays its place and explore mood folder", () => {
  assert.deepEqual(trackFor(LIBRARY, VILLAGE, null, "explore"), {
    folder: "village/grim",
    tracks: LIBRARY["village/grim"],
  });
});

test("inside a place with music of its own, the place's folder plays", () => {
  assert.equal(trackFor(LIBRARY, VILLAGE, TAVERN, "explore").folder, "tavern/grim");
});

test("a place's music falls back to its zone's for a mood it does not name", () => {
  assert.equal(trackFor(LIBRARY, VILLAGE, { place: "tavern" }, "explore").folder, "village/grim");
});

test("a state the music does not name falls back to explore", () => {
  assert.deepEqual(stateChain("explore"), ["explore"]);
  assert.equal(stateChain("fight").at(-1), "explore");
  assert.equal(trackFor(LIBRARY, VILLAGE, null, "fight").folder, "village/grim");
});

test("no music, or a folder with no track, is silence", () => {
  assert.equal(trackFor(LIBRARY, null, null, "explore"), null);
  assert.equal(trackFor(LIBRARY, { place: "village", explore: "calm" }, null, "explore"), null);
  assert.equal(trackFor({}, VILLAGE, TAVERN, "explore"), null);
  assert.equal(trackFor(null, VILLAGE, null, "explore"), null);
});

// A small zone: an inn of 4 by 4 squares (its room C3..D4), a door on its east wall.
const ZONE = {
  id: "hamlet",
  width: 8,
  height: 6,
  rows: ["........", ".####...", ".#__#...", ".#__+...", ".####...", "........"],
  legend: { ".": "grass", "#": "wall", "_": "floor-wood", "+": "door" },
  places: [
    { name: "The inn", at: "C3", music: TAVERN },
    { name: "The green", at: "G6" },
  ],
  diorama: { buildings: [{ id: "inn", recipe: "inn", box: [1, 1, 4, 4] }] },
};

test("the place's music is chosen while a hero stands inside its building (the board's open rule)", () => {
  const buildings = buildingsOf(ZONE);
  assert.deepEqual(placeMusicOf(ZONE, buildings, [[2, 2]]), { name: "The inn", music: TAVERN });
  assert.deepEqual(
    placeMusicOf(ZONE, buildings, [
      [6, 5],
      [3, 3],
    ]).name,
    "The inn",
  );
  assert.equal(placeMusicOf(ZONE, buildings, [[6, 5]]), null);
  assert.equal(placeMusicOf(ZONE, buildings, []), null);
  assert.equal(placeMusicOf({ ...ZONE, places: [] }, buildings, [[2, 2]]), null);
});
