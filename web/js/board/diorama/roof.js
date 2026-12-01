// A hip roof for a footprint of any shape, and where a gable roof's chimney stands. Pure: no three.js, no DOM.
//
// Each corner of the footprint's squares gets a depth: 0 on the outline, 1 one square in, and so on. A corner's
// height is the eaves plus its depth times the slope, up to `max`. Each square becomes 2 triangles, cut along the
// diagonal with the bigger step, so a rectangle gets clean hips. The outline's corners move out by `overhang` and
// down by the slope, and a dark strip (the fascia) hangs under the edge.
//
//   hipRoof(cells, {eaves, pitch, overhang = 0, tile = 2, max = Infinity}) -> {positions, uvs, fascia, top}
//   roofHeights(cells, {eaves, pitch, max = Infinity}) -> Map("x,y" -> the roof's height over the middle of that
//                                                         square), for clicks on a roof
//   roofFloors(cells, {eaves, pitch, overhang = 0, max = Infinity}) -> Map("x,y" -> the lowest point of the hip
//                                                         roof's top over that square), for what stands under it: the
//                                                         roof dips under the eaves where the outline bends in
//   chimneySpot(box, eaves, pitch) -> {x, z, bottom, top, half, cell}: the chimney of a gable roof over a rectangle
//                                     box {x0, y0, x1, y1} (the ridge runs along its longer side): the middle of its
//                                     stack on the ground, how high it starts and ends (its lid included), half its
//                                     width (the lid's) and the square of the house it stands over

const FASCIA = 0.1; // squares the dark strip hangs under the roof's edge
export const CHIMNEY = 0.55; // squares across a chimney's stack
export const CHIMNEY_LID = 0.1; // how thick its lid is; the lid is 0.13 wider than the stack
const CHIMNEY_ABOVE = 0.35; // how far the stack rises over the ridge
const CHIMNEY_IN = 0.9; // how far the stack stands in from the end of the ridge
const key = (x, y) => `${x},${y}`;

// The 4 squares round a corner.
function around(i, j) {
  return [
    [i - 1, j - 1],
    [i, j - 1],
    [i - 1, j],
    [i, j],
  ];
}

// The depth of every corner: steps (8 ways) from the nearest corner on the outline.
function depthsOf(cells, inside) {
  const depth = new Map();
  let front = [];
  for (const [x, y] of cells) {
    for (const [i, j] of [
      [x, y],
      [x + 1, y],
      [x, y + 1],
      [x + 1, y + 1],
    ]) {
      if (depth.has(key(i, j))) continue;
      const onOutline = around(i, j).some(([cx, cy]) => !inside.has(key(cx, cy)));
      depth.set(key(i, j), onOutline ? 0 : -1);
      if (onOutline) front.push([i, j]);
    }
  }
  for (let step = 1; front.length; step++) {
    const next = [];
    for (const [i, j] of front) {
      for (let dj = -1; dj <= 1; dj++) {
        for (let di = -1; di <= 1; di++) {
          const k = key(i + di, j + dj);
          if (depth.get(k) !== -1) continue;
          depth.set(k, step);
          next.push([i + di, j + dj]);
        }
      }
    }
    front = next;
  }
  return depth;
}

// Which way an outline corner moves out: away from the footprint, 1 square at most along each axis.
function outward(inside, i, j) {
  let dx = 0;
  let dz = 0;
  for (const [cx, cy] of around(i, j)) {
    if (inside.has(key(cx, cy))) continue;
    dx += cx + 0.5 - i;
    dz += cy + 0.5 - j;
  }
  const most = Math.max(Math.abs(dx), Math.abs(dz));
  return most ? [dx / most, dz / most] : [0, 0];
}

