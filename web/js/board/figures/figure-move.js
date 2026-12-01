// Where one figure is and which way it faces, frame by frame (pure: no three.js and no DOM). A figure's
// motion keeps the times its walk, lunge, hit and fall began, on the frame clock (ms); stepMotion turns them
// into a pose. Its square is its ground point (gx, gz); its feet (x, y, z) move off it for a lunge, a shake,
// a hop or a flight. Ported from the walk and lunge parts of the old board3d/figures.js.
//
//   makeMotion({cell, n, facing, flies, figurine, phase}) -> m    figurine: a static model (hops, shakes)
//   placeAt(m, cell)                     stand there at once
//   walkAlong(m, path, t, pace) -> ms    walk the server's route (cells) from where it is now (pace > 1 is
//                                        quicker); m.cell is the square it walks to; 0 ms: it is there
//   walking(m, t) -> true while it walks
//   faceToward(m, dx, dz, t), faceFacing(m, degrees, t)    turn, the short way, in TURN ms
//   startLunge(m, target, t, delay, face)  step toward a ground point [x, z] and back, from t + delay; face:
//                                          it turns to face it (a dodge does not)
//   startHit(m, from, t)                 a blow from a ground point [x, z] (or null): its flinch recoils
//   setDown(m, down, t)                  it falls, or gets up
//   stepMotion(m, t, still) -> {gx, gz, x, y, z, yaw, walking, walked, out, bob}    still: reduced motion;
//                                bob: the part of y that is a flier's idle bob (its name plate holds still)

import { RISE } from "./clips.js";
import { DROP, HIT, LUNGE, LUNGE_MAX, eased, flyAt, hopAt, lungeAt, shakeAt, walkTime } from "./motion.js";
import { lengthOf, pointAt, routePoints } from "./route-walk.js";
import { facing, middleOf, turnAt, yawOfFacing } from "./stand.js";

export const TURN = 200; // ms, a figure turns to face its way or its target

export function makeMotion({
  cell,
  n = 1,
  facing: degrees = 180,
  flies = false,
  figurine = false,
  phase = 0,
}) {
  const [gx, gz] = middleOf(cell, n);
  const yaw = yawOfFacing(degrees);
  return {
    n,
    cell: [cell[0], cell[1]],
    flies,
    figurine,
    phase,
    gx,
    gz,
    yaw,
    yawFrom: yaw,
    yawTo: yaw,
    turnStart: -Infinity,
    walk: null,
    lunge: { start: -Infinity, by: [0, 0] },
    hitStart: -Infinity,
    hitFrom: null,
    down: false,
    downStart: -Infinity,
    upStart: -Infinity,
  };
}

function yawAt(m, t) {
  return turnAt(m.yawFrom, m.yawTo, (t - m.turnStart) / TURN);
}

export function faceToward(m, dx, dz, t) {
  const yaw = facing(dx, dz);
  if (yaw === null) return;
  m.yawFrom = yawAt(m, t);
  m.yawTo = yaw;
  m.turnStart = t;
}

export function faceFacing(m, degrees, t) {
  m.yawFrom = yawAt(m, t);
  m.yawTo = yawOfFacing(degrees);
  m.turnStart = t;
}

// The walk's progress at t moves the ground point; round a corner the figure turns to its new stretch.
function walkStep(m, t) {
  const w = m.walk;
  if (!w) return 1;
  const walked = eased((t - w.start) / w.ms);
  const at = pointAt(w.points, walked);
  m.gx = at.x;
  m.gz = at.z;
  if (at.leg !== w.leg) {
    w.leg = at.leg;
    faceToward(m, at.dx, at.dz, t);
  }
  if (t - w.start >= w.ms) m.walk = null;
  return walked;
}

export function placeAt(m, cell) {
  [m.gx, m.gz] = middleOf(cell, m.n);
  m.cell = [cell[0], cell[1]];
  m.walk = null;
}

export function walkAlong(m, path, t, pace = 1) {
  if (!path?.length) return 0;
  walkStep(m, t);
  const last = path[path.length - 1];
  m.cell = [last[0], last[1]];
  const goal = middleOf(last, m.n);
  const points = routePoints([m.gx, m.gz], goal, path, m.n / 2);
  const length = lengthOf(points);
  if (length < 1e-6) {
    m.walk = null;
    return 0;
  }
  const ms = walkTime(length) / pace;
  m.walk = { points, start: t, ms, length, leg: 0 };
  faceToward(m, points[1][0] - points[0][0], points[1][1] - points[0][1], t);
  return ms;
}

export function walking(m, t) {
  return !!m.walk && t - m.walk.start < m.walk.ms;
}

export function startLunge(m, target, t, delay = 0, face = true) {
  const dx = (target[0] - m.gx) * 0.3;
  const dz = (target[1] - m.gz) * 0.3;
  const scale = Math.min(1, LUNGE_MAX / (Math.hypot(dx, dz) || 1));
  m.lunge = { start: t + delay, by: [dx * scale, dz * scale] };
  if (face) faceToward(m, dx, dz, t);
}

export function startHit(m, from, t) {
  m.hitStart = t;
  if (!from) return;
  const dx = m.gx - from[0];
  const dz = m.gz - from[1];
  const n = Math.hypot(dx, dz) || 1;
  m.hitFrom = [dx / n, dz / n];
}

export function setDown(m, down, t) {
  if (down && !m.down) m.downStart = t;
  if (!down && m.down) m.upStart = t;
  m.down = down;
}

function heightAt(m, walk, t, walked, out, still) {
  const hop = m.figurine && walk && !still ? hopAt(t - walk.start, walk.ms) : 0;
  if (!m.flies) return hop;
  return flyAt({
    t,
    phase: m.phase,
    walked: walk ? walked : 1,
    out,
    hitPart: m.down ? Infinity : (t - m.hitStart) / HIT,
    down: m.down,
    dropPart: (t - m.downStart) / DROP,
    risePart: (t - m.upStart) / RISE,
    still,
  });
}

export function stepMotion(m, t, still = false) {
  const moving = walking(m, t);
  const walk = m.walk;
  const walked = walkStep(m, t);
  const out = lungeAt((t - m.lunge.start) / LUNGE);
  const shake = m.figurine && !m.down ? shakeAt((t - m.hitStart) / HIT) : 0;
  m.yaw = yawAt(m, t);
  const y = heightAt(m, walk, t, walked, out, still);
  return {
    gx: m.gx,
    gz: m.gz,
    x: m.gx + m.lunge.by[0] * out + Math.cos(m.yaw) * shake,
    z: m.gz + m.lunge.by[1] * out - Math.sin(m.yaw) * shake,
    y,
    bob: m.flies ? y - heightAt(m, walk, t, walked, out, true) : 0, // a flier's idle bob (its plate holds still)
    yaw: m.yaw,
    walking: moving,
    walked,
    out,
    walkLength: walk?.length || 0,
    walkMs: walk?.ms || 0,
  };
}
