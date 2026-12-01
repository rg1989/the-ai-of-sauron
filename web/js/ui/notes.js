// The calm notes at the top of every screen that follow the stream on arrival: the difficulty's ("Difficulty:
// Hard") and a mature act's heat ("Scenes: Explicit"), each once for each beat after the state the page loaded with.
// (A bond's note is its beat's own `notes`, shown as the beat plays; a quest's once its reply has played:
// ui/quest-note.js.)
//
//   makeNotes(show(text)) -> {hello(data), beat(data)}

import { makeDifficultyNote } from "./difficulty.js";
import { makeHeatNote } from "./heat.js";

export function makeNotes(show) {
  const notes = [makeDifficultyNote(show), makeHeatNote(show)];
  return {
    hello: (data) => notes.forEach((note) => note.hello(data)),
    beat: (data) => notes.forEach((note) => note.beat(data)),
  };
}
