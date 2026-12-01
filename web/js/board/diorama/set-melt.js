// How set pieces become meshes (ported from the old set-pieces.js): each part of a set is a copy of its model where
// the set says; all the meshes of all the pieces are melted into one mesh per material (and cloth colour), so a
// market of four stalls is a dozen draws. The meshes are opaque scenery (ORDER.scenery): they write depth.
//
//   partOf(model, part, cloth) -> object3D         part: {model, at, turn, lean, roll, scale, squash, stretch, lies, bright,
//                                                  tint, tints, dye (multiplies), lampLight (0 to 1: how much of the
//                                                  lamps' light out of doors it takes), emit, grey (0 to 1: its colour taken
//                                                  out), paint, paints, paintTall, picture, crop, without}; cloth: a colour for the cloth materials; without: the
//                                                  names of model materials left out (a stray rail of a stall)
//   melted(groups, room, paintings) -> group       one mesh per material; every material takes the room light;
//                                                  paintings: Map piece id -> texture, the painted parts' (paint.js)
//   boxOf(group, source) -> {x0, x1, z0, z1, top, cell, oriented}   the box a piece fills, for the pointer
//   flamesOf(group) -> [{x, y, z, flame, cell}]    where its flames burn (indoors.js flameOf)
//   lampsOf(entry, set) -> [{x, y, z, colour, size}]   where a set's lamps hang, in squares

import * as THREE from "../../../vendor/three/three.module.js";
import { mergeGeometries } from "../../../vendor/three/addons/utils/BufferGeometryUtils.js";
import { ORDER } from "../order.js";
import { shining } from "./crystal-look.js";
import { flameOf } from "./indoors.js";
import { cropped, laidOn, paintOf, paintedMaterial } from "./paint.js";
import { METRE } from "./set-files.js";
import { roomLit } from "./room-light.js";

const CLOTH = /banner|cloth/i; // the materials of a model that are cloth
const METAL = 0.25; // the most a set piece's metal mirrors: the board has no sky to mirror
const degrees = (d) => ((d || 0) * Math.PI) / 180;
const WHOLE = [0, 0, 1, 1]; // the whole of a picture
const tintOf = (part, name) => part.tints?.[name] || part.tint || "";

export function partOf(model, part, cloth) {
  const copy = model.clone(true);
  copy.position.set(part.at[0], part.at[1], part.at[2]);
  copy.rotation.set(degrees(part.lean), degrees(part.turn), degrees(part.roll), "YXZ"); // roll: about its own z
  copy.scale.multiplyScalar(part.scale || 1);
  if (part.squash) copy.scale.multiply(new THREE.Vector3(...part.squash));
  copy.scale[part.lies === "z" ? "z" : "x"] *= part.stretch || 1; // a long table over more squares, or fewer
  copy.userData.flame = flameOf(part.model);
  const own = copy.userData.flame ? { ...part, dye: "" } : part; // a fire or a candle keeps its own colours
  const left = new Set(part.without || []);
  const out = [];
  copy.traverse((mesh) => {
    if (!mesh.isMesh) return;
    if (left.has(mesh.material.name)) out.push(mesh);
    marked(mesh, own, cloth);
  });
  out.forEach((mesh) => mesh.parent.remove(mesh));
  return copy;
}

// What a mesh of a part wears, read when the meshes melt (kindsOf).
function marked(mesh, part, cloth) {
  const name = mesh.material.name;
  Object.assign(mesh.userData, {
    cloth: cloth && CLOTH.test(name) ? cloth : "",
    bright: part.bright || 1,
    tint: tintOf(part, name),
    dye: part.dye || "", // a zone's tint for this piece: it multiplies whatever colour it has
    lampLight: part.lampLight ?? 1,
    emit: part.emit || 0,
    grey: part.grey || 0,
    paint: paintOf(mesh, part),
    paintTall: part.paintTall || 0,
    crop: part.crop || (part.picture ? WHOLE : null), // a picture is stretched once, never tiled
  });
}

