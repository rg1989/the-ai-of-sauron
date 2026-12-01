// How the set pieces stand (set-pieces.js): every piece of a zone made from its set or model, melted into batches
// (set-melt.js), each piece with a box for the pointer. Most pieces melt into one batch; these stand apart, so they
// can go as a whole:
//   - a piece on the outside of a building (a mill's sails): it hides while the party is inside, as the roof does
//   - the pieces against one wall run (a bookcase, a hearth): they hide while that wall is sunk
//   - a tall piece whose set says "cut": true: a close camera fades it out whole (set-cut.js)
//   - what stands on the top of a cave's rock (a crystal or a mushroom up there) or leans on it (a set that says
//     "withRock": true: the ladder and the collar of its shaft): it sinks with the rock where the rock sinks out of
//     the camera's way (rock-sink.js, rock-sunk.js)
//
//   makeAll(list, loaded, log) -> Promise<{sources, made, missing}>
//   standAll(made, sources, loaded, room, paintings, rockTall) -> {batches, boxes}
//   onRock(source, set, rockTall) -> bool   rockTall: the height of the zone's rock, 0 with none

import * as THREE from "../../../vendor/three/three.module.js";
import { boxOf, melted, partOf } from "./set-melt.js";
import { shapeModel } from "./prims.js";
import { METRE, modelOf } from "./set-files.js";

const degrees = (d) => ((d || 0) * Math.PI) / 180;

export function onRock(source, set, rockTall) {
  if (!(rockTall > 0)) return false;
  return (source.up || 0) >= rockTall - 0.01 || !!set?.withRock;
}

// A piece on the rock sinks whole with the rock where it meets it (rock-sunk.js): where it stands, or the point of
// the rock it leans on (its set's "leansOn": [x, z], in metres of the set: the ladder's top in the collar).
function anchor(group, entry, set) {
  const k = METRE * (entry.scale || 1);
  const turn = degrees(entry.turn);
  const [x, z] = set?.leansOn || [0, 0];
  const at = [
    entry.at[0] + (x * Math.cos(turn) + z * Math.sin(turn)) * k,
    entry.at[1] + (-x * Math.sin(turn) + z * Math.cos(turn)) * k,
  ];
  group.userData.anchor = at;
  group.traverse((mesh) => {
    if (mesh.isMesh) mesh.userData.anchor = at;
  });
}

// A set where a zone places it.
async function standing(entry, set) {
  const group = new THREE.Group();
  const loaded = await Promise.all(
    set.parts.map((part) => (part.shape ? shapeModel(part) : modelOf(part.model))),
  );
  const lift = entry.bright || 1; // a whole set made lighter (in a cave lit by torches)
  const dye = entry.dye || entry.tint || ""; // a tile's or the zone's models entry's tint: it multiplies every part
  set.parts.forEach((part, i) => {
    group.add(
      partOf(loaded[i], { ...part, bright: (part.bright || 1) * lift, dye }, part.cloth || entry.cloth),
    );
  });
  group.scale.setScalar(METRE * (entry.scale || 1));
  group.position.set(entry.at[0], entry.up || 0, entry.at[1]);
  group.rotation.y = degrees(entry.turn);
  return group;
}

// One model on its own, standing on the ground (a barrel on a barrel square).
async function single(item) {
  const model = await modelOf(item.model);
  const part = { ...item, at: [0, (item.up || 0) / METRE, 0] };
  const group = new THREE.Group();
  group.add(partOf(model, part, null));
  group.scale.setScalar(METRE);
  group.position.set(item.at[0], 0, item.at[1]);
  return group;
}

