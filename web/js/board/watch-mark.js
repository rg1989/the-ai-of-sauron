// What a figure watches, on the ground (docs/sight-and-sneak.md section 5; the owner, 2026-11-17: "a more muted red
// and not checkered. Just semi-transparent ... and the cone of the vision ... should be like another color, and it
// should be visibly a cone"). Two layers under the figures: the squares it can reach in one turn (`walks`), a flat,
// muted, see-through red with a thin soft edge; over them its vision in pale gold, drawn as smooth shapes from the
// server's squares (watch-cone.js, watch-vision.js): the cone, the stronger sneaking cone inside it, and the faint
// hearing ring all round. Red is only the walk, gold only the vision. It eases in when set and fades out when taken
// away; every square is the server's answer as it came (GET /api/watch).
//
//   makeWatchMark(stage) -> {setWatch(watch | null, centre), frame(t)}   centre: the figure's middle [x, y] (squares)
//   easeWatch(shown, goal, ms) -> the opacity after `ms` more ms (in WATCH_IN_MS, out WATCH_OUT_MS)
//   WATCH_LOOKS   {walks: {colour, fill, edge, edgeWidth, glow}, vision: {colour, ring, ringEdge, cone, coneEdge,
//                 sneak, sneakEdge}}

import { makeAreaLayer } from "./area-mark.js";
import { makeVisionLayer } from "./watch-vision.js";
import { visionShapes } from "./watch-cone.js";
import { ORDER } from "./order.js";

export const WATCH_IN_MS = 140;
export const WATCH_OUT_MS = 240;
export const WATCH_LOOKS = {
  walks: { colour: "#96372d", fill: 0.33, edge: 0.4, edgeWidth: 3, glow: 0 },
  vision: {
    colour: "#ffe6a0",
    ring: 0.1,
    ringEdge: 0.3,
    cone: 0.24,
    coneEdge: 0.85,
    sneak: 0.26,
    sneakEdge: 0.9,
  },
};

export function easeWatch(shown, goal, ms) {
  if (goal > shown) return Math.min(goal, shown + ms / WATCH_IN_MS);
  return Math.max(goal, shown - ms / WATCH_OUT_MS);
}

export function makeWatchMark(stage) {
  const walks = makeAreaLayer(stage, ORDER.marks + 0.01, WATCH_LOOKS.walks);
  const vision = makeVisionLayer(stage, ORDER.marks + 0.02, WATCH_LOOKS.vision);
  const has = { walks: false, vision: false };
  let goal = 0;
  let shown = 0;
  let last = null;

  // A new watch is painted at once; none keeps the old picture while it fades.
  function setWatch(watch, centre) {
    goal = watch ? 1 : 0;
    if (!watch) return;
    has.walks = Boolean(watch.walks && watch.walks.length);
    walks.show(has.walks ? watch.walks : null, WATCH_LOOKS.walks.colour);
    vision.show(centre ? visionShapes(watch, centre) : null, WATCH_LOOKS.vision.colour);
    has.vision = vision.mesh.visible;
  }

  function frame(t) {
    const ms = last === null ? 0 : Math.max(0, t - last);
    last = t;
    shown = easeWatch(shown, goal, ms);
    for (const [layer, on] of [
      [walks, has.walks],
      [vision, has.vision],
    ]) {
      layer.mesh.visible = on && shown > 0;
      layer.material.opacity = shown;
    }
  }

  return { setWatch, frame };
}
