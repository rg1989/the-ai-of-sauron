// The shafts of the ways out (diorama/index.js): a set placed over a zone's exit that says it has a shaft (the old
// well, the ladder up to it) gives that way out its shaft, in squares of the board (glows.js, way-lamp.js).
//
//   shaftsOf(exits, made, sets) -> [{cell, at, set, shaft: {down, at: [x, z], radius, deep, high, foot}}]

import { METRE } from "./set-files.js";

// The ways out a set with a shaft stands over (the old well over its exit, the ladder): the set's square is the
// exit's. The set says where its shaft is, in metres of the set: "shaft": {"at": [x, y, z], "radius", "deep" (in
// squares), "down" (a hole going down; else daylight from above), "foot": [x, y, z] (where that light falls)}.
export function shaftsOf(exits, made, sets) {
  const out = [];
  for (const cell of exits) {
    const entry = made.placed.find((one) => one.cell && one.cell[0] === cell[0] && one.cell[1] === cell[1]);
    const set = entry && sets.get(entry.set);
    if (set?.shaft) out.push({ cell, at: entry.at, set: entry.set, shaft: shaftOf(entry, set.shaft) });
  }
  return out;
}

function shaftOf(entry, shaft) {
  const k = METRE * (entry.scale || 1);
  const turn = ((entry.turn || 0) * Math.PI) / 180;
  const flat = ([x, , z]) => [
    entry.at[0] + (x * Math.cos(turn) + z * Math.sin(turn)) * k,
    entry.at[1] + (-x * Math.sin(turn) + z * Math.cos(turn)) * k,
  ];
  const at = shaft.at || [0, 0, 0];
  return {
    down: !!shaft.down,
    at: flat(at),
    radius: (shaft.radius || 0.5) * k,
    deep: shaft.deep || 3,
    high: (entry.up || 0) + at[1] * k,
    foot: shaft.foot ? flat(shaft.foot) : null,
  };
}
