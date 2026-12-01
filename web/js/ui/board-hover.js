// The pointer over the board on the play screen, wired: the name label (ui/hover-label.js, ui/hover-text.js), the
// squares of the chosen cone or cube on a foe (ui/area-preview.js), and, with Shift held over a figure that is not
// a hero, what it watches (ui/sight-watch.js, docs/sight-and-sneak.md section 5). Shift is heard on the window
// (held, let go, the window losing the focus) and read again from each pointer move, so a Shift pressed while
// another window had the focus counts too.
//
//   wireBoardHover({canvas, tip, boardView, latest(), seat(), chosenAttack(), get(url), target?})
//     -> {label, sight}   boardView: ui/board-view.js (hoverAt, area, watch); get: net/api.js getJson;
//     target: where the keys are heard (the window)

import { makeHoverLabel } from "./hover-label.js";
import { hoverText } from "./hover-text.js";
import { previewArea } from "./area-preview.js";
import { makeSightWatch, wireSightKeys } from "./sight-watch.js";

export function wireBoardHover({
  canvas,
  tip,
  boardView,
  latest,
  seat,
  chosenAttack,
  get,
  target = globalThis,
}) {
  const sight = makeSightWatch({ get, show: (watch) => boardView.watch(watch), latest });
  let label = null;
  // Shift held or let go: the label's "Hold Shift" line shows only while it is up.
  const press = (down) => {
    const was = sight.held();
    sight.shift(down);
    if (label && was !== sight.held()) label.refresh();
  };
  wireSightKeys(target, { shift: press });
  canvas.addEventListener("pointermove", (event) => press(Boolean(event.shiftKey)));
  label = makeHoverLabel(canvas, {
    tip,
    find: (px, py) => sight.point(boardView.hoverAt(px, py)),
    text: (found) => {
      const attack = chosenAttack();
      boardView.area(previewArea(found, attack)); // a cone's or a cube's squares (docs/heroes.md section 8)
      return hoverText(found, { state: latest(), seat: seat(), attack, shift: sight.held() });
    },
  });
  return { label, sight };
}
