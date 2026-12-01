// Which music a zone plays, pure (no audio, no DOM). The library is the old game's layout, music/<place>/<mood>/
// <file>.mp3, as the server lists it (GET /music/library.json: {"village/grim": [urls]}). A zone names its music in
// data, `"music": {"place": "village", "explore": "grim", "danger": "dread", "fight": "combat", "boss": "..."}`, and
// a named place indoors may name its own (the inn: place "tavern"); the place's music plays while a hero stands
// inside the building that holds the place's square (the board's own rule of an open building, diorama/open.js
// openIds; the server's is game/rules/sight.py).
//
// The snapshot's word (game/rules/music_mood.py; held against flicker by play/music-mood.js) picks the mood. A
// state falls back along FALLBACK: boss to fight, fight to danger, danger to explore. For each state the place's
// music is asked first, then its zone's; the first folder that holds a track plays. A folder named but empty (a
// track the music sheet plans and nobody made yet) falls back the same way; nothing at all is silence (the content
// check names a folder no sheet plans: game/content/check_music.py). A cutscene may name its own track (the
// snapshot's music_scene). The player (play/music-player.js) only plays what this chooses.
//
//   trackFor(library, zoneMusic, placeMusic, state) -> {folder, tracks: [url]} | null
//   sceneChoice(library, {place, mood} | null) -> {folder, tracks} | null
//   stateChain(state) -> [state, ..., "explore"]
//   placeOf(zone, buildings, heroCells, key) -> the place naming `key` ("music", "ambience") the heroes are inside
//   placeMusicOf(zone, buildings, heroCells) -> {name, music} | null    buildings: diorama/buildings.js buildingsOf

import { openIds } from "../board/diorama/open.js";
import { cellXY } from "../board/diorama/tiles.js";

// state -> the state it falls back to; every chain ends at explore.
const FALLBACK = { boss: "fight", fight: "danger", danger: "explore" };
const EXPLORE = "explore";

export function stateChain(state) {
  const chain = [];
  for (let at = state || EXPLORE; at && !chain.includes(at); at = FALLBACK[at]) chain.push(at);
  if (!chain.includes(EXPLORE)) chain.push(EXPLORE);
  return chain;
}

function named(music, mood) {
  return music && typeof music.place === "string" && typeof music[mood] === "string"
    ? `${music.place}/${music[mood]}`
    : null;
}

function tracksOf(library, folder) {
  return (folder && library && library[folder]) || [];
}

export function trackFor(library, zoneMusic, placeMusic, state = EXPLORE) {
  for (const mood of stateChain(state)) {
    for (const music of [placeMusic, zoneMusic]) {
      const folder = named(music, mood);
      const tracks = tracksOf(library, folder);
      if (tracks.length) return { folder, tracks };
    }
  }
  return null;
}

export function sceneChoice(library, scene) {
  const folder = scene && scene.place && scene.mood ? `${scene.place}/${scene.mood}` : null;
  const tracks = tracksOf(library, folder);
  return tracks.length ? { folder, tracks } : null;
}

export function placeOf(zone, buildings, heroCells, key) {
  const open = openIds(buildings, heroCells || []);
  if (!open.size) return null;
  for (const place of (zone && zone.places) || []) {
    const at = place[key] && cellXY(place.at);
    if (!at) continue;
    const home = buildings.find((b) => b.has.has(`${at[0]},${at[1]}`));
    if (home && open.has(home.id)) return place;
  }
  return null;
}

export function placeMusicOf(zone, buildings, heroCells) {
  const place = placeOf(zone, buildings, heroCells, "music");
  return place ? { name: place.name, music: place.music } : null;
}
