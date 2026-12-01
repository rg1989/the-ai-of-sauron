// The camera of the board: pure maths, no three.js and no DOM, so Node can test it. Ported from the old
// board3d/geometry.js and rig.js. Ground coordinates are squares: gx grows east, gy grows south, h is the height.
//
// A view is {x, y, yaw, tilt, dist}: the look point on the ground, the turn (0 looks north, so north is up on
// screen), the angle above the ground (PI / 2 looks straight down) and the distance from the look point to the eye.
// A size is the canvas in CSS pixels: {w, h}.
//
//   basis(view) -> {eye, fwd, right, up}, each [east, up, south]
//   project(view, size, gx, gy, h) -> {x, y, ppu, depth} | null   ppu: pixels per square at that depth
//   unproject(view, size, px, py) -> {gx, gy} | null                the ground under a pixel
//   cellOf(ground, W, H) -> [x, y] | null
//   distFor(across, size), fitDist(view, size, W, H), corners(view, size)
//
// A rig holds the view now, its limits (the map's size) and its glides. Times are ms on the frame clock.
//   makeRig(), open(rig, gx, gy, yaw = 0), openYaw(zone) -> the zone's opening yaw (its diorama.camera.yaw, degrees), lookAt(rig, gx, gy, ms, t), fit(rig), zoomBy(rig, factor, px, py),
//   panBy(rig, dx, dy), turnBy(rig, dyaw, dtilt), turnTo(rig, yaw, tilt, ms, t), stepYaw(yaw, dir),
//   resettle(rig), step(rig, t) -> true when the view changed since the last call
//   frameTo(rig, {x, y, dist}, ms, t)   glide the look point and the distance together (the fight's camera)
//   byHand(rig)   the player moved, turned or zoomed the camera (controls.js, keys.js): rig.hand counts it, and a
//     frameTo glide still running ends where it is (a turn that began under a held key or a drag never zooms by
//     itself under the player's hand); a walk's follow (lookAt) and a turn's glide (turnTo) go on
//   clearOf(view, boxes) -> view   the view tilted up as little as it takes for the eye to stand out of every box
//     ({x0, x1, z0, z1, top}: a building, a square of rock), so the camera never looks out from inside a roof

export const FOV = (35 * Math.PI) / 180; // the vertical field of view
const FOCAL = 1 / Math.tan(FOV / 2);
const DEG = Math.PI / 180;
export const TILT_MIN = 25 * DEG;
export const TILT_MAX = 90 * DEG;
export const OPEN_TILT = 55 * DEG;
export const OPEN_ACROSS = 16; // squares across the view when it opens
export const CLOSEST = 8; // squares across the view at the closest zoom
const EIGHTH = 45 * DEG;

const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const between = (value, low, high) => Math.min(high, Math.max(low, value));

export function basis(view) {
  const cy = Math.cos(view.yaw);
  const sy = Math.sin(view.yaw);
  const ct = Math.cos(view.tilt);
  const st = Math.sin(view.tilt);
  return {
    eye: [view.x + view.dist * sy * ct, view.dist * st, view.y + view.dist * cy * ct],
    fwd: [-sy * ct, -st, -cy * ct],
    right: [cy, 0, -sy],
    up: [-sy * st, ct, -cy * st],
  };
}

export function project(view, size, gx, gy, h = 0) {
  const b = basis(view);
  const v = [gx - b.eye[0], h - b.eye[1], gy - b.eye[2]];
  const depth = dot(v, b.fwd);
  if (depth <= 0.01) return null; // behind the eye
  const ppu = (FOCAL * size.h) / 2 / depth;
  return {
    x: size.w / 2 + dot(v, b.right) * ppu,
    y: size.h / 2 - dot(v, b.up) * ppu,
    ppu,
    depth,
  };
}

// The ray of a pixel: from the eye, along dir (not normalised).
export function rayOf(view, size, px, py) {
  const b = basis(view);
  const rx = ((px - size.w / 2) * 2) / (FOCAL * size.h);
  const ry = ((size.h / 2 - py) * 2) / (FOCAL * size.h);
  const dir = [0, 1, 2].map((i) => b.fwd[i] + b.right[i] * rx + b.up[i] * ry);
  return { from: b.eye, dir };
}

export function unproject(view, size, px, py) {
  const { from, dir } = rayOf(view, size, px, py);
  if (dir[1] > -1e-6) return null; // the ray never comes down to the ground
  const t = -from[1] / dir[1];
  return { gx: from[0] + dir[0] * t, gy: from[2] + dir[2] * t };
}

export function cellOf(ground, W, H) {
  if (!ground) return null;
  const x = Math.floor(ground.gx);
  const y = Math.floor(ground.gy);
  return x >= 0 && y >= 0 && x < W && y < H ? [x, y] : null;
}

export function distFor(across, size) {
  return (FOCAL * size.h * across) / (2 * size.w);
}

// The distance that shows a whole W by H map from its middle (bisection).
export function fitDist(view, size, W, H) {
  const mapCorners = [
    [0, 0],
    [W, 0],
    [0, H],
    [W, H],
  ];
  const allInside = (dist) =>
    mapCorners.every(([x, y]) => {
      const p = project({ ...view, x: W / 2, y: H / 2, dist }, size, x, y);
      return p && p.x >= 0 && p.x <= size.w && p.y >= 0 && p.y <= size.h;
    });
  let near = 1;
  let far = 4 * (W + H);
  for (let i = 0; i < 30; i++) {
    const mid = (near + far) / 2;
    if (allInside(mid)) far = mid;
    else near = mid;
  }
  return far;
}

