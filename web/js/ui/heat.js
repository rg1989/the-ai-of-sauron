// How a mature act's intimate scenes are told (docs/notes/mature.md, point 2), from the snapshot's "mature" block:
// the calm note "Scenes: <Name>" once for each change of its heat. The host sets the scenes with the adult slider of
// the DM's style (ui/dm-style.js; its Veiled and Explicit steps), or with POST /api/heat.
//
//   makeHeatNote(show(text)) -> {hello(data), beat(data)}   the calm note "Scenes: <Name>", once for each change

import { makeLevelNote } from "./level-control.js";

const LABEL = "Scenes";

function read(state) {
  const mature = state.mature;
  return mature && mature.heat ? { level: mature.heat, levels: mature.heats || [] } : null;
}

export function makeHeatNote(show) {
  return makeLevelNote({ show, what: "heat", label: LABEL, read });
}
