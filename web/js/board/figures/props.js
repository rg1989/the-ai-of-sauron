// The meshes of held, worn and lying items: a kit model (art/kit/models/, CC0) or a shape built in code (a
// staff, a bow, a dagger, a pie), as a skin's design says (designs.js). Each is made once per design and
// cloned per use. Ported from the old board3d/gear/props.js with the shared meshopt loader; a model that does
// not load is an error.
//
//   propOf(design) -> Promise<Object3D>    a fresh copy, its materials its own (a fade is its own)
//   normalised(scene, design) -> Object3D  the model turned, leaned and stood up (or laid out) in a unit box
//   keyOf(design) -> string                one made copy per key
//
// A long prop ("up", "forward", "side") stands on its long axis: +Y from its bottom end (y = 0) to its top
// (y = 1), the hand's line (x = z = 0) through the middle of its grip, its flat side facing +Z. A generated
// model that came lying or tip down is stood so by its skin's turn (designs.js), applied first; then its lean.
// A flat prop ("flat": a pie) lies flat, its widest side 1 across, its middle over 0, 0 and its bottom at y = 0.

import * as THREE from "../../../vendor/three/three.module.js";
import { gltfLoader } from "../loader.js";
import { ORDER } from "../order.js";

const made = new Map(); // design key -> Promise<Object3D>

function lit(colour, extra = {}) {
  return new THREE.MeshStandardMaterial({ color: colour, roughness: 0.7, metalness: 0.05, ...extra });
}

function staff(crystal = true) {
  const group = new THREE.Group();
  const shaft = new THREE.Mesh(
    new THREE.CylinderGeometry(0.014, 0.019, 0.92, 8).translate(0, 0.46, 0),
    lit(0x6b4a2b),
  );
  const knot = new THREE.Mesh(
    new THREE.TorusGeometry(0.03, 0.012, 6, 12).rotateX(Math.PI / 2).translate(0, 0.9, 0),
    lit(0x4a3220),
  );
  const glow = { emissive: 0x3aa8ff, emissiveIntensity: 1.4, roughness: 0.2 };
  const gem = new THREE.Mesh(
    new THREE.OctahedronGeometry(0.045, 0).scale(0.8, 1.3, 0.8).translate(0, 0.96, 0),
    lit(0x9fe0ff, glow),
  );
  group.add(shaft, knot);
  if (crystal) group.add(gem);
  return group;
}

function bow() {
  const group = new THREE.Group();
  const limb = new THREE.Mesh(
    new THREE.TorusGeometry(0.62, 0.014, 6, 28, Math.PI * 0.72)
      .rotateZ(Math.PI / 2 - Math.PI * 0.36)
      .translate(-0.48, 0.5, 0),
    lit(0x5a3a1e),
  );
  const string = new THREE.Mesh(
    new THREE.CylinderGeometry(0.003, 0.003, 0.96, 4).translate(0, 0.5, 0),
    lit(0xe9dcc0),
  );
  string.position.x = -0.1;
  group.add(limb, string);
  return group;
}

function dagger() {
  const group = new THREE.Group();
  const grip = new THREE.Mesh(
    new THREE.CylinderGeometry(0.03, 0.03, 0.3, 8).translate(0, 0.15, 0),
    lit(0x4a3220),
  );
  const guard = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.04, 0.05).translate(0, 0.32, 0), lit(0x8a7a5a));
  const blade = new THREE.Mesh(
    new THREE.ConeGeometry(0.06, 0.66, 4).scale(1, 1, 0.3).translate(0, 0.67, 0),
    lit(0xd6dde4, { metalness: 0.6, roughness: 0.3 }),
  );
  group.add(grip, guard, blade);
  return group;
}

// A pie: a golden crust with a crimped rim, its filling in the skin's tint, a lattice on top. Flat, 1 across.
function pie(tint) {
  const group = new THREE.Group();
  const crust = lit(0xc98a3e, { roughness: 0.85 });
  const dish = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.42, 0.16, 28).translate(0, 0.08, 0), crust);
  const rim = new THREE.Mesh(
    new THREE.TorusGeometry(0.44, 0.065, 8, 28).rotateX(Math.PI / 2).translate(0, 0.16, 0),
    lit(0xdca457, { roughness: 0.85 }),
  );
  const filling = new THREE.Mesh(
    new THREE.CylinderGeometry(0.4, 0.4, 0.03, 28).translate(0, 0.165, 0),
    lit(tint ?? 0x8a1f3a, { roughness: 0.4 }),
  );
  group.add(dish, rim, filling);
  for (const turn of [0, Math.PI / 2]) {
    for (const at of [-0.16, 0.16]) {
      const strip = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.03, 0.07).translate(0, 0.19, at), crust);
      strip.rotation.y = turn;
      group.add(strip);
    }
  }
  return group;
}

