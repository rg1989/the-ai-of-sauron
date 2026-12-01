// Which buildings of a diorama are open (roof up, the walls on the camera's side down), and which doors invite
// the party in. Pure.
//
// A building opens only while a hero stands in it. The camera never opens one, and a creature or a townsperson
// alone inside does not either: what is inside a building stays hidden until the party goes in (the owner asked for
// it, 2026-11-12).
//
//   openIds(buildings, cells) -> Set of building ids     cells: [[x, y]] where the heroes stand
//   entranceCue(building, door, openNow) -> "warm" | "cool" | null   how a door's way in shows from outside
//     door: {known, open, locked, hidden}: known is false until the board told its state
//   cueGlow(cue, {open, lamps, t, still}) -> 0 to 1   how strongly that cue glows now: brighter at dusk and at night
//     (lamps, 0 to 1, the preset's) and through an open door; a slow pulse at time t (ms), none when still
//   openSides(building) -> [{side, x, y, length}]   the open fronts of a building (a tent's front): runs of room
//     squares whose `side` gives onto the outside, with no wall between. A way in with no door to it, so it invites
//     as a door does; x, y: the first square of the run, which goes east (north, south) or south (west, east)
//   sinks(side, yaw, ahead) -> a wall whose outside faces `side` (north, south, east, west, or a step [x, z] out of
//     the building) stands between the camera and the room

const OUT = { north: [0, -1], south: [0, 1], west: [-1, 0], east: [1, 0] };
const FACING = 0.25; // a wall counts as facing the camera from this much of a full turn toward it
const NEAR = 0.5; // squares: a wall this far toward the camera from the middle of its building is on the camera's side
const key = (x, y) => `${x},${y}`;
const GLOW = { warm: 0.82, cool: 0.4 }; // in daylight; a locked door is dimmer
const NIGHT = 0.3; // how much more the lamps of the hour add at full night
const AJAR = 0.15; // how much more an open door lets out
const PULSE = 0.14; // the pulse goes this much up and down
const PULSE_MS = 2800; // one slow breath

export function openIds(buildings, cells) {
  const open = new Set();
  for (const building of buildings) {
    if (cells.some(([x, y]) => building.has.has(key(x, y)))) open.add(building.id);
  }
  return open;
}

// "warm": light spills out of the doorway, the party may walk in. "cool": a locked door, a way in but not yet.
// null: nothing to show: a solid block of walls has no room to go into, a hidden door is a secret, and the door
// of a building the party already stands in needs no invitation.
export function entranceCue(building, door, openNow) {
  if (!door?.known || door.hidden || openNow) return null;
  if (!building.rooms || building.rooms.size === 0) return null;
  if (door.locked && !door.open) return "cool";
  return "warm";
}

// ahead: how far the wall's middle is from the building's middle toward the camera, in squares. A wall on the
// camera's side sinks unless it faces away, so the steps of a round tower do not stand up like teeth.
export function sinks(side, yaw, ahead = 0) {
  const [x, z] = Array.isArray(side) ? side : OUT[side];
  const facing = x * Math.sin(yaw) + z * Math.cos(yaw);
  return facing > FACING || (facing > -FACING && ahead > NEAR);
}

// A run goes on while the next square along is a room square that also gives onto the outside on that side.
export function openSides(building) {
  const gives = (x, y, side) => {
    const [dx, dy] = OUT[side];
    return building.rooms.has(key(x, y)) && !building.has.has(key(x + dx, y + dy));
  };
  const runs = [];
  for (const side of Object.keys(OUT)) {
    const [ax, ay] = OUT[side][0] === 0 ? [1, 0] : [0, 1]; // the way a run goes along this side
    for (const [x, y] of building.room || []) {
      if (!gives(x, y, side) || gives(x - ax, y - ay, side)) continue; // not the first square of a run
      let length = 1;
      while (gives(x + ax * length, y + ay * length, side)) length++;
      runs.push({ side, x, y, length });
    }
  }
  return runs;
}

export function cueGlow(cue, { open = false, lamps = 0, t = 0, still = false } = {}) {
  if (!GLOW[cue]) return 0;
  const lit = GLOW[cue] + NIGHT * Math.max(0, Math.min(1, lamps)) + (open ? AJAR : 0);
  const pulse = still ? 0 : PULSE * Math.sin((t / PULSE_MS) * Math.PI * 2);
  return Math.max(0, Math.min(1, lit * (1 + pulse)));
}
