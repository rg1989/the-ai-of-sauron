// The top of a cave's rock as a mesh (terrain.js): the outline's inside cut into small triangles (rock-top.js), so
// it bends where the rock sinks part way (rock-sunk.js), with gentle lumps away from the rim, so it reads as rough
// rock and not as a table top, lit by the room light (a crystal on it) and under the fog. It has no painting of its
// own: it wears the walls' rough painting, darker, and where it sinks the sunk look (rock-sunk-look.js): its ledges
// rise, a lit lip, a fall into the dark. Its recipe's "top" gives only its tint ("piece" is for the content check).
//
//   rockLid(loops, tall, recipe, room, keep, wall) -> mesh   loops: the rock's outline, dense (rock-top.js
//                                        densify); keep: [[x, z]] where things stand on the top (no lump there);
//                                        wall: the walls' rough painting for the top (rock-sunk-look.js)
//   lidShape(loops, tall, keep) -> BufferGeometry   its shape, with the attributes rim (squares from the rim, up
//                                        to RIM_REACH), relief and reliefNormal
//   unreadTopKeys(top) -> [key]          the keys of a recipe's "top" the lid does not read; rockLid names them at
//                                        load (console.error), so a dead key is never changed for nothing

import * as THREE from "../../../vendor/three/three.module.js";
import { ORDER } from "../order.js";
import { roomLit } from "./room-light.js";
import { areaOf, containsPoint } from "./outline.js";
import { bumpsOf, refine, reliefOf, rimDistanceOf } from "./rock-top.js";
import { RIM_REACH, sunkLook } from "./rock-sunk-look.js";

const FINE = 0.7; // squares: the longest stretch inside the top
const NEAR = 3; // squares: the lumps and ledges ask no further from the rim than this (a quick search)
const DEEP = 0.5; // how dark the top is far from the rim, against its rim
const TOP_KEYS = ["piece", "tint"]; // what a recipe's "top" may say: its tint here, its piece for the content check

// The outer loops with their holes.
function groupsOf(loops) {
  const groups = loops.filter((loop) => areaOf(loop) < 0).map((outer) => ({ outer, holes: [] }));
  for (const hole of loops.filter((loop) => areaOf(loop) > 0)) {
    const homes = groups.filter((group) => containsPoint(group.outer, hole[0]));
    homes.sort((a, b) => Math.abs(areaOf(a.outer)) - Math.abs(areaOf(b.outer)));
    homes[0]?.holes.push(hole);
  }
  return groups;
}

// One outer loop with its holes, cut fine; triangles turned to face up.
function pieceOf({ outer, holes }) {
  const loops = [outer, ...holes];
  const points = loops.flat();
  const starts = [];
  let n = 0;
  for (const loop of loops) {
    starts.push([n, loop.length]);
    n += loop.length;
  }
  const loopOf = (i) => starts.find(([s, len]) => i >= s && i < s + len);
  const onRim = (a, b) => {
    if (a >= n || b >= n) return false;
    const [s, len] = loopOf(a);
    if (b < s || b >= s + len) return false;
    const d = Math.abs(a - b);
    return d === 1 || d === len - 1;
  };
  const flat = (loop) => loop.map(([x, z]) => new THREE.Vector2(x, z));
  const triangles = THREE.ShapeUtils.triangulateShape(flat(outer), holes.map(flat)).map(([a, b, c]) => {
    const [pa, pb, pc] = [points[a], points[b], points[c]];
    const up = (pb[1] - pa[1]) * (pc[0] - pa[0]) - (pb[0] - pa[0]) * (pc[1] - pa[1]) > 0;
    return up ? [a, b, c] : [a, c, b];
  });
  return refine(points, triangles, onRim, FINE);
}

