// The way a thing flies from the hand (an arrow, a thrown weapon, a pie): a curve from where it leaves the hand
// to where it meets the target, and, when the blow missed, on from where it is past the target into the ground.
// Pure: no three.js and no DOM. Points are [x, y, z] in squares.
//
//   wayOf(from, to, lift) -> way       a curve that rises `lift` squares over its middle
//   turnedWay(at, heading, to) -> way  from a point, leaving along `heading` (where it flew), curving to `to`
//   pointOf(way, part), headingOf(way, part) -> [x, y, z]    part 0 to 1 of the way
//   lengthOf(way) -> squares (measured along it)
//   pastPoint(from, target, h) -> [x, y, z]   where a miss ends: in the ground behind the target, off to its side
//   flightMs(squares, speed, least) -> ms     how long it flies at `speed` squares a second
//   trailLength(speed, flown, across) -> squares   its speed lines (`across`: how much of its flight the screen
//                                      shows, 0 to 1)

const lerp = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k);

export function wayOf(from, to, lift = 0) {
  const middle = lerp(from, to, 0.5);
  return { p0: from, c: [middle[0], middle[1] + 2 * lift, middle[2]], p1: to };
}

export function turnedWay(at, heading, to) {
  const far = Math.hypot(to[0] - at[0], to[1] - at[1], to[2] - at[2]);
  const n = Math.hypot(...heading) || 1;
  const reach = far * 0.45;
  const c = at.map((v, i) => v + (heading[i] / n) * reach);
  return { p0: at, c, p1: to };
}

export function pointOf(way, part) {
  const f = Math.min(1, Math.max(0, part));
  const a = (1 - f) * (1 - f);
  const b = 2 * (1 - f) * f;
  const c = f * f;
  return [0, 1, 2].map((i) => a * way.p0[i] + b * way.c[i] + c * way.p1[i]);
}

export function headingOf(way, part) {
  const f = Math.min(1, Math.max(0, part));
  return [0, 1, 2].map((i) => 2 * (1 - f) * (way.c[i] - way.p0[i]) + 2 * f * (way.p1[i] - way.c[i]));
}

export function lengthOf(way) {
  let sum = 0;
  let last = way.p0;
  for (let k = 1; k <= 12; k++) {
    const p = pointOf(way, k / 12);
    sum += Math.hypot(p[0] - last[0], p[1] - last[1], p[2] - last[2]);
    last = p;
  }
  return sum;
}

export function pastPoint(from, target, h) {
  const dx = target[0] - from[0];
  const dz = target[2] - from[2];
  const n = Math.hypot(dx, dz) || 1;
  const [ux, uz] = [dx / n, dz / n];
  const side = 0.3 + 0.1 * h;
  const on = 0.55 + 0.25 * h;
  return [target[0] + ux * on - uz * side, 0.06, target[2] + uz * on + ux * side];
}

export function flightMs(squares, speed, least = 120) {
  return Math.max(least, (squares / speed) * 1000);
}

// The speed lines behind a thing in flight: as long as its speed allows, never longer than the way it has flown
// (they grow from the hand), and as long as the screen shows its flight (`across`: 0 end on, 1 across the view).
const TRAIL = 1.3; // squares at most
const END_ON = 0.45; // seen more end on than this (about 27 degrees off the line), no lines at all

export function trailLength(speed, flown, across) {
  if (across < END_ON) return 0;
  return Math.min(TRAIL, 0.12 * speed, Math.max(0, flown)) * across;
}
