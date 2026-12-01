// The shapes of the walls of a building (wall-graph.js) as plain arrays. Pure: no three.js, no DOM.
//
// A run is a slab `thick` across, from the ground to `tall`, along the middles of its wall squares: its two long
// faces wear the wall painting, repeated sideways at its true size and running on from face to face (u comes from
// where a face stands in the world, so two runs in one line match); the top is a cap; its ends are closed. A door
// or a window is a hole through it, its reveal (the hole's sides, sill and head) faced in the wall's own painting.
// A hole is a rectangle, a rectangle with a round head (an arched door), or a circle (a round window).
// A post closes the corner where runs meet: square where all its runs go straight, eight-sided where a slant meets
// it (its flats lie flush with every run's faces). A pier fills a block of 2 by 2 wall squares.
//
//   slabShape(run, spec) -> shape     spec: {thick, tall, period, paint?, openings: [hole]}
//     paint: squares of wall height one painting covers (default tall: a low yard wall keeps the stone's size)
//     hole: {at, wide, bottom, top, head: "flat" | "arch" | "round"}: at, the middle along the run (from its first
//     square's middle); bottom and top, in squares above the ground; a hole up to `tall` is a notch (slab-cap.js)
//   postShape(node, spec) -> shape    spec: {thick, tall, period, inside(x, z)}
//   pierShape([x, y], spec) -> shape  spec: {thick, tall, period, inside(x, z)}
//   holeAt(hole, s) -> [low, high] | null   the heights a hole leaves open over a point s along its run
//   archSpots(a, b, steps) -> [s]           points across a round head, closer together at its shoulders
//   shape: {positions, normals, uvs, index, groups: [{start, count, materialIndex}]}
//     materialIndex: 0 the outside painting, 1 the inside one (a face that looks into a room), 2 the cap

import { capPieces, capUv, notches } from "./slab-cap.js";

const OUT = 0;
const IN = 1;
const CAP = 2;
const REVEAL = 3; // the timber lining a hole (a window's or a door's reveal): never a stretched strip of the wall
const PLANK = 0.6; // squares one plank painting covers on a reveal
const ARCH_STEPS = 32; // columns across a round head, closer together at its shoulders (archSpots)

function collector() {
  const lists = [0, 1, 2, 3].map(() => ({ positions: [], normals: [], uvs: [], index: [], count: 0 }));
  // A quad from 4 corners in order round it, its normal and the uv of each corner; turned to face its normal.
  function quad(corners, normal, uvs, material) {
    const list = lists[material];
    const [a, b, c] = corners;
    const e1 = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    const e2 = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
    const cross = [
      e1[1] * e2[2] - e1[2] * e2[1],
      e1[2] * e2[0] - e1[0] * e2[2],
      e1[0] * e2[1] - e1[1] * e2[0],
    ];
    const facing = cross[0] * normal[0] + cross[1] * normal[1] + cross[2] * normal[2];
    const order = facing >= 0 ? [0, 1, 2, 3] : [0, 3, 2, 1];
    const first = list.count;
    for (const i of order) {
      list.positions.push(...corners[i]);
      list.normals.push(...normal);
      list.uvs.push(...uvs[i]);
    }
    list.index.push(first, first + 1, first + 2, first, first + 2, first + 3);
    list.count += 4;
  }
  function done() {
    const shape = { positions: [], normals: [], uvs: [], index: [], groups: [] };
    let base = 0;
    lists.forEach((list, material) => {
      if (!list.count) return;
      shape.groups.push({ start: shape.index.length, count: list.index.length, materialIndex: material });
      shape.positions.push(...list.positions);
      shape.normals.push(...list.normals);
      shape.uvs.push(...list.uvs);
      shape.index.push(...list.index.map((i) => i + base));
      base += list.count;
    });
    return shape;
  }
  return { quad, done };
}

// The painting on an upright face: sideways by where the face stands in the world, as seen from in front of it.
function wallUv([x, y, z], [nx, , nz], spec) {
  return [(x * nz - z * nx) / spec.period, y / (spec.paint || spec.tall)];
}

const wallUvs = (corners, normal, spec) => corners.map((p) => wallUv(p, normal, spec));

// The heights a hole leaves open over a point along it: [low, high], or null outside it.
// Points from a to b, closer together near both ends (as a half circle's points are, seen from the side), so a round
// head is smooth at its shoulders, where it rises steeply.
export function archSpots(a, b, steps) {
  return Array.from(
    { length: steps + 1 },
    (_, i) => a + ((b - a) * (1 - Math.cos((Math.PI * i) / steps))) / 2,
  );
}

