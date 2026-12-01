// Where the figures are on the screen: the points their name plates hang from, the top of a figure (a speech
// or a roll can point there) and which figure is under a pixel. The stage projects ground points (x east, y
// south, h up) to the canvas in CSS pixels: stage.project(x, y, h) -> {x, y, ppu, depth} | null.
//
//   footPoint(stage, pose, n) -> the front edge of the figure's base, toward the camera, on the screen
//   topPoint(stage, pose) -> just over the figure's head, on the screen, as it stands (the plates hang there)
//   topHeight(pose) -> the height of that point (squares): the fight's camera keeps it on the screen
//   standOf(f, pose) -> {top, n} | null   that height and its base, for the fight's camera; with no pose yet (no
//                            frame since it was placed) the height it will stand at; null: no figure
//   headPoint(stage, f, pose) -> the middle of its head this frame: its head bone when it has one (a hit pushes it
//                            back and ducks it), else a little under its top (a name plate's tie ends there);
//                            like topPoint, without a flier's idle bob
//   liveTop(stage, f, pose) -> just over its head this frame, as it ducks (a "-3" rises from there)
//   hasHead(f) -> bool       it has a head bone: its head is narrower than its body (plate-spots.js screenBoxes)
//   outlineOf(stage, pose, n) -> [points] the back of its base, its middle and the front and back of its top: a
//                            figure is on the screen while any of these is (labels.js plateShown)
//   pickAt(stage, figures, px, py) -> the id of the nearest figure under the pixel, or null
//   nearestAt(stage, figures, px, py) -> {f, distance} | null   the same figure and how far along the ray
//   hitAt(stage, figures, px, py) -> {kind: "figure", id, cell, depth} | null    for the board's addPick
//   rayAt(stage, px, py) -> the THREE.Raycaster through that pixel (shared: use it at once)

import * as THREE from "../../../vendor/three/three.module.js";
import { HOVER } from "./motion.js";
import { topHeight as standTop } from "./stand.js";

const OVER_HEAD = 0.12; // squares over the top of its head
const ray = new THREE.Raycaster();
const pixel = new THREE.Vector2();

export function footPoint(stage, pose, n) {
  const eye = stage.camera.position;
  const dx = eye.x - pose.gx;
  const dz = eye.z - pose.gz;
  const far = Math.hypot(dx, dz) || 1;
  return stage.project(pose.gx + (dx / far) * n * 0.5, pose.gz + (dz / far) * n * 0.5, 0);
}

// A flier's idle bob is left out: its plate and tie hold still while it bobs (figure-move.js pose.bob).
export function topPoint(stage, pose) {
  return stage.project(pose.x, pose.z, topHeight(pose));
}

export function topHeight(pose) {
  return pose.top + OVER_HEAD - (pose.bob || 0);
}

// A figure placed in the same step as the fight's camera has had no frame yet, so no pose: it stands as its
// first still frame will stand it (a flier hovers, a figure that is down lies low).
function restingTop(f) {
  const m = f.motion || {};
  const feet = m.flies && !m.down ? HOVER : 0;
  return feet + standTop(f.h, 1, Boolean(m.down)) + OVER_HEAD;
}

export function standOf(f, pose) {
  if (!f) return null;
  return { top: pose ? topHeight(pose) : restingTop(f), n: f.n };
}

const HEAD_UP = 0.07; // of its height, from the head bone (the neck) to the middle of the head
const TOP_UP = 0.2; // of its height, from the head bone to the top of the head
const HEAD_DOWN = 0.15; // of its height under its top: the middle of the head of a figure with no head bone
const spot = new THREE.Vector3();

function headBone(f) {
  if (f.headBone === undefined) {
    const grip = f.template.grips?.head;
    f.headBone = (grip && f.body.copy?.root.getObjectByName(grip.name)) || null;
  }
  return f.headBone;
}

export function hasHead(f) {
  return Boolean(headBone(f));
}

// The head bone in the world this frame, or null (no bone, or the figure lies down: its top is then low).
function boneAt(f) {
  const bone = headBone(f);
  if (!bone || f.motion?.down) return null;
  return bone.getWorldPosition(spot);
}

export function headPoint(stage, f, pose) {
  const bone = boneAt(f);
  const bob = pose.bob || 0;
  if (bone) return stage.project(bone.x, bone.z, bone.y + HEAD_UP * f.h - bob);
  const at = f.body.stand.position;
  return stage.project(at.x, at.z, pose.top - HEAD_DOWN * f.h - bob);
}

export function liveTop(stage, f, pose) {
  const bone = boneAt(f);
  if (bone) return stage.project(bone.x, bone.z, bone.y + TOP_UP * f.h + OVER_HEAD);
  const at = f.body.stand.position;
  return stage.project(at.x, at.z, pose.top + OVER_HEAD);
}

export function outlineOf(stage, pose, n) {
  const eye = stage.camera.position;
  const dx = eye.x - pose.gx;
  const dz = eye.z - pose.gz;
  const far = Math.hypot(dx, dz) || 1;
  const [ox, oz] = [(dx / far) * n * 0.5, (dz / far) * n * 0.5];
  const points = [
    stage.project(pose.gx - ox, pose.gz - oz, 0),
    stage.project(pose.x, pose.z, pose.top / 2),
    stage.project(pose.x + ox * 0.6, pose.z + oz * 0.6, pose.top),
    stage.project(pose.x - ox * 0.6, pose.z - oz * 0.6, pose.top),
  ];
  return points.filter(Boolean);
}

export function rayAt(stage, px, py) {
  const size = stage.size();
  pixel.set((px / size.w) * 2 - 1, 1 - (py / size.h) * 2);
  ray.setFromCamera(pixel, stage.camera);
  return ray;
}

// A ray through the pixel against each figure's own meshes (never its x-ray twins): the nearest hit, or null.
function nearestHit(stage, figures, px, py) {
  rayAt(stage, px, py);
  let best = null;
  for (const f of figures) {
    if (!f.body.stand.visible) continue;
    const hit = ray.intersectObject(f.body.stand, true).find((h) => !h.object.userData.xray);
    if (hit && (!best || hit.distance < best.hit.distance)) best = { f, hit };
  }
  return best;
}

export function nearestAt(stage, figures, px, py) {
  const best = nearestHit(stage, figures, px, py);
  return best ? { f: best.f, distance: best.hit.distance } : null;
}

export function pickAt(stage, figures, px, py) {
  return nearestHit(stage, figures, px, py)?.f.id ?? null;
}

// The board's pickers (web/js/board/index.js addPick) take {kind, id, cell, depth}: depth along the camera's
// forward axis, as stage.project gives it, so the nearest of a figure and a set wins.
export function hitAt(stage, figures, px, py) {
  const best = nearestHit(stage, figures, px, py);
  if (!best) return null;
  const { point } = best.hit;
  const depth = stage.project(point.x, point.z, point.y)?.depth;
  return { kind: "figure", id: best.f.id, cell: [...best.f.motion.cell], depth };
}
