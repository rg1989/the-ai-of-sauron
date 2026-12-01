// The outline of a mass (rock, a drop) as smooth loops, not a staircase of square edges. Pure: no three.js, no DOM.
//
// The loops run along the sides of the squares, then are evened out and rounded (Chaikin's corner cutting), so a
// straight run of squares stays a straight wall on the squares' side, a staircase of squares becomes a slope and
// every corner a curve. The walls, the
// top of a rock and the hole a drop cuts in the ground are all made from the same loops, so they meet.
//
//   loopsOf(isMass, W, H, {outside, join}) -> [[[x, z], ...]]   closed loops round the masses of a map of W by H
//                             squares; isMass(x, y) for a square inside the map; outside: whether the squares past
//                             the map are of the mass (a drop goes on past the map's edge, rock does not); join:
//                             where two squares of the mass touch only at a corner, they are one mass (true) or two
//                             (false). Each loop keeps the mass on the same side: outer loops have a negative area,
//                             the loops round holes in a mass a positive one (areaOf)
//   smooth(loop, times) -> loop                 the loop with its corners cut `times` times
//   areaOf(loop) -> the signed area
//   wallsOf(loops, {from, to, period, inward, W, H}) -> {positions, uvs, normals, index, looks: [[x, y]]}
//                             one upright quad per stretch of a loop, from height `from` to `to`; it faces away from
//                             the mass, or into it with `inward` (the side of a drop); its painting repeats every
//                             `period` squares along the loop; edge: false leaves out the stretches along the map's
//                             own edge (a drop's land ends at the board's frame); looks: per quad, the square it
//                             looks at, for its fog (the square off the mass; the square of the mass at the map's edge)
//   containsPoint(loop, [x, z]) -> whether the point is inside the loop
//   maskOf(loops, W, H, scale, outside) -> Uint8Array(W * scale * H * scale * 4)   byte 0 is 255 inside the mass,
//                             row by row from the north, `scale` texels a square

const RELAX = 2; // averaging passes: a staircase of squares becomes a slope
const SMOOTHING = 2; // corner cuts after them: the corners round

// The four sides of a square of the mass that may look off it, each as a step along the loop [from, to]: the mass
// is always on the same side of the walk.
function stepsOf(x, y) {
  return [
    { dx: 0, dy: -1, from: [x + 1, y], to: [x, y] },
    { dx: -1, dy: 0, from: [x, y], to: [x, y + 1] },
    { dx: 0, dy: 1, from: [x, y + 1], to: [x + 1, y + 1] },
    { dx: 1, dy: 0, from: [x + 1, y + 1], to: [x + 1, y] },
  ];
}

const key = ([x, z]) => `${x},${z}`;

// Of the steps out of a corner, the one that turns the chosen way: -1 keeps to one square of the mass (two squares
// touching at a corner are two masses), +1 goes on round both.
function nextStep(from, outs, turn) {
  if (outs.length === 1) return outs[0];
  const din = [from.to[0] - from.from[0], from.to[1] - from.from[1]];
  return outs.find((step) => {
    const dout = [step.to[0] - step.from[0], step.to[1] - step.from[1]];
    return Math.sign(din[0] * dout[1] - din[1] * dout[0]) === turn;
  });
}

// Every step along the outline of the mass, filed by the corner it leaves: corner -> [step].
function stepsByCorner(mass, W, H) {
  const starts = new Map();
  const outOfReach = (x, y) => x < -1 || y < -1 || x > W || y > H;
  for (let y = -1; y <= H; y++) {
    for (let x = -1; x <= W; x++) {
      if (!mass(x, y)) continue;
      for (const step of stepsOf(x, y)) {
        const nx = x + step.dx;
        const ny = y + step.dy;
        if (outOfReach(nx, ny) || mass(nx, ny)) continue;
        const list = starts.get(key(step.from)) || [];
        list.push(step);
        starts.set(key(step.from), list);
      }
    }
  }
  return starts;
}

// One loop from its first step on, each step taken once.
function walkLoop(first, starts, used, turn) {
  const loop = [];
  let step = first;
  while (step && !used.has(step)) {
    used.add(step);
    loop.push(step.from);
    const outs = (starts.get(key(step.to)) || []).filter((s) => !used.has(s) || s === first);
    step = nextStep(step, outs, turn);
  }
  return loop;
}

export function loopsOf(isMass, W, H, { outside = false, join = true } = {}) {
  const mass = (x, y) => (x < 0 || y < 0 || x >= W || y >= H ? outside : isMass(x, y));
  const starts = stepsByCorner(mass, W, H);
  const used = new Set();
  const loops = [];
  for (const list of starts.values()) {
    for (const first of list) {
      if (!used.has(first)) loops.push(walkLoop(first, starts, used, join ? 1 : -1));
    }
  }
  return loops.map((loop) => smooth(relaxed(loop, RELAX), SMOOTHING));
}

