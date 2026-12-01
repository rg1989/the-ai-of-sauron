// The small parts the meshes of a house share (house.js, house-walls.js, house-doors.js, house-roof.js): the
// opaque scenery mesh, the shadow twin, the painted wall plane and the frame a wall stands in.
//
//   solid(mesh) -> mesh                 casts and takes shadows, drawn as scenery (ORDER.scenery)
//   shadowTwin(object) -> object        a copy that only casts a shadow: it stays where the roof or the wall was
//                                       while the building is open, so the room keeps its shade
//   wallShape(length, tall, period, offset) -> geometry   a wall facing +z on y = 0, its painting repeated sideways
//   wallEnds(wall) -> [[x, z], [x, z]]  the two ends of a wall on the ground
//   holderOn(wall) -> group             a frame on the middle of a wall's line, +z where the wall faces
//   middleOf(wall, opening)             where the middle of an opening is along its wall, in the wall's frame
//   shapeOf({positions, uvs, normals, index, groups}) -> geometry

import * as THREE from "../../../vendor/three/three.module.js";
import { ORDER } from "../order.js";

export const TURN = { south: 0, north: Math.PI, east: Math.PI / 2, west: -Math.PI / 2 };
export const INK = 0x1c1420;

// What stands between a room and the sun stays there while the building is open. The twin writes no colour and no
// depth: it only casts.
const SHADOW_ONLY = new THREE.MeshBasicMaterial({
  colorWrite: false,
  depthWrite: false,
  side: THREE.DoubleSide,
});

export function shadowTwin(object) {
  const twin = object.clone(true);
  twin.traverse((part) => {
    if (!part.isMesh) return;
    part.material = SHADOW_ONLY;
    part.castShadow = true;
    part.receiveShadow = false;
    part.name = "shadow twin";
  });
  return twin;
}

export function solid(mesh) {
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  mesh.renderOrder = ORDER.scenery;
  return mesh;
}

export function wallShape(length, tall, period, offset) {
  const shape = new THREE.PlaneGeometry(length, tall);
  const uv = shape.attributes.uv;
  for (let i = 0; i < uv.count; i++) uv.setX(i, offset + (uv.getX(i) * length) / period);
  shape.translate(0, tall / 2, 0);
  return shape;
}

export function wallEnds(wall) {
  if (wall.side === "north" || wall.side === "south") {
    const z = wall.side === "south" ? wall.y + 1 : wall.y;
    return [
      [wall.x, z],
      [wall.x + wall.length, z],
    ];
  }
  const x = wall.side === "east" ? wall.x + 1 : wall.x;
  return [
    [x, wall.y],
    [x, wall.y + wall.length],
  ];
}

export function holderOn(wall) {
  const holder = new THREE.Group();
  const [a, b] = wallEnds(wall);
  holder.position.set((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2);
  holder.rotation.y = TURN[wall.side];
  return holder;
}

// Seen from outside, a wall's left end is its west (south wall), east (north), south (east) or north (west) end.
export function middleOf(wall, opening) {
  const leftToRight = wall.side === "south" || wall.side === "west";
  const fromLeft = leftToRight ? opening.at : wall.length - opening.at - opening.wide;
  return fromLeft + opening.wide / 2 - wall.length / 2;
}

export function shapeOf(made) {
  const shape = new THREE.BufferGeometry();
  shape.setAttribute("position", new THREE.Float32BufferAttribute(made.positions, 3));
  shape.setAttribute("uv", new THREE.Float32BufferAttribute(made.uvs, 2));
  if (made.normals) shape.setAttribute("normal", new THREE.Float32BufferAttribute(made.normals, 3));
  if (made.index) shape.setIndex(made.index);
  for (const group of made.groups || []) shape.addGroup(group.start, group.count, group.materialIndex);
  if (!made.normals) shape.computeVertexNormals();
  return shape;
}
