// The zone music wired to the page (web/js/play/zone-music.js): the shown state's zone and its heroes choose the
// track (music-choice.js), the player plays it (music-player.js); the menus and a cutscene's title card hush it, a
// voice line ducks it. Fake states, fetch, card and voice: no sound, no network.
import { test } from "node:test";
import assert from "node:assert/strict";
import { makeZoneMusic } from "../../web/js/play/zone-music.js";

const LIBRARY = {
  "village/grim": ["/music/village/grim/v.mp3"],
  "tavern/grim": ["/music/tavern/grim/t.mp3"],
};
const ZONE = {
  id: "hamlet",
  width: 8,
  height: 6,
  rows: ["........", ".####...", ".#__#...", ".#__+...", ".####...", "........"],
  legend: { ".": "grass", "#": "wall", "_": "floor-wood", "+": "door" },
  music: { place: "village", explore: "grim" },
  places: [{ name: "The inn", at: "C3", music: { place: "tavern", explore: "grim" } }],
  diorama: { buildings: [{ id: "inn", recipe: "inn", box: [1, 1, 4, 4] }] },
};

function fakePlayer() {
  const said = [];
  return {
    said,
    play: (choice, why) => said.push(["play", choice && choice.folder, why]),
    hush: (on, why) => said.push(["hush", on, why]),
    duck: (on) => said.push(["duck", on]),
    setSoundOn() {},
    setVolume() {},
    unlock() {},
    state: () => ({ folder: "x" }),
  };
}

function rig({ zone = ZONE } = {}) {
  const shown = [];
  const asked = [];
  const states = { onShown: (fn) => shown.push(fn) };
  let cardFn = null;
  const getJson = async (path) => {
    asked.push(path);
    return path === "/music/library.json" ? LIBRARY : zone;
  };
  const player = fakePlayer();
  const voice = { playLine: async () => "spoken" };
  const music = makeZoneMusic({ player, states, voice, getJson, watchCard: (fn) => (cardFn = fn) });
  const show = async (state) => {
    shown.forEach((fn) => fn(state));
    await new Promise((done) => setTimeout(done, 0));
  };
  return { music, player, voice, show, asked, card: (on) => cardFn(on) };
}

const at = (cell) => ({ world: "vale", zone: "hamlet", figures: [{ id: "roman", side: "hero", cell }] });

test("in the zone the zone's folder plays; inside the inn the inn's", async () => {
  const { player, show, asked } = rig();
  await show(at([6, 5]));
  assert.deepEqual(player.said.at(-1), ["play", "village/grim", "zone hamlet"]);
  assert.deepEqual(asked, ["/music/library.json", "/content/worlds/vale/zones/hamlet.json"]);
  await show(at([2, 2]));
  assert.deepEqual(player.said.at(-1), ["play", "tavern/grim", "inside The inn"]);
  await show(at([6, 5]));
  assert.deepEqual(player.said.at(-1), ["play", "village/grim", "zone hamlet"]);
  assert.equal(asked.length, 2); // the zone and the library are fetched once
});

test("a second state of the zone, shown while the zone loads, waits for it", async () => {
  const { player, show } = rig();
  show(at([6, 5]));
  await show(at([2, 2]));
  assert.deepEqual(
    player.said.filter((entry) => entry[0] === "play"),
    [
      ["play", "village/grim", "zone hamlet"],
      ["play", "tavern/grim", "inside The inn"],
    ],
  );
});

test("the menus hush it until the game is in play", async () => {
  const { music, player } = rig();
  assert.deepEqual(player.said[0], ["hush", true, "the menus"]);
  music.inPlay(true);
  assert.deepEqual(player.said.at(-1), ["hush", false, "in play"]);
});

test("a cutscene's title card hushes it while it shows", async () => {
  const { music, player, card } = rig();
  music.inPlay(true);
  card(true);
  assert.deepEqual(player.said.at(-1), ["hush", true, "a cutscene card"]);
  card(false);
  assert.deepEqual(player.said.at(-1), ["hush", false, "the card is gone"]);
});

test("a voice line ducks it while it plays", async () => {
  const { voice, player } = rig();
  assert.equal(await voice.playLine({ kind: "line" }), "spoken");
  assert.deepEqual(
    player.said.filter((entry) => entry[0] === "duck"),
    [
      ["duck", true],
      ["duck", false],
    ],
  );
});

test("a zone that does not load is silence, never the last zone's music", async () => {
  const { player, show, music } = rig({ zone: null });
  await show(at([6, 5]));
  assert.deepEqual(player.said.at(-1), ["play", null, "zone hamlet did not load"]);
  assert.equal(music.state().zone, null);
});

test("rapid line transition keeps music ducked until the second line finishes", async () => {
  const resolves = [];
  const player = fakePlayer();
  const voice = {
    playLine: () => new Promise((r) => resolves.push(r)),
  };
  makeZoneMusic({
    player,
    states: { onShown() {} },
    voice,
    getJson: async () => LIBRARY,
    watchCard() {},
  });
  const p1 = voice.playLine({ seq: 1 });
  const p2 = voice.playLine({ seq: 2 });
  resolves[0]();
  await p1;
  await new Promise((r) => setTimeout(r, 0));
  assert.deepEqual(
    player.said.filter((e) => e[0] === "duck"),
    [["duck", true]],
    "line 1 ending while line 2 still speaks must not un-duck music",
  );
  resolves[1]();
  await p2;
  await new Promise((r) => setTimeout(r, 0));
  assert.deepEqual(
    player.said.filter((e) => e[0] === "duck"),
    [
      ["duck", true],
      ["duck", false],
    ],
  );
});
