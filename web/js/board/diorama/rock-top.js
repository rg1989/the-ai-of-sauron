// The shape of the top of a cave's rock (terrain.js). Its outline is made dense and the top is cut into small
// triangles, so it can bend where the rock sinks only part way (rock-sink.js); and it is not a table top: gentle
// lumps rise and fall away from the rim, never at the rim (the faces meet it there) nor under a thing that stands
// on the top. Pure.
//
//   densify(loops, most) -> loops          no stretch of an outline longer than `most` squares; its points kept
//   refine(points, triangles, onRim(a, b), most) -> {points, triangles}   every stretch not on the rim cut in two
//                                          until none is longer than `most`; the points it had keep their indices
//   rimDistanceOf(loops, reach) -> ([x, z]) -> squares to the nearest stretch of the outline, at most `reach`
//   bumpsOf(points, rimDistance, keep) -> [height]   the lump at each point: none at the rim nor within a square
//                                          of a point in keep; at most LUMP
//   reliefOf(points, rimDistance, keep) -> [height]   the form the top takes as it sinks (rock-sunk-look.js): low
//                                          ledges, RELIEF_STEP apart, up to RELIEF; none at the rim nor within a
//                                          square of a point in keep, never below the top (its shadow stays under it)
//   LUMP, RELIEF, RELIEF_STEP

export const LUMP = 0.3; // squares: the most a lump rises or falls
export const RELIEF_STEP = 0.15; // squares: one ledge of the sunk rock, tall enough to catch the room's light
export const RELIEF = 3 * RELIEF_STEP; // the highest ledge
const LEDGE_FROM = 0.72; // the share of a ledge that is flat; the rest is its step up to the next
const PASSES = 16;

export function densify(loops, most) {
  return loops.map((loop) => {
    const out = [];
    loop.forEach((a, i) => {
      const b = loop[(i + 1) % loop.length];
      const pieces = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / most - 1e-9));
      for (let k = 0; k < pieces; k++) {
        const t = k / pieces;
        out.push(k === 0 ? a : [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]);
      }
    });
    return out;
  });
}

const keyOf = (a, b) => (a < b ? `${a},${b}` : `${b},${a}`);

// The stretches to cut this pass: longer than `most` and not on the rim.
function longOnes(points, triangles, onRim, most) {
  const marked = new Set();
  for (const tri of triangles) {
    for (let e = 0; e < 3; e++) {
      const [a, b] = [tri[e], tri[(e + 1) % 3]];
      const [pa, pb] = [points[a], points[b]];
      if (Math.hypot(pb[0] - pa[0], pb[1] - pa[1]) > most && !onRim(a, b)) marked.add(keyOf(a, b));
    }
  }
  return marked;
}

// One triangle cut along its marked stretches (one, two or three), the turn of its corners kept.
function cut(tri, marked, middle) {
  const edges = [0, 1, 2].map((e) => marked.has(keyOf(tri[e], tri[(e + 1) % 3])));
  const count = edges.filter(Boolean).length;
  if (count === 0) return [tri];
  const turned = (r) => [tri[r % 3], tri[(r + 1) % 3], tri[(r + 2) % 3]];
  if (count === 3) {
    const [a, b, c] = tri;
    const [ab, bc, ca] = [middle(a, b), middle(b, c), middle(c, a)];
    return [
      [a, ab, ca],
      [ab, b, bc],
      [ca, bc, c],
      [ab, bc, ca],
    ];
  }
  if (count === 1) {
    const [a, b, c] = turned(edges.indexOf(true));
    const m = middle(a, b);
    return [
      [a, m, c],
      [m, b, c],
    ];
  }
  const [a, b, c] = turned(edges.indexOf(false) + 1); // the uncut stretch is c-a
  const [ab, bc] = [middle(a, b), middle(b, c)];
  return [
    [ab, b, bc],
    [a, ab, bc],
    [a, bc, c],
  ];
}

export function refine(points, triangles, onRim, most) {
  const out = points.map((p) => [p[0], p[1]]);
  let tris = triangles.map((tri) => [...tri]);
  for (let pass = 0; pass < PASSES; pass++) {
    const marked = longOnes(out, tris, onRim, most);
    if (!marked.size) break;
    const middles = new Map();
    const middle = (a, b) => {
      const key = keyOf(a, b);
      if (!middles.has(key)) {
        middles.set(key, out.length);
        out.push([(out[a][0] + out[b][0]) / 2, (out[a][1] + out[b][1]) / 2]);
      }
      return middles.get(key);
    };
    tris = tris.flatMap((tri) => cut(tri, marked, middle));
  }
  return { points: out, triangles: tris };
}

