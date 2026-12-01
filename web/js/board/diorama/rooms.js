// The light in the rooms of a diorama each frame (ported from the old diorama/index.js lightRooms): the flames
// burning in the open buildings, the day falling in through their open doors, and the cold light of the ways out,
// the strongest LAMPS of them handed to the ground's room light (ground.js setRoom, indoors.js).
//
//   makeRooms(plans) -> {lamps(t, {flames, daylight, open, exits, preset, still, glows, look, doors}) -> [lamp]}
//     flames: set-pieces.js flames(); daylight: houses.js daylight(); open: Set of open building ids;
//     exits: [{x, y, level}] the ways out of the zone; glows: set-pieces.js glows() (crystals, lamp posts at
//     night); look: [x, z] the camera's look point: the glows nearest it light their surroundings; doors:
//     houses.js doorLights(), the light of the door under the pointer, in the room and on the street

import { doorLamps } from "./door-hover.js";
import {
  brightest,
  daylightFor,
  exitLamps,
  glowLamps,
  lampsFor,
  numberOf,
  outdoorFlames,
} from "./indoors.js";

const GLOWS = 16; // glowing things that light their surroundings at once

export function makeRooms(plans) {
  const numberById = new Map(plans.map((plan) => [plan.building.id, numberOf(plans, plan.building.id)]));
  let flamesFrom = null; // the flames list the numbered list was made from
  let numbered = [];

  // The building a square is in, by its number (0: out of doors).
  function numberAt(x, y) {
    const plan = plans.find((one) => one.building.has.has(`${x},${y}`));
    return plan ? numberById.get(plan.building.id) : 0;
  }

  // The flames are known once the set pieces stand; each list is numbered once.
  function flamesIn(flames) {
    if (flames !== flamesFrom) {
      flamesFrom = flames;
      numbered = flames.map((one) => ({ ...one, number: numberAt(one.cell[0], one.cell[1]) }));
    }
    return numbered;
  }

  function lamps(t, { flames, daylight, open, exits, preset, still, glows = [], look = [0, 0], doors = [] }) {
    const openNumbers = new Set([...open].map((id) => numberById.get(id)).filter(Boolean));
    const ways = daylight.map((way) => ({ ...way, number: numberById.get(way.id) }));
    const all = flamesIn(flames);
    const burning = lampsFor(all, openNumbers, t, still);
    const outside = outdoorFlames(all, preset.lamps, t, still);
    const outdoors = [...exitLamps(exits, t, still), ...glowLamps(glows, look, GLOWS), ...outside];
    outdoors.push(...doorLamps(doors, (id) => numberById.get(id))); // the door under the pointer, both sides
    return brightest([...burning, ...daylightFor(ways, openNumbers, preset.sun), ...outdoors]);
  }

  return { lamps };
}
