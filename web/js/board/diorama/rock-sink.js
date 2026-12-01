// The rock of a cave sinks out of the way (terrain.js), as a close camera takes a house away (cutaway.js): when the
// rock stands between the eye and what the camera looks at, the rock on the eye's side of the look point sinks to a
// low stub (knee high, so the cave's outline still reads) and rises again when the camera turns away; the rock past
// the look point stands, as the far walls of an open house do, and between the two the top slopes down. Never a
// hole cut into it; what stands on its top (a crystal, a glow mushroom) rides down with the top, and what leans on
// its face (the ladder, the collar of its shaft) is pressed down with the face, so nothing floats. Pure.
//
//   rockHides(isRock, eye, focus, tall) -> bool   eye: [x, height, z]; focus: [x, z] on the ground; isRock(x, y): a
//                                        square of rock (past the map's edge as the edge square is); tall: the
//                                        rock's height. True when the rock hides the focus or the ground round it
//                                        (a square and a bit to each side and toward the eye)
//   sinkStep(level, want, dt) -> 0 to 1  how far the rock is sunk, one frame of dt ms later
//   heightOf(tall, level) -> squares     the rock's height at that level
//   makeRockSink(isRock, tall) -> {step(eye, focus, t) -> level, level(), view()}
//   view() -> {level, focus: [x, z], toward: [x, z]}   toward: the flat way from the look point to the eye
//   sunkness(view, x, z) -> 0 to 1       how far the rock at that place is sunk: the level on the eye's side of the
//                                        look point, nothing past it (SIDE_FROM to SIDE_TO squares toward the eye);
//                                        view.hold [x, z, radius] (terrain.js hold): the rock round a shaft's collar
//                                        sinks as one, as deep as the side of it nearest the eye, so it never stands
//                                        up out of the sunk rock in front of it (a stump); round it, it eases back
//   sunkHeight(y, sunk, tall) -> squares where a point of the rock (or of a thing on it) at height y stands: below
//                                        the top it is pressed down with the rock, above the top it rides down whole
//   STUB, SINK_MS, AROUND, SIDE_FROM, SIDE_TO, HOLD_EASE, SINK_GLSL

export const STUB = 0.4; // squares: the sunk rock, below the knee (it hides little by the look point)
export const SINK_MS = 380;
export const AROUND = 1.3; // squares round the focus that must show
export const SIDE_FROM = -0.2; // squares toward the eye from the look point where the rock starts to sink
export const SIDE_TO = 0.5; // and where it is sunk all the way: the rim of a wall by the look point is (no bank)
export const HOLD_EASE = 0.9; // squares round a hold over which the rock eases back to its own sink
const STEP = 0.12; // squares between two looks along a line of sight

const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

// The points that must show: the focus, a little to each side of it across the view, and a little toward the eye.
function targetsOf(eye, [fx, fz]) {
  const dx = eye[0] - fx;
  const dz = eye[2] - fz;
  const flat = Math.hypot(dx, dz) || 1;
  const [tx, tz] = [dx / flat, dz / flat]; // toward the eye
  const [sx, sz] = [-tz, tx]; // across the view
  return [
    [fx, fz],
    [fx + sx * AROUND, fz + sz * AROUND],
    [fx - sx * AROUND, fz - sz * AROUND],
    [fx + tx * AROUND, fz + tz * AROUND],
  ];
}

// The line from a point on the ground up to the eye passes through rock below its top.
function blocked(isRock, eye, [px, pz], tall) {
  const dy = eye[1];
  if (dy <= 0) return false;
  const length = Math.hypot(eye[0] - px, dy, eye[2] - pz);
  const steps = Math.ceil(length / STEP);
  for (let i = 1; i <= steps; i++) {
    const t = i / steps;
    const y = dy * t;
    if (y >= tall) return false; // above the rock's top from here on: the line only climbs
    const x = px + (eye[0] - px) * t;
    const z = pz + (eye[2] - pz) * t;
    if (isRock(Math.floor(x), Math.floor(z))) return true;
  }
  return false;
}

export function rockHides(isRock, eye, focus, tall) {
  return targetsOf(eye, focus).some(([x, z]) => {
    if (isRock(Math.floor(x), Math.floor(z))) return false; // a point inside the rock is not one to see
    return blocked(isRock, eye, [x, z], tall);
  });
}

export function sinkStep(level, want, dt) {
  const step = Math.max(0, dt) / SINK_MS;
  return want ? Math.min(1, level + step) : Math.max(0, level - step);
}

