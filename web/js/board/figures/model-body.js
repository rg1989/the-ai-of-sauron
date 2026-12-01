// The one body of a figure: its 3D model (models.js), standing on its square, turned to its yaw, scaled to
// its size. There is no other body: no sprite, no card, no picture. Ported from the old board3d/model-body.js
// without the sprite swap. A figure falls about its feet when down (a static model tips over, a rigged one
// plays its fall clip or slumps), flinches away from a blow, flashes red when hit, and fades only while it
// leaves the board.
//
//   makeBody(template, scene, side, room) -> body   body.stand is in the scene; body.props: slot -> prop
//                                                   (attach.js); room: the stage's room light, or null
//   showBody(body, pose, look)                  place it for this frame
//       pose: figure-move.js stepMotion
//       look: {k, flash, breath, tip, fall, opacity, sway, pitch, spin, squash, grow, sink, recoil, glow}
//   paintMesh(mesh, flash, opacity, fading, glow)   its colours of the moment (the red flash, the hover light)
//   twinsOf(body), useXray(body, material)     its x-ray twins (xray.js); the speaking one's material while
//                                              it speaks
//   setSide(body, side), disposeBody(body)
//
// Graph: stand (feet; a fall or a lean turns it about a ground axis) > turn (yaw) > scale (size, breath) >
// model.

import * as THREE from "../../../vendor/three/three.module.js";
import { roomLit } from "../diorama/room-light.js";
import { ORDER } from "../order.js";
import { cloneModel, releaseModel } from "./models.js";
import { makeFlinch, makeSlump, makeWings } from "./slump.js";
import { isTail } from "./clips.js";
import { litColour, litEmissive } from "./hover.js";
import { addTwins, removeTwins, setTwins, xrayMaterial } from "./xray.js";

// A mesh of the figure or of its prop, not one of their x-ray twins (whose material is shared by a whole
// side).
const own = (part) => part.isMesh && !part.userData.xray;

export const MODEL_LIFT = 0.01; // squares over the ground, so its soles do not flicker against it
const TIP_ANGLE = (80 * Math.PI) / 180;
const ROLL = (15 * Math.PI) / 180; // a slumped model leans to one side
const RECOIL = (12 * Math.PI) / 180; // a flinch leans it back
const STAGGER = 0.08; // squares, a flinch steps it back
const FLASH = 0.45; // of a figurine's red flash, on a rigged model

function actionsOf(template, mixer) {
  const actions = {};
  for (const [role, clip] of Object.entries(template.rig?.clips || {})) {
    actions[role] = mixer.clipAction(clip);
    if (role === "idle" || role === "walk") continue;
    actions[role].setLoop(THREE.LoopOnce, 1);
    actions[role].clampWhenFinished = true; // a fall stays down
  }
  return actions;
}

function tailOf(root) {
  const tail = [];
  root.traverse((part) => part.isBone && isTail(part.name) && tail.push(part));
  return tail.map((bone) => ({ bone, rest: bone.quaternion.clone() }));
}

export function makeBody(template, scene, side, room = null) {
  const copy = cloneModel(template);
  for (const mesh of copy.meshes) {
    mesh.renderOrder = ORDER.figure;
    if (room) roomLit(mesh.material, room, true); // the light of the room it stands in (stage.room)
  }
  const scale = new THREE.Group();
  scale.add(copy.root);
  const turn = new THREE.Group();
  turn.add(scale);
  const stand = new THREE.Group();
  stand.add(turn);
  scene.add(stand);
  stand.updateMatrixWorld(true);
  const mixer = template.rig ? new THREE.AnimationMixer(copy.root) : null;
  const actions = mixer ? actionsOf(template, mixer) : {};
  const body = {
    template,
    copy,
    stand,
    turn,
    scale,
    mixer,
    actions,
    props: new Map(),
    axis: new THREE.Vector3(),
  };
  body.tail = mixer ? tailOf(copy.root) : [];
  body.slump = mixer && !actions.fall ? makeSlump(copy.root) : null;
  body.slumped = 0;
  body.wings = mixer ? makeWings(copy.root) : null;
  body.beat = 0;
  body.flinch = mixer && !actions.hit ? makeFlinch(copy.root) : null;
  body.flinching = 0;
  body.playing = null;
  body.last = null;
  body.opacity = 1;
  body.xray = xrayMaterial(side);
  body.xrayNow = body.xray;
  body.twins = addTwins(copy.root, body.xray);
  return body;
}

