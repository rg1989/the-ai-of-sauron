// A pointed roof over a round building (a tower, a windmill): the wall squares of its ring, joined slantwise into
// a many-sided wall (wall-graph.js), wear a roof of as many sides, each a triangle from the top of the wall's outer
// face up to one peak over the middle, with a short skirt that reaches out past the wall by the overhang. Pure: no
// three.js, no DOM.
//
//   hullOf(points) -> [[x, z]]   the convex hull of points, round it anticlockwise as seen from above (x east, z
//                                south), with no point on a straight edge
//   coneRoof(points, {tall, face, overhang, pitch, max, tile}) -> {positions, uvs, fascia, ridges, top, peak,
//                                                                 heightAt}
//     points: the middles of the ring's wall squares; face: from a wall's middle line to its outer face; tall: the
//     walls' height; positions and uvs: triangles (the slates), fascia: triangles (the dark strip under the edge),
//     ridges: triangles (a dark strip up each hip, from the eaves to the peak);
//     peak: [x, z]; top: the peak's height; heightAt(x, z): the roof's height over a point inside it

const FASCIA = 0.1; // how far the dark strip hangs under the roof's edge
const SKIRT_DROP = 0.75; // the skirt falls this much for each square it reaches out
const RIDGE = 0.045; // half the width of the strip up a hip
const RIDGE_UP = 0.025; // how far it stands over the slates

const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);

export function hullOf(points) {
  const sorted = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const half = (list) => {
    const out = [];
    for (const p of list) {
      while (out.length >= 2 && cross(out[out.length - 2], out[out.length - 1], p) <= 1e-9) out.pop();
      out.push(p);
    }
    out.pop();
    return out;
  };
  return [...half(sorted), ...half([...sorted].reverse())];
}

// The hull moved out by `by` on every side: each edge's line moved out, the corners where they meet.
function grown(hull, by) {
  const n = hull.length;
  const lines = hull.map((a, i) => {
    const b = hull[(i + 1) % n];
    const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const out = [(b[1] - a[1]) / len, -(b[0] - a[0]) / len]; // the outer side of an anticlockwise hull (z south)
    return {
      a: [a[0] + out[0] * by, a[1] + out[1] * by],
      d: [(b[0] - a[0]) / len, (b[1] - a[1]) / len],
      out,
    };
  });
  return lines.map((line, i) => {
    const before = lines[(i + n - 1) % n];
    const det = before.d[0] * line.d[1] - before.d[1] * line.d[0];
    const dx = line.a[0] - before.a[0];
    const dz = line.a[1] - before.a[1];
    const t = (dx * line.d[1] - dz * line.d[0]) / det;
    return [before.a[0] + before.d[0] * t, before.a[1] + before.d[1] * t];
  });
}

const middleOf = (hull) => [
  hull.reduce((s, p) => s + p[0], 0) / hull.length,
  hull.reduce((s, p) => s + p[1], 0) / hull.length,
];

// A triangle's uvs: along its base, and up its slope from the base, in slates.
function slateUvs(a, b, c, tile) {
  const base = Math.hypot(b[0] - a[0], b[2] - a[2]);
  const ux = (b[0] - a[0]) / base;
  const uz = (b[2] - a[2]) / base;
  const at = (p) => {
    const along = (p[0] - a[0]) * ux + (p[2] - a[2]) * uz;
    const across = Math.hypot(p[0] - a[0] - ux * along, p[2] - a[2] - uz * along, p[1] - a[1]);
    return [along / tile, across / tile];
  };
  return [...at(a), ...at(b), ...at(c)];
}

// A strip up each hip, the whole way from its corner of the eaves over the corner of the walls to the peak, a little
// over the slates (the skirt is less steep than the roof above it, so the strip bends where they meet).
function hipRidges(eaves, walls, low, tall, peak, top) {
  const out = [];
  const strip = ([x0, y0, z0], [x1, y1, z1]) => {
    const len = Math.hypot(x1 - x0, z1 - z0) || 1;
    const [sx, sz] = [(-(z1 - z0) / len) * RIDGE, ((x1 - x0) / len) * RIDGE];
    const a = [x0 - sx, y0 + RIDGE_UP, z0 - sz];
    const b = [x0 + sx, y0 + RIDGE_UP, z0 + sz];
    const c = [x1 + sx, y1 + RIDGE_UP, z1 + sz];
    const d = [x1 - sx, y1 + RIDGE_UP, z1 - sz];
    out.push(...a, ...b, ...c, ...a, ...c, ...d);
  };
  eaves.forEach(([x, z], i) => {
    const corner = [walls[i][0], tall, walls[i][1]];
    strip([x, low, z], corner);
    strip(corner, [peak[0], top, peak[1]]);
  });
  return out;
}

export function coneRoof(points, { tall, face, overhang, pitch, max = Infinity, tile = 2 }) {
  const hull = hullOf(points);
  const walls = grown(hull, face);
  const eaves = grown(hull, face + overhang);
  const peak = middleOf(hull);
  const reach = Math.min(...walls.map((p) => Math.hypot(p[0] - peak[0], p[1] - peak[1])));
  const top = Math.min(max, tall + reach * Math.tan((pitch * Math.PI) / 180));
  const low = tall - overhang * SKIRT_DROP;
  const positions = [];
  const uvs = [];
  const fascia = [];
  const tri = (a, b, c) => {
    positions.push(...a, ...b, ...c);
    uvs.push(...slateUvs(a, b, c, tile));
  };
  const n = hull.length;
  for (let i = 0; i < n; i++) {
    const j = (i + 1) % n;
    const [w0, w1] = [walls[i], walls[j]].map(([x, z]) => [x, tall, z]);
    const [e0, e1] = [eaves[i], eaves[j]].map(([x, z]) => [x, low, z]);
    tri(w1, w0, [peak[0], top, peak[1]]);
    tri(e1, e0, w0);
    tri(e1, w0, w1);
    const [f0, f1] = [eaves[i], eaves[j]].map(([x, z]) => [x, low - FASCIA, z]);
    fascia.push(...e0, ...e1, ...f1, ...e0, ...f1, ...f0);
  }
  const ridges = hipRidges(eaves, walls, low, tall, peak, top);
  const rise = top - tall;
  // Each side is flat: over a point it stands as high as its plane there; the lowest side is the roof.
  const sides = walls.map((w0, i) => {
    const w1 = walls[(i + 1) % n];
    const len = Math.hypot(w1[0] - w0[0], w1[1] - w0[1]);
    const out = [(w1[1] - w0[1]) / len, -(w1[0] - w0[0]) / len];
    return { out, far: (w0[0] - peak[0]) * out[0] + (w0[1] - peak[1]) * out[1] };
  });
  const heightAt = (x, z) => {
    const k = Math.max(
      ...sides.map(({ out, far }) => ((x - peak[0]) * out[0] + (z - peak[1]) * out[1]) / far),
    );
    return top - rise * Math.max(0, k);
  };
  return { positions, uvs, fascia, ridges, top, peak, heightAt };
}