export function heightOf(tall, level) {
  return tall - clamp(level, 0, 1) * (tall - STUB);
}

const smooth = (a, b, v) => {
  const k = clamp((v - a) / (b - a), 0, 1);
  return k * k * (3 - 2 * k);
};

function sunkOwn(view, x, z) {
  const along = (x - view.focus[0]) * view.toward[0] + (z - view.focus[1]) * view.toward[1];
  return clamp(view.level, 0, 1) * smooth(SIDE_FROM, SIDE_TO, along);
}

// Squares from a point to the hold and the strip that runs from it toward the eye: in front of the collar the rock
// eases back across the view only, so a line toward the eye never climbs out of the hold.
function fromHold([tx, tz], [hx, hz], x, z) {
  const ahead = Math.max(0, (x - hx) * tx + (z - hz) * tz);
  return Math.hypot(x - hx - tx * ahead, z - hz - tz * ahead);
}

export function sunkness(view, x, z) {
  const own = sunkOwn(view, x, z);
  const [hx, hz, radius] = view.hold || [0, 0, 0];
  if (!(radius > 0)) return own;
  const held = sunkOwn(view, hx + view.toward[0] * radius, hz + view.toward[1] * radius);
  const near = 1 - smooth(radius, radius + HOLD_EASE, fromHold(view.toward, [hx, hz], x, z));
  return Math.max(own, own + (held - own) * near); // never less sunk than the rock's own
}

export function sunkHeight(y, sunk, tall) {
  const keep = 1 - (clamp(sunk, 0, 1) * (tall - STUB)) / tall;
  return y <= tall ? y * keep : y - tall * (1 - keep);
}

// The same in a vertex shader, for the rock and what stands on it (rock-sunk.js): uniforms sinkView (focus x, z,
// toward x, z), sinkShape (level, tall, stub) and sinkHold (x, z, radius); sunkOf(at) -> 0 to 1: how far the rock at
// `at` is sunk (sunkness); sunkBy(p, sunk) -> p pressed down that far; sunkPoint(p) -> p where it stands now;
// sunkPiece(p, at): a point of a piece that sinks whole as the rock at `at`; sunkHere(p) = sunkOf(p.xz).
export const SINK_GLSL = /* glsl */ `
uniform vec4 sinkView;
uniform vec3 sinkShape;
uniform vec3 sinkHold;
float sunkAt(vec2 at) {
  float along = dot(at - sinkView.xy, sinkView.zw);
  return sinkShape.x * smoothstep(${SIDE_FROM.toFixed(2)}, ${SIDE_TO.toFixed(2)}, along);
}
float sunkOf(vec2 at) {
  float own = sunkAt(at);
  if (sinkHold.z <= 0.0) return own;
  float held = sunkAt(sinkHold.xy + sinkView.zw * sinkHold.z);
  vec2 off = at - sinkHold.xy;
  float apart = length(off - sinkView.zw * max(0.0, dot(off, sinkView.zw)));
  float near = 1.0 - smoothstep(sinkHold.z, sinkHold.z + ${HOLD_EASE.toFixed(2)}, apart);
  return max(own, own + (held - own) * near);
}
vec3 sunkBy(vec3 p, float sunk) {
  float keep = 1.0 - sunk * (sinkShape.y - sinkShape.z) / sinkShape.y;
  p.y = p.y <= sinkShape.y ? p.y * keep : p.y - sinkShape.y * (1.0 - keep);
  return p;
}
vec3 sunkPiece(vec3 p, vec2 at) {
  return sunkBy(p, sunkOf(at));
}
vec3 sunkPoint(vec3 p) {
  return sunkBy(p, sunkOf(p.xz));
}
float sunkHere(vec3 p) {
  return sunkOf(p.xz);
}`;

function towardOf(eye, [fx, fz]) {
  const dx = eye[0] - fx;
  const dz = eye[2] - fz;
  const flat = Math.hypot(dx, dz);
  return flat > 1e-6 ? [dx / flat, dz / flat] : [0, 0];
}

export function makeRockSink(isRock, tall) {
  let level = 0;
  let last = null;
  let view = { level: 0, focus: [0, 0], toward: [0, 0] };
  function step(eye, focus, t) {
    const dt = last === null ? 0 : Math.min(100, t - last);
    last = t;
    level = sinkStep(level, rockHides(isRock, eye, focus, tall), dt);
    view = { level, focus: [focus[0], focus[1]], toward: towardOf(eye, focus) };
    return level;
  }
  return { step, level: () => level, view: () => view };
}