// Squares from the rim, each point asked once: near the rim a quick search, further in a wide one (the fall into
// the dark reaches RIM_REACH).
function rimsOf(loops) {
  const near = rimDistanceOf(loops, NEAR);
  const far = rimDistanceOf(loops, RIM_REACH);
  const known = new Map();
  const nearOnly = ([x, z]) => {
    const key = `${x},${z}`;
    if (!known.has(key)) known.set(key, near([x, z]));
    return known.get(key);
  };
  const full = (p) => {
    const d = nearOnly(p);
    return d < NEAR ? d : far(p);
  };
  return { nearOnly, full };
}

export function lidShape(loops, tall, keep) {
  const { nearOnly, full } = rimsOf(loops);
  const positions = [];
  const raised = []; // the top with its ledges up, as it is when sunk all the way: for their normals
  const uvs = [];
  const rims = [];
  const reliefs = [];
  const index = [];
  for (const group of groupsOf(loops)) {
    const { points, triangles } = pieceOf(group);
    const base = positions.length / 3;
    const bumps = bumpsOf(points, nearOnly, keep);
    const relief = reliefOf(points, nearOnly, keep);
    points.forEach(([x, z], i) => {
      positions.push(x, tall + bumps[i], z);
      raised.push(x, bumps[i] + relief[i], z);
      uvs.push(x, z);
      rims.push(full([x, z]));
      reliefs.push(relief[i]);
    });
    for (const tri of triangles) index.push(...tri.map((i) => base + i));
  }
  const shape = new THREE.BufferGeometry();
  shape.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  shape.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  shape.setAttribute("rim", new THREE.Float32BufferAttribute(rims, 1));
  shape.setAttribute("relief", new THREE.Float32BufferAttribute(reliefs, 1));
  shape.setIndex(index);
  shape.computeVertexNormals();
  shape.setAttribute("reliefNormal", normalsOf(raised, index));
  return shape;
}

function normalsOf(positions, index) {
  const shape = new THREE.BufferGeometry();
  shape.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  shape.setIndex(index);
  shape.computeVertexNormals();
  const normals = shape.getAttribute("normal");
  shape.dispose();
  return normals;
}

export function unreadTopKeys(top) {
  return Object.keys(top || {}).filter((key) => !TOP_KEYS.includes(key));
}

function sayUnread(recipe) {
  for (const key of unreadTopKeys(recipe.top)) {
    console.error(
      `recipe ${recipe.id}: top.${key} is not read: the rock's top wears the walls' painting ` +
        `(rock-sunk-look.js); take it out of content/kit/recipes/${recipe.id}.json`,
    );
  }
}

// The colour the walls' painting is laid on with (the sunk look paints it); its emissive is set by terrain.js light().
function lidMaterial(recipe, room, wall) {
  sayUnread(recipe);
  const material = new THREE.MeshLambertMaterial({ color: recipe.top?.tint || "#5a504a" });
  return sunkLook(deepening(roomLit(material, room)), wall);
}

// Away from the rim the top goes darker, so the rock reads as a deep dark mass round the rooms and not as a grey
// table top; the lamps on it (a crystal up there) still light it.
function deepening(material) {
  const before = material.onBeforeCompile;
  material.onBeforeCompile = (shader, renderer) => {
    before?.call(material, shader, renderer);
    shader.vertexShader = `attribute float rim;\nvarying float vRim;\n${shader.vertexShader}`.replace(
      "#include <begin_vertex>",
      "#include <begin_vertex>\nvRim = rim;",
    );
    shader.fragmentShader = `varying float vRim;\n${shader.fragmentShader}`.replace(
      "#include <opaque_fragment>",
      `outgoingLight *= mix(1.0, ${DEEP.toFixed(2)}, smoothstep(0.5, 2.8, vRim));\n#include <opaque_fragment>`,
    );
  };
  const key = material.customProgramCacheKey();
  material.customProgramCacheKey = () => `${key}|deep`;
  return material;
}

export function rockLid(loops, tall, recipe, room, keep, wall) {
  const lid = new THREE.Mesh(lidShape(loops, tall, keep), lidMaterial(recipe, room, wall));
  lid.castShadow = true;
  lid.receiveShadow = true;
  lid.renderOrder = ORDER.scenery;
  return lid;
}
