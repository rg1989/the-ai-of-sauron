// Boxes on the screen that may lean, pure. A figure away from the screen's middle leans on the screen (the
// board's camera has perspective), so the box of its body leans with it: {l, t, r, b, lean, y0}, whose sides
// stand lean * (y - y0) px further right at the height y (l and r hold at y0, its base front). A box with no lean
// stands upright (a plate, a part kept clear, a number's lane). The tests are exact for a leaning box: its top and
// bottom stay level, only its sides slant.
//
//   leaning(k, t, b, [x0, y0], [x1, y1]) -> box   from t to b, k px either side of the line through the two
//                                     points (the first is where l and r hold); upright from one to the other
//                                     when the line lies nearly flat
//   shiftAt(box, y) -> px             how far its sides stand right of l and r at the height y
//   inside(p, box) -> bool
//   depthIn(p, box) -> px             how deep a point lies inside the box, to its nearest side (0: not inside)
//   overlaps(a, b) -> bool            either or both may lean
//   grow(box, by) -> box              by px wider on every side (less when by < 0)
//   upright(line, box) -> line        the line {x1, y1, x2, y2} in the box's upright frame (plate-lines.js): a
//                                     point is inside the box where it is inside {l, t, r, b} there

const MOST_LEAN = 1; // px sideways a px up: past this a figure lies nearly flat on the screen (seen from high)

// Lying nearly flat (the camera looks down from high, the figure is off the middle), the box is upright and
// wide: it then holds the figure from end to end and little else, and a box whose sides slant further would
// reach far beyond the figure's ends at its top and bottom.
export function leaning(k, t, b, [x0, y0], [x1, y1]) {
  const lean = y1 === y0 ? 0 : (x1 - x0) / (y1 - y0);
  if (Math.abs(lean) > MOST_LEAN)
    return { l: Math.min(x0, x1) - k, r: Math.max(x0, x1) + k, t, b, lean: 0, y0 };
  return { l: x0 - k, r: x0 + k, t, b, lean, y0 };
}

export function shiftAt(box, y) {
  return box.lean ? box.lean * (y - box.y0) : 0;
}

export function inside(p, box) {
  const x = p.x - shiftAt(box, p.y);
  return x > box.l && x < box.r && p.y > box.t && p.y < box.b;
}

export function depthIn(p, box) {
  if (!inside(p, box)) return 0;
  const x = p.x - shiftAt(box, p.y);
  return Math.min(x - box.l, box.r - x, p.y - box.t, box.b - p.y);
}

// Over the heights both span, a's sides move against b's as a straight line, so the two meet at some height
// when they meet anywhere over that span.
export function overlaps(a, b) {
  const y1 = Math.max(a.t, b.t);
  const y2 = Math.min(a.b, b.b);
  if (!(y1 < y2)) return false;
  const d1 = shiftAt(a, y1) - shiftAt(b, y1);
  const d2 = shiftAt(a, y2) - shiftAt(b, y2);
  return a.l + Math.min(d1, d2) < b.r && a.r + Math.max(d1, d2) > b.l;
}

export function grow(box, by) {
  return { ...box, l: box.l - by, r: box.r + by, t: box.t - by, b: box.b + by };
}

export function upright(line, box) {
  if (!box.lean) return line;
  return {
    x1: line.x1 - shiftAt(box, line.y1),
    y1: line.y1,
    x2: line.x2 - shiftAt(box, line.y2),
    y2: line.y2,
  };
}
