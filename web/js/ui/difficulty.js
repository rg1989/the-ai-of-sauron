// The table's difficulty (docs/SPEC.md 5a), from the snapshot's "difficulty" block: {level, levels: [{id, name,
// about}]}, shown and chosen as every table level is (ui/level-control.js): the host's buttons, "Difficulty: <Name>"
// for anyone else, the about line for both. The same module stands in the lobby and in Settings > Game.
//
//   makeDifficulty({root, post, meId(), host?(), onRefuse(text, at), onAccept?()}) -> {render(state)}
//   makeDifficultyNote(show(text)) -> {hello(data), beat(data)}   the calm note "Difficulty: <Name>", once for
//                                     each change beat after the state the page loaded with
//   difficultyName(block, level) -> name

import { levelName, makeLevelControl, makeLevelNote } from "./level-control.js";

const read = (state) => state.difficulty;

export const difficultyName = levelName;

export function makeDifficulty(parts) {
  return makeLevelControl({ ...parts, read, route: "difficulty", label: "Difficulty" });
}

export function makeDifficultyNote(show) {
  return makeLevelNote({ show, what: "difficulty", label: "Difficulty", read });
}
