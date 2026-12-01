// How a house moves each frame (ported from the old houses.js): an open building's roof rises and fades, its walls
// on the camera's side and the walls between its rooms sink to knee height (doors stay standing in their frames),
// a post sinks with the last of the walls it joins; doors swing to their state and shake when knocked; a door that
// invites the party in shows the light behind it (open.js, doorglow.js).
//
//   moveHouse(house, {dt, t, yaw, hot, night, still})
//     hot: "x,y" of the door under the pointer or ""; night: the hour's lamps, 0 to 1; still: reduced motion
//   shows(house, door) -> a door in a partition shows only while its room does

import { lightDoor, pointedCue, riseHot } from "./door-hover.js";
import { SUNK } from "./door-stub.js";
import { showCue, showPool } from "./doorglow.js";
import { squaresOf } from "./house-doors.js";
import { cutWall } from "./house-walls.js";
import { cueGlow, entranceCue, sinks } from "./open.js";

const STUB = SUNK; // the height of a sunk wall
const LIFT = 1.2; // squares an open building's roof rises while it fades
const LIFT_MS = 350;
const SINK_MS = 250;
const SWING_MS = 450;
const SWING = 1.75; // radians a door leaf opens
const KNOCK_MS = 320;

export const eased = (k) => k * k * (3 - 2 * k);

function toward(now, target, step) {
  return now < target ? Math.min(target, now + step) : Math.max(target, now - step);
}

export function shows(house, door) {
  return !door.inner || house.open || house.cut || !house.roof;
}

// An open building, or one a close camera takes away (cutaway.js), lifts its roof and sinks its walls.
const away = (house) => house.open || house.cut;

function liftRoof(house, dt) {
  const before = house.lift;
  house.lift = toward(house.lift, away(house) ? 1 : 0, dt / LIFT_MS);
  if (house.lift === before) return;
  const k = eased(house.lift);
  house.roof.position.y = LIFT * k;
  house.roof.visible = k < 1;
  for (const material of house.roofMaterials) {
    const fading = k > 0;
    if (material.transparent !== fading) {
      material.transparent = fading;
      material.needsUpdate = true;
    }
    material.opacity = 1 - k;
  }
}

// Whether a wall goes down now. A building taken away by a close camera stands between it and what it looks at:
// all its walls sink. A pier (a chimney breast), the wall line it stands in and the short runs inside it go down
// only together, when all that line faces the camera (house-walls.js).
function wantsDown(house, wall, yaw) {
  if (house.cut) return true;
  if (wall.pier?.length) return wall.pier.every((one) => facesCamera(house, one, yaw)); // the whole line or none
  return facesCamera(house, wall, yaw);
}

function facesCamera(house, wall, yaw) {
  const ahead = (wall.x - house.middle[0]) * Math.sin(yaw) + (wall.z - house.middle[1]) * Math.cos(yaw);
  return house.open && (wall.inner || sinks(wall.out, yaw, ahead));
}

const unseen = (door) => door.hidden && door.angle === 0; // a hidden door, shut: nothing of it shows

function sinkWall(house, wall, dt, yaw) {
  const down = wantsDown(house, wall, yaw) ? 1 : 0;
  wall.sunk = toward(wall.sunk, down, dt / SINK_MS);
  wall.body.scale.y = 1 - (1 - STUB / house.tall) * eased(wall.sunk);
  for (const door of wall.doors) door.low = wall.sunk >= 0.5; // a sunk wall leaves its doorway open, no door
  cutWall(wall, wall.doors.map(unseen)); // a hidden door's doorway is never cut: it would give it away
  if (wall.notched) {
    wall.notched.visible = wall.sunk >= 0.5; // and no strip of the wall over the door lies across it
    wall.mesh.visible = !wall.notched.visible;
  }
  for (const pane of wall.panes || []) pane.visible = wall.sunk < 0.5; // and no window squashed flat on its stub
}

// A post stands while one of the walls it joins stands, and sinks as the last of them does. A pier (a chimney
// breast) is part of its wall line: it sinks as soon as one of the runs going on out of it does.
function sinkPost(house, post) {
  const levels = post.walls.map((wall) => wall.sunk);
  const sunk = levels.length ? (post.pier ? Math.max(...levels) : Math.min(...levels)) : 0;
  post.mesh.scale.y = 1 - (1 - STUB / house.tall) * eased(sunk);
}

function swing(door, dt, t) {
  door.angle = toward(door.angle, door.target, dt / SWING_MS);
  const since = t - door.knockAt;
  const knocking = since >= 0 && since < KNOCK_MS;
  const shake = knocking ? 0.06 * Math.sin((since / KNOCK_MS) * Math.PI * 6) * (1 - since / KNOCK_MS) : 0;
  const shown = (!door.hidden || door.angle > 0) && !door.low; // no leaf stands alone on a sunk wall
  door.frame.visible = !door.low && !unseen(door);
  door.stub.visible = door.low && !unseen(door); // only the stub of its frame and its sill (door-stub.js)
  if (door.step) door.step.visible = !unseen(door); // no step leads up to a blank wall
  for (const leaf of door.leaves) {
    leaf.hinge.visible = shown;
    leaf.hinge.rotation.y = leaf.way * (SWING * eased(door.angle) + shake);
  }
}

// The light at a door that invites the party in: warm, cool for a locked door, none for the rest. The door under
// the pointer answers with its own light, stronger, and its lamps come up (door-hover.js): from inside too.
function glow(house, door, now) {
  const state = { known: door.known, open: door.target === 1, locked: door.locked, hidden: door.hidden };
  const invites = door.inner ? null : entranceCue(house.building, state, house.open);
  const on = squaresOf(door).some(([x, y]) => `${x},${y}` === now.hot);
  const pointed = !!now.hot && !door.hidden && shows(house, door) && on;
  const cue = invites || (pointed && door.known ? pointedCue(door) : null);
  const amount = cueGlow(cue, { open: door.angle > 0.5, lamps: now.night, t: now.t, still: now.still });
  showCue(door, cue, amount, pointed);
  riseHot(door, pointed ? cue : null, now.dt, now.still);
  lightDoor(door);
}

function glowFronts(house, now) {
  const cue = entranceCue(house.building, { known: true, open: true }, house.open);
  const amount = cueGlow(cue, { open: true, lamps: now.night, t: now.t, still: now.still });
  for (const front of house.fronts) showPool(front.pool, cue, amount);
}

export function moveHouse(house, now) {
  if (house.roof) liftRoof(house, now.dt);
  for (const wall of house.walls) sinkWall(house, wall, now.dt, now.yaw);
  for (const post of house.posts) sinkPost(house, post);
  for (const door of house.doors) {
    swing(door, now.dt, now.t);
    glow(house, door, now);
  }
  glowFronts(house, now);
}
