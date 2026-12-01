// The light of a door under the pointer, so its glow is plainly on the door from every side. Pure: no three.js.
//
// On the door itself (lightDoor): the face of its leaf looking into the room, its frame and the edges of its leaves,
// and over a sunk wall the stub of its frame and its sill take its light, on their own materials (door-wood.js), so
// it shows from inside straight on, edge-on and over the sunk wall. The face looking out keeps its look: from outside
// the cracks and the spill show the light (doorglow.js).
// On the floor by it, as lamps in the scene (indoors.js): while the room shows (its building open, taken away by a
// close camera, or the door standing open), a small lamp in the doorway's mouth lights the floor at the door's foot.
// While the door's wall is sunk a second one stands a step out on the ground, the threshold lit on both sides; not
// for a locked door, whose cool light stays on the door (a cool lamp on the grass reads as a pale wash). A lamp
// lights only its own building, or only the street (number 0), so the light never shows through a wall onto
// something else. Lamps and materials change only uniforms: nothing is compiled on a hover.
//
//   hoverLights(house, door) -> [{id, x, z, inside, level, tone}]   the door's lamps now, in world squares; level
//     0 to 1 (door.hot: how far the pointer's light has come up); tone "warm" | "cool" (door.cue)
//   doorLamps(lights, numberOf) -> lamps   in the lamp shape of indoors.js; numberOf(id) -> the building's number
//     in the ground's room map (rooms.js); a lamp of a room with no number is left out (it would light the street)
//   pointedCue(door) -> "warm" | "cool"   the tone of a door under the pointer, from inside too: cool while locked,
//     as its label says
//   lightDoor(door)   door.lit {room, wood, sill, gain} take the door's light now (door.hot, door.cue)
//   riseHot(door, cue, dt, still)   one frame of the pointer's light: door.hot comes up toward 1 over RAMP_MS while
//     cue (the door is under the pointer and lit), and goes down when not; door.cue keeps its tone meanwhile

import { exitLamps } from "./indoors.js";

const STEP_IN = 0.3; // squares from the middle of the doorway into the room: in the doorway's mouth
const STEP_OUT = 0.55; // and out onto the street
const LEVEL = { room: 4.4, street: 0.8 }; // the street has the spill already (doorglow.js); the room's floor takes light by
// multiplying its painting (ground.js), so it needs more to show as plainly
const HIGH = { room: 0.32, street: 0.18 }; // squares over the floor: just over the sunk stub, and on the step
const REACH = 1.5; // squares: the floor at the door's foot, not a wash over the room
const COOL_DIM = 0.45; // a locked door's light is cool and dimmer (as open.js GLOW): never a pale wash on the floor
const RAMP_MS = 220; // as glows.js
// The light on the door's own parts at its full (emissive: added to what the scene's light gives them). The room
// face and the sill carry it on their paintings, which are about half bright, so they take more.
const ON_DOOR = {
  warm: { room: [0.8, 0.47, 0.2], wood: [0.2, 0.095, 0.028], sill: [1.5, 0.88, 0.36] },
  cool: { room: [0.45, 0.62, 1.0], wood: [0.012, 0.022, 0.045], sill: [0.4, 0.58, 1.0] },
};

export const pointedCue = (door) => (door.locked ? "cool" : "warm");

export function riseHot(door, cue, dt, still = false) {
  const step = still ? 1 : Math.max(0, dt) / RAMP_MS;
  door.hot = cue ? Math.min(1, door.hot + step) : Math.max(0, door.hot - step);
  if (cue) door.cue = cue;
  if (door.hot === 0) door.cue = null;
}

export function lightDoor(door) {
  const tone = ON_DOOR[door.cue];
  for (const part of ["room", "wood", "sill"]) {
    const [r, g, b] = tone ? tone[part] : [0, 0, 0];
    const k = tone ? door.hot * (part === "room" ? door.lit.gain : 1) : 0; // a dark leaf takes more (door-wood.js)
    door.lit[part].emissive.setRGB(r * k, g * k, b * k);
  }
}

export function hoverLights(house, door) {
  if (!(door.hot > 0) || !door.cue || door.hidden || !door.out) return [];
  const [x, z] = door.middle;
  const [ox, oz] = door.out;
  const shared = { id: house.id, level: door.hot, tone: door.cue };
  const lights = [];
  if (house.open || house.cut || door.angle > 0)
    lights.push({ ...shared, x: x - ox * STEP_IN, z: z - oz * STEP_IN, inside: true });
  if (door.low && door.cue === "warm")
    lights.push({ ...shared, x: x + ox * STEP_OUT, z: z + oz * STEP_OUT, inside: false });
  return lights;
}

export function doorLamps(lights, numberOf) {
  const placed = lights
    .map((one) => ({ ...one, number: one.inside ? numberOf(one.id) || 0 : 0 }))
    .filter((one) => !one.inside || one.number > 0);
  const asExits = placed.map((one) => ({
    x: one.x - 0.5, // exitLamps lights the middle of a square: these stand where they are
    y: one.z - 0.5,
    level: (one.inside ? LEVEL.room : LEVEL.street) * one.level * (one.tone === "cool" ? COOL_DIM : 1),
    tone: one.tone,
    high: one.inside ? HIGH.room : HIGH.street,
    reach: REACH,
  }));
  const lamps = exitLamps(asExits, 0, true); // no breath
  return lamps.map((lamp, i) => ({ ...lamp, radius: REACH, number: placed[i].number })); // its reach, at any level
}
