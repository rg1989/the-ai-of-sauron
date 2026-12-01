// The play keys, pure. Skip (N) skips the line being spoken, Shift+N everything being told; talk (V) held talks (push to talk); End my turn (no
// key at first) presses End turn; Sneak (Z) presses the panel's Sneak tile (docs/sight-and-sneak.md section 5). The keys are the player's (core/keymap.js, Settings > Keys). None takes a
// letter that is being typed: in the text box, skip works only while the box is empty and a line is speaking, and
// talk, End my turn and Sneak never fire.
//
//   keyAction(event, {typing, boxEmpty, speaking}) -> "skip" | "skipAll" | "talk" | "endTurn" | "sneak" | null

import { actionOf } from "../core/keymap.js";

export function keyAction(event, { typing, boxEmpty, speaking }) {
  const action = actionOf(event);
  if (action === "skip" && event.shiftKey && !typing) return "skipAll";
  if (action === "skip") return !typing || (boxEmpty && speaking) ? "skip" : null;
  if (typing || event.repeat) return null;
  if (["talk", "endTurn", "sneak"].includes(action)) return action;
  return null;
}
