// The masses of a diorama that are not buildings (mass.js, outline.js; ported from the old terrain.js without the
// fog). Rock (cave walls, a cliff) stands as solid masses: painted faces as tall as the recipe says under a flat
// top of dark rough rock; at the map's edge the rock runs on into the dark. A drop (a chasm, open sky round a peak) is a hole in the ground: the ground's shader leaves
// the dropped squares out, cliff sides hang below the rim, and far below may lie a sheet with a painting that
// drifts (clouds). With no sheet, the backdrop shows in the hole (the dark of a chasm).
//
//   makeTerrain(scene, ground) -> {build, clear, light, frame, columns, sink, rockTall}
//   build(zone, parts, kit, keep)  parts: {rock, drop}: null, or {tiles, recipe}; kit: {texture(id), px(id), has(id)};
//                            keep: [[x, z]] where things stand on the rock's top (rock-lid.js: no lump there)
//   light(preset)            the sheet under a drop takes the preset's tint for unlit things
//   frame(t)                 the sheet drifts
//   columns()                [{x0, x1, z0, z1, top, cell: [x, y]}]: one box per rock square, for the pointer
//   sink(eye, focus, t) -> view   the rock on the eye's side sinks to a stub while it hides what the camera looks
//                            at (rock-sink.js); eye: [x, height, z], focus: [x, z]; view: {level, focus, toward,
//                            tall, hold}, for what stands on the rock (sunkness, sunkHeight)
//   rockTall()               the rock's full height, or 0 with no rock
//   hold(points)             [[x, z]]: the shafts going up through the rock; round the first the rock sinks as one

import * as THREE from "../../../vendor/three/three.module.js";
import { ORDER } from "../order.js";
import { foggedMaterial } from "./fog.js";
import { roomLit } from "./room-light.js";
import { tileAt } from "./tiles.js";
import { cellsOf } from "./mass.js";
import { loopsOf, maskOf, wallsOf } from "./outline.js";
import { faceLook, roughOf } from "./rock-look.js";
import { makeRockSink, sunkHeight, sunkness } from "./rock-sink.js";
import { rockLid } from "./rock-lid.js";
import { densify } from "./rock-top.js";
import { setSink, sinkUniforms, sinkingMesh } from "./rock-sunk.js";

const FOOT = 0.7; // the foot of a rock face is this much darker than its top
const DEEP = 0.12; // the bottom of a drop's side is this dark, unless its recipe says ("walls": {"foot": 0.4})
const FACE_GLOW = 0.42;
const TOP_GLOW = 0.55; // the top of rock shows less of itself than its faces: it is the dark above the rooms
const SHEET = 240; // squares the sheet under a drop reaches past the map
const RIM = 4; // squares rock at the map's edge runs on past it, into the dark
const HOLD = 0.8; // squares round a shaft's collar where the rock sinks as one with it
const DENSE = 0.5; // squares: the longest stretch of the rock's outline
const PLAIN = 0.28; // the bottom of a wall painting with its pebbles
const HOLE_DETAIL = 8; // texels a square in the mask of a drop's hole, so its rim follows the round outline

function shapeOf(made) {
  const shape = new THREE.BufferGeometry();
  shape.setAttribute("position", new THREE.Float32BufferAttribute(made.positions, 3));
  shape.setAttribute("uv", new THREE.Float32BufferAttribute(made.uvs, 2));
  if (made.normals) shape.setAttribute("normal", new THREE.Float32BufferAttribute(made.normals, 3));
  shape.setIndex(made.index);
  return shape;
}

// The smooth outline of a part of a map (outline.js). outside: whether it goes on past the map's edge (a drop).
function loopsFor(map, part, outside) {
  const also = new Set((part.cells || []).map(([x, y]) => `${x},${y}`)); // squares it takes besides its tiles
  const isMass = (x, y) => part.tiles.includes(tileAt(map, x, y)) || also.has(`${x},${y}`);
  return loopsOf(isMass, map.width, map.height, { outside, join: !outside });
}

// The faces of a mass along its outline as one mesh, darker at the foot. The painting with its pebbles covers
// `paintTall` squares of height (the recipe's walls.paintTall, else the whole face) at the foot; above it the rough
// rock runs on from the painting's top with no seam (rock-look.js), so no band line runs along the rock.
function facesOf(loops, spec, recipe, kit, map, room, low) {
  const [w, h] = kit.px(recipe.walls.piece);
  const high = recipe.walls.paintTall || Math.abs(spec.to - spec.from);
  const made = footOf(wallsOf(loops, { ...spec, period: (high * w) / h, W: map.width, H: map.height }), low);
  const shape = shapeOf(made);
  shape.setAttribute("color", new THREE.Float32BufferAttribute(made.colours, 3));
  const painting = kit.texture(recipe.walls.piece);
  const rough = roughOf(painting.image, PLAIN);
  const material = new THREE.MeshLambertMaterial({
    map: painting,
    color: recipe.walls.tint || "#ffffff",
    vertexColors: true,
    emissiveMap: painting, // its painting shows of itself too (light()), as the unlit ground beside it does
  });
  const tallRough = 2 * high * (1 - PLAIN);
  material.userData.rough = rough;
  material.userData.wall = { rough, along: (high * w) / h, up: tallRough }; // for the sunk top (rock-lid.js)
  return new THREE.Mesh(
    shape,
    faceLook(roomLit(material, room), { rough, high, from: spec.from, tallRough }),
  );
}