function toSegment([x, z], a, b) {
  const [dx, dz] = [b[0] - a[0], b[1] - a[1]];
  const span = dx * dx + dz * dz || 1;
  const t = Math.min(1, Math.max(0, ((x - a[0]) * dx + (z - a[1]) * dz) / span));
  return Math.hypot(x - a[0] - dx * t, z - a[1] - dz * t);
}

export function rimDistanceOf(loops, reach) {
  const buckets = new Map();
  const cell = (v) => Math.floor(v / reach);
  for (const loop of loops) {
    loop.forEach((a, i) => {
      const b = loop[(i + 1) % loop.length];
      const xs = [cell(Math.min(a[0], b[0])), cell(Math.max(a[0], b[0]))];
      const zs = [cell(Math.min(a[1], b[1])), cell(Math.max(a[1], b[1]))];
      for (let x = xs[0]; x <= xs[1]; x++) {
        for (let z = zs[0]; z <= zs[1]; z++) {
          const key = `${x},${z}`;
          if (!buckets.has(key)) buckets.set(key, []);
          buckets.get(key).push([a, b]);
        }
      }
    });
  }
  return (p) => {
    let best = reach;
    for (let x = cell(p[0]) - 1; x <= cell(p[0]) + 1; x++) {
      for (let z = cell(p[1]) - 1; z <= cell(p[1]) + 1; z++) {
        for (const [a, b] of buckets.get(`${x},${z}`) || []) best = Math.min(best, toSegment(p, a, b));
      }
    }
    return best;
  };
}

// Smooth noise in -1..1 from a hash of the corners of a square.
function hash(x, z) {
  const s = Math.sin(x * 127.1 + z * 311.7) * 43758.5453;
  return (s - Math.floor(s)) * 2 - 1;
}

function noise(x, z) {
  const [ix, iz] = [Math.floor(x), Math.floor(z)];
  const [fx, fz] = [x - ix, z - iz];
  const [u, v] = [fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)];
  const top = hash(ix, iz) * (1 - u) + hash(ix + 1, iz) * u;
  const bottom = hash(ix, iz + 1) * (1 - u) + hash(ix + 1, iz + 1) * u;
  return top * (1 - v) + bottom * v;
}

const ramp = (a, b, v) => {
  const k = Math.min(1, Math.max(0, (v - a) / (b - a)));
  return k * k * (3 - 2 * k);
};

export function bumpsOf(points, rimDistance, keep) {
  return points.map(([x, z]) => {
    const fromRim = ramp(0.15, 2.2, rimDistance([x, z]));
    const clear = keep.reduce((k, [kx, kz]) => Math.min(k, ramp(0.5, 1.3, Math.hypot(x - kx, z - kz))), 1);
    const lump = 0.65 * noise(x * 0.42, z * 0.42) + 0.35 * noise(x * 1.1 + 7.3, z * 1.1 - 3.1);
    return LUMP * fromRim * clear * Math.max(-1, Math.min(1, lump * 1.4)) || 0; // never -0
  });
}

// A ledge from a level in 0 to 1: flat most of the way, then a short soft step up to the next.
function ledge(level) {
  const scaled = Math.min(0.999, Math.max(0, level)) * (RELIEF / RELIEF_STEP);
  const k = Math.floor(scaled);
  return RELIEF_STEP * (k + ramp(LEDGE_FROM, 1, scaled - k));
}

export function reliefOf(points, rimDistance, keep) {
  return points.map(([x, z]) => {
    const fromRim = ramp(0.5, 2.2, rimDistance([x, z])); // none by the rim: it would hide the room
    const clear = keep.reduce((k, [kx, kz]) => Math.min(k, ramp(0.5, 1.3, Math.hypot(x - kx, z - kz))), 1);
    const wave = 0.7 * noise(x * 0.42 + 2.7, z * 0.42 - 1.9) + 0.3 * noise(x * 1.1 - 5.3, z * 1.1 + 4.1);
    return ledge(0.5 + 0.75 * wave) * fromRim * clear || 0; // never -0
  });
}
