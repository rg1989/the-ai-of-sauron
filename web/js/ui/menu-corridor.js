// The safe corridor to an open submenu, pure geometry (the critic: a slow hand moving from "Spells" down to the
// submenu's lowest row crossed Shove and Steal, and the submenu closed under it). While the pointer moves inside the
// triangle from its last position to the submenu's two near corners it is heading for the submenu, and the rows it
// crosses on the way neither close the submenu nor open another (ui/context-submenu.js).
//
//   inTriangle(p, a, b, c) -> bool        p on an edge counts as inside; the corners may go either way round
//   headingTo(last, now, box, side) -> bool   last, now: {x, y}, the pointer's last and present positions; box: the
//     submenu's {left, right, top, bottom}; side: "right" (it opens to the right of the menu) or "left"

function cross(o, a, b) {
  return (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x);
}

export function inTriangle(p, a, b, c) {
  const one = cross(a, b, p);
  const two = cross(b, c, p);
  const three = cross(c, a, p);
  const below = one < 0 || two < 0 || three < 0;
  const above = one > 0 || two > 0 || three > 0;
  return !(below && above);
}

function nearCorners(box, side) {
  const x = side === "left" ? box.right : box.left;
  return [
    { x, y: box.top },
    { x, y: box.bottom },
  ];
}

export function headingTo(last, now, box, side) {
  if (!last || !now || !box) return false;
  if (last.x === now.x && last.y === now.y) return false; // standing still heads nowhere
  const [top, bottom] = nearCorners(box, side);
  return inTriangle(now, last, top, bottom);
}
