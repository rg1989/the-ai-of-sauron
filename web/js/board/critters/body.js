// A critter's 3D body: its model from the catalogue (content/catalog/critters.json), sized to its `size` (the long
// side of its box in the rest clip's first frame, in squares) and turned by its `front` so it faces south at rest,
// its feet on the ground. It plays its `rest` clip, and its `move` clip while it runs or hops. A model that does not
// load is an error that names it (rule 2), never a stand-in.
//
//   loadKind(kind, entry) -> Promise<template>      one load per file
//   makeBody(template, room) -> body                room: stage.room (the light of rooms and the fog), or null
//   body.root                                       add it to the scene
//   body.place(pose, dt)                            pose: life.js poseAt; dt in seconds
//   body.dispose()

import * as THREE from "../../../vendor/three/three.module.js";
import { clone } from "../../../vendor/three/addons/utils/SkeletonUtils.js";
import { gltfLoader } from "../loader.js";
import { roomLit } from "../diorama/room-light.js";

const loads = new Map(); // file -> Promise<template>
const FADE = 0.15; // seconds between the rest and the move clip
const TURN = 10; // how fast it turns to its heading (per second)

function clipNamed(gltf, kind, name) {
  const clip = gltf.animations.find((c) => c.name === name);
  if (!clip) throw new Error(`the critter "${kind}" has no clip "${name}"`);
  return clip;
}

function boxAtRest(scene, rest) {
  const mixer = new THREE.AnimationMixer(scene);
  mixer.clipAction(rest).play();
  mixer.update(0);
  scene.updateMatrixWorld(true);
  scene.traverse((part) => part.isSkinnedMesh && part.skeleton.update());
  const box = new THREE.Box3().setFromObject(scene, true);
  mixer.stopAllAction();
  mixer.uncacheRoot(scene);
  return box;
}

async function load(kind, entry) {
  const gltf = await gltfLoader().loadAsync(`/${entry.file}`);
  const clips = {
    rest: clipNamed(gltf, kind, entry.clips.rest),
    move: clipNamed(gltf, kind, entry.clips.move),
  };
  const box = boxAtRest(gltf.scene, clips.rest);
  const size = box.getSize(new THREE.Vector3());
  const scale = entry.size / Math.max(size.x, size.z);
  const middle = box.getCenter(new THREE.Vector3());
  gltf.scene.position.set(-middle.x, -box.min.y, -middle.z);
  const turn = new THREE.Group();
  turn.rotation.y = ((entry.front || 0) * Math.PI) / 180;
  turn.scale.setScalar(scale);
  turn.add(gltf.scene);
  return { kind, entry, turn, clips };
}

export function loadKind(kind, entry) {
  if (!loads.has(entry.file)) {
    const failed = (e) => {
      loads.delete(entry.file);
      throw new Error(`the critter "${kind}" (${entry.file}) did not load: ${e?.message || e}`);
    };
    loads.set(entry.file, load(kind, entry).catch(failed));
  }
  return loads.get(entry.file);
}

function shortest(from, to) {
  return ((((to - from) % 360) + 540) % 360) - 180;
}

export function makeBody(template, room) {
  const root = new THREE.Group();
  const turn = clone(template.turn);
  root.add(turn);
  const materials = [];
  turn.traverse((part) => {
    if (!part.isMesh) return;
    part.material = part.material.clone();
    if (room) roomLit(part.material, room, true);
    part.castShadow = true;
    part.frustumCulled = false; // a skinned mesh's bounds are of its rest pose
    materials.push(part.material);
  });
  const mixer = new THREE.AnimationMixer(turn);
  const rest = mixer.clipAction(template.clips.rest);
  const move = mixer.clipAction(template.clips.move);
  rest.play();
  mixer.update(Math.random() * template.clips.rest.duration); // two of a kind do not breathe as one
  let moving = false;
  let heading = null;

  function place(pose, dt) {
    if (pose.moving !== moving) {
      moving = pose.moving;
      const [from, to] = moving ? [rest, move] : [move, rest];
      to.reset().play();
      from.crossFadeTo(to, FADE, false);
    }
    heading =
      heading === null ? pose.heading : heading + shortest(heading, pose.heading) * Math.min(1, dt * TURN);
    root.position.set(pose.x, pose.y, pose.z);
    root.rotation.y = (heading * Math.PI) / 180;
    mixer.update(dt);
  }

  function dispose() {
    mixer.stopAllAction();
    mixer.uncacheRoot(turn);
    for (const material of materials) material.dispose();
  }

  return { root, place, dispose };
}
