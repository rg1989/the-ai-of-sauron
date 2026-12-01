// The set pieces of a diorama (ported from the old set-pieces.js): things built of ready-made 3D models (a market
// stall with its goods, the old well, a toll gate) that stand where the zone says, turned to fit, and the single
// models of the tiles (a barrel on a barrel square, tile-models.js). A set (content/kit/sets/<id>.json) says which
// models make one thing and where each stands in it, in metres:
//   {"id": "well", "size": [1.4, 2.0], "parts": [{"model": "quaternius-lowpoly-village/Well.glb", "at": [0, 0.5, 0]}]}
//   part keys: model, at, turn, lean, scale, squash, tint, cloth, bright, emit; set keys: glows [{at, colour, size}]
// A zone's "diorama.models" places sets: {"set", "at": [x, z] squares, "turn", "scale", "cloth", "outside"}; a single
// may be a set too, with "up": how high it stands, in squares (a crystal on the top of the rock).
// A set the kit lacks is an error that names it (set-files.js). A model that still does not come after its tries
// (retry.js) leaves out the one piece it belongs to: the error is logged and the piece listed (missing()), so one
// lost bottle never blanks the whole board. A part may be a shape made here (prims.js) and wear kit paintings
// (paint.js).
//
//   makeSetPieces(scene, room, log = console) -> {build(list, sets, singles, paintings, rockTall), clear(),
//                                  lamps(amount), setOpen(ids), columns(), flames(), frame(t, still), missing(),
//                                  sinkWith(sunk), cutBy(cuts, t), withRock(view)}
//     withRock(view): what stands on the top of the rock or leans on it (set-stand.js) sinks with the rock where it
//     stands (terrain.js sink's view; rock-sunk.js)
//     cutBy(cuts, t): a tall piece whose set says "cut": true fades out whole while cuts(box, was) (cut-view.js)
//     sinkWith(sunk): the pieces against a wall (against.js) hide while sunk(building, run) says it is sunk
//     paintings: Map piece id -> texture, the kit paintings the sets' parts are painted with
//     columns(): [{x0, x1, z0, z1, top, cell, oriented, set, exact(ray)}] one box for each piece, for the pointer;
//                exact: the ray against the piece's own meshes (ray.js nearest)
//     missing(): the sets (or models) of the pieces left out at the last build
//     glows(): [{x, y, z, colour, size}] where the sets' glows are (crystals; lamp posts at dusk and night), for the
//              room light (rooms.js); none while the preset has no lamps lit
//     flames(): [{x, y, z, flame, cell}] where each flame burns, in squares
//     fog(fogAt): how seen a point is (ground.js fogAt), so a flame's core never shines in the dark of the fog

import * as THREE from "../../../vendor/three/three.module.js";
import { ORDER } from "../order.js";
import { cutPieces } from "./set-cut.js";
import { sunkHeight, sunkness } from "./rock-sink.js";
import { setSink, sinkUniforms, sinkingMesh } from "./rock-sunk.js";
import { flamesOf, lampsOf } from "./set-melt.js";
import { makeAll, onRock, standAll } from "./set-stand.js";
import { softDisc } from "./textures.js";

const LAMP = 0.85; // a lamp's light at full night
const FLAME_DAY = 0.75; // how much a flame glows in daylight, against a lamp at full night
const FLAME_SIZE = { fire: 0.42, torch: 0.2, lantern: 0.16, candle: 0.07 }; // squares across its bright core
const FLAME_STRENGTH = { fire: 0.75, torch: 0.6, lantern: 0.5, candle: 0.35 };