const BUILT = { staff, bow, dagger, pie };

// The points of the model between two heights (world space).
function pointsBetween(scene, low, high) {
  const found = [];
  scene.traverse((part) => {
    if (!part.isMesh) return;
    const at = part.geometry.attributes.position;
    for (let i = 0; i < at.count; i++) {
      const v = new THREE.Vector3().fromBufferAttribute(at, i).applyMatrix4(part.matrixWorld);
      if (v.y >= low && v.y <= high) found.push(v);
    }
  });
  return found;
}

function median(numbers) {
  const sorted = [...numbers].sort((a, b) => a - b);
  const half = sorted.length / 2;
  return sorted.length % 2 ? sorted[Math.floor(half)] : (sorted[half - 1] + sorted[half]) / 2;
}

// The middle of a crowd of points, x and z each the median: a few points of a thin string do not move it.
function middleOf(points) {
  if (!points.length) return null;
  return new THREE.Vector3(median(points.map((p) => p.x)), 0, median(points.map((p) => p.z)));
}

// Where the hand's line runs: the middle (median) of the model's points at its grip's height (a bow's handle, not the
// line of its tips and string); a model with no points there (a built staff: points only at its ends) is held
// on the middle of its bottom end (its lowest fifth), else the middle of its box.
function gripMiddle(scene, box, grip) {
  const tall = box.max.y - box.min.y;
  const at = box.min.y + tall * grip;
  const band = middleOf(pointsBetween(scene, at - tall * 0.04, at + tall * 0.04));
  if (band) return band;
  return (
    middleOf(pointsBetween(scene, box.min.y, box.min.y + tall * 0.2)) || box.getCenter(new THREE.Vector3())
  );
}

// Turn the model, lean it, then stand it up (long) or lay it out (flat) in a unit box.
export function normalised(scene, design) {
  const turned = new THREE.Group();
  const [x, y, z] = design.turn || [0, 0, 0];
  turned.rotation.set(x, y, z, "ZYX"); // about the fixed x, then y, then z
  turned.add(scene);
  const leaned = new THREE.Group();
  leaned.rotation.x = design.lean;
  leaned.add(turned);
  leaned.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(leaned);
  const size = box.getSize(new THREE.Vector3());
  const flat = design.rest === "flat";
  const middle = flat ? box.getCenter(new THREE.Vector3()) : gripMiddle(leaned, box, design.grip ?? 0.5);
  const shift = new THREE.Group();
  leaned.position.set(-middle.x, -box.min.y, -middle.z);
  shift.add(leaned);
  shift.scale.setScalar(1 / (flat ? Math.max(size.x, size.z) : size.y));
  const outer = new THREE.Group();
  outer.add(shift);
  return outer;
}

function tinted(root, tint) {
  if (tint === null) return root;
  const colour = new THREE.Color(tint);
  root.traverse((part) => {
    if (part.isMesh) part.material = part.material.clone();
    if (part.isMesh) part.material.color.multiply(colour);
  });
  return root;
}

async function build(design) {
  if (design.build === "none")
    throw new Error("a skin built as none has no prop: the figure's model shows it");
  // A pie's tint is its filling.
  if (design.build === "pie") return normalised(pie(design.tint), { ...design, lean: 0 });
  if (design.build) {
    const made = design.build === "staff" ? staff(design.crystal) : BUILT[design.build]();
    return tinted(normalised(made, { ...design, lean: 0 }), design.tint);
  }
  const url = `/art/kit/models/${design.model}`;
  try {
    const gltf = await gltfLoader().loadAsync(url);
    return tinted(normalised(gltf.scene, design), design.tint);
  } catch (e) {
    throw new Error(`the prop model ${url} did not load: ${e?.message || e}`);
  }
}

export function keyOf(design) {
  const turn = (design.turn || [0, 0, 0]).join(",");
  return [design.model || design.build, turn, design.lean, design.rest, design.tint, design.crystal].join(
    "|",
  );
}

export function disposeProp(prop) {
  if (!prop) return;
  prop.removeFromParent?.();
  prop.traverse((part) => part.isMesh && part.material?.dispose?.());
}

export async function propOf(design) {
  const key = keyOf(design);
  if (!made.has(key)) {
    const pending = build(design).catch((err) => {
      made.delete(key);
      throw err;
    });
    made.set(key, pending);
  }
  const copy = (await made.get(key)).clone(true);
  copy.traverse((part) => {
    if (!part.isMesh) return;
    part.material = part.material.clone();
    part.material.transparent = false;
    part.userData.colour = part.material.color.clone();
    part.castShadow = true;
    part.renderOrder = ORDER.figure; // with the figures: after the x-ray twins (order.js)
  });
  return copy;
}
