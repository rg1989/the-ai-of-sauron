// Settings > Game (docs/SPEC.md 5a and 5b): the table's difficulty, the same control as the lobby's
// (ui/difficulty.js), and the DM's style sliders (ui/dm-style.js; a mature act's scenes are the adult slider's top
// steps), from the newest snapshot. Every player has the tab: the host chooses, anyone else reads the difficulty as
// a line ("Difficulty: Easy") and the sliders locked, so a guest in play sees them here (docs/notes/loose-ends.md,
// piece 4c). The lead line names the settings shown and when each holds. A snapshot without the difficulty (no story
// chosen yet) says so.
//
//   makeGameTab({pane, post, isHost(), toast(text, options)}) -> {render(state)}

import { make } from "../dom.js";
import { makeDifficulty } from "../difficulty.js";
import { makeDmStyle } from "../dm-style.js";
import { lead } from "./parts.js";

const PLAIN = "The difficulty, for the whole table: a change holds from the next roll, also in a fight.";
const STYLED =
  "Two settings for the whole table: the difficulty, which holds from the next roll, also in a fight, and the " +
  "DM's style, how the DM tells the story (in a story for adults, also its intimate scenes), which holds from " +
  "its next answer.";

export function makeGameTab({ pane, post, isHost, toast }) {
  const root = make("div", { className: "difficulty in-settings" });
  const none = make("p", {
    className: "set-note",
    text: "Choose a story first: the difficulty belongs to a game.",
  });
  const styleRoot = make("div", { className: "dm-style in-settings" });
  const said = lead(PLAIN);
  pane.append(said, root, none);
  pane.append(styleRoot);
  const shared = { post, meId: () => null, host: isHost, onRefuse: (text) => toast(text) };
  const difficulty = makeDifficulty({ root, ...shared });
  const sliders = makeDmStyle({ root: styleRoot, ...shared }); // the DM's style, a mature act's scenes in it

  function render(state) {
    difficulty.render(state);
    sliders.render(state);
    said.textContent = state && state.style ? STYLED : PLAIN;
    none.hidden = Boolean(state && state.difficulty && state.difficulty.level);
  }

  return { render };
}
