// What a figure holds and wears, as 3D props: each rides on the bone its figures.json entry names for the
// slot (right, left, head, back), so every clip swings it; a static model (no bones) carries it at a fixed
// offset (designs.js OFFSETS). Generalised from the old board3d/gear/attach.js (heroes' weapons only) to any
// figure and any slot. The grip of each bone is its pose in the first frame of the idle (models.js grips): a
// staff stands up beside the figure, a blade points forward, a shield faces out, a pie lies flat on the palm.
//
//   mountProp(body, slot, prop, design, held)   put a prop in a slot, with its x-ray (it leaves where it was)
//   unmountProp(body, slot) -> {prop, design, held} | null   take it out, keeping where it is in the scene
//   propAt(body, slot) -> {prop, design, held, holder} | undefined
//   propPoint(body, slot) -> Vector3 | null     where the prop's middle is now, in the scene
//   tipOf(body, slot) -> Vector3 | null         its far end now (a staff's crystal, a blade's point)
//   restTurn(rest, slot) -> Quaternion           how a prop sits in the model's space at rest (weapon-pose.js)
// Each holder keeps its place on the bone (holder.userData.base: position, quaternion, scale): a weapon's move
// (weapon-pose.js) turns it from there and puts it back.

import * as THREE from "../../../vendor/three/three.module.js";
import { roomLit } from "../diorama/room-light.js";
import { offsetFor } from "./designs.js";
import { addTwins, removeTwins } from "./xray.js";

const PALM = 0.035; // of the figure's height: from the wrist to the middle of the palm
const HANDS = ["right", "left"];

// The prop's turn in the model's space (the model faces +Z): its +Y along `rest`, its flat side (+Z) as it
// says.
export function restTurn(rest, slot) {
  const m = new THREE.Matrix4();
  const out = slot === "left" ? 1 : -1; // its right hand is on -X, its left on +X
  if (rest === "side") {
    m.makeBasis(new THREE.Vector3(0, 0, -out), new THREE.Vector3(0, 1, 0), new THREE.Vector3(out, 0, 0));
  } else if (rest === "forward") {
    m.makeBasis(new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 0, 1), new THREE.Vector3(1, 0, 0));
  } else {
    m.identity(); // up, and flat: as it was made
  }
  return new THREE.Quaternion().setFromRotationMatrix(m);
}

// A flat thing (a pie) is carried in front of the hand and a little out from the body, so it never cuts into
// the figure: the hand holds it under its near rim. In the model's space (it faces +Z).
function flatShift(design, slot, h) {
  if (design.rest !== "flat" || !HANDS.includes(slot)) return new THREE.Vector3();
  const across = design.length * h;
  const out = slot === "left" ? 1 : -1;
  return new THREE.Vector3(out * 0.3 * across, 0, 0.45 * across);
}

// A holder on the slot's bone: in the idle the prop then sits in the model's space as `rest` says.
function onBone(body, slot, design) {
  const grip = body.template.grips[slot];
  const bone = body.copy.root.getObjectByName(grip.name);
  const holder = new THREE.Group();
  const back = grip.quat.clone().invert();
  holder.quaternion.copy(back.clone().multiply(restTurn(design.rest, slot)));
  const reach = HANDS.includes(slot) ? PALM : 0;
  const at = grip.along
    .clone()
    .multiplyScalar(reach * grip.h)
    .add(flatShift(design, slot, grip.h));
  holder.position.copy(at.applyQuaternion(back)).divideScalar(grip.scale);
  holder.scale.setScalar((design.length * grip.h) / grip.scale);
  bone.add(holder);
  return holder;
}

// A holder at a fixed place by a static model: in its own space, in figure heights.
function atOffset(body, slot, design) {
  const h = body.template.h;
  const holder = new THREE.Group();
  const [x, y, z] = offsetFor(slot, body.template.entry);
  holder.position.set(x * h, y * h, z * h);
  holder.quaternion.copy(restTurn(design.rest, slot));
  holder.scale.setScalar(design.length * h);
  body.copy.root.add(holder);
  return holder;
}

export function mountProp(body, slot, prop, design, held) {
  if (body.props.has(slot)) throw new Error(`the ${slot} of ${body.template.key} is not free`);
  const rigged = !!body.template.grips[slot];
  if (!rigged && Object.keys(body.template.grips).length) {
    throw new Error(`${body.template.key} has bones but none for its ${slot}`);
  }
  const holder = rigged ? onBone(body, slot, design) : atOffset(body, slot, design);
  holder.userData.base = {
    position: holder.position.clone(),
    quaternion: holder.quaternion.clone(),
    scale: holder.scale.clone(),
  };
  prop.removeFromParent();
  prop.position.set(0, design.rest === "flat" ? 0 : -design.grip, 0); // the grip at the holder's middle
  prop.quaternion.identity();
  prop.scale.setScalar(1);
  holder.add(prop);
  if (body.room) prop.traverse((part) => part.isMesh && roomLit(part.material, body.room, true));
  const twins = addTwins(prop, body.xrayNow); // a covered prop shows with its figure
  body.props.set(slot, { prop, design, held, holder, twins });
}

export function unmountProp(body, slot) {
  const p = body.props.get(slot);
  if (!p) return null;
  removeTwins(p.twins);
  p.holder.updateMatrixWorld(true);
  const scene = body.stand.parent;
  scene.attach(p.prop); // it keeps where it is
  p.holder.removeFromParent();
  body.props.delete(slot);
  return { prop: p.prop, design: p.design, held: p.held };
}

export function propAt(body, slot) {
  return body.props.get(slot);
}

export function propPoint(body, slot) {
  const p = body.props.get(slot);
  if (!p) return null;
  const box = new THREE.Box3().setFromObject(p.prop);
  return box.getCenter(new THREE.Vector3());
}

export function tipOf(body, slot = "right") {
  const p = body.props.get(slot);
  if (!p || p.design.rest === "flat") return null;
  return p.prop.localToWorld(new THREE.Vector3(0, 0.97, 0));
}