// The foot of each face darker than its top.
function footOf(made, low) {
  const colours = [];
  for (let q = 0; q < made.looks.length; q++) colours.push(low, low, low, low, low, low, 1, 1, 1, 1, 1, 1);
  return { ...made, colours };
}

// The squares of a mass as a map `rim` squares wider on each side: past the map's edge the mass goes on as the edge
// square is, so rock at the map's edge runs on into the dark (fog.js fades all past the edge) and never ends in a
// straight cut.
function rimmed(map, part, rim) {
  const clamp = (v, n) => Math.min(n - 1, Math.max(0, v));
  const isMass = (x, y) =>
    part.tiles.includes(tileAt(map, clamp(x - rim, map.width), clamp(y - rim, map.height)));
  const W = map.width + 2 * rim;
  const H = map.height + 2 * rim;
  const loops = loopsOf(isMass, W, H, { outside: false, join: true });
  return loops.map((loop) => loop.map(([x, z]) => [x - rim, z - rim]));
}

function buildRock(root, ground, map, part, kit, keep) {
  const recipe = part.recipe;
  const tall = recipe.walls.tall;
  const loops = densify(rimmed(map, part, recipe.rim ?? RIM), DENSE); // short stretches: the rock bends as it sinks
  const faces = facesOf(loops, { from: -0.05, to: tall }, recipe, kit, map, ground.room, FOOT);
  faces.castShadow = true;
  faces.receiveShadow = true;
  faces.renderOrder = ORDER.scenery;
  const top = rockLid(loops, tall, recipe, ground.room, keep, faces.material.userData.wall);
  const uniforms = sinkUniforms(tall);
  sinkingMesh(faces, uniforms);
  sinkingMesh(top, uniforms);
  root.add(faces, top);
  const boxes = cellsOf(map, part.tiles).map(([x, y]) => ({
    x0: x,
    x1: x + 1,
    z0: y,
    z1: y + 1,
    top: tall,
    cell: [x, y],
  }));
  const isRock = (x, y) => part.tiles.includes(tileAt(map, clampTo(x, map.width), clampTo(y, map.height)));
  return { faces, top, boxes, tall, uniforms, sinking: makeRockSink(isRock, tall) };
}

const clampTo = (v, n) => Math.min(n - 1, Math.max(0, v));

// The rock as sunk now (rock-sink.js view): the shaders press it down (rock-sunk.js), the pointer's boxes follow.
function sunkTo(rock, view) {
  setSink(rock.uniforms, view);
  for (const box of rock.boxes) {
    const sunk = sunkness(view, (box.x0 + box.x1) / 2, (box.z0 + box.z1) / 2);
    box.top = sunkHeight(rock.tall, sunk, rock.tall);
  }
}

function sheetUnder(map, under, kit, room) {
  const size = Math.max(map.width, map.height) + SHEET;
  const painting = kit.texture(under.piece);
  painting.repeat.set(size / under.tile, size / under.tile);
  const plain = new THREE.MeshBasicMaterial({ map: painting, depthTest: false, depthWrite: false });
  const material = foggedMaterial(plain, room);
  const sheet = new THREE.Mesh(new THREE.PlaneGeometry(size, size).rotateX(-Math.PI / 2), material);
  sheet.position.set(map.width / 2, -under.deep, map.height / 2);
  sheet.renderOrder = ORDER.ground - 0.5;
  return sheet;
}

// A drop's sides fade down into the dark of its depth (the recipe's "abyss" colour), and the dark lies under it.
function abyssOf(material, from, colour) {
  const before = material.onBeforeCompile;
  material.onBeforeCompile = (shader, renderer) => {
    before?.call(material, shader, renderer);
    shader.uniforms.abyss = { value: new THREE.Color(colour) };
    shader.uniforms.abyssFrom = { value: from };
    shader.fragmentShader = `uniform vec3 abyss;\nuniform float abyssFrom;\n${shader.fragmentShader}`.replace(
      "#include <opaque_fragment>",
      `#include <opaque_fragment>
      float deep = clamp(vRoomAt.y / abyssFrom, 0.0, 1.0);
      gl_FragColor.rgb = mix(gl_FragColor.rgb, abyss, smoothstep(0.08, 0.85, deep));`,
    );
  };
  const key = material.customProgramCacheKey();
  material.customProgramCacheKey = () => `${key}|abyss`;
}

