// Which ambience plays, pure (no audio, no DOM). A zone names its loop, `"ambience": "winter-wind"`, filed at
// music/ambience/<name>/ (the server lists it as the folder "ambience/<name>"); a named place indoors may name its
// own (`"ambience": "hearth"`). Outdoors the zone's loop plays open. While the party is inside a building (the
// board's open rule, diorama/open.js openIds: a hero stands in it; the same rule as the music's place) the zone's
// loop is muffled (play/ambience-graph.js), and the loop of the place inside, if it names one, plays as well. A
// name with no loop in the library is silence (the first campaign's old words "meadow" and "mine").
//
//   ambienceFor(library, zone, buildings, heroCells)
//     -> {outdoor: {folder, tracks} | null, muffled, indoor: {folder, tracks} | null, place: name | null}

import { openIds } from "../board/diorama/open.js";
import { placeOf } from "./music-choice.js";

function loop(library, name) {
  if (typeof name !== "string" || !name) return null;
  const folder = `ambience/${name}`;
  const tracks = (library && library[folder]) || [];
  return tracks.length ? { folder, tracks } : null;
}

export function ambienceFor(library, zone, buildings, heroCells) {
  const cells = heroCells || [];
  const place = placeOf(zone, buildings, cells, "ambience");
  return {
    outdoor: loop(library, zone && zone.ambience),
    muffled: openIds(buildings, cells).size > 0,
    indoor: place ? loop(library, place.ambience) : null,
    place: place ? place.name : null,
  };
}