function lampSprite(disc, lamp) {
  const material = new THREE.SpriteMaterial({
    map: disc,
    color: lamp.colour,
    transparent: true,
    opacity: 0,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  const sprite = new THREE.Sprite(material);
  sprite.position.set(lamp.x, lamp.y, lamp.z);
  sprite.scale.set(lamp.size, lamp.size, 1);
  sprite.renderOrder = ORDER.vfx;
  sprite.userData = { size: lamp.size, flame: !!lamp.flame, strength: lamp.strength ?? 1 };
  return sprite;
}

function flameLamp(one) {
  const colour = `#${one.flame.colour.toString(16).padStart(6, "0")}`;
  const size = FLAME_SIZE[one.flame.kind] || 0.3;
  const strength = FLAME_STRENGTH[one.flame.kind] || 0.5;
  return { x: one.x, y: one.y, z: one.z, colour, size, strength, flame: true };
}

// The pieces against a wall hide while it is sunk: sunk(building, run) -> 0 to 1 (houses.js wallSunk).
function sinkWith(root, sunk) {
  for (const batch of root.children) {
    const wall = batch.userData.against;
    if (wall) batch.visible = sunk(wall.building, wall.run) < 0.5;
  }
}

// The sets' lamps (a crystal's), each knowing whether it stands on the rock's top.
function glowsOf(sources, loaded, rockTall) {
  return sources
    .filter((one) => one.set)
    .flatMap((entry) => {
      const rocky = onRock(entry, loaded.get(entry.set), rockTall);
      return lampsOf(entry, loaded.get(entry.set)).map((lamp) => ({ ...lamp, onRock: rocky }));
    });
}

// The pieces on the outside of an open building hide (a mill's sails while the party is inside).
function openBatches(root, ids) {
  for (const batch of root.children) {
    if (batch.userData.outside) batch.visible = !ids.has(batch.userData.outside);
  }
}

// What stands on the rock's top rides down with it, and what leans on its face is pressed down with it (rock-sunk.js);
// the lamps of the things on a sunk top go out (glows()).
function withRock(state, view) {
  state.view = view;
  if (state.sinkU) setSink(state.sinkU, view);
}

// The rock's batch sinks with the rock.
function rockBatch(batches, rockTall) {
  const batch = batches.find((one) => one.userData.withRock);
  if (!batch) return null;
  const uniforms = sinkUniforms(rockTall);
  for (const mesh of batch.children) if (mesh.isMesh) sinkingMesh(mesh, uniforms, true);
  return uniforms;
}

// A box of a thing on the rock, where it stands now.
function sunkBox(box, view) {
  if (box.batch?.userData.withRock !== true || !(view.level > 0)) return box;
  const sunk = sunkness(view, ...(box.anchor || [(box.x0 + box.x1) / 2, (box.z0 + box.z1) / 2]));
  return { ...box, top: sunkHeight(box.top, sunk, view.tall) };
}

// A piece on the outside of a building takes no pointer: the building and its door behind it do; nor does a piece a
// close camera has taken away. A piece on the rock is where the rock's sinking has put it.
function columnsOf(state) {
  const view = state.view || STILL;
  const pointable = state.boxes.filter((box) => !box.outside && !(box.batch?.userData.fade > 0.5));
  return pointable.map((box) => sunkBox(box, view));
}

const lampLit = (glow, view) => !glow.onRock || !(view.level > 0) || sunkness(view, glow.x, glow.z) < 0.5;

// A glow on each flame of the pieces; returns where the flames burn. The glows of the sets (a crystal, a lamp post's
// lantern) are no sprite: they light their surroundings through the room light (glows(), rooms.js).
function hangLamps(lights, disc, made) {
  const burning = made.flatMap(flamesOf);
  for (const one of burning) lights.add(lampSprite(disc, flameLamp(one)));
  return burning;
}

// A flame's core wavers, each on its own, and shows only as much as its square is in sight (fog.js).
function flicker(lights, t, still, glowOf, fogAt) {
  for (const sprite of lights.children) {
    const seed = sprite.position.x * 12.9898 + sprite.position.z * 78.233;
    const k = still ? 1 : 1 + 0.1 * Math.sin(t * 0.013 + seed) + 0.06 * Math.sin(t * 0.031 + seed * 1.3);
    const { seen, known } = fogAt(sprite.position.x, sprite.position.z);
    sprite.material.opacity = glowOf(sprite) * k * known * (0.35 + 0.65 * seen);
    sprite.scale.setScalar(sprite.userData.size * (0.96 + 0.04 * k));
  }
}

const CLEAR = () => ({ seen: 1, known: 1 });
const STILL = { level: 0, focus: [0, 0], toward: [0, 0], tall: 0 }; // the rock not sunk at all (withRock)

function disposeAll(root, lights) {
  root.traverse((part) => {
    if (!part.isMesh) return;
    part.geometry.dispose();
    part.material.dispose();
  });
  root.clear();
  lights.children.forEach((sprite) => sprite.material.dispose());
  lights.clear();
}

const freshState = () => ({
  run: 0,
  glowing: 0,
  boxes: [],
  burning: [],
  open: new Set(),
  missing: [],
  glows: [],
});

export function makeSetPieces(scene, room, log = console) {
  const root = new THREE.Group();
  const lights = new THREE.Group(); // the lamps: sprites, never melted into the meshes
  scene.add(root, lights);
  const disc = softDisc();
  const state = freshState();
  let fogAt = CLEAR;

  const glowOf = (sprite) => {
    const { flame, strength } = sprite.userData;
    return LAMP * strength * (flame ? Math.max(state.glowing, FLAME_DAY) : state.glowing);
  };

  function lamps(amount) {
    state.glowing = amount || 0;
    for (const sprite of lights.children) sprite.material.opacity = glowOf(sprite);
  }

  function clear() {
    state.run += 1;
    disposeAll(root, lights);
    state.boxes = [];
    state.burning = [];
    state.glows = [];
  }

  async function build(list, loaded, singles = [], paintings = new Map(), rockTall = 0) {
    clear();
    const mine = state.run;
    const { sources, made, missing } = await makeAll([...singles, ...list], loaded, log);
    if (mine !== state.run) return;
    state.missing = missing;
    const { batches, boxes } = standAll(made, sources, loaded, room, paintings, rockTall);
    root.add(...batches);
    state.sinkU = rockBatch(batches, rockTall);
    state.boxes = boxes;
    setOpen(state.open);
    state.burning = hangLamps(lights, disc, made);
    state.glows = glowsOf(sources, loaded, rockTall);
    lamps(state.glowing);
  }

  function setOpen(ids) {
    state.open = ids;
    openBatches(root, ids);
  }

  return {
    build,
    clear,
    lamps,
    setOpen,
    columns: () => columnsOf(state),
    cutBy: (cuts, t) => cutPieces(root, cuts, t),
    flames: () => state.burning,
    missing: () => state.missing,
    glows: () => (state.glowing > 0 ? state.glows.filter((glow) => lampLit(glow, state.view || STILL)) : []),
    withRock: (view) => withRock(state, view),
    frame: (t, still) => flicker(lights, t, still, glowOf, fogAt),
    sinkWith: (sunk) => sinkWith(root, sunk),
    fog: (fn) => (fogAt = fn || CLEAR),
  };
}
