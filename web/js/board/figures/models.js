// The 3D models of the figures: the GLB files of content/catalog/figures.json (meshopt geometry, a WebP
// colour), loaded once per model, cloned per figure. A variant (variants.js: `of` another entry) shares its model's
// file and template, with its own entry (size, tall, tint). Ported from the old board3d/models.js without
// its fallback: a model that does not load is an error (the promise rejects with the key and the reason),
// never a picture. Figures are opaque; they draw after the scenery and their x-ray twins
// (web/js/board/order.js).
//
//   loadTemplate(key, entry) -> Promise<template>     entry: the figures.json entry of `key`, resolved (variants.js);
//                                                     an entry with a `fault` rejects with it
//   cloneModel(template) -> {root, meshes}            its own materials and bones; geometry, textures shared; the
//                                                     entry's `tint` ("#rrggbb") multiplies its own materials' colour
//   releaseModel(copy)                                dispose a clone's materials
//
// A template stands with its feet at 0 and its middle over 0, 0, turned by its `front` (degrees) to face
// south:
//   {key, entry, scene, root, rig, grips, box, h, w, emotes}
//   rig: null, or {clips: role -> AnimationClip, lengths: role -> ms}
//   grips: slot -> {name, quat, scale, along, h} of each bone the entry names, in the first frame of its idle
//   h: its height and w: its widest footprint in its idle, both in the file's units
// A rigged model is centred on its hips, not on its box (an arm held out to one side would pull the box off
// it).

import * as THREE from "../../../vendor/three/three.module.js";
import { clone as cloneRigged } from "../../../vendor/three/addons/utils/SkeletonUtils.js";
import { gltfLoader } from "../loader.js";
import { boneNamed } from "./bone-name.js";
import { hideParts } from "./hide-parts.js";
import { hipsOf, loadEmotes, rigOf } from "./rig-clips.js";

const loaded = new Map(); // catalogue key -> Promise<template>

function boxOf(turn) {
  turn.updateMatrixWorld(true);
  turn.traverse((part) => part.isSkinnedMesh && part.skeleton.update());
  return new THREE.Box3().setFromObject(turn, true);
}

// Pose the idle clip's first frame, run `measure`, and put the bones back to rest.
function inIdle(scene, rig, measure) {
  if (!rig?.clips.idle) return measure();
  const mixer = new THREE.AnimationMixer(scene);
  mixer.clipAction(rig.clips.idle).play();
  mixer.update(0);
  const out = measure();
  mixer.stopAllAction();
  mixer.uncacheRoot(scene);
  return out;
}

function gripOf(bone, h) {
  const at = bone.getWorldPosition(new THREE.Vector3());
  const from = bone.parent.getWorldPosition(new THREE.Vector3());
  return {
    name: bone.name,
    quat: bone.getWorldQuaternion(new THREE.Quaternion()),
    scale: bone.getWorldScale(new THREE.Vector3()).x,
    along: at.sub(from).normalize(),
    h,
  };
}

// Where each bone of the entry is in the idle: the grip of what that slot holds (attach.js).
function gripsOf(turn, entry, h) {
  turn.updateMatrixWorld(true);
  const grips = {};
  for (const [slot, name] of Object.entries(entry.bones || {})) {
    const bone = boneNamed(turn, name);
    if (!bone?.isBone) throw new Error(`it has no bone "${name}" for its ${slot}`);
    grips[slot] = gripOf(bone, h);
  }
  return grips;
}

function finish(root) {
  root.traverse((part) => {
    if (!part.isMesh) return;
    part.castShadow = true;
    part.material.transparent = false;
    part.material.depthTest = true;
    part.material.depthWrite = true;
    if (part.isSkinnedMesh) part.frustumCulled = false; // its bounds are of its rest pose, not of the clip
  });
}

async function load(key, entry) {
  const gltf = await gltfLoader().loadAsync(`/${entry.file}`);
  hideParts(gltf.scene, entry.hide);
  const turn = new THREE.Group();
  turn.rotation.y = ((entry.front || 0) * Math.PI) / 180;
  turn.add(gltf.scene);
  const rig = rigOf(gltf, entry);
  const idle = inIdle(gltf.scene, rig, () => boxOf(turn)); // a T-pose bind is as wide as it is tall
  const size = idle.getSize(new THREE.Vector3());
  const grips = inIdle(gltf.scene, rig, () => gripsOf(turn, entry, size.y));
  const hips = rig && hipsOf(gltf.scene)?.getWorldPosition(new THREE.Vector3());
  const middle = hips || idle.getCenter(new THREE.Vector3());
  turn.position.set(-middle.x, -idle.min.y, -middle.z);
  const root = new THREE.Group();
  root.add(turn);
  finish(root);
  const box = {
    min: new THREE.Vector3(-size.x / 2, 0, -size.z / 2),
    max: new THREE.Vector3(size.x / 2, size.y, size.z / 2),
  };
  const template = {
    key,
    entry,
    scene: gltf.scene,
    root,
    rig,
    grips,
    box,
    h: size.y,
    w: Math.max(size.x, size.z),
  };
  template.emotes = null;
  await loadEmotes(
    template,
    (entry.emotes || []).map((file) => `/${file}`),
  );
  return template;
}

const files = new Map(); // the key of the entry a model is loaded for (a variant's: the entry it is of) -> Promise

function modelOf(key, entry, loadFile) {
  if (entry?.fault) return Promise.reject(new Error(entry.fault));
  const model = entry.of || key;
  if (!files.has(model)) {
    const pending = Promise.resolve()
      .then(() => loadFile(model, entry))
      .catch((err) => {
        files.delete(model);
        throw err;
      });
    files.set(model, pending);
  }
  return files.get(model);
}

// loadFile(key, entry) -> Promise<template> is the GLB load; a test gives its own.
export function loadTemplate(key, entry, loadFile = load) {
  if (!loaded.has(key)) {
    const failed = (e) => {
      loaded.delete(key);
      throw new Error(`the model "${key}" (${entry?.file}) did not load: ${e?.message || e}`);
    };
    const own = (template) => ({ ...template, key, entry }); // its own size, tall and tint; the model shared
    loaded.set(key, modelOf(key, entry, loadFile).then(own, failed));
  }
  return loaded.get(key);
}

function tintOf(entry) {
  return entry?.tint ? new THREE.Color(entry.tint) : null;
}

export function cloneModel(template) {
  // A rig needs its own bones.
  const root = template.rig ? cloneRigged(template.root) : template.root.clone(true);
  const tint = tintOf(template.entry);
  const meshes = [];
  root.traverse((part) => {
    if (!part.isMesh) return;
    part.material = part.material.clone(); // the red flash, a fade and the tint are its own
    if (tint) part.material.color.multiply(tint);
    part.userData.colour = part.material.color.clone(); // the flash and the hover light come back to it
    meshes.push(part);
  });
  return { root, meshes };
}

export function releaseModel(copy) {
  for (const mesh of copy.meshes) mesh.material.dispose();
}
