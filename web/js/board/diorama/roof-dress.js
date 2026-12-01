// What makes a roof read as a roof and not as a flat slab: each slope shaded by the way it faces, a scalloped canvas
// valance round a tent's eaves, and the flagged poles at the ends of a tent's ridge.
//
//   SLOPE_LIGHT                    the way the painted light comes from, [east, up, south] (as the day's sun)
//   toneOf(normal) -> k            how light a slope facing that way is painted (about 0.7 to 1.08)
//   facetTones(positions) -> Float32Array   a colour per corner of each triangle (r = g = b = its tone)
//   valance(edges, deep, tile) -> {positions, uvs}   a row of hanging scallops under each stretch of eaves;
//                                  edges: [[e0, e1]] the stretches, [x, y, z] each (eavesOf)
//   eavesOf(fascia, second) -> edges   the stretches of eaves of a fascia (roof.js: second 6, cone.js: second 3,
//                                  the index of a stretch's other end among its 18 numbers)
//   sagged(made, box, eaves, sag)   a tent's canvas sinks between the poles at the ends of its ridge (in place)
//   tentPoles(box, top, materials) -> THREE.Group   a pole at each end of the ridge of a long hip roof, with a flag
//   ridgesOf(ridges, slates, house) -> mesh   the capping up the hips of a pointed roof (cone.js ridges), of its
//                                  own slates a shade darker; its material joins house.roofMaterials

import * as THREE from "../../../vendor/three/three.module.js";

const raw = [-0.8, 0.62, 0.42];
const len = Math.hypot(...raw);
export const SLOPE_LIGHT = raw.map((v) => v / len);
const SCALLOP = 0.42; // squares across one scallop of a valance

export function toneOf([nx, ny, nz]) {
  const d = nx * SLOPE_LIGHT[0] + ny * SLOPE_LIGHT[1] + nz * SLOPE_LIGHT[2];
  return 0.7 + 0.38 * Math.max(0, Math.min(1, d));
}

export function facetTones(positions) {
  const colours = new Float32Array(positions.length);
  for (let i = 0; i + 8 < positions.length; i += 9) {
    const [ax, ay, az, bx, by, bz, cx, cy, cz] = positions.slice(i, i + 9);
    const u = [bx - ax, by - ay, bz - az];
    const v = [cx - ax, cy - ay, cz - az];
    let n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
    const size = Math.hypot(...n) || 1;
    n = n.map((k) => k / size);
    if (n[1] < 0) n = n.map((k) => -k); // a slope's outer side looks up
    colours.fill(toneOf(n), i, i + 9);
  }
  return colours;
}

export function eavesOf(fascia, second) {
  const edges = [];
  for (let i = 0; i + 17 < fascia.length; i += 18)
    edges.push([fascia.slice(i, i + 3), fascia.slice(i + second, i + second + 3)]);
  return edges;
}

export function valance(edges, deep, tile = 1) {
  const positions = [];
  const uvs = [];
  for (const [e0, e1] of edges) {
    const run = Math.hypot(e1[0] - e0[0], e1[2] - e0[2]);
    const teeth = Math.max(1, Math.round(run / SCALLOP));
    const at = (k, drop) => [
      e0[0] + ((e1[0] - e0[0]) * k) / teeth,
      e0[1] + ((e1[1] - e0[1]) * k) / teeth - drop,
      e0[2] + ((e1[2] - e0[2]) * k) / teeth,
    ];
    for (let k = 0; k < teeth; k++) {
      const [a, b] = [at(k, 0), at(k + 1, 0)];
      const mid = at(k + 0.5, deep);
      const [la, lb] = [at(k + 0.15, deep * 0.72), at(k + 0.85, deep * 0.72)];
      for (const tri of [
        [a, b, lb],
        [a, lb, mid],
        [a, mid, la],
      ]) {
        positions.push(...tri.flat());
        for (const p of tri)
          uvs.push((k + (p === b || p === lb ? 1 : 0)) / teeth / tile, (e0[1] - p[1]) / tile);
      }
    }
  }
  return { positions, uvs };
}

function pole(x, z, base, materials) {
  const group = new THREE.Group();
  const tall = 1.1;
  const stick = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.05, tall, 8), materials.wood);
  stick.position.set(x, base + tall / 2, z);
  const knob = new THREE.Mesh(new THREE.SphereGeometry(0.07, 10, 8), materials.flag);
  knob.position.set(x, base + tall + 0.03, z);
  const shape = new THREE.BufferGeometry();
  const f = [x, base + tall - 0.02, z, x, base + tall - 0.32, z, x + 0.42, base + tall - 0.14, z + 0.06];
  shape.setAttribute("position", new THREE.Float32BufferAttribute(f, 3));
  shape.computeVertexNormals();
  const flag = new THREE.Mesh(shape, materials.flag);
  for (const mesh of [stick, knob, flag]) {
    mesh.castShadow = true;
    group.add(mesh);
  }
  return group;
}

export function tentPoles({ x0, y0, x1, y1 }, top, materials) {
  const alongX = x1 - x0 >= y1 - y0;
  const half = (alongX ? y1 - y0 : x1 - x0) / 2;
  const mid = alongX ? (y0 + y1) / 2 : (x0 + x1) / 2;
  const ends = alongX
    ? [
        [x0 + half, mid],
        [x1 - half, mid],
      ]
    : [
        [mid, y0 + half],
        [mid, y1 - half],
      ];
  const group = new THREE.Group();
  for (const [x, z] of ends) group.add(pole(x, z, top - 0.25, materials));
  return group;
}

// A tent's canvas sags between the poles at the ends of its ridge: the higher a point of the roof, the more it sinks
// toward the middle of the long side (the eaves stay where they are).
export function sagged(made, box, eaves, sag) {
  const long = box.x1 - box.x0 >= box.y1 - box.y0;
  const [c0, c1] = long ? [box.x0, box.x1] : [box.y0, box.y1];
  const p = made.positions;
  for (let i = 0; i < p.length; i += 3) {
    const t = Math.min(1, Math.max(0, ((long ? p[i] : p[i + 2]) - c0) / (c1 - c0)));
    const high = Math.min(1, Math.max(0, (p[i + 1] - eaves) / Math.max(0.01, made.top - eaves)));
    p[i + 1] -= sag * Math.sin(Math.PI * t) * high;
  }
}

const RIDGE_TILE = 0.6; // squares one slate painting covers on a hip's capping
const RIDGE_SHADE = 0.62;

// The strips up the hips of a pointed roof: thin, of the roof's own slates a shade darker (their painting laid flat
// over them), so they read as capping slates and not as flat bands of paint.
export function ridgesOf(ridges, slates, house) {
  const shape = new THREE.BufferGeometry();
  shape.setAttribute("position", new THREE.Float32BufferAttribute(ridges, 3));
  const uvs = [];
  for (let i = 0; i < ridges.length; i += 3) uvs.push(ridges[i] / RIDGE_TILE, ridges[i + 2] / RIDGE_TILE);
  shape.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  shape.computeVertexNormals();
  const capping = slates.clone();
  capping.vertexColors = false;
  capping.color.multiplyScalar(RIDGE_SHADE);
  house.roofMaterials.push(capping);
  return new THREE.Mesh(shape, capping);
}