function normalOf(a, b, c) {
  const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
  const v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
  return [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
}

// Where a point lies on the roof painting: along the eaves of the way its face falls, and up the slope; a face that
// falls slantwise (by a hip) takes the way of its square's nearest side, so a tent's stripes run from eave to ridge
// on every slope and meet at the hips as sewn canvas does. -> uvOf(p, normal, fall); fallOf(x, y) -> "x" | "z"
function paintingOf({ inside, eaves, slant, tile }) {
  const uvOf = (p, normal, fall) => {
    const long = Math.hypot(normal[0], normal[1], normal[2]) || 1;
    if (Math.abs(normal[1]) / long > 0.999) return [p[0] / tile, p[2] / tile];
    const up = (p[1] - eaves) / slant / tile;
    const [ax, az] = [Math.abs(normal[0]), Math.abs(normal[2])];
    const way = ax > 2 * az ? "x" : az > 2 * ax ? "z" : fall; // a face that falls slantwise: its square's way
    return way === "x" ? [p[2] / tile, up] : [p[0] / tile, up];
  };
  const reach = (x, y, dx, dy) => {
    let n = 0;
    while (inside.has(key(x + dx * (n + 1), y + dy * (n + 1)))) n++;
    return n;
  };
  // the way the roof falls over a square: toward the nearer of its sides, east-west ("x") or north-south ("z")
  uvOf.fallOf = (x, y) =>
    Math.min(reach(x, y, -1, 0), reach(x, y, 1, 0)) < Math.min(reach(x, y, 0, -1), reach(x, y, 0, 1))
      ? "x"
      : "z";
  return uvOf;
}

export function hipRoof(cells, { eaves, pitch, overhang = 0, tile = 2, max = Infinity }) {
  const slope = Math.tan((pitch * Math.PI) / 180);
  const slant = Math.sin((pitch * Math.PI) / 180);
  const inside = new Set(cells.map(([x, y]) => key(x, y)));
  const depth = depthsOf(cells, inside);
  let top = eaves;

  const point = (i, j) => {
    const steps = depth.get(key(i, j));
    if (steps === 0 && overhang) {
      const [dx, dz] = outward(inside, i, j);
      return [i + dx * overhang, eaves - overhang * slope, j + dz * overhang];
    }
    const height = eaves + Math.min(max, steps * slope);
    top = Math.max(top, height);
    return [i, height, j];
  };

  const uvOf = paintingOf({ inside, eaves, slant, tile });
  const positions = [];
  const uvs = [];
  let fall = "z";
  const triangle = (a, b, c) => {
    const normal = normalOf(a, b, c);
    for (const p of [a, b, c]) {
      positions.push(p[0], p[1], p[2]);
      uvs.push(...uvOf(p, normal, fall));
    }
  };

  const fascia = [];
  const strip = (a, b) => {
    const lowA = [a[0], a[1] - FASCIA, a[2]];
    const lowB = [b[0], b[1] - FASCIA, b[2]];
    for (const p of [a, lowA, b, b, lowA, lowB]) fascia.push(p[0], p[1], p[2]);
  };

  for (const [x, y] of cells) {
    fall = uvOf.fallOf(x, y);
    const a = point(x, y);
    const b = point(x + 1, y);
    const c = point(x + 1, y + 1);
    const d = point(x, y + 1);
    const stepAC = Math.abs(depth.get(key(x, y)) - depth.get(key(x + 1, y + 1)));
    const stepBD = Math.abs(depth.get(key(x + 1, y)) - depth.get(key(x, y + 1)));
    if (stepAC >= stepBD) {
      triangle(a, d, c);
      triangle(a, c, b);
    } else {
      triangle(a, d, b);
      triangle(b, d, c);
    }
    if (!inside.has(key(x, y - 1))) strip(a, b);
    if (!inside.has(key(x, y + 1))) strip(d, c);
    if (!inside.has(key(x - 1, y))) strip(a, d);
    if (!inside.has(key(x + 1, y))) strip(b, c);
  }
  return { positions, uvs, fascia, top };
}

export function roofHeights(cells, { eaves, pitch, max = Infinity }) {
  const slope = Math.tan((pitch * Math.PI) / 180);
  const inside = new Set(cells.map(([x, y]) => key(x, y)));
  const depth = depthsOf(cells, inside);
  const heights = new Map();
  for (const [x, y] of cells) {
    const corners = [
      depth.get(key(x, y)),
      depth.get(key(x + 1, y)),
      depth.get(key(x, y + 1)),
      depth.get(key(x + 1, y + 1)),
    ];
    const mean = (corners[0] + corners[1] + corners[2] + corners[3]) / 4;
    heights.set(key(x, y), eaves + Math.min(max, mean * slope));
  }
  return heights;
}

// The part of a triangle (3 points [x, height, z]) over a square of the ground: a polygon, empty when they do not
// meet. The triangle is cut by each side of the square in turn, a point on a cut found along the edge it lies on.
function overSquare(points, x, y) {
  const cuts = [
    [0, x, 1],
    [0, x + 1, -1],
    [2, y, 1],
    [2, y + 1, -1],
  ]; // axis, where, which way is in
  let polygon = points;
  for (const [axis, at, way] of cuts) {
    const kept = [];
    polygon.forEach((p, i) => {
      const q = polygon[(i + 1) % polygon.length];
      const pIn = (p[axis] - at) * way >= 0;
      const qIn = (q[axis] - at) * way >= 0;
      if (pIn) kept.push(p);
      if (pIn === qIn) return;
      const t = (at - p[axis]) / (q[axis] - p[axis]);
      kept.push(p.map((v, k) => v + (q[k] - v) * t));
    });
    polygon = kept;
    if (!polygon.length) break;
  }
  return polygon;
}

// The roof is flat between its corners, so its lowest point over a square is a corner of the part of a triangle over
// it. Every triangle counts, not only the square's own: by a bend in the outline a corner moves out over the
// square next door.
export function roofFloors(cells, { eaves, pitch, overhang = 0, max = Infinity }) {
  const made = hipRoof(cells, { eaves, pitch, overhang, max });
  const inside = new Set(cells.map(([x, y]) => key(x, y)));
  const floors = new Map();
  const p = made.positions;
  for (let i = 0; i < p.length; i += 9) {
    const points = [p.slice(i, i + 3), p.slice(i + 3, i + 6), p.slice(i + 6, i + 9)];
    const xs = points.map((q) => q[0]);
    const zs = points.map((q) => q[2]);
    for (let y = Math.floor(Math.min(...zs)); y < Math.max(...zs); y++) {
      for (let x = Math.floor(Math.min(...xs)); x < Math.max(...xs); x++) {
        if (!inside.has(key(x, y))) continue;
        const part = overSquare(points, x, y);
        if (!part.length) continue;
        const low = Math.min(...part.map((q) => q[1]));
        floors.set(key(x, y), Math.min(floors.get(key(x, y)) ?? Infinity, low));
      }
    }
  }
  return floors;
}

export function chimneySpot(box, eaves, pitch) {
  const w = box.x1 - box.x0;
  const h = box.y1 - box.y0;
  const alongZ = h > w; // the ridge runs along the longer side
  const span = alongZ ? w : h;
  const length = alongZ ? h : w;
  const slope = Math.tan((pitch * Math.PI) / 180);
  const at = span / 4; // halfway down one slope
  const fromMiddle = length / 2 - CHIMNEY_IN;
  const x = (box.x0 + box.x1) / 2 + (alongZ ? at : fromMiddle);
  const z = (box.y0 + box.y1) / 2 + (alongZ ? -fromMiddle : at);
  const ridge = eaves + (span / 2) * slope;
  return {
    x,
    z,
    bottom: ridge - at * slope - 0.15, // seated just inside the slates
    top: ridge + CHIMNEY_ABOVE + CHIMNEY_LID,
    half: (CHIMNEY + 0.13) / 2,
    cell: [Math.floor(x), Math.floor(z)],
  };
}
