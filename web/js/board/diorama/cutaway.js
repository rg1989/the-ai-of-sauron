// The close camera's cutaway, as in Baldur's Gate 3 and Divinity: a building, a tree or a tall set piece (a stage
// backdrop, the maypole) that stands between the eye and the square the camera looks at is taken away as one whole
// piece: a building lifts its roof off and sinks its walls on the camera's side, a tree or a piece fades out whole.
// Never a dithered hole, never the ground, a low thing (a barrel, the well, a crystal), a figure or the building the
// look point stands in, unless the eye looks through the whole of it at its far side (a door seen from behind). When unsure it cuts nothing: an occluded view is better than a cut-up one. Pure.
//
//   closeness(across) -> 0 to 1        how strongly the camera cuts at that many squares across the view
//   cutOf(eye, focus, close, through) -> cut   eye, focus: [x, height, z]; cut: {from, to, radius, on, through}
//                                      through: whether the building looked at may be cut (throughness(across))
//   throughness(across) -> 0 or 1      a building seen through at its far side is cut up to play distance
//   boxCut(cut, box, wide = 1) -> bool that box stands in the way: box {x0, x1, z0, z1, top}; wide: the radius made
//                                      that much wider (a piece already cut stays cut a little longer: no flicker)
//   fadeStep(level, cutNow, dt) -> 0 to 1   how far a piece is faded out, one frame of dt ms later
//   STAY                               the wide a piece already cut is tested with
//   FADE_MS                            how long a piece takes to fade out or back in

export const RADIUS = 0.9; // squares round the line of sight
export const STAY = 1.6;
export const FADE_MS = 260;
const MARGIN = 0.9; // squares before the look point where the cut stops: the thing looked at stays whole
const LOW = 1.2; // a thing no taller than this is never cut
const THROUGH_FAR = 18; // squares across: up to play distance
const THROUGH = 2.2;
const EDGE = 1.2; // squares from a building's edge: a door square // squares of the building looked at the line of sight crosses before the look point: in the way
const NEAR = 7; // squares across: cut fully
const FAR = 9.5; // squares across: no cut

export function closeness(across) {
  const k = Math.min(1, Math.max(0, (FAR - across) / (FAR - NEAR)));
  return k * k * (3 - 2 * k);
}

export function cutOf(eye, focus, close, through = close) {
  return { from: eye, to: focus, radius: RADIUS, on: close, through };
}

// Seen through, the building looked at is cut up to play distance (squares across).
export const throughness = (across) => (across <= THROUGH_FAR ? 1 : 0);

const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

export function boxCut(cut, box, wide = 1) {
  if (box.top <= LOW) return false;
  const [fx, , fz] = cut.to;
  const axis = sub(cut.to, cut.from);
  const len = Math.hypot(...axis);
  const dir = axis.map((v) => v / len);
  if (fx >= box.x0 && fx <= box.x1 && fz >= box.z0 && fz <= box.z1) return seenThrough(cut, box, len, dir);
  if (!(cut.on > 0.5)) return false;
  const middle = [(box.x0 + box.x1) / 2, box.top / 2, (box.z0 + box.z1) / 2];
  const t = clamp(dot(sub(middle, cut.from), dir), 0, len);
  const onAxis = cut.from.map((v, i) => v + dir[i] * t);
  const near = [
    clamp(onAxis[0], box.x0, box.x1),
    clamp(onAxis[1], 0, box.top),
    clamp(onAxis[2], box.z0, box.z1),
  ];
  const along = dot(sub(near, cut.from), dir);
  const off = sub(
    sub(near, cut.from),
    dir.map((v) => v * along),
  );
  return along < len - MARGIN && Math.hypot(...off) < cut.radius * wide;
}

// The building looked at is cut only when seen through the whole of it at a door on its far side; a look point
// deep inside a shut building leaves it shut.
function seenThrough(cut, box, len, dir) {
  const [fx, , fz] = cut.to;
  const edge = Math.min(fx - box.x0, box.x1 - fx, fz - box.z0, box.z1 - fz) <= EDGE;
  const may = edge && (cut.on > 0.5 || (cut.through ?? 0) > 0.5);
  return may && len - entering(cut.from, dir, box) > THROUGH;
}

// How far along the line of sight it enters the box (slabs in x, height and z).
function entering(from, dir, box) {
  let enter = 0;
  const spans = [
    [box.x0, box.x1],
    [0, box.top],
    [box.z0, box.z1],
  ];
  spans.forEach(([lo, hi], i) => {
    if (Math.abs(dir[i]) < 1e-9) return;
    const a = (lo - from[i]) / dir[i];
    const b = (hi - from[i]) / dir[i];
    enter = Math.max(enter, Math.min(a, b));
  });
  return enter;
}

export function fadeStep(level, cutNow, dt) {
  const step = Math.max(0, dt) / FADE_MS;
  return cutNow ? Math.min(1, level + step) : Math.max(0, level - step);
}
