// The straight lines of the name plates' ties, pure (plate-crowd.js prices them; labels.js draws them).
//
//   tieOf(box, anchor) -> {x1, y1, x2, y2} | null   the tie from its figure's point to the plate (plate-ease.js)
//   enters(line, box) -> 0..1 | null                how far along the line it first enters the box (null: never);
//                                                   the box may lean (plate-boxes.js)
//   insideOf(line, box) -> px                       how much of the line lies inside the box
//   crosses(a, b) -> bool                           two lines cross
//   stopAt(from, to, box) -> {x, y}                 the point where the line from `from` toward `to` enters the
//                                                   box, a px short of it (a dashed tie that runs behind a body)

import { upright } from "./plate-boxes.js";
import { tieLine } from "./plate-ease.js";

export const tieOf = tieLine;

// Liang-Barsky: the part of the line inside the box, [from, to] along it (0..1), or null. A leaning box
// (plate-boxes.js) is upright in its own frame, and a line keeps its parts there.
function within(seen, box) {
  const line = upright(seen, box);
  const dx = line.x2 - line.x1;
  const dy = line.y2 - line.y1;
  const sides = [
    [-dx, line.x1 - box.l],
    [dx, box.r - line.x1],
    [-dy, line.y1 - box.t],
    [dy, box.b - line.y1],
  ];
  let t0 = 0;
  let t1 = 1;
  for (const [p, q] of sides) {
    if (p === 0) {
      if (q < 0) return null;
      continue;
    }
    const r = q / p;
    if (p < 0) t0 = Math.max(t0, r);
    else t1 = Math.min(t1, r);
    if (t0 > t1) return null;
  }
  return [t0, t1];
}

export function enters(line, box) {
  return within(line, box)?.[0] ?? null;
}

// How many px of the line lie inside the box.
export function insideOf(line, box) {
  const part = within(line, box);
  if (!part) return 0;
  return (part[1] - part[0]) * Math.hypot(line.x2 - line.x1, line.y2 - line.y1);
}

const side = (ax, ay, bx, by, cx, cy) => Math.sign((bx - ax) * (cy - ay) - (by - ay) * (cx - ax));

export function crosses(a, b) {
  const one = side(a.x1, a.y1, a.x2, a.y2, b.x1, b.y1) * side(a.x1, a.y1, a.x2, a.y2, b.x2, b.y2);
  const two = side(b.x1, b.y1, b.x2, b.y2, a.x1, a.y1) * side(b.x1, b.y1, b.x2, b.y2, a.x2, a.y2);
  return one < 0 && two < 0;
}

export function stopAt(from, to, box) {
  const line = { x1: from.x, y1: from.y, x2: to.x, y2: to.y };
  const t = enters(line, box) ?? 1;
  const long = Math.hypot(to.x - from.x, to.y - from.y) || 1;
  const part = Math.max(0, t - 1 / long);
  return { x: from.x + (to.x - from.x) * part, y: from.y + (to.y - from.y) * part };
}
