// The music follows the state of play (web/js/play/music-choice.js): the snapshot's word (explore, danger, fight,
// boss) picks a mood of the zone's music, boss falls back to fight, fight to danger, danger to explore, and a
// place's music to its zone's; a folder planned but not made yet falls back too. A cutscene may name its own track.
import { test } from "node:test";
import assert from "node:assert/strict";
import { placeOf, sceneChoice, stateChain, trackFor } from "../../web/js/play/music-choice.js";
import { buildingsOf } from "../../web/js/board/diorama/buildings.js";

const LIBRARY = {
  "village/grim": ["/music/village/grim/a.mp3"],
  "village/dread": ["/music/village/dread/d.mp3"],
  "village/combat": ["/music/village/combat/c.mp3"],
  "tavern/calm": ["/music/tavern/calm/t.mp3"],
  "themes/lord": ["/music/themes/lord/lord.mp3"],
};
const VILLAGE = { place: "village", explore: "grim", danger: "dread", fight: "combat" };
const TAVERN = { place: "tavern", explore: "calm" };

test("every state falls back down the table to explore", () => {
  assert.deepEqual(stateChain("boss"), ["boss", "fight", "danger", "explore"]);
  assert.deepEqual(stateChain("fight"), ["fight", "danger", "explore"]);
  assert.deepEqual(stateChain("danger"), ["danger", "explore"]);
  assert.deepEqual(stateChain(null), ["explore"]);
  assert.deepEqual(stateChain("cheer"), ["cheer", "explore"]);
});

test("each state plays its own mood of the zone's music", () => {
  assert.equal(trackFor(LIBRARY, VILLAGE, null, "explore").folder, "village/grim");
  assert.equal(trackFor(LIBRARY, VILLAGE, null, "danger").folder, "village/dread");
  assert.equal(trackFor(LIBRARY, VILLAGE, null, "fight").folder, "village/combat");
});

test("a boss fight with no boss mood plays the fight; a fight with no fight mood the danger", () => {
  assert.equal(trackFor(LIBRARY, VILLAGE, null, "boss").folder, "village/combat");
  const calm = { place: "village", explore: "grim", danger: "dread" };
  assert.equal(trackFor(LIBRARY, calm, null, "fight").folder, "village/dread");
  assert.equal(trackFor(LIBRARY, { place: "village", explore: "grim" }, null, "boss").folder, "village/grim");
});

test("inside the inn a fight plays the zone's fight before the inn's quiet music", () => {
  assert.equal(trackFor(LIBRARY, VILLAGE, TAVERN, "explore").folder, "tavern/calm");
  assert.equal(trackFor(LIBRARY, VILLAGE, TAVERN, "fight").folder, "village/combat");
  assert.equal(trackFor(LIBRARY, VILLAGE, TAVERN, "danger").folder, "village/dread");
});

test("a mood planned but not made yet falls back: a place's to its zone's, a state to the one below", () => {
  const planned = { ...VILLAGE, boss: "bride" };
  assert.equal(trackFor(LIBRARY, planned, null, "boss").folder, "village/combat");
  assert.equal(
    trackFor(LIBRARY, VILLAGE, { place: "tavern", explore: "warm" }, "explore").folder,
    "village/grim",
  );
  assert.equal(trackFor(LIBRARY, { place: "churchyard", explore: "grief" }, null, "fight"), null);
});

test("a cutscene's own track is its folder; one not made yet is none", () => {
  assert.deepEqual(sceneChoice(LIBRARY, { place: "themes", mood: "lord" }), {
    folder: "themes/lord",
    tracks: LIBRARY["themes/lord"],
  });
  assert.equal(sceneChoice(LIBRARY, { place: "themes", mood: "romance" }), null);
  assert.equal(sceneChoice(LIBRARY, null), null);
  assert.equal(sceneChoice(null, { place: "themes", mood: "lord" }), null);
});

const ZONE = {
  id: "hamlet",
  width: 8,
  height: 6,
  rows: ["........", ".####...", ".#__#...", ".#__+...", ".####...", "........"],
  legend: { ".": "grass", "#": "wall", "_": "floor-wood", "+": "door" },
  places: [{ name: "The inn", at: "C3", ambience: "hearth" }],
  diorama: { buildings: [{ id: "inn", recipe: "inn", box: [1, 1, 4, 4] }] },
};

test("a place is found by what it names: its ambience as well as its music", () => {
  const buildings = buildingsOf(ZONE);
  assert.deepEqual(placeOf(ZONE, buildings, [[2, 2]], "ambience"), ZONE.places[0]);
  assert.equal(placeOf(ZONE, buildings, [[2, 2]], "music"), null);
  assert.equal(placeOf(ZONE, buildings, [[6, 5]], "ambience"), null);
});
