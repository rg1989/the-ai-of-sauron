// The shapes of a figure's vision on the ground, pure (docs/sight-and-sneak.md section 5; the owner, 2026-11-17:
// "the cone of the vision doesn't need to follow the squares specifically, it should be as close as possible to
// them ... it should be visibly a cone"). Rays leave the figure's middle every few degrees across its cone; each
// ends at the last point along it that lies on one of the server's squares (a barrel it sees past does not cut it;
// a wall, past which it sees nothing, does), at most at its reach. A ray cut only in its last part square runs on
// to the reach: the squares are "middle within sight", so an open cone is a clean arc. The page reads the given
// squares only; it computes no rule (the server's GET /api/watch answer is the truth).
//
//   visionShapes(watch, centre) -> {cone, sneak, ring}   each a polygon [[x, y], ...] in squares, or null
//     cone: the apex then the ray ends across `cone` degrees round `facing` (0 north = -y, 90 east, 180 south), out
//     to `sight`, over `sees`; sneak: the same over the `sneak` squares, out to the farthest of them; ring: the
//     hearing ring, a closed outline all round over `sees`, out to the farthest square seen outside the cone
//     (null when there is none, or the cone is a full circle)
//   rayEnd(centre, degrees, reach, has) -> [x, y]   has: a Set of "x,y"
//   bearingOf(from, to) -> degrees, 0 north, clockwise

const STEP = 2; // degrees between the cone's rays
const RING_STEP = 4;
const SAMPLE = 0.05; // squares between the points tried along a ray
const LAST_PART = 0.75; // a ray cut no nearer than this to its reach runs on to it
const FULL = 360;

const keyOf = (x, y) => `${x},${y}`;

export function bearingOf(from, to) {
  const degrees = (Math.atan2(to[0] - from[0], -(to[1] - from[1])) * 180) / Math.PI;
  return (degrees + FULL) % FULL;
}

function along(centre, degrees, t) {
  const r = (degrees * Math.PI) / 180;
  return [centre[0] + Math.sin(r) * t, centre[1] - Math.cos(r) * t];
}

export function rayEnd(centre, degrees, reach, has) {
  const own = keyOf(Math.floor(centre[0]), Math.floor(centre[1]));
  let last = 0;
  for (let t = SAMPLE; t <= reach + 1e-9; t += SAMPLE) {
    const [x, y] = along(centre, degrees, t);
    const key = keyOf(Math.floor(x), Math.floor(y));
    if (key === own || has.has(key)) last = t;
  }
  const end = last >= reach - LAST_PART ? reach : last;
  return along(centre, degrees, end);
}

function fan(centre, from, width, step, reach, has) {
  const count = Math.max(1, Math.ceil(width / step));
  const ends = [];
  for (let i = 0; i <= count; i += 1) ends.push(rayEnd(centre, from + (width * i) / count, reach, has));
  return ends;
}

function farthest(centre, cells) {
  return cells.reduce(
    (most, [x, y]) => Math.max(most, Math.hypot(x + 0.5 - centre[0], y + 0.5 - centre[1])),
    0,
  );
}

function offCone(watch, centre, [x, y]) {
  const off = Math.abs(((bearingOf(centre, [x + 0.5, y + 0.5]) - watch.facing + 540) % FULL) - 180);
  return off > watch.cone / 2 + 1e-6;
}

function coneOf(watch, centre, cells, reach) {
  if (!cells.length || !(reach > 0)) return null;
  const has = new Set(cells.map(([x, y]) => keyOf(x, y)));
  const width = Math.min(FULL, watch.cone);
  const ends = fan(centre, watch.facing - width / 2, width, STEP, reach, has);
  return width >= FULL ? ends : [centre, ...ends];
}

function ringOf(watch, centre, sees) {
  if (watch.cone >= FULL) return null;
  const behind = sees.filter((cell) => offCone(watch, centre, cell));
  if (!behind.length) return null;
  const has = new Set(sees.map(([x, y]) => keyOf(x, y)));
  return fan(centre, 0, FULL - RING_STEP, RING_STEP, farthest(centre, behind), has);
}

export function visionShapes(watch, centre) {
  const sees = watch.sees || [];
  const sneak = watch.sneak || [];
  return {
    cone: coneOf(watch, centre, sees, watch.sight),
    sneak: coneOf(watch, centre, sneak, farthest(centre, sneak)),
    ring: ringOf(watch, centre, sees),
  };
}