export function holeAt(hole, s) {
  const d = s - hole.at;
  const half = hole.wide / 2;
  if (d < -half - 1e-9 || d > half + 1e-9) return null;
  const r = Math.min(half, hole.head === "round" ? (hole.top - hole.bottom) / 2 : half);
  const bulge = Math.sqrt(Math.max(0, r * r - d * d));
  if (hole.head === "round") {
    const middle = (hole.top + hole.bottom) / 2;
    return [middle - bulge, middle + bulge];
  }
  if (hole.head === "arch") return [hole.bottom, hole.top - r + bulge];
  return [hole.bottom, hole.top];
}

function holeSpan(hole) {
  const half = hole.head === "round" ? Math.min(hole.wide, hole.top - hole.bottom) / 2 : hole.wide / 2;
  return [hole.at - half, hole.at + half];
}

// A run in its own frame: s along it from its first square's middle, h across it (+ its left hand), y up.
function frameOf(run) {
  const [x0, y0] = run.cells[0];
  const along = [run.dx / run.step, run.dy / run.step];
  const left = [along[1], -along[0]];
  const at = (s, h, y) => [x0 + 0.5 + along[0] * s + left[0] * h, y, y0 + 0.5 + along[1] * s + left[1] * h];
  return { at, along, left };
}

function longFaces(add, frame, run, spec, [s0, s1], lows, highs) {
  const half = spec.thick / 2;
  for (const [hand, sign] of [
    ["left", 1],
    ["right", -1],
  ]) {
    const normal = [frame.left[0] * sign, 0, frame.left[1] * sign];
    const material = run.inside[hand] ? IN : OUT;
    const face = (ya0, ya1, yb0, yb1) => {
      if (ya1 - ya0 < 1e-6 && yb1 - yb0 < 1e-6) return;
      const h = half * sign;
      const corners = [
        frame.at(s0, h, ya0),
        frame.at(s1, h, yb0),
        frame.at(s1, h, yb1),
        frame.at(s0, h, ya1),
      ];
      add.quad(corners, normal, wallUvs(corners, normal, spec), material);
    };
    if (!lows) face(0, spec.tall, 0, spec.tall);
    else {
      face(0, lows[0], 0, lows[1]);
      face(highs[0], spec.tall, highs[1], spec.tall);
    }
  }
}

// The reveal of a hole over one column: its sill (looking up) and its head (looking down), across the slab.
function revealColumn(add, frame, spec, [s0, s1], lows, highs) {
  const half = spec.thick / 2;
  const curve = (y0, y1, up) => {
    const slope = (y1 - y0) / (s1 - s0);
    const k = up ? 1 : -1;
    const n = Math.hypot(slope, 1);
    const normal2 = [(-slope * k) / n, k / n]; // in s, y
    const normal = [frame.along[0] * normal2[0], normal2[1], frame.along[1] * normal2[0]];
    const corners = [
      frame.at(s0, -half, y0),
      frame.at(s1, -half, y1),
      frame.at(s1, half, y1),
      frame.at(s0, half, y0),
    ];
    const uvs = [
      [s0 / PLANK, 0],
      [s1 / PLANK, 0],
      [s1 / PLANK, spec.thick / PLANK],
      [s0 / PLANK, spec.thick / PLANK],
    ];
    add.quad(corners, normal, uvs, REVEAL);
  };
  if (lows[0] > 1e-6 || lows[1] > 1e-6) curve(lows[0], lows[1], true);
  if (highs[0] < spec.tall - 1e-6 || highs[1] < spec.tall - 1e-6) curve(highs[0], highs[1], false); // a notch: none
}

// The upright sides of a hole: at its first end looking along the run, at its last looking back.
function revealSides(add, frame, spec, [a, b], hole) {
  const half = spec.thick / 2;
  for (const [s, sign] of [
    [a, 1],
    [b, -1],
  ]) {
    const [low, high] = holeAt(hole, s) || [0, 0];
    if (high - low < 1e-6) continue;
    const normal = [frame.along[0] * sign, 0, frame.along[1] * sign];
    const corners = [
      frame.at(s, -half, low),
      frame.at(s, half, low),
      frame.at(s, half, high),
      frame.at(s, -half, high),
    ];
    const uvs = [
      [low / PLANK, 0],
      [low / PLANK, spec.thick / PLANK],
      [high / PLANK, spec.thick / PLANK],
      [high / PLANK, 0],
    ];
    add.quad(corners, normal, uvs, REVEAL);
  }
}

