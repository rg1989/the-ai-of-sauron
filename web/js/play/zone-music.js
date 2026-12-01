// The zone music of the play screen, wired: the SHOWN state (play/states.js) names the zone, where the heroes stand,
// the state of play (`music`: explore, danger, fight, boss; game/rules/music_mood.py) and a cutscene's own track
// (`music_scene`); the zone's file (the board's own, /content/worlds/<world>/zones/<zone>.json) names its music, its
// ambience and its places'; the library (GET /music/library.json) lists the tracks. The choosing is
// play/music-choice.js and ambience-choice.js, the hold against flicker play/music-mood.js, the playing
// music-player.js and ambience.js. Here only the page's events reach the players: a zone, a building or the state
// of play changed (play, set), the menu screens (hush both), a cutscene's title card (hush the music, unless the
// cutscene plays a track of its own), a voice line (duck both: voice.playLine is wrapped).
//
//   makeZoneMusic({player, ambience?, states, voice, getJson, watchCard(fn(shown))}) -> {inPlay(on), state()}
//     state(): the player's state with the zone, the place, the word, the held mood, the scene and the ambience

import { buildingsOf } from "../board/diorama/buildings.js";
import { ambienceFor } from "./ambience-choice.js";
import { placeMusicOf, sceneChoice, trackFor } from "./music-choice.js";
import { makeMoodHold } from "./music-mood.js";

const LIBRARY_URL = "/music/library.json";
const zoneUrl = (world, zone) => `/content/worlds/${world}/zones/${zone}.json`;
const heroCells = (state) =>
  (state.figures || []).filter((f) => f.side === "hero" && Array.isArray(f.cell)).map((f) => f.cell);
const SILENT = { set() {}, hush() {}, duck() {}, state: () => null };
// What plays a track of its own: a cutscene (by its id), else an interlude (game/state/mature_view.py).
const sceneOf = (state) => (state.cutscene ? `the cutscene ${state.cutscene}` : "the interlude");

// Wrap the voice so the music ducks while a line plays (and comes back when it ends, however it ends).
function duckUnder(voice, players) {
  const playLine = voice.playLine;
  let depth = 0;
  voice.playLine = (beat) => {
    depth += 1;
    if (depth === 1) players.forEach((player) => player.duck(true));
    return Promise.resolve(playLine(beat)).finally(() => {
      depth = Math.max(0, depth - 1);
      if (depth === 0) players.forEach((player) => player.duck(false));
    });
  };
}

// The hush reasons: the menu screens and a cutscene's title card; the music plays when there is none.
function makeHush(player) {
  const reasons = new Set();
  return (reason, on, why) => {
    const before = reasons.size > 0;
    if (on) reasons.add(reason);
    else reasons.delete(reason);
    if (before !== reasons.size > 0) player.hush(reasons.size > 0, why);
  };
}

function freshLive() {
  const live = { library: null, key: null, ready: null, zone: null, buildings: [], place: null, asked: 0 };
  return { ...live, word: null, mood: "explore", scene: null, card: false };
}

// The zone's file and the library, once each: a later state of the same zone waits for the same load.
function makeLoad(live, getJson) {
  return async (state) => {
    const ask = ++live.asked;
    if (!live.library) live.library = (await getJson(LIBRARY_URL)) || {};
    const zone = await getJson(zoneUrl(state.world, state.zone));
    if (ask !== live.asked) return false; // another zone was asked for meanwhile
    live.zone = zone && zone.id ? zone : null;
    live.buildings = live.zone ? buildingsOf(live.zone) : [];
    return true;
  };
}

// What both layers play for a shown state of a loaded zone.
function makeChoose({ live, player, ambience, hush }) {
  const hold = makeMoodHold();
  function music(state, place) {
    const scene = sceneChoice(live.library, state.music_scene);
    live.scene = scene ? scene.folder : null;
    hush("card", live.card && !scene, live.card ? "a cutscene card" : "the card is gone");
    if (scene) return player.play(scene, `${sceneOf(state)}: ${scene.folder}`);
    const choice = trackFor(live.library, live.zone.music, place && place.music, live.mood);
    const where = place ? `inside ${place.name}` : `zone ${live.zone.id}`;
    return player.play(choice, live.mood === "explore" ? where : `${where}, ${live.mood}`);
  }
  return (state) => {
    live.word = state.music || null;
    live.mood = hold(state.music, state);
    if (!live.zone) {
      live.place = null;
      ambience.set({}, `zone ${state.zone} did not load`);
      return player.play(null, `zone ${state.zone} did not load`);
    }
    const cells = heroCells(state);
    const place = placeMusicOf(live.zone, live.buildings, cells);
    live.place = place ? place.name : null;
    const loops = ambienceFor(live.library, live.zone, live.buildings, cells);
    ambience.set(loops, loops.place ? `inside ${loops.place}` : `zone ${live.zone.id}`);
    return music(state, place);
  };
}

export function makeZoneMusic({ player, ambience = SILENT, states, voice, getJson, watchCard }) {
  const live = freshLive();
  const hush = makeHush(player);
  const load = makeLoad(live, getJson);
  const choose = makeChoose({ live, player, ambience, hush });
  hush("menus", true, "the menus");
  ambience.hush(true, "the menus");

  states.onShown(async (state) => {
    if (!state || !state.zone || !state.world) return;
    const key = `${state.world}/${state.zone}`;
    if (key !== live.key) {
      live.key = key;
      live.zone = null;
      live.ready = load(state); // a later state of the same zone waits for this load too
    }
    if ((await live.ready) && key === live.key) choose(state);
  });
  watchCard((shown) => {
    live.card = Boolean(shown);
    hush("card", live.card && !live.scene, shown ? "a cutscene card" : "the card is gone");
  });
  duckUnder(voice, [player, ambience]);

  return {
    inPlay(on) {
      hush("menus", !on, on ? "in play" : "the menus");
      ambience.hush(!on, on ? "in play" : "the menus");
    },
    state: () => ({
      ...player.state(),
      zone: live.zone ? live.zone.id : null,
      place: live.place,
      word: live.word,
      mood: live.mood,
      scene: live.scene,
      ambience: ambience.state(),
    }),
  };
}
