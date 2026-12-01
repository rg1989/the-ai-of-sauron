// The parts of the 2D cartoon (docs/weapons.md section 4): flat pictures that face the camera, played over the 3D
// scene with normal blending. Each is a part of vfx.js: {step(t, dt) -> false once over, end()}; it leaves the
// scene and frees its quad and its material when it ends (the strips' textures are shared, toon-textures.js).
// Places are [x, y, z] in squares.
//
//   strip(scene, camera, at, o)   a strip of frames (toon-plan.js STRIPS) that pops in and fades out
//       o: {name, paint, size (squares), life (ms; the last frame holds), delay, roll (radians on the screen),
//           flip (mirrored), color, opacity, pop (false: no pop), lift (squares a second it drifts up)}
//   drops(scene, camera, at, dir, o)   drops thrown along the blow (dir: [x, y, z]) that fall and shrink
//       o: {count, paint, size, speed, delay}
//   toonQuad(texture, order) -> Mesh    a quad of a strip, see-through, drawn over the scene. Its texture is
//                                       premultiplied (toon-textures.js), so it blends with ONE: a fade scales
//                                       its colour and its alpha together (fadeQuad), and the shrunk mipmaps of
//                                       far strips keep clean edges, never a dark rim
//   fadeQuad(quad, k)                   0 to 1
//   screenRoll(camera, dir) -> radians  the angle of a direction in the scene as the screen shows it

import * as THREE from "../../../vendor/three/three.module.js";
import { ORDER } from "../order.js";
import { STRIPS, frameAt, popAt } from "./toon-plan.js";
import { frameUv, toonTex } from "./toon-textures.js";

const TOP = ORDER.vfx + 0.2;
const GRAVITY = 9; // squares a second a second
const rnd = (a, b) => a + Math.random() * (b - a);
const toV = (p) => (p.isVector3 ? p.clone() : new THREE.Vector3(p[0], p[1], p[2]));
const inverse = new THREE.Quaternion();

export function screenRoll(camera, dir) {
  const v = toV(dir).applyQuaternion(inverse.copy(camera.quaternion).invert());
  return Math.atan2(v.y, v.x);
}

export function toonQuad(texture, order = TOP) {
  const material = new THREE.MeshBasicMaterial({
    map: texture,
    transparent: true,
    depthTest: false,
    depthWrite: false,
    side: THREE.DoubleSide,
    blending: THREE.CustomBlending,
    blendSrc: THREE.OneFactor,
    blendDst: THREE.OneMinusSrcAlphaFactor,
    blendSrcAlpha: THREE.OneFactor,
    blendDstAlpha: THREE.OneMinusSrcAlphaFactor,
  });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), material);
  quad.renderOrder = order;
  quad.visible = false;
  quad.userData.tint = new THREE.Color(1, 1, 1);
  return quad;
}

export function fadeQuad(quad, k) {
  quad.material.opacity = k;
  quad.material.color.copy(quad.userData.tint).multiplyScalar(k);
}

export function dropQuad(scene, quad) {
  scene.remove(quad);
  quad.geometry.dispose();
  quad.material.dispose();
}

function clock(o) {
  let t0 = null;
  return (t) => {
    if (t0 === null) t0 = t + (o.delay || 0);
    return t - t0;
  };
}

function face(quad, camera, roll) {
  quad.quaternion.copy(camera.quaternion);
  quad.rotateZ(roll || 0);
}

export function strip(scene, camera, at, o) {
  const age = clock(o);
  const { texture, frames } = toonTex(o.name, o.paint);
  const quad = toonQuad(texture);
  if (o.color !== undefined) quad.userData.tint.setHex(o.color);
  scene.add(quad);
  const life = o.life ?? STRIPS[o.name].ms;
  const where = toV(at);
  let shown = -1;
  return {
    step(t) {
      const a = age(t);
      if (a < 0) return true;
      const i = frameAt(o.name, a, life);
      if (i < 0) return false;
      if (i !== shown) frameUv(quad.geometry.attributes.uv, i, frames);
      shown = i;
      quad.position.copy(where);
      quad.position.y += ((o.lift || 0) * a) / 1000;
      face(quad, camera, o.roll);
      const k = o.size * (o.pop === false ? 1 : popAt(a / life));
      quad.scale.set(o.flip ? -k : k, k, 1);
      fadeQuad(quad, (o.opacity ?? 1) * Math.min(1, (life - a) / (life * 0.3)));
      quad.visible = true;
      return true;
    },
    end: () => dropQuad(scene, quad),
  };
}

function oneDrop(scene, texture, at, dir, o) {
  const quad = toonQuad(texture, TOP + 0.1);
  scene.add(quad);
  const along = toV(dir).normalize();
  const side = new THREE.Vector3(-along.z, 0, along.x).multiplyScalar(rnd(-0.45, 0.45));
  const vel = along
    .multiplyScalar(rnd(0.5, 1) * (o.speed ?? 2.2))
    .add(side)
    .add(new THREE.Vector3(0, rnd(0.6, 1.8), 0));
  return { quad, pos: toV(at), vel, life: rnd(380, 600), size: rnd(0.6, 1) * (o.size ?? 0.1) };
}

// A drop flies, falls and shrinks; on the ground it stops.
function moveDrop(d, camera, age, dt) {
  const f = age / d.life;
  if (f >= 1) {
    d.quad.visible = false;
    return false;
  }
  if (d.pos.y > 0.02) {
    d.vel.y -= GRAVITY * dt;
    d.pos.addScaledVector(d.vel, dt);
  }
  d.pos.y = Math.max(0.02, d.pos.y);
  d.quad.position.copy(d.pos);
  face(d.quad, camera, screenRoll(camera, d.vel));
  const k = d.size * (f < 0.1 ? f / 0.1 : 1 - 0.6 * Math.max(0, (f - 0.5) / 0.5));
  d.quad.scale.set(k * 1.5, k, 1); // stretched along its flight
  d.quad.visible = true;
  return true;
}

export function drops(scene, camera, at, dir, o) {
  const age = clock(o);
  const { texture } = toonTex("drop", o.paint);
  const list = Array.from({ length: o.count ?? 7 }, () => oneDrop(scene, texture, at, dir, o));
  return {
    step(t, dt) {
      const a = age(t);
      if (a < 0) return true;
      let alive = false;
      for (const d of list) alive = moveDrop(d, camera, a, dt) || alive;
      return alive;
    },
    end: () => list.forEach((d) => dropQuad(scene, d.quad)),
  };
}