function holeFaces(add, frame, run, spec, hole) {
  const [a, b] = holeSpan(hole);
  const spots = hole.head === "flat" ? [a, b] : archSpots(a, b, ARCH_STEPS);
  for (let i = 0; i + 1 < spots.length; i++) {
    const [s0, s1] = [spots[i], spots[i + 1]];
    const [l0, h0] = holeAt(hole, s0) || [0, 0];
    const [l1, h1] = holeAt(hole, s1) || [0, 0];
    longFaces(add, frame, run, spec, [s0, s1], [l0, l1], [h0, h1]);
    revealColumn(add, frame, spec, [s0, s1], [l0, l1], [h0, h1]);
  }
  revealSides(add, frame, spec, [a, b], hole);
}

// The cap in pieces between the notches (slab-cap.js), and the two ends.
function topAndEnds(add, frame, run, spec) {
  const half = spec.thick / 2;
  const { from, to } = run;
  for (const [s0, s1] of capPieces(run, notches(spec, spec.openings || []).map(holeSpan))) {
    const top = [s0, s1, s1, s0].map((s, i) => frame.at(s, i < 2 ? -half : half, spec.tall));
    add.quad(top, [0, 1, 0], top.map(capUv(spec)), CAP);
  }
  for (const [s, sign] of [
    [from, -1],
    [to, 1],
  ]) {
    const normal = [frame.along[0] * sign, 0, frame.along[1] * sign];
    const corners = [
      frame.at(s, -half, 0),
      frame.at(s, half, 0),
      frame.at(s, half, spec.tall),
      frame.at(s, -half, spec.tall),
    ];
    add.quad(corners, normal, wallUvs(corners, normal, spec), OUT);
  }
}

export function slabShape(run, spec) {
  const add = collector();
  const frame = frameOf(run);
  const holes = [...(spec.openings || [])].sort((p, q) => p.at - q.at);
  let s = run.from;
  for (const hole of holes) {
    const [a, b] = holeSpan(hole);
    if (a > s) longFaces(add, frame, run, spec, [s, a]);
    holeFaces(add, frame, run, spec, hole);
    s = b;
  }
  if (run.to > s) longFaces(add, frame, run, spec, [s, run.to]);
  topAndEnds(add, frame, run, spec);
  return add.done();
}

// An upright prism round (cx, cz): `sides` faces, each `apothem` from the middle, the first looking east.
function prism(add, [cx, cz], sides, apothem, spec) {
  const radius = apothem / Math.cos(Math.PI / sides);
  const corner = (k) => {
    const angle = ((k - 0.5) * 2 * Math.PI) / sides;
    return [cx + radius * Math.cos(angle), cz + radius * Math.sin(angle)];
  };
  const tops = [];
  for (let k = 0; k < sides; k++) {
    const [ax, az] = corner(k);
    const [bx, bz] = corner(k + 1);
    const angle = (k * 2 * Math.PI) / sides;
    const normal = [Math.cos(angle), 0, Math.sin(angle)];
    const looks = spec.inside(cx + normal[0] * (apothem + 0.3), cz + normal[2] * (apothem + 0.3));
    const corners = [
      [ax, 0, az],
      [bx, 0, bz],
      [bx, spec.tall, bz],
      [ax, spec.tall, az],
    ];
    add.quad(corners, normal, wallUvs(corners, normal, spec), looks ? IN : OUT);
    tops.push([ax, az]);
  }
  for (let k = 1; k + 1 < sides; k += 2) {
    const pick = [tops[0], tops[k], tops[k + 1], tops[(k + 2) % sides]];
    const corners = pick.map(([x, z]) => [x, spec.tall, z]);
    add.quad(corners, [0, 1, 0], corners.map(capUv(spec)), CAP);
  }
}

export function postShape(node, spec) {
  const add = collector();
  prism(add, [node.x + 0.5, node.y + 0.5], node.slant ? 8 : 4, spec.thick / 2, spec);
  return add.done();
}

export function pierShape([x, y], spec) {
  const add = collector();
  prism(add, [x + 1, y + 1], 4, 0.5 + spec.thick / 2, spec);
  return add.done();
}
