// A chosen entry and the board, pure (docs/action-panel.md section 5.1). While an entry is chosen the pointer is a
// targeting cursor: `cast` for a spell (a rune ring), `aim` for a weapon attack, a common move or a feature (a
// crosshair with a blade). It may be used on a foe (an entry aimed at a foe; never a foe a chosen cone or cube
// cannot reach) or on the party, the hero itself too (an entry aimed at a friend: a heal, a buff). A click anywhere
// else does nothing but say how to go on. The server still answers every use: this only says what a click asks.
//
//   targeting(attack) -> bool             the chosen entry is being aimed: usable, and it aims at somebody
//   reticleOf(attack) -> "cast" | "aim"
//   mayTarget(attack, figure) -> bool     figure: the snapshot's figure under the pointer, or null
//   LET_GO_HINT                           the soft toast of a click that uses nothing

import { aimOf } from "./attacks.js";
import { outOfReach } from "./area-preview.js";

export const LET_GO_HINT = "Choose a target, or right-click to let go.";

const PARTY = ["hero", "friend"];
const SPELLS = ["cantrip", "spell"];

export function targeting(attack) {
  return Boolean(attack && !attack.spent && aimOf(attack) !== "self");
}

export function reticleOf(attack) {
  return SPELLS.includes(attack.group) || attack.kind === "spell" ? "cast" : "aim";
}

export function mayTarget(attack, figure) {
  if (!attack || !figure) return false;
  if (aimOf(attack) === "friend") return PARTY.includes(figure.side);
  return figure.side === "foe" && !outOfReach(attack, figure.id);
}
