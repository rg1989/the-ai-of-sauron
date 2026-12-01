// The painted cards of a diorama (ported from the old cutouts.js): the plants the zone's block scatters (trees,
// bushes, flowers, mushrooms: scatter.js, trim.js), as upright cards; every other piece is a 3D model (solids.js).
// They are scenery only: never a figure. A card turns about the up axis to face the camera and lies back by a part
// of the camera's tilt. All cards of one kit piece are one instanced mesh, opaque with an alpha test, so they write
// depth (ORDER.scenery). Their shadows come from twins
// that only the sun sees (layer 1, light.js) and always face the sun; each card has a soft round shadow at its foot.
// A card is not lit: its colour is the preset's tint, cooler in a building's shadow. The see-through dither is gone:
// a figure behind a card shows as its own silhouette (the figures' x-ray).
//
//   makeCutouts(scene, room) -> {build(items, kit), clear(), face(yaw, tilt), light(preset, boxes), pick(view, size,
//                          px, py) -> {x, y, piece, depth} | null, point(cell), count(), glows(), cutBy(cuts),
//                          sinkWith(sunk), withRock(view)}
//     withRock(view): a card on the top of the rock (a glow mushroom up there) rides down with it, with its shadow,
//     and its light goes out,
//     while the rock is sunk out of the camera's way (rock-sink.js)
//     room: the ground's room uniforms (the fog of war); glows(): [{x, y, z, colour, size}] the glowing plants (a glow
//     mushroom), for the room light (rooms.js), while the preset's lamps are lit

import * as THREE from "../../../vendor/three/three.module.js";
import { ORDER } from "../order.js";
import { awayFrom } from "./beyond-plants.js";
import { maskOf, pickCard } from "./card-pick.js";
import { foggedMaterial } from "./fog.js";
import { hasSun, sunYaw } from "./presets.js";
import { shaded } from "./ray.js";
import { sunkHeight, sunkness } from "./rock-sink.js";
import { softDisc } from "./textures.js";

export const LEAN = 0.3; // a card lies back by this part of the camera's tilt
const BLOB = 0.42; // how dark the round shadow is
const POINTED = 1.3; // how much brighter the card under the pointer is
const GLOW = 1.5; // squares a glowing plant's light reaches (rooms.js), at its size 1
const SHINE = 1.9; // a glowing plant (a glow mushroom) shines of itself this much brighter where lamps are lit
const CUT_TALL = 1.6; // squares: a card this tall (a tree) is taken away whole by a close camera (cutaway.js)
const LAMP = "#ffc46b"; // the warm light of a lamp that names no colour of its own ("glowColour" in the index)
const CARD = new THREE.PlaneGeometry(1, 1).translate(0, 0.5, 0);
const LYING = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
const WHITE = [1, 1, 1];
let disc = null; // the soft round shadow, made on first use (no canvas in Node)
const DISC = () => (disc ??= softDisc());

function instanced(material, count, order) {
  const mesh = new THREE.InstancedMesh(CARD, material, count);
  mesh.frustumCulled = false; // its instances stand all over the zone
  mesh.renderOrder = order;
  return mesh;
}

function groupOf(id, list, kit, room) {
  const piece = kit.piece(id);
  const [w, h] = kit.px(id);
  const map = kit.texture(id);
  const mask = maskOf(map);
  for (const item of list) {
    const own = piece.tint || WHITE;
    const hue = item.hue || WHITE;
    Object.assign(item, {
      mask,
      wide: (item.tall * w) / h,
      tint: own.map((k, i) => k * hue[i]),
      shady: false,
    });
  }
  const face = { map, alphaTest: 0.5, alphaToCoverage: true, side: THREE.DoubleSide };
  const material = new THREE.MeshBasicMaterial(face);
  const card = instanced(room ? foggedMaterial(material, room) : material, list.length, ORDER.scenery);
  const twin = instanced(
    new THREE.MeshBasicMaterial({ map, alphaTest: 0.5, side: THREE.DoubleSide }),
    list.length,
    0,
  );
  twin.castShadow = true;
  twin.layers.set(1); // only the sun's shadow camera sees it
  return { card, twin, items: list, piece };
}