// Each point moves to the middle of its stretch, `passes` times: the steps of a staircase of squares even out into
// a slope, and a straight run stays where it is.
function relaxed(loop, passes) {
  let points = loop;
  for (let n = 0; n < passes; n++) {
    points = points.map((a, i) => {
      const b = points[(i + 1) % points.length];
      return [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    });
  }
  return points;
}

export function smooth(loop, times) {
  let points = loop;
  for (let n = 0; n < times; n++) {
    const next = [];
    points.forEach((a, i) => {
      const b = points[(i + 1) % points.length];
      next.push([a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25]);
      next.push([a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75]);
    });
    points = next;
  }
  return straightened(points);
}

// Points in the middle of a straight run carry nothing: they go.
function straightened(points) {
  return points.filter((b, i) => {
    const a = points[(i + points.length - 1) % points.length];
    const c = points[(i + 1) % points.length];
    const cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]);
    return Math.abs(cross) > 1e-6;
  });
}

export function areaOf(loop) {
  let sum = 0;
  loop.forEach((a, i) => {
    const b = loop[(i + 1) % loop.length];
    sum += a[0] * b[1] - b[0] * a[1];
  });
  return sum / 2;
}

export function containsPoint(loop, [x, z]) {
  let into = false;
  loop.forEach((a, i) => {
    const b = loop[(i + 1) % loop.length];
    if (a[1] <= z === b[1] <= z) return;
    if (x < a[0] + ((z - a[1]) / (b[1] - a[1])) * (b[0] - a[0])) into = !into;
  });
  return into;
}

// A stretch that runs along the map's own edge, or past it.
function onTheEdge(a, b, W, H) {
  const mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
  const NEAR = 0.02;
  return mid[0] <= NEAR || mid[1] <= NEAR || mid[0] >= W - NEAR || mid[1] >= H - NEAR;
}

const inside = (x, y, W, H) => x >= 0 && y >= 0 && x < W && y < H;

export function wallsOf(loops, { from, to, period, inward = false, edge = true, W, H }) {
  const positions = [];
  const uvs = [];
  const normals = [];
  const index = [];
  const looks = [];
  for (const loop of loops) {
    let along = 0;
    loop.forEach((a, i) => {
      const b = loop[(i + 1) % loop.length];
      const run = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (run < 1e-6) return;
      if (!edge && onTheEdge(a, b, W, H)) {
        along += run;
        return;
      }
      const off = [-(b[1] - a[1]) / run, (b[0] - a[0]) / run]; // away from the mass
      const face = inward ? [-off[0], -off[1]] : off;
      const right = [face[1], -face[0]]; // to the right of someone before the face
      const flip = (b[0] - a[0]) * right[0] + (b[1] - a[1]) * right[1] < 0;
      const [left, rightEnd] = flip ? [b, a] : [a, b];
      const [u0, u1] = flip
        ? [(along + run) / period, along / period]
        : [along / period, (along + run) / period];
      const n = positions.length / 3;
      positions.push(left[0], from, left[1], rightEnd[0], from, rightEnd[1]);
      positions.push(rightEnd[0], to, rightEnd[1], left[0], to, left[1]);
      uvs.push(u0, 0, u1, 0, u1, 1, u0, 1);
      for (let corner = 0; corner < 4; corner++) normals.push(face[0] || 0, 0, face[1] || 0);
      index.push(n, n + 1, n + 2, n, n + 2, n + 3);
      const mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
      const off2 = [Math.floor(mid[0] + off[0] * 0.5), Math.floor(mid[1] + off[1] * 0.5)];
      const on = [Math.floor(mid[0] - off[0] * 0.5), Math.floor(mid[1] - off[1] * 0.5)];
      looks.push(inside(off2[0], off2[1], W, H) ? off2 : on);
      along += run;
    });
  }
  return { positions, uvs, normals, index, looks };
}

// Inside the mass or not, by how many loops a line to the west of the point crosses.
export function maskOf(loops, W, H, scale, outside = false) {
  const cols = W * scale;
  const rows = H * scale;
  const bytes = new Uint8Array(cols * rows * 4);
  for (let row = 0; row < rows; row++) {
    const z = (row + 0.5) / scale;
    const crossings = [];
    for (const loop of loops) {
      loop.forEach((a, i) => {
        const b = loop[(i + 1) % loop.length];
        if (a[1] <= z === b[1] <= z) return;
        crossings.push(a[0] + ((z - a[1]) / (b[1] - a[1])) * (b[0] - a[0]));
      });
    }
    crossings.sort((p, q) => p - q);
    let next = 0;
    for (let col = 0; col < cols; col++) {
      const x = (col + 0.5) / scale;
      while (next < crossings.length && crossings[next] < x) next += 1;
      const mass = next % 2 === 1 ? !outside : outside;
      const i = (row * cols + col) * 4;
      bytes[i] = mass ? 255 : 0;
      bytes[i + 3] = 255;
    }
  }
  return bytes;
}
