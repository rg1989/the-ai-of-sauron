// The way a figure walks on the board: along the route the server found (round a stall, through a doorway),
// not straight through what stands between. Pure: no three.js, no DOM.
//
//   routePoints(from, goal, path, half) -> [[x, z], ...]
//     from, goal: where the figure's middle is now and where it must end, in squares
//     path: the squares of the server's route ([[x, y], ...], its corner square at each step), or nothing
//     half: half the unit's size in squares (0.5 for one square), from a corner square to the middle
//     The route counts only when it ends on the goal; else the figure goes straight. Steps in one line join.
//   lengthOf(points) -> the length of the route in squares (motion.js walkTime paces a walk by it)
//   pointAt(points, part) -> {x, z, dx, dz, leg}
//     part: 0 to 1 of the whole way; dx, dz: the way the figure heads now; leg: which stretch it is on

const same = (a, b) => Math.abs(a[0] - b[0]) < 1e-6 && Math.abs(a[1] - b[1]) < 1e-6;

// Three points in one line, in that order: the middle one can go.
function inLine(a, b, c) {
  const cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]);
  const ahead = (b[0] - a[0]) * (c[0] - b[0]) + (b[1] - a[1]) * (c[1] - b[1]);
  return Math.abs(cross) < 1e-6 && ahead > 0;
}

export function routePoints(from, goal, path, half = 0.5) {
  const middles = (path || []).map(([x, y]) => [x + half, y + half]);
  const usable = middles.length > 0 && same(middles[middles.length - 1], goal);
  const points = [from];
  for (const point of usable ? middles : [goal]) {
    if (same(point, points[points.length - 1])) continue;
    const n = points.length;
    if (n >= 2 && inLine(points[n - 2], points[n - 1], point)) points[n - 1] = point;
    else points.push(point);
  }
  if (points.length === 1) points.push(goal);
  return points;
}

// The length of a route in squares.
export function lengthOf(points) {
  let whole = 0;
  for (let i = 1; i < points.length; i++) {
    whole += Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]);
  }
  return whole;
}

export function pointAt(points, part) {
  const lengths = points
    .slice(1)
    .map((point, i) => Math.hypot(point[0] - points[i][0], point[1] - points[i][1]));
  const whole = lengths.reduce((sum, length) => sum + length, 0);
  let left = Math.min(1, Math.max(0, part)) * whole;
  let leg = 0;
  while (leg < lengths.length - 1 && left > lengths[leg]) {
    left -= lengths[leg];
    leg += 1;
  }
  const [a, b] = [points[leg], points[leg + 1]];
  const along = lengths[leg] > 0 ? left / lengths[leg] : 1;
  return {
    x: a[0] + (b[0] - a[0]) * along,
    z: a[1] + (b[1] - a[1]) * along,
    dx: b[0] - a[0],
    dz: b[1] - a[1],
    leg,
  };
}