// The light of a glowing plant, at the height its piece says, in the piece's own colour (a glow mushroom's teal): no
// sprite, it lights the ground and rock round it (rooms.js glows) and its card shines (paint).
function glowOf(item, height, colour) {
  const y = (item.up || 0) + item.tall * height;
  const size = GLOW * Math.max(0.5, item.tall);
  return { x: item.x, y, z: item.z, colour: colour || LAMP, size, onRock: (item.up || 0) > 0, of: item };
}

// The index names a glow's colour as a number, a "#rrggbb" or nothing.
function colourOf(colour) {
  if (colour === undefined || colour === null) return null;
  return typeof colour === "number" ? `#${colour.toString(16).padStart(6, "0")}` : colour;
}

function blobsOf(all, disc) {
  const blob = { map: disc, color: 0x000000, transparent: true, opacity: BLOB, depthWrite: false };
  const blobs = new THREE.InstancedMesh(LYING, new THREE.MeshBasicMaterial(blob), Math.max(1, all.length));
  blobs.frustumCulled = false;
  blobs.renderOrder = ORDER.marks - 0.6;
  placeBlobs(blobs, all);
  return blobs;
}

function placeBlobs(blobs, all) {
  const dummy = new THREE.Object3D();
  all.forEach((item, i) => {
    dummy.position.set(item.x, item.up ? item.up - (item.drop || 0) + 0.02 : 0.005, item.z); // just over the rock
    const k = item.floats ? 0 : 1; // what floats over a drop has no shadow on the ground
    dummy.scale.set(item.wide * 0.85 * k, 1, item.wide * 0.5 * k);
    dummy.updateMatrix();
    blobs.setMatrixAt(i, dummy.matrix);
  });
  blobs.instanceMatrix.needsUpdate = true;
}

// The cards on the rock's top ride down with it where it sinks (rock-sink.js view), their shadows too; true when
// one moved.
function rockCards(state, view) {
  let changed = false;
  for (const item of state.all) {
    if (!((item.up || 0) > 0)) continue;
    const sunk = view.level > 0 ? sunkness(view, item.x, item.z) : 0;
    const drop = Math.round((item.up - sunkHeight(item.up, sunk, item.up)) * 100) / 100;
    if (drop === (item.drop || 0)) continue;
    item.drop = drop;
    item.rocked = sunk > 0.5; // its lamp goes out
    changed = true;
  }
  if (changed && state.blobs) placeBlobs(state.blobs, state.all);
  return changed;
}

function place(mesh, items, turnY, turnX, cutting = true) {
  const dummy = new THREE.Object3D();
  items.forEach((item, i) => {
    dummy.position.set(item.x, (item.up || 0) - (item.drop || 0), item.z); // up: it stands on rock (drop: sunk)
    dummy.rotation.set(turnX, turnY, 0, "YXZ");
    // a tree taken away (cutBy), a plant on a sunk wall's trim, the wood past the edge on the camera's side
    const away = cutting && item.beyond ? awayFrom(item.out, turnY) : 1;
    const k = cutting && (item.cut || item.sunk) ? 0 : away;
    dummy.scale.set(item.wide * (item.mirror ? -1 : 1) * k, item.tall * k, 1);
    dummy.updateMatrix();
    mesh.setMatrixAt(i, dummy.matrix);
  });
  mesh.instanceMatrix.needsUpdate = true;
}

// Each card's colour: the preset's tint, its piece's own, the shade of a building, the pointer's light.
function paint(groups, preset, pointed) {
  const lit = preset ? preset.lamps : 0;
  const tint = preset ? preset.cutout : WHITE;
  const cool = preset ? preset.shade : WHITE;
  const colour = new THREE.Color();
  for (const group of groups) {
    group.items.forEach((item, i) => {
      const shade = item.shady ? cool : WHITE;
      const lift = (item === pointed ? POINTED : 1) * (group.piece.glow ? 1 + (SHINE - 1) * lit : 1);
      colour.setRGB(...[0, 1, 2].map((c) => tint[c] * item.tint[c] * shade[c] * lift));
      group.card.setColorAt(i, colour);
    });
    if (group.card.instanceColor) group.card.instanceColor.needsUpdate = true;
  }
}

