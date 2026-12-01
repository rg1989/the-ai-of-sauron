// The things that fly from a hand (docs/weapons.md section 3): a bow's arrow, built in code (free), and a copy of
// the thrown thing in the hand (a dagger, a javelin, a handaxe, a pie), so what flies is what the figure held.
// Each is a group whose +Z is its point (where it flies, for an arrow or a javelin); a flat thing lies flat.
//
//   arrowThing(h) -> Object3D       h: the shooter's height in squares (the arrow is about half of it)
//   copyThing(prop, design) -> Object3D    a copy of a prop in the hand, as large as it is there now; its own
//                                   materials (it fades on its own), its geometry shared with the prop
//   propOfThing(thing) -> the copy's prop (its frame is a held prop's frame: the drop cue puts the real one there)
//   fadeThing(thing, opacity), disposeThing(thing)

import * as THREE from "../../../vendor/three/three.module.js";
import { ORDER } from "../order.js";

const WOOD = 0xe2c48f;
const STEEL = 0xd9e0e6;
const FLETCH = 0xd23a2a;
const FLETCH_LIGHT = 0xfff4dc;

function lit(colour) {
  return new THREE.MeshStandardMaterial({ color: colour, roughness: 0.6, metalness: 0.1 });
}

// Along +Z: the tip ahead, two crossed fletchings behind, one red and one cream.
export function arrowThing(h) {
  const long = Math.max(0.42, 0.5 * h);
  const group = new THREE.Group();
  const shaft = new THREE.Mesh(
    new THREE.CylinderGeometry(0.012, 0.012, long, 6).rotateX(Math.PI / 2),
    lit(WOOD),
  );
  const tip = new THREE.Mesh(
    new THREE.ConeGeometry(0.035, 0.1, 6).rotateX(Math.PI / 2).translate(0, 0, long / 2 + 0.04),
    lit(STEEL),
  );
  const fins = [FLETCH, FLETCH_LIGHT].map((colour, i) => {
    const fin = new THREE.Mesh(
      new THREE.BoxGeometry(0.075, 0.004, 0.11).translate(0, 0, -long / 2 + 0.07),
      new THREE.MeshStandardMaterial({ color: colour, roughness: 0.8, side: THREE.DoubleSide }),
    );
    fin.rotation.z = (i * Math.PI) / 2;
    return fin;
  });
  group.add(shaft, tip, ...fins);
  group.traverse((part) => (part.renderOrder = ORDER.figure));
  group.userData.built = true; // its geometry is its own: freed with it
  return group;
}

// The prop's own frame inside the thing: a long prop's +Y (its handle to its point) turned onto +Z, its middle
// at the thing's origin; a flat one as it lies.
export function copyThing(prop, design) {
  prop.updateMatrixWorld(true);
  const scale = prop.getWorldScale(new THREE.Vector3()).x;
  const copy = prop.clone(true);
  const twins = [];
  copy.traverse((part) => part.isMesh && part.userData.xray && twins.push(part));
  twins.forEach((twin) => twin.removeFromParent()); // a thing in flight has no x-ray silhouette
  copy.traverse((part) => {
    if (!part.isMesh) return;
    part.material = part.material.clone();
    part.renderOrder = ORDER.figure;
  });
  const inner = new THREE.Group();
  if (design.rest !== "flat") {
    inner.rotation.x = Math.PI / 2;
    copy.position.set(0, -0.5, 0);
  } else {
    copy.position.set(0, 0, 0);
  }
  copy.quaternion.identity();
  copy.scale.setScalar(1);
  inner.add(copy);
  const thing = new THREE.Group();
  thing.add(inner);
  thing.scale.setScalar(scale);
  thing.userData.prop = copy;
  return thing;
}

export const propOfThing = (thing) => thing.userData.prop;

export function fadeThing(thing, opacity) {
  thing.traverse((part) => {
    if (!part.isMesh) return;
    part.material.transparent = opacity < 1;
    part.material.opacity = opacity;
  });
}

export function disposeThing(thing) {
  thing.removeFromParent();
  const built = thing.userData.built;
  thing.traverse((part) => {
    if (!part.isMesh) return;
    part.material.dispose();
    if (built) part.geometry.dispose();
  });
}