// Every twin of the figure and of its props.
export function twinsOf(body) {
  return [body.twins, ...[...body.props.values()].map((p) => p.twins)].flat();
}

// Its silhouette: its side's colour, or `material` (the speaking one) while it speaks.
export function useXray(body, material = null) {
  body.xrayNow = material || body.xray;
  setTwins(twinsOf(body), body.xrayNow);
}

export function setSide(body, side) {
  const speaking = body.xrayNow !== body.xray;
  body.xray = xrayMaterial(side);
  if (!speaking) useXray(body);
}

export function disposeBody(body) {
  removeTwins(twinsOf(body));
  body.stand.removeFromParent();
  body.mixer?.stopAllAction();
  body.mixer?.uncacheRoot(body.copy.root);
  releaseModel(body.copy);
  for (const { prop } of body.props.values()) {
    prop.traverse((part) => own(part) && part.material.dispose());
  }
  body.props.clear();
}

// A turn of `angle` about the ground axis up x d leans the model's top toward the ground direction d.
function leanToward(body, dx, dz, angle) {
  body.axis.set(dz, 0, -dx);
  if (body.axis.lengthSq() < 1e-12) body.axis.set(1, 0, 0);
  body.axis.normalize();
  body.stand.quaternion.setFromAxisAngle(body.axis, angle);
}

function leanOf(body, pose, look) {
  const back = look.recoil || [-Math.sin(pose.yaw), -Math.cos(pose.yaw)];
  const tip = body.actions.fall || body.slump ? 0 : look.tip;
  if (tip > 0 && look.fall) return leanToward(body, look.fall[0], look.fall[1], tip * TIP_ANGLE);
  if (body.slumped > 0 && look.fall) return leanToward(body, look.fall[0], look.fall[1], body.slumped * ROLL);
  if (body.flinching) return leanToward(body, back[0], back[1], body.flinching * RECOIL);
  const side = look.sway || 0;
  const pitch = look.pitch || 0;
  const right = [Math.cos(pose.yaw), -Math.sin(pose.yaw)];
  const dx = right[0] * side + Math.sin(pose.yaw) * pitch;
  const dz = right[1] * side + Math.cos(pose.yaw) * pitch;
  leanToward(body, dx, dz, Math.hypot(dx, dz));
}

function paint(body, look) {
  const flash = body.mixer ? FLASH * look.flash : look.flash;
  const fading = look.opacity < 1;
  const glow = look.glow || 0; // the hover light (hover.js)
  for (const mesh of body.copy.meshes) paintMesh(mesh, flash, look.opacity, fading, glow);
  for (const { prop } of body.props.values()) {
    prop.traverse((part) => own(part) && paintMesh(part, 0, look.opacity, fading, glow));
  }
  for (const twin of twinsOf(body)) twin.visible = !fading && look.opacity > 0;
}

export function paintMesh(mesh, flash, opacity, fading, glow = 0) {
  const material = mesh.material;
  if (material.transparent !== fading) {
    material.transparent = fading;
    material.needsUpdate = true;
  }
  material.opacity = opacity;
  const c = mesh.userData.colour;
  if (c) {
    const lit = litColour(c, glow, flash);
    material.color.setRGB(lit.r, lit.g, lit.b);
  }
  if (material.emissive) material.emissive.setRGB(...litEmissive(glow, flash));
}

export function showBody(body, pose, look) {
  const back = look.recoil || [0, 0];
  const step = STAGGER * body.flinching;
  body.stand.position.set(
    pose.x + back[0] * step,
    pose.y + MODEL_LIFT - (look.sink || 0),
    pose.z + back[1] * step,
  );
  leanOf(body, pose, look);
  body.turn.rotation.y = pose.yaw + (look.spin || 0);
  const breath = body.actions.idle ? 0 : look.breath;
  const k = look.k * (look.grow ?? 1);
  body.scale.scale.set(k, k * (1 + breath) * (look.squash ?? 1), k);
  body.scale.position.y = body.slump ? -body.slump.sink * body.slumped * k : 0;
  body.stand.visible = look.opacity > 0 && k > 1e-4;
  paint(body, look);
}