// The material of one kind of mesh: the model's own (or a kit painting), painted, lighter, shining, and lit by the
// room it stands in.
function materialOf(mesh, room, paintings) {
  const { cloth, bright, tint, dye, emit, paint, crop, grey, lampLight } = mesh.userData;
  const painting = paint ? paintings.get(paint) : null;
  if (paint && !painting) throw new Error(`the kit painting ${paint} of a set piece was not loaded`);
  const own = painting
    ? paintedMaterial(mesh.material, cropped(painting, crop), !!crop)
    : mesh.material.clone();
  const material = roomLit(own, room);
  coloured(material.color, { tint, dye, cloth, bright });
  if (emit && material.emissive) shining(material, emit); // a crystal (crystal-look.js)
  if (lampLight !== 1) lampDimmed(material, lampLight);
  if (material.metalness !== undefined) material.metalness = Math.min(material.metalness, METAL);
  if (grey) greyed(material, grey);
  return material;
}

// A part's colour: its set's tint in place of the model's, then the zone's dye and the cloth over it, then lighter.
function coloured(colour, { tint, dye, cloth, bright }) {
  if (tint) colour.set(tint);
  if (dye) colour.multiply(new THREE.Color(dye));
  if (cloth) colour.multiply(new THREE.Color(cloth));
  colour.multiplyScalar(bright);
}

// A model painted in a colour the set does not want (a lantern's green tin): its painting loses that much of its
// colour, so the set's tint gives it a new one (dark iron).
function greyed(material, amount) {
  const before = material.onBeforeCompile;
  material.onBeforeCompile = (shader, renderer) => {
    before?.call(material, shader, renderer);
    shader.fragmentShader = shader.fragmentShader.replace(
      "#include <map_fragment>",
      `#include <map_fragment>
      diffuseColor.rgb = mix(diffuseColor.rgb, vec3(dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11))), ${amount.toFixed(2)});`,
    );
  };
  const key = material.customProgramCacheKey();
  material.customProgramCacheKey = () => `${key}|grey${amount}`;
}

// A part that takes only a share of the lamps' light out of doors (its part's "lampLight": a lamp post's iron by its
// own lantern, which would else glow as brass): the term of room-light.js's street lamps, scaled.
function lampDimmed(material, amount) {
  const before = material.onBeforeCompile;
  material.onBeforeCompile = (shader, renderer) => {
    before?.call(material, shader, renderer);
    const term = "* lampSoft(lampLight(vRoomAt, normalize(vRoomNormal), 0.0))";
    shader.fragmentShader = shader.fragmentShader.replace(term, `* ${amount.toFixed(3)} ${term}`);
  };
  const key = material.customProgramCacheKey();
  material.customProgramCacheKey = () => `${key}|lamps${amount}`;
}

// A copy of a mesh's shape in plain floats where it stands. A meshopt model keeps quantized numbers (normalized
// 8- and 16-bit, in -1..1): writing the world matrix into them would clamp every vertex to -1..1.
function worldShape(mesh) {
  const shape = mesh.geometry.clone();
  for (const [name, attribute] of Object.entries(shape.attributes)) {
    if (attribute.array instanceof Float32Array && !attribute.normalized) continue;
    const plain = new Float32Array(attribute.count * attribute.itemSize);
    for (let i = 0; i < attribute.count; i++)
      for (let k = 0; k < attribute.itemSize; k++)
        plain[i * attribute.itemSize + k] = attribute.getComponent(i, k);
    shape.setAttribute(name, new THREE.BufferAttribute(plain, attribute.itemSize));
  }
  return shape.applyMatrix4(mesh.matrixWorld);
}

// How far up its own height each point of a glowing part stands (0 at its foot, 1 at its tip), for its glow.
function risen(shape) {
  shape.computeBoundingBox();
  const { min, max } = shape.boundingBox;
  const tall = Math.max(max.y - min.y, 0.0001);
  const at = shape.attributes.position;
  const rise = new Float32Array(at.count);
  for (let i = 0; i < at.count; i++) rise[i] = (at.getY(i) - min.y) / tall;
  shape.setAttribute("rise", new THREE.BufferAttribute(rise, 1));
}

// Where the piece a point belongs to meets the rock (set-stand.js), so the piece sinks whole with it (rock-sunk.js).
function anchored(shape, [x, z]) {
  const anchor = new Float32Array(shape.attributes.position.count * 2).map((_, i) => (i % 2 ? z : x));
  shape.setAttribute("anchor", new THREE.BufferAttribute(anchor, 2));
}

