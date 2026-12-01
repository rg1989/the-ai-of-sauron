// The note every screen shows while the party rests (docs/heroes.md section 2, the snapshot's `rest`), under the
// zone's name: "The party takes a short rest" and what may be done meanwhile (rest.js restNote). It goes when the
// rest ends.
//
//   makeRestNote(node) -> {render(state)}

import { make, clear } from "../dom.js";
import { restNote } from "./rest.js";

export function makeRestNote(node) {
  node.hidden = true;
  let shownKind = null;
  return {
    render(state) {
      const note = restNote(state);
      const kind = note ? note.kind : null;
      if (kind === shownKind) return;
      shownKind = kind;
      clear(node);
      node.hidden = !note;
      if (!note) return;
      node.dataset.rest = kind;
      node.append(make("b", { text: note.title }), make("span", { text: note.line }));
    },
  };
}
