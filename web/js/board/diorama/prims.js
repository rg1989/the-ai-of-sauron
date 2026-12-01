// Parts of a set made here instead of loaded: a set part with "shape" in place of "model" (a well's stone rim, a
// notice board's plank, a gate's bar). Sizes are in metres, as a model's are; each shape stands on its foot (y 0 up)
// and is centred in x and z. Its uv is in metres too (along the surface, and up), so a kit painting laid on it
// (part "paint", set-melt.js) keeps the same size of stone or plank on every face; "picture" stretches a painting (or
// the part of it that "crop" names: [x0, y0, x1, y1] from 0 to 1) once over a plane instead.
//
//   {"shape": "box", "size": [wide, tall, deep]}
//   {"shape": "ring", "size": [outer, inner, tall, sides?]}    a round wall, open in the middle (a well's rim)
//   {"shape": "cylinder", "size": [radius, tall, sides?, top?]} a post, a hub; top: the radius at its top (a taper)
//   {"shape": "cone", "size": [radius, tall, sides?]}          a tent's peak
//   {"shape": "disc", "size": [radius, sides?]}                flat, facing up
//   {"shape": "plane", "size": [wide, tall]}                   upright, facing +z: a picture, uv 0 to 1
//   {"shape": "cone", "size": [radius, tall, sides], "crumple": seed}   a crumpled heap of cloth: a lumpy dome with
//                                                              folds in place of the cone (seeded: the same each load)
//
//   shapeModel(part) -> THREE.Group   one mesh, as a loaded model's scene is; its material names what paints it

import * as THREE from "../../../vendor/three/three.module.js";

const SIDES = 24;
const materials = new Map(); // a painting (and crop) -> its material, shared, so the pieces melt together

function materialFor(part) {
  const key = part.picture
    ? `picture:${part.picture}:${(part.crop || []).join(",")}`
    : `paint:${part.paint || ""}`;
  if (!materials.has(key)) {
    const material = new THREE.MeshStandardMaterial({ roughness: 0.92, metalness: 0 });
    material.name = key;
    materials.set(key, material);
  }
  return materials.get(key);
}

// Four corners of a flat face, its uv in metres from the corner a.
function quad(out, a, b, c, d, normal, [u0, v0, u1, v1]) {
  const n = out.positions.length / 3;
  out.positions.push(...a, ...b, ...c, ...d);
  for (let i = 0; i < 4; i++) out.normals.push(...normal);
  out.uvs.push(u0, v0, u1, v0, u1, v1, u0, v1);
  out.index.push(n, n + 1, n + 2, n, n + 2, n + 3);
}

function boxShape([w, h, d]) {
  const out = { positions: [], normals: [], uvs: [], index: [] };
  const [x0, x1, z0, z1] = [-w / 2, w / 2, -d / 2, d / 2];
  quad(out, [x0, 0, z1], [x1, 0, z1], [x1, h, z1], [x0, h, z1], [0, 0, 1], [x0, 0, x1, h]);
  quad(out, [x1, 0, z0], [x0, 0, z0], [x0, h, z0], [x1, h, z0], [0, 0, -1], [x0, 0, x1, h]);
  quad(out, [x1, 0, z1], [x1, 0, z0], [x1, h, z0], [x1, h, z1], [1, 0, 0], [z0, 0, z1, h]);
  quad(out, [x0, 0, z0], [x0, 0, z1], [x0, h, z1], [x0, h, z0], [-1, 0, 0], [z0, 0, z1, h]);
  quad(out, [x0, h, z1], [x1, h, z1], [x1, h, z0], [x0, h, z0], [0, 1, 0], [x0, z0, x1, z1]);
  quad(out, [x0, 0, z0], [x1, 0, z0], [x1, 0, z1], [x0, 0, z1], [0, -1, 0], [x0, z0, x1, z1]);
  return out;
}

// The side of a round thing from radius r0 at y0 to r1 at y1, facing out (or in); u is the length round it.
function roundSide(out, sides, [r0, y0], [r1, y1], inward) {
  const slope = Math.atan2(r0 - r1, y1 - y0);
  for (let i = 0; i < sides; i++) {
    const [a, b] = [(i / sides) * Math.PI * 2, ((i + 1) / sides) * Math.PI * 2];
    const at = (r, angle, y) => [Math.sin(angle) * r, y, Math.cos(angle) * r];
    const mid = (a + b) / 2;
    const sign = inward ? -1 : 1;
    const normal = [
      Math.sin(mid) * Math.cos(slope) * sign,
      Math.sin(slope) * sign,
      Math.cos(mid) * Math.cos(slope) * sign,
    ];
    const r = Math.max(r0, r1);
    const span = [a * r, y0, b * r, y1];
    const corners = [at(r0, a, y0), at(r0, b, y0), at(r1, b, y1), at(r1, a, y1)];
    if (inward) quad(out, corners[1], corners[0], corners[3], corners[2], normal, [span[2], y0, span[0], y1]);
    else quad(out, ...corners, normal, span);
  }
}