function kindsOf(groups, room, paintings) {
  const all = new THREE.Group();
  groups.forEach((group) => all.add(group));
  all.updateMatrixWorld(true);
  const kinds = new Map(); // material and cloth colour -> {material, shapes}
  all.traverse((mesh) => {
    if (!mesh.isMesh) return;
    const { cloth, bright, tint, dye, emit, paint, paintTall, crop, grey, lampLight } = mesh.userData;
    const own = paint ? `${paint}|${crop}` : mesh.material.uuid; // painted parts melt together, whatever their model
    const key = `${own}|${cloth}|${bright}|${tint}|${dye}|${emit}|${grey}|${lampLight}`;
    if (!kinds.has(key)) kinds.set(key, { material: materialOf(mesh, room, paintings), shapes: [] });
    const shape = worldShape(mesh);
    if (emit) risen(shape);
    const laid = paint && !crop ? laidOn(shape, mesh, paintings.get(paint), paintTall || undefined) : shape;
    if (mesh.userData.anchor) anchored(laid, mesh.userData.anchor); // after laidOn: it makes a new shape
    kinds.get(key).shapes.push(laid);
  });
  return kinds;
}

export function melted(groups, room, paintings = new Map()) {
  const out = new THREE.Group();
  for (const { material, shapes } of kindsOf(groups, room, paintings).values()) {
    const one = shapes.length > 1 ? mergeGeometries(shapes, false) : shapes[0];
    const meshes = one ? [one] : shapes; // null: their attributes differ, they stay apart
    if (one && shapes.length > 1) shapes.forEach((shape) => shape.dispose());
    for (const shape of meshes) {
      const mesh = new THREE.Mesh(shape, material);
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      mesh.renderOrder = ORDER.scenery;
      out.add(mesh);
    }
  }
  return out;
}

// The box round an object's meshes, from their shapes where they stand (not Box3.setFromObject: a model with bones
// shares the bones of its first copy, and three.js would measure it there).
function boundsOf(object) {
  object.updateMatrixWorld(true);
  const box = new THREE.Box3();
  const part = new THREE.Box3();
  object.traverse((mesh) => {
    if (!mesh.isMesh) return;
    if (!mesh.geometry.boundingBox) mesh.geometry.computeBoundingBox();
    box.union(part.copy(mesh.geometry.boundingBox).applyMatrix4(mesh.matrixWorld));
  });
  return box;
}

// A turned piece's own box, round where it stands, before it was turned (ray.js oriented).
function orientedOf(group) {
  const { x, z } = group.position;
  const angle = group.rotation.y;
  group.position.set(0, group.position.y, 0);
  group.rotation.y = 0;
  const own = boundsOf(group);
  group.position.set(x, group.position.y, z);
  group.rotation.y = angle;
  group.updateMatrixWorld(true);
  return { px: x, pz: z, angle, x0: own.min.x, x1: own.max.x, z0: own.min.z, z1: own.max.z, top: own.max.y };
}

export function boxOf(group, source) {
  const oriented = group.rotation.y ? orientedOf(group) : null;
  const box = boundsOf(group);
  const cell = source.cell || [Math.floor(source.at[0]), Math.floor(source.at[1])];
  return { x0: box.min.x, x1: box.max.x, z0: box.min.z, z1: box.max.z, top: box.max.y, cell, oriented };
}

export function flamesOf(group) {
  group.updateMatrixWorld(true);
  const out = [];
  group.traverse((copy) => {
    const flame = copy.userData.flame;
    if (!flame) return;
    const box = boundsOf(copy);
    const x = (box.min.x + box.max.x) / 2;
    const z = (box.min.z + box.max.z) / 2;
    const y = box.min.y + (box.max.y - box.min.y) * flame.high;
    out.push({ x, y, z, flame, cell: [Math.floor(x), Math.floor(z)] });
  });
  return out;
}

export function lampsOf(entry, set) {
  const scale = METRE * (entry.scale || 1);
  const angle = degrees(entry.turn);
  return (set.glows || []).map((glow) => {
    const [gx, gy, gz] = glow.at;
    const x = entry.at[0] + (gx * Math.cos(angle) + gz * Math.sin(angle)) * scale;
    const z = entry.at[1] + (-gx * Math.sin(angle) + gz * Math.cos(angle)) * scale;
    const size = (glow.size || 1.5) * (entry.scale || 1); // a small crystal has a small glow
    return { x, y: (entry.up || 0) + gy * scale, z, colour: glow.colour || "#ffc46b", size };
  });
}
