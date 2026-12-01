// The cutaway of the close camera on the board (cutaway.js): each frame the line from the eye to the look point is
// measured, and each building, tree and tall set piece asks whether it stands in the way (houses.js, set-pieces.js,
// cutouts.js take themselves away as whole pieces; no shader cuts anything).
//
//   makeCutView() -> {frame(stage, view), cuts(box, was) -> bool}
//     was: the piece is cut now (it stays cut a little further off the line: no flicker at the rim)

import { distFor } from "../camera.js";
import { STAY, boxCut, closeness, cutOf, throughness } from "./cutaway.js";

const FOCUS_HIGH = 0.6; // squares over the ground: the middle of what a close camera looks at

export function makeCutView() {
  let cut = { on: 0, through: 0 };

  function frame(stage, view) {
    const size = stage.size();
    const across = view.dist / distFor(1, size) || 99;
    const eye = stage.camera.position;
    const focus = [view.x, FOCUS_HIGH, view.y];
    cut = cutOf([eye.x, eye.y, eye.z], focus, closeness(across), throughness(across));
  }

  const cuts = (box, was = false) => boxCut(cut, box, was ? STAY : 1);
  return { frame, cuts };
}