// The pieces that hang on the outside of a building (a mill's sails) are a batch of their own: they hide while the
// party is inside it, as its roof does. So are the pieces against each wall (a bookcase, a hearth): they hide while
// that wall is sunk (sinkWith).
function batchesOf(made, sources, room, paintings, { cutting, rocky }) {
  const wallOf = (source) => (source.against ? `${source.against.building}|${source.against.run}` : null);
  const pick = (outside, wall) =>
    made.filter(
      (group, i) =>
        (sources[i].outside || null) === outside && wallOf(sources[i]) === wall && !cutting[i] && !rocky[i],
    );
  const batches = [melted(pick(null, null), room, paintings)];
  if (rocky.some(Boolean)) {
    const batch = melted(
      made.filter((_, i) => rocky[i]),
      room,
      paintings,
    ); // goes with the rock's top
    Object.assign(batch.userData, { withRock: true, fade: 0 });
    batches.push(batch);
  }
  made.forEach((group, i) => {
    if (!cutting[i]) return;
    const batch = melted([group], room, paintings); // a tall piece a close camera may take away: its own batch
    Object.assign(batch.userData, { cutBox: boxOf(group, sources[i]), fade: 0 });
    batches.push(batch);
  });
  for (const id of new Set(sources.map((source) => source.outside).filter(Boolean))) {
    const batch = melted(pick(id, null), room, paintings);
    batch.userData.outside = id;
    batches.push(batch);
  }
  for (const wall of new Set(
    sources
      .filter((one) => !one.outside)
      .map(wallOf)
      .filter(Boolean),
  )) {
    const batch = melted(pick(null, wall), room, paintings);
    batch.userData.against = sources.find((one) => wallOf(one) === wall).against;
    batches.push(batch);
  }
  return batches;
}

// The batches of the pieces made, and a pointer box for each. A tall piece whose set says "cut": true (cutaway.js)
// is a batch of its own, so a close camera can take it away whole; its box knows that batch.
export function standAll(made, sources, loaded, room, paintings, rockTall = 0) {
  const rocky = sources.map((one) => onRock(one, one.set ? loaded.get(one.set) : null, rockTall));
  made.forEach((group, i) => rocky[i] && anchor(group, sources[i], loaded.get(sources[i].set)));
  const cutting = sources.map(
    (one, i) => !!(one.set && loaded.get(one.set)?.cut && !one.outside && !one.against && !rocky[i]),
  );
  const batches = batchesOf(made, sources, room, paintings, { cutting, rocky });
  const rockBatch = batches.find((batch) => batch.userData.withRock) || null;
  const cutBatches = batches.filter((batch) => batch.userData.cutBox);
  let next = 0;
  const boxes = made.map((group, i) => ({
    ...boxOf(group, sources[i]),
    ...pointerOf(sources[i]),
    exact: exactOf(group),
    anchor: group.userData.anchor || null,
    batch: cutting[i] ? cutBatches[next++] : rocky[i] ? rockBatch : null,
  }));
  return { batches, boxes };
}

// Every piece of the list made; one whose model does not come is left out, logged and listed.
export async function makeAll(all, loaded, log) {
  const making = all.map((source) =>
    (source.set ? standing(source, loaded.get(source.set)) : single(source)).catch((e) => {
      log.error(`a set piece was left out: ${source.set || source.model} at ${source.at}: ${e.message || e}`);
      return null;
    }),
  );
  const tried = await Promise.all(making);
  return {
    sources: all.filter((_, i) => tried[i]),
    made: tried.filter(Boolean),
    missing: all.filter((_, i) => !tried[i]).map((source) => source.set || source.model),
  };
}

// The ray of the pointer against a piece's own meshes (they stay where melted() measured them, out of the scene):
// how far along the ray it meets them, in the ray's own length, or null.
const caster = new THREE.Raycaster();
const along = new THREE.Vector3();

function exactOf(group) {
  return (ray) => {
    along.set(...ray.dir);
    const length = along.length();
    caster.ray.origin.set(...ray.from);
    caster.ray.direction.copy(along).divideScalar(length);
    const hits = caster.intersectObject(group, true);
    return hits.length ? hits[0].distance / length : null;
  };
}

// What the pointer learns of a piece: its set (or model) and the building it hangs on.
function pointerOf(source) {
  return { set: source.set || null, model: source.model || null, outside: source.outside || null };
}