export function corners(view, size) {
  const pixels = [
    [0, 0],
    [size.w, 0],
    [size.w, size.h],
    [0, size.h],
  ];
  return pixels.map(([px, py]) => unproject(view, size, px, py));
}

// ---------------------------------------------------------------- the rig

export function makeRig() {
  return {
    now: { x: 0, y: 0, yaw: 0, tilt: OPEN_TILT, dist: 10 },
    glides: {}, // property -> {from, to, t0, ms}
    size: { w: 1, h: 1 },
    map: { W: 1, H: 1 },
    moved: true,
    hand: 0, // the player's own camera moves (byHand)
  };
}

export function zoomLimits(rig, at = rig.now) {
  const near = distFor(CLOSEST, rig.size);
  const far = fitDist(at, rig.size, rig.map.W, rig.map.H);
  return [near, Math.max(near, far)];
}

// The same place, inside the limits.
function settled(rig, at) {
  const tilt = between(at.tilt, TILT_MIN, TILT_MAX);
  const [near, far] = zoomLimits(rig, { ...at, tilt });
  return {
    x: between(at.x, 0, rig.map.W),
    y: between(at.y, 0, rig.map.H),
    yaw: at.yaw,
    tilt,
    dist: between(at.dist, near, far),
  };
}

function jump(rig, change) {
  for (const p of Object.keys(change)) delete rig.glides[p];
  rig.now = settled(rig, { ...rig.now, ...change });
  rig.moved = true;
}

function glide(rig, change, ms, t) {
  if (!(ms > 0)) {
    jump(rig, change);
    return;
  }
  const goal = settled(rig, { ...rig.now, ...change });
  for (const p of Object.keys(change)) rig.glides[p] = { from: rig.now[p], to: goal[p], t0: t, ms };
}

export function resettle(rig) {
  jump(rig, {});
}

export function open(rig, gx, gy, yaw = 0) {
  rig.glides = {};
  jump(rig, { x: gx, y: gy, yaw, tilt: OPEN_TILT, dist: distFor(OPEN_ACROSS, rig.size) });
}

// Owner, 2026-11-22: Karnholt opens turned 45 degrees, so the heroes come off the pass bottom-left and head top-right.
export function openYaw(zone) {
  return (zone?.diorama?.camera?.yaw ?? 0) * DEG;
}

export function fit(rig) {
  rig.glides = {};
  jump(rig, { x: rig.map.W / 2, y: rig.map.H / 2, dist: Infinity });
}

export function lookAt(rig, gx, gy, ms, t) {
  glide(rig, { x: gx, y: gy }, ms, t);
}

export function frameTo(rig, { x, y, dist }, ms, t) {
  glide(rig, { x, y, dist }, ms, t);
  for (const p of ["x", "y", "dist"]) if (rig.glides[p]) rig.glides[p].framed = true;
}

export function byHand(rig) {
  rig.hand = (rig.hand || 0) + 1;
  for (const [p, g] of Object.entries(rig.glides)) if (g.framed) delete rig.glides[p];
}

// Zoom toward a pixel: the ground under it stays under it.
export function zoomBy(rig, factor, px, py) {
  const following = "x" in rig.glides || "y" in rig.glides;
  const before = following ? null : unproject(rig.now, rig.size, px, py);
  jump(rig, { dist: rig.now.dist / factor });
  const after = before && unproject(rig.now, rig.size, px, py);
  if (!after) return;
  jump(rig, { x: rig.now.x + before.gx - after.gx, y: rig.now.y + before.gy - after.gy });
}

// Drag the ground by pixels.
export function panBy(rig, dx, dy) {
  const ground = unproject(rig.now, rig.size, rig.size.w / 2 - dx, rig.size.h / 2 - dy);
  if (ground) jump(rig, { x: ground.gx, y: ground.gy });
}

export function turnBy(rig, dyaw, dtilt) {
  jump(rig, { yaw: rig.now.yaw + dyaw, tilt: rig.now.tilt + dtilt });
}

export function turnTo(rig, yaw, tilt, ms, t) {
  glide(rig, { yaw, tilt }, ms, t);
}

// The next multiple of 45 degrees from yaw, the way dir points (+1 or -1).
export function stepYaw(yaw, dir) {
  const eighths = yaw / EIGHTH;
  const next = dir > 0 ? Math.floor(eighths + 1e-6) + 1 : Math.ceil(eighths - 1e-6) - 1;
  return next * EIGHTH;
}

export function step(rig, t) {
  for (const [property, g] of Object.entries(rig.glides)) {
    const part = between((t - g.t0) / g.ms, 0, 1);
    const eased = part * part * (3 - 2 * part);
    rig.now[property] = g.from + (g.to - g.from) * eased;
    if (part >= 1) delete rig.glides[property];
    rig.moved = true;
  }
  const moved = rig.moved;
  rig.moved = false;
  return moved;
}

const CLEAR = 0.25; // squares the eye keeps from a box
const CLEAR_STEP = 4 * DEG;

const holds = (box, [x, h, z]) =>
  x > box.x0 - CLEAR && x < box.x1 + CLEAR && z > box.z0 - CLEAR && z < box.z1 + CLEAR && h < box.top + CLEAR;

export function clearOf(view, boxes) {
  let out = view;
  for (let tries = 0; tries < 16 && out.tilt < TILT_MAX; tries++) {
    const eye = basis(out).eye;
    if (!boxes.some((box) => holds(box, eye))) return out;
    out = { ...out, tilt: Math.min(TILT_MAX, out.tilt + CLEAR_STEP) };
  }
  return out;
}
