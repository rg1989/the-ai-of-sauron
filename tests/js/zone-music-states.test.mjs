// The zone music follows the play (web/js/play/zone-music.js): the shown state's `music` word picks the mood (held
// against flicker), a cutscene's `music_scene` plays its own track through its card and lines, and the ambience
// layer follows the zone and the building the party is in. Fake states, fetch, card, voice and players.
import { test } from "node:test";
import assert from "node:assert/strict";
import { makeZoneMusic } from "../../web/js/play/zone-music.js";

const LIBRARY = {
  "village/grim": ["/music/village/grim/v.mp3"],
  "village/combat": ["/music/village/combat/c.mp3"],
  "tavern/calm": ["/music/tavern/calm/t.mp3"],
  "themes/lord": ["/music/themes/lord/l.mp3"],
  "themes/romance": ["/music/themes/romance/r.mp3"],
  "ambience/winter-wind": ["/music/ambience/winter-wind/w.mp3"],
  "ambience/hearth": ["/music/ambience/hearth/h.mp3"],
};
const ZONE = {
  id: "hamlet",
  width: 8,
  height: 6,
  rows: ["........", ".####...", ".#__#...", ".#__+...", ".####...", "........"],
  legend: { ".": "grass", "#": "wall", "_": "floor-wood", "+": "door" },
  music: { place: "village", explore: "grim", fight: "combat" },
  ambience: "winter-wind",
  places: [{ name: "The inn", at: "C3", music: { place: "tavern", explore: "calm" }, ambience: "hearth" }],
  diorama: { buildings: [{ id: "inn", recipe: "inn", box: [1, 1, 4, 4] }] },
};

function fakePlayer() {
  const said = [];
  return {
    said,
    play: (choice, why) => said.push(["play", choice && choice.folder, why]),
    hush: (on, why) => said.push(["hush", on, why]),
    duck: (on) => said.push(["duck", on]),
    state: () => ({}),
  };
}

function fakeAmbience() {
  const said = [];
  return {
    said,
    set: (choice, why) =>
      said.push([
        choice.outdoor && choice.outdoor.folder,
        choice.muffled,
        choice.indoor && choice.indoor.folder,
        why,
      ]),
    hush: (on) => said.push(["hush", on]),
    duck: (on) => said.push(["duck", on]),
    state: () => ({ muffle: {} }),
  };
}

function rig() {
  const shown = [];
  const states = { onShown: (fn) => shown.push(fn) };
  let cardFn = null;
  const getJson = async (path) => (path === "/music/library.json" ? LIBRARY : ZONE);
  const player = fakePlayer();
  const ambience = fakeAmbience();
  const voice = { playLine: async () => "spoken" };
  const music = makeZoneMusic({ player, ambience, states, voice, getJson, watchCard: (fn) => (cardFn = fn) });
  let v = 0;
  const show = async (cell, extra = {}) => {
    v += 1;
    const state = { v, seq: v, world: "vale", zone: "hamlet", figures: [{ side: "hero", cell }], ...extra };
    shown.forEach((fn) => fn(state));
    await new Promise((done) => setTimeout(done, 0));
  };
  // the folders in the order they began (the real player ignores the folder it plays already)
  const plays = () =>
    player.said
      .filter((entry) => entry[0] === "play")
      .map((entry) => entry[1])
      .filter((folder, n, all) => n === 0 || all[n - 1] !== folder);
  return { music, player, ambience, voice, show, plays, card: (on) => cardFn(on) };
}

const OUT = [6, 5];
const IN = [2, 2];

test("a fight plays the zone's fight at once and the explore music again as soon as it ends", async () => {
  const { show, plays, music } = rig();
  await show(OUT, { music: "explore" });
  await show(OUT, { music: "fight" });
  assert.equal(music.state().mood, "fight");
  await show(OUT, { music: "explore" }); // the fight is over, and nothing happens after it
  assert.deepEqual(plays(), ["village/grim", "village/combat", "village/grim"]);
  assert.equal(music.state().word, "explore");
  assert.equal(music.state().mood, "explore");
});

test("a cutscene that names its track plays it through its card, then the zone's music returns", async () => {
  const { show, plays, player, card, music } = rig();
  music.inPlay(true);
  await show(OUT, { music: "explore" });
  card(true);
  await show(OUT, { music: "explore", cutscene: "the-lord", music_scene: { place: "themes", mood: "lord" } });
  assert.equal(plays().at(-1), "themes/lord");
  assert.equal(player.said.filter((entry) => entry[0] === "hush").at(-1)[1], false); // the card does not hush it
  card(false);
  await show(OUT, { music: "explore", cutscene: null, music_scene: null });
  assert.equal(plays().at(-1), "village/grim");
  assert.equal(music.state().scene, null);
});

test("the music's reason names what plays: the cutscene and its track, or the interlude and its theme", async () => {
  const { show, player } = rig();
  await show(OUT, { music: "explore", cutscene: "the-lord", music_scene: { place: "themes", mood: "lord" } });
  assert.deepEqual(player.said.at(-1), ["play", "themes/lord", "the cutscene the-lord: themes/lord"]);
  const interlude = { hero: "roman", with: ["sabine"], card: "/art/cutscenes/x/interlude-sabine.jpg" };
  const romance = { place: "themes", mood: "romance" };
  await show(OUT, { music: "explore", cutscene: null, music_scene: romance, mature: { interlude } });
  assert.deepEqual(player.said.at(-1), ["play", "themes/romance", "the interlude: themes/romance"]);
  assert.ok(!player.said.some((entry) => String(entry[2]).includes("null")));
});

test("a cutscene without a track of its own still hushes the music while its card shows", async () => {
  const { show, player, card, music } = rig();
  music.inPlay(true);
  await show(OUT, { music: "explore", cutscene: "pass-closes", music_scene: null });
  card(true);
  assert.deepEqual(player.said.at(-1), ["hush", true, "a cutscene card"]);
});

test("the ambience follows the party: the wind outdoors, muffled under the hearth in the inn", async () => {
  const { show, ambience } = rig();
  await show(OUT, { music: "explore" });
  assert.deepEqual(ambience.said.at(-1), ["ambience/winter-wind", false, null, "zone hamlet"]);
  await show(IN, { music: "explore" });
  assert.deepEqual(ambience.said.at(-1), ["ambience/winter-wind", true, "ambience/hearth", "inside The inn"]);
});

test("the menus hush the ambience too, and a voice line ducks it", async () => {
  const { music, ambience, voice } = rig();
  assert.deepEqual(ambience.said[0], ["hush", true]);
  music.inPlay(true);
  assert.deepEqual(ambience.said.at(-1), ["hush", false]);
  await voice.playLine({ kind: "line" });
  assert.deepEqual(ambience.said.slice(-2), [
    ["duck", true],
    ["duck", false],
  ]);
});