// The dark at the bottom of a drop is under the fog as the ground is: never-seen chasm is as black as never-seen
// floor, and past the map's edge it fades to black (fog.js).
function abyssSheet(map, colour, deep, room) {
  const size = Math.max(map.width, map.height) + SHEET;
  const plain = new THREE.MeshBasicMaterial({ color: colour, depthTest: false, depthWrite: false });
  const material = foggedMaterial(plain, room);
  const sheet = new THREE.Mesh(new THREE.PlaneGeometry(size, size).rotateX(-Math.PI / 2), material);
  sheet.position.set(map.width / 2, -deep, map.height / 2);
  sheet.renderOrder = ORDER.ground - 0.5;
  return sheet;
}

function buildDrop(root, ground, map, part, kit) {
  const recipe = part.recipe;
  const loops = loopsFor(map, part, true); // a drop goes on past the map: the land is an island in it
  ground.setDrop(maskOf(loops, map.width, map.height, HOLE_DETAIL, true), HOLE_DETAIL);
  const spec = { from: -recipe.walls.tall, to: 0, inward: true, edge: false };
  const faces = facesOf(loops, spec, recipe, kit, map, ground.room, recipe.walls.foot ?? DEEP);
  faces.renderOrder = ORDER.ground - 0.4; // before the ground: the ground of a nearer square covers them
  if (recipe.abyss) abyssOf(faces.material, -recipe.walls.tall, recipe.abyss);
  root.add(faces);
  let sheet = recipe.under?.piece ? sheetUnder(map, recipe.under, kit, ground.room) : null;
  if (!sheet && recipe.abyss) sheet = abyssSheet(map, recipe.abyss, recipe.walls.tall, ground.room);
  if (sheet) root.add(sheet);
  return { faces, sheet, under: recipe.under };
}

function disposeMesh(mesh) {
  mesh.parent?.remove(mesh);
  mesh.geometry.dispose();
  if (mesh.material.map) {
    mesh.material.map.repeat.set(1, 1);
    mesh.material.map.offset.set(0, 0);
  }
}

export function makeTerrain(scene, ground) {
  const root = new THREE.Group();
  scene.add(root);
  let rock = null; // {faces, top, boxes}
  let drop = null; // {faces, sheet, under}

  function clear() {
    for (const mesh of [rock?.faces, drop?.faces, drop?.sheet].filter(Boolean)) {
      disposeMesh(mesh);
      mesh.material.userData.rough?.dispose();
      mesh.material.dispose();
    }
    if (rock) {
      disposeMesh(rock.top);
      rock.top.material.dispose(); // it has no painting of its own; the walls' rough one goes with the faces
    }
    if (drop) ground.setDrop(null);
    rock = null;
    drop = null;
  }

  function build(map, parts, kit, keep = []) {
    clear();
    if (parts.rock) rock = buildRock(root, ground, map, parts.rock, kit, keep);
    if (parts.drop) drop = buildDrop(root, ground, map, parts.drop, kit);
  }

  // The faces show their painting at a share of the ground's own tint, so in a cave lit by torches (no sun) the
  // rock reads as painted rock and not as a black band; the lights add on top.
  function light(preset) {
    const tint = preset.ground.map((k, i) => k * preset.seen[i] * FACE_GLOW);
    for (const faces of [rock?.faces, drop?.faces].filter(Boolean)) faces.material.emissive.setRGB(...tint);
    rock?.top.material.emissive.setRGB(...tint.map((k) => k * TOP_GLOW));
    if (drop?.sheet && drop.under) drop.sheet.material.color.setRGB(...preset.cutout);
  }

  function frame(t) {
    if (!drop?.sheet || !drop.under) return;
    const [dx, dz] = drop.under.drift || [0, 0];
    const seconds = t / 1000;
    drop.sheet.material.map.offset.set((seconds * dx) / drop.under.tile, (seconds * dz) / drop.under.tile);
  }

  const STILL = { level: 0, focus: [0, 0], toward: [0, 0], tall: 0 };
  function sink(eye, focus, t) {
    if (!rock) return STILL;
    const before = rock.sinking.level();
    const level = rock.sinking.step(eye, focus, t);
    const view = { ...rock.sinking.view(), tall: rock.tall, hold: rock.hold };
    if (level !== before || level > 0) sunkTo(rock, view);
    return view;
  }

  // The rock round a shaft going up through it sinks as one with its collar (rock-sink.js SINK_GLSL sinkHold).
  function hold(points) {
    const at = points[0];
    if (!rock) return;
    rock.hold = at ? [at[0], at[1], HOLD] : null;
    rock.uniforms.sinkHold.value.set(at?.[0] || 0, at?.[1] || 0, at ? HOLD : 0);
  }

  const columns = () => (rock ? rock.boxes : []);
  return { build, clear, light, frame, sink, hold, rockTall: () => rock?.tall || 0, columns };
}