// A tall card (a tree) between a close camera and its look point is taken away whole (cutaway.js). True when a
// card changed.
function cutCards(all, cuts) {
  let changed = false;
  for (const item of all) {
    if (item.tall < CUT_TALL) continue;
    const half = item.wide * 0.3;
    const box = { x0: item.x - half, x1: item.x + half, z0: item.z - half, z1: item.z + half };
    const cut = cuts({ ...box, top: (item.up || 0) + item.tall }, !!item.cut);
    if (cut !== !!item.cut) changed = true;
    item.cut = cut;
  }
  return changed;
}

// A plant on a wall's trim (a planter's flowers) hides while that wall is sunk: sunk(building, run) -> 0 to 1.
function sinkCards(all, sunk) {
  let changed = false;
  for (const item of all) {
    if (!item.against) continue;
    const down = sunk(item.against.building, item.against.run) >= 0.5;
    if (down !== !!item.sunk) changed = true;
    item.sunk = down;
  }
  return changed;
}

// The cards in the preset's light: shaded where a building stands between them and the sun, their shadow twins
// turned to the sun.
function lightCards(state, preset, boxes) {
  state.preset = preset;
  const toSun = hasSun(preset) ? preset.sun.from : null;
  for (const item of state.all) {
    item.shady = !!toSun && shaded(item.x, (item.up || 0) + item.tall * 0.45, item.z, toSun, boxes);
  }
  for (const group of state.groups) {
    group.twin.visible = !!toSun;
    place(group.twin, group.items, toSun ? sunYaw(preset.sun.from) : 0, 0, false);
  }
  paint(state.groups, preset, state.pointed);
}

// The card under the pointer, of those not taken away by a close camera.
function pickOf(all, view, size, px, py) {
  const shown = all.filter((item) => !item.cut && !item.beyond); // the wood past the edge takes no pointer
  const hit = pickCard(shown, view, size, px, py, LEAN);
  return hit && { x: hit.item.cell[0], y: hit.item.cell[1], piece: hit.item.piece, depth: hit.depth };
}

export function makeCutouts(scene, room = null) {
  const root = new THREE.Group();
  scene.add(root);
  const state = { groups: [], all: [], glows: [], pointed: null, preset: null, facing: "" };

  function clear() {
    root.traverse((part) => {
      if (part.material) part.material.dispose();
    });
    root.clear();
    Object.assign(state, { groups: [], all: [], glows: [], facing: "", blobs: null, rockSunk: false });
  }

  function build(items, kit) {
    clear();
    const byPiece = Map.groupBy(items, (item) => item.piece);
    for (const [id, list] of byPiece) {
      const group = groupOf(id, list, kit, room);
      root.add(group.card, group.twin);
      state.groups.push(group);
      if (!group.piece.glow) continue;
      for (const item of list)
        state.glows.push(glowOf(item, group.piece.glow, colourOf(group.piece.glowColour)));
    }
    state.all = items;
    state.blobs = blobsOf(items, DISC());
    root.add(state.blobs);
    paint(state.groups, state.preset, state.pointed);
  }

  function face(yaw, tilt) {
    const key = `${yaw}|${tilt}`;
    if (key === state.facing) return;
    state.facing = key;
    for (const group of state.groups) place(group.card, group.items, yaw, -tilt * LEAN);
  }

  function point(cell) {
    const same = (item) => cell && item.cell[0] === cell[0] && item.cell[1] === cell[1];
    const next = state.all.find(same) || null;
    if (next === state.pointed) return;
    state.pointed = next;
    paint(state.groups, state.preset, next);
  }

  const lit = (glow) => !(glow.onRock && glow.of?.rocked);
  const glows = () => (state.preset?.lamps > 0 ? state.glows.filter(lit) : []);
  // a card shown again or hidden is placed again at the next face()
  const redo = (changed) => changed && (state.facing = "");
  return {
    build,
    clear,
    face,
    light: (preset, boxes) => lightCards(state, preset, boxes),
    pick: (view, size, px, py) => pickOf(state.all, view, size, px, py),
    point,
    cutBy: (cuts) => redo(cutCards(state.all, cuts)),
    sinkWith: (sunk) => redo(sinkCards(state.all, sunk)),
    withRock: (view) => redo(rockCards(state, view)),
    count: () => state.all.length,
    glows,
  };
}