// A flat ring (or disc, inner 0) at height y, facing up (or down).
function flatRing(out, sides, outer, inner, y, down) {
  for (let i = 0; i < sides; i++) {
    const [a, b] = [(i / sides) * Math.PI * 2, ((i + 1) / sides) * Math.PI * 2];
    const p = (r, angle) => [Math.sin(angle) * r, y, Math.cos(angle) * r];
    const corners = [p(outer, a), p(outer, b), p(inner, b), p(inner, a)];
    const uv = (point) => [point[0], point[2]];
    const n = out.positions.length / 3;
    const order = down ? [0, 3, 2, 1] : [0, 1, 2, 3];
    for (const k of order) {
      out.positions.push(...corners[k]);
      out.normals.push(0, down ? -1 : 1, 0);
      out.uvs.push(...uv(corners[k]));
    }
    out.index.push(n, n + 1, n + 2, n, n + 2, n + 3);
  }
}

function ringShape([outer, inner, tall, sides = SIDES]) {
  const out = { positions: [], normals: [], uvs: [], index: [] };
  roundSide(out, sides, [outer, 0], [outer, tall], false);
  roundSide(out, sides, [inner, 0], [inner, tall], true);
  flatRing(out, sides, outer, inner, tall, false);
  return out;
}

function cylinderShape([radius, tall, sides = SIDES, top = radius]) {
  const out = { positions: [], normals: [], uvs: [], index: [] };
  roundSide(out, sides, [radius, 0], [top, tall], false);
  if (top > 0) flatRing(out, sides, top, 0, tall, false);
  flatRing(out, sides, radius, 0, 0, true);
  return out;
}

function planeShape([w, h]) {
  const out = { positions: [], normals: [], uvs: [], index: [] };
  quad(out, [-w / 2, 0, 0], [w / 2, 0, 0], [w / 2, h, 0], [-w / 2, h, 0], [0, 0, 1], [0, 0, 1, 1]);
  return out;
}

// A crumpled cloth: a dome whose radius and height wander in lumps and sharp folds (seeded, the same every load),
// with smooth normals, so it shades darker in its folds as cloth does.
function crumpleShape([radius, tall, seed = 1]) {
  const RINGS = 9;
  const SIDES_ROUND = 28;
  const wave = (a, b, k) => Math.sin(a * k + seed * 1.7) * Math.cos(b * (k - 1) + seed * 2.3);
  const positions = [];
  const uvs = [];
  for (let i = 0; i <= RINGS; i++) {
    const polar = (i / RINGS) * (Math.PI / 2);
    for (let j = 0; j <= SIDES_ROUND; j++) {
      const round = (j / SIDES_ROUND) * Math.PI * 2;
      const fold = Math.abs(Math.sin(round * 3 + polar * 4 + seed)) * 0.24; // sharp creases
      const lump = 0.16 * wave(round, polar, 3) + 0.1 * wave(round + polar, polar, 5) - fold;
      const r = radius * Math.sin(polar) * (1 + (i === RINGS ? lump * 0.4 : lump));
      const y = i === RINGS ? 0 : tall * Math.cos(polar) * (1 + 0.6 * lump);
      positions.push(Math.sin(round) * r, Math.max(0, y), Math.cos(round) * r);
      uvs.push((round * radius) / 1, polar * tall);
    }
  }
  const index = [];
  const row = SIDES_ROUND + 1;
  for (let i = 0; i < RINGS; i++) {
    for (let j = 0; j < SIDES_ROUND; j++) {
      const a = i * row + j;
      index.push(a, a + row, a + 1, a + 1, a + row, a + row + 1);
    }
  }
  const shape = new THREE.BufferGeometry();
  shape.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  shape.setIndex(index);
  shape.computeVertexNormals();
  return { positions, normals: [...shape.getAttribute("normal").array], uvs, index };
}

const SHAPES = {
  box: boxShape,
  ring: ringShape,
  cylinder: cylinderShape,
  cone: ([radius, tall, sides = SIDES]) => cylinderShape([radius, tall, sides, 0]),
  disc: ([radius, sides = SIDES]) => {
    const out = { positions: [], normals: [], uvs: [], index: [] };
    flatRing(out, sides, radius, 0, 0, false);
    return out;
  },
  plane: planeShape,
};

export function shapeModel(part) {
  const make = SHAPES[part.shape];
  if (!make)
    throw new Error(`a set part has no shape "${part.shape}" (one of ${Object.keys(SHAPES).join(", ")})`);
  const made =
    part.crumple !== undefined
      ? crumpleShape([...(part.size || [1, 1]).slice(0, 2), part.crumple])
      : make(part.size || [1, 1, 1]);
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(made.positions, 3));
  geometry.setAttribute("normal", new THREE.Float32BufferAttribute(made.normals, 3));
  geometry.setAttribute("uv", new THREE.Float32BufferAttribute(made.uvs, 2));
  geometry.setIndex(made.index);
  const mesh = new THREE.Mesh(geometry, materialFor(part));
  mesh.userData.metres = part.shape !== "plane"; // its uv is in metres: a painting is laid on it by size
  const group = new THREE.Group();
  group.add(mesh);
  return group;
}
