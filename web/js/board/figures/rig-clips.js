// The clips of a rigged model, held in place. Ported from the old board3d/models.js (pinsOf, inPlace, rigOf)
// and emote-clips.js. Every clip plays in place: its top bones and its hips keep their height from the clip
// but not their way over the ground, as the figure itself walks from square to square (most rigs move the
// hips, not the top bone: an idle that shifts its weight would stand the figure off its base).
//
//   pinsOf(scene) -> pins                    the bones a clip may not carry over the ground
//   inPlace(clip, pins) -> clip              keep those bones where they stand at rest, over the ground
//   rigOf(gltf, entry) -> {clips, lengths} | null    role -> clip and role -> ms (clips.js names the roles);
//                                            throws when the file lacks a role the catalogue entry lists
//   hipsOf(scene) -> the hips bone or null
//   loadEmotes(template, urls) -> Promise    clip-only files on the same skeleton (Roman and Nina):
//                                            template.emotes becomes a Map, clip name -> clip

import * as THREE from "../../../vendor/three/three.module.js";
import { gltfLoader } from "../loader.js";
import { clipRoles, missingRoles, spanOf } from "./clips.js";

const HIPS = /hips?$|pelvis/i; // "Hip", "Hips", "mixamorig:Hips", "CC_Base_Hip", "Pelvis"
const UP = new THREE.Vector3(0, 1, 0);

export function hipsOf(scene) {
  let hips = null;
  scene.traverse((part) => {
    if (!hips && part.isBone && HIPS.test(part.name)) hips = part;
  });
  return hips;
}

// The two axes of a bone's own position that lie flat on the ground (its parent may be turned: a Z-up rig).
function flatAxes(bone) {
  const up = UP.clone().applyQuaternion(bone.parent.getWorldQuaternion(new THREE.Quaternion()).invert());
  let tall = 1;
  for (const k of [0, 2]) if (Math.abs(up.getComponent(k)) > Math.abs(up.getComponent(tall))) tall = k;
  return [0, 1, 2].filter((k) => k !== tall);
}

export function pinsOf(scene) {
  scene.updateMatrixWorld(true);
  const pins = new Map(); // bone name -> {axes, rest}
  const pin = (bone) => {
    const axes = flatAxes(bone);
    pins.set(bone.name, { axes, rest: axes.map((k) => bone.position.getComponent(k)) });
  };
  scene.traverse((part) => part.isBone && !part.parent?.isBone && pin(part));
  const hips = hipsOf(scene);
  if (hips?.parent) pin(hips);
  return pins;
}

export function inPlace(clip, pins) {
  for (const track of clip.tracks) {
    const pinned = track.name.endsWith(".position") && pins.get(track.name.slice(0, -".position".length));
    if (!pinned) continue;
    const v = track.values;
    for (let i = 0; i < v.length; i += 3) {
      v[i + pinned.axes[0]] = pinned.rest[0];
      v[i + pinned.axes[1]] = pinned.rest[1];
    }
  }
  return clip;
}

function isSkinned(scene) {
  let skinned = false;
  scene.traverse((part) => {
    if (part.isSkinnedMesh) skinned = true;
  });
  return skinned;
}

// A clip longer than its role's span plays only the span (frames at 30 fps).
function cut(whole, role) {
  const [from, to] = spanOf(role, whole.duration * 1000);
  if (!from && to >= whole.duration * 1000) return whole;
  return THREE.AnimationUtils.subclip(whole, role, from * 0.03, to * 0.03);
}

export function rigOf(gltf, entry) {
  const listed = entry.clips || [];
  if (!isSkinned(gltf.scene) || !gltf.animations.length) {
    if (listed.length) throw new Error(`it lists clips ${listed.join(", ")} but has no rig`);
    return null;
  }
  const roles = clipRoles(gltf.animations.map((c) => c.name));
  const missing = missingRoles(listed, roles);
  if (missing.length) throw new Error(`it has no clip for ${missing.join(", ")}`);
  const pins = pinsOf(gltf.scene);
  const clips = {};
  const lengths = {};
  for (const [role, i] of Object.entries(roles)) {
    clips[role] = cut(inPlace(gltf.animations[i], pins), role);
    lengths[role] = clips[role].duration * 1000;
  }
  return { clips, lengths };
}

const clipFiles = new Map(); // url -> Promise<AnimationClip[]>

function clipsOf(url) {
  if (!clipFiles.has(url)) {
    clipFiles.set(
      url,
      gltfLoader()
        .loadAsync(url)
        .then((gltf) => gltf.animations),
    );
  }
  return clipFiles.get(url);
}

export async function loadEmotes(template, urls) {
  if (!template.rig || !urls?.length) return;
  const emotes = template.emotes || new Map();
  template.emotes = emotes;
  const pins = pinsOf(template.scene);
  const files = await Promise.all(urls.map(clipsOf));
  for (const clips of files) for (const clip of clips) emotes.set(clip.name, inPlace(clip.clone(), pins));
}
