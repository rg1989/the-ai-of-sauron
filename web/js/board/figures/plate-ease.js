// A name plate that must change place glides there with a short ease, never a jump; a plate that had to move
// away from its figure is tied to it by a thin line (plate-crowd.js marks it). Pure: labels.js draws.
//
//   PLATE_EASE_MS, easeMs(distance) -> ms   the glide takes a little longer on a longer way, gentle at both ends
//   makeEase() -> {boxAt(id, key, now, boxOf, still) -> box | null, forget(id)}
//     the box to draw this frame for a plate whose place is `key` ("hidden": null); boxOf(key) -> its box this
//     frame (plate-spots.js spotBox for that figure). A plate that changes place glides from where it was drawn,
//     even when it was still gliding (it never jumps), and follows its figure as it glides. A plate seen for the
//     first time, shown again after it was hidden, or with reduced motion (still) is at its place at once.
//   blendBox(a, b, part) -> the box part of the way from a to b
//   tieLine(box, anchor) -> {x1, y1, x2, y2} | null   from the figure's point to the nearest edge of its plate;
//     null when the plate sits at that point

export const PLATE_EASE_MS = 170;
const MS_PER_PX = 0.4; // a longer way takes a little longer...
const MOST_MS = 340; // ...up to this
const TOUCH = 8; // px: a plate this near its figure's point needs no tie

// Gentle at both ends (a fast start reads as a jump on a long way).
const smooth = (x) => x * x * (3 - 2 * x);

export function easeMs(distance) {
  return Math.min(MOST_MS, PLATE_EASE_MS + distance * MS_PER_PX);
}
const minus = (a, b) => ({ l: a.l - b.l, r: a.r - b.r, t: a.t - b.t, b: a.b - b.b });
const plus = (a, d) => ({ l: a.l + d.l, r: a.r + d.r, t: a.t + d.t, b: a.b + d.b });

export function makeEase() {
  const known = new Map(); // id -> {key, from, since, shift, last}

  // A new place: the glide starts where the plate was drawn, kept as a shift from its old place's box (so it
  // moves with the figure).
  function start(was, key, now, boxOf) {
    const old = boxOf(was.key);
    const from = was.last || old;
    const target = boxOf(key);
    const ms = easeMs(Math.hypot(target.l - from.l, target.t - from.t));
    return { key, from: was.key, since: now, ms, shift: minus(from, old), last: was.last };
  }

  function boxAt(id, key, now, boxOf, still = false) {
    const was = known.get(id);
    if (key === "hidden") {
      known.set(id, { key });
      return null;
    }
    const target = boxOf(key);
    if (!was || was.key === "hidden" || still) {
      known.set(id, { key, from: null, last: target });
      return target;
    }
    if (was.key !== key) known.set(id, start(was, key, now, boxOf));
    const one = known.get(id);
    const raw = one.from ? (now - one.since) / one.ms : 1;
    if (raw >= 1) {
      one.from = null;
      one.last = target;
      return target;
    }
    const from = plus(boxOf(one.from), one.shift);
    one.last = blendBox(from, target, smooth(Math.max(0, raw)));
    return one.last;
  }

  return { boxAt, forget: (id) => known.delete(id) };
}

export function blendBox(a, b, part) {
  const mix = (x, y) => x + (y - x) * part;
  return { l: mix(a.l, b.l), r: mix(a.r, b.r), t: mix(a.t, b.t), b: mix(a.b, b.b) };
}

export function tieLine(box, anchor) {
  const x = Math.max(box.l, Math.min(box.r, anchor.x));
  const y = anchor.y <= box.t ? box.t : anchor.y >= box.b ? box.b : anchor.y;
  if (Math.hypot(x - anchor.x, y - anchor.y) < TOUCH) return null;
  return { x1: anchor.x, y1: anchor.y, x2: x, y2: y };
}
