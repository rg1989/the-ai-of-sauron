// What stays of a door when the camera looks into its room over its sunk wall (house-motion.js): no leaf stands
// alone on a stub of wall, but the doorway still shows where it is: the two posts of its frame cut down to the
// height of the sunk wall, and a sill of worn timber across the threshold between them, low on the floor. Both are
// the door's own materials (door-wood.js): its hover light lies on them (door-hover.js lightDoor), so a door seen
// from inside glows where it is drawn.
//
//   SUNK                          the height of a sunk wall, in squares
//   makeStub(hole, wood, sill) -> group   in the door's frame (x across, centred; y up; +z out of the building);
//                                 hidden until the wall sinks; wood: the posts'; sill: the threshold's (planks)

import * as THREE from "../../../vendor/three/three.module.js";
import { solid } from "./house-parts.js";
import { THICK } from "./wall-graph.js";

export const SUNK = 0.35;
const POST = 0.07; // a post's width: the frame's timber (house-doors.js FRAME) cut, as heavy as the wall's reveal
const PROUD = 0.015; // and how far it stands out of the wall's faces
const POST_OVER = 0.02; // the posts stand this much over the cut wall: the frame's ends read as wood, not wall
const SILL = { high: 0.02, more: 0.01 }; // the sill's height, and how far it reaches past the wall's faces
const PLANKS = { across: 0.45, deep: 0.1 }; // the share of the plank painting the sill's top shows: a few boards

function block(width, high, deep, material) {
  const mesh = solid(new THREE.Mesh(new THREE.BoxGeometry(width, high, deep), material));
  mesh.position.y = high / 2;
  return mesh;
}

// The sill: a strip of the plank painting, its boards running across the doorway, not the whole painting squashed.
function sillOf(wide, material) {
  const sill = block(wide, SILL.high, THICK + 2 * SILL.more, material);
  const uv = sill.geometry.attributes.uv;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * PLANKS.across, uv.getY(i) * PLANKS.deep);
  return sill;
}

export function makeStub(hole, wood, sill = wood) {
  const stub = new THREE.Group();
  const deep = THICK + 2 * PROUD;
  const half = hole.wide / 2 - POST / 2;
  for (const side of [-1, 1]) {
    const post = block(POST, SUNK + POST_OVER, deep, wood);
    post.position.x = side * half;
    stub.add(post);
  }
  stub.add(sillOf(hole.wide - 2 * POST, sill));
  stub.visible = false;
  return stub;
}
