// The table settings of the lobby (docs/SPEC.md 5a, docs/notes/dm-style.md): the difficulty under the heroes and the
// DM's style sliders (ui/dm-style.js) in the "DM style" fold beside it; a mature act's scenes are the adult slider's
// top steps. A refusal of either is the lobby's note; a change the server takes clears it. No agreement box (the
// owner, 2026-11-22: "assume we're all adults").
//
//   makeLobbyFoot({post, meId()}) -> {render(state)}   reads #lobbyDifficulty, #lobbyStyle, #lobbyNote

import { byId } from "./dom.js";
import { makeDifficulty } from "./difficulty.js";
import { makeDmStyle } from "./dm-style.js";

export function makeLobbyFoot({ post, meId }) {
  const note = byId("lobbyNote");
  const onRefuse = (text) => (note.textContent = text);
  const onAccept = () => (note.textContent = "");
  const parts = [
    makeDifficulty({ root: byId("lobbyDifficulty"), post, meId, onRefuse, onAccept }),
    makeDmStyle({ root: byId("lobbyStyle"), post, meId, onRefuse, onAccept }),
  ];
  return { render: (state) => parts.forEach((part) => part.render(state)) };
}
