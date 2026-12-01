// Rays against boxes, for clicks on buildings and for the shade behind them. Pure: no three.js, no DOM.
// A box stands on the ground: {x0, x1, z0, z1, top}. A ray is {from: [x, height, z], dir: [x, height, z]}.
// A box may also be turned, as a set piece turned to fit the painting is: box.oriented = {px, pz, angle, x0, x1, z0,
// z1, top}, its own box round the point (px, pz) before it was turned by `angle` (radians about the up axis, as
// three.js rotation.y). The ray meets the turned box, not the bigger box round it.
//
//   rayAt(view, size, px, py)  -> the ray of a pixel of the view (camera.js rayOf)
//   enter(ray, box)            -> how far along the ray it enters the box (0 when it starts inside), or null
//   nearest(ray, boxes)        -> {box, t} for the box it enters first, or null; a box with exact(ray) -> t | null
//                                 counts where the ray meets the thing in it (its own meshes), not its box
//   pointAt(ray, t)            -> [x, height, z]
//   shaded(x, height, z, toSun, boxes) -> a box stands between that point and the sun
//   cardBox(rig, size, card, lean)     -> {left, right, top, bottom, depth, slant} | null: the box on screen of an
//                                         upright card {x, z, wide, tall} that faces the camera and lies back by
//                                         `lean` of its tilt, round its foot; depth counts as a ray's t does, so the
//                                         two can be compared; slant: how many pixels its top is to the right of its
//                                         foot (a card off the middle of the view leans out with the perspective)

import { project, rayOf } from "../camera.js";

const FLAT = 1e-9;

export const rayAt = rayOf;

// A ray seen from a turned box: as if the box had not been turned. Lengths along it stay as they were.
function turnedInto(ray, { px, pz, angle }) {
  const c = Math.cos(angle);
  const s = Math.sin(angle);
  const [fx, fy, fz] = ray.from;
  const [dx, dy, dz] = ray.dir;
  const x = fx - px;
  const z = fz - pz;
  return { from: [x * c - z * s, fy, x * s + z * c], dir: [dx * c - dz * s, dy, dx * s + dz * c] };
}

export function enter(ray, box) {
  if (box.oriented) {
    const { x0, x1, z0, z1, top } = box.oriented;
    return enter(turnedInto(ray, box.oriented), { x0, x1, z0, z1, top });
  }
  const low = [box.x0, 0, box.z0];
  const high = [box.x1, box.top, box.z1];
  let near = 0;
  let far = Infinity;
  for (let axis = 0; axis < 3; axis++) {
    const from = ray.from[axis];
    const dir = ray.dir[axis];
    if (Math.abs(dir) < FLAT) {
      if (from < low[axis] || from > high[axis]) return null;
      continue;
    }
    const a = (low[axis] - from) / dir;
    const b = (high[axis] - from) / dir;
    near = Math.max(near, Math.min(a, b));
    far = Math.min(far, Math.max(a, b));
  }
  return near <= far ? near : null;
}

// A box may carry exact(ray) -> t | null: the ray against the thing itself (a set piece's own meshes). Its box is
// only the first sieve: a ray through the box that misses the thing goes on to what lies behind.
export function nearest(ray, boxes) {
  const entered = [];
  for (const box of boxes) {
    const t = enter(ray, box);
    if (t !== null) entered.push({ box, t });
  }
  entered.sort((a, b) => a.t - b.t);
  let best = null;
  for (const one of entered) {
    if (best && one.t > best.t) break; // every box after this one starts past the best hit
    const t = one.box.exact ? one.box.exact(ray) : one.t;
    if (t !== null && (!best || t < best.t)) best = { box: one.box, t };
  }
  return best;
}

export function pointAt(ray, t) {
  return [ray.from[0] + ray.dir[0] * t, ray.from[1] + ray.dir[1] * t, ray.from[2] + ray.dir[2] * t];
}

export function shaded(x, height, z, toSun, boxes) {
  const ray = { from: [x, height, z], dir: toSun };
  return boxes.some((box) => enter(ray, box) !== null);
}

export function cardBox(rig, size, card, lean) {
  const feet = project(rig, size, card.x, card.z, 0);
  if (!feet) return null;
  const back = rig.tilt * lean;
  const reach = Math.sin(back) * card.tall;
  const headX = card.x - Math.sin(rig.yaw) * reach;
  const headZ = card.z - Math.cos(rig.yaw) * reach;
  const head = project(rig, size, headX, headZ, Math.cos(back) * card.tall);
  if (!head) return null;
  const half = (card.wide * feet.ppu) / 2;
  return {
    left: feet.x - half,
    right: feet.x + half,
    top: Math.min(head.y, feet.y),
    bottom: feet.y,
    depth: feet.depth,
    slant: head.x - feet.x,
  };
}
