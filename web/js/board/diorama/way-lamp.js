// The lamp of a way out on the ground (diorama/index.js, rooms.js): a road off the map is a soft daylight mist a
// square past the map's edge, where the road runs on into the trees; over a shaft going down (the old well) the lamp
// is in the shaft's mouth and softer (its light is in the shaft: the cobbles round it only catch a little of it);
// daylight down a shaft going up (the ladder) lies in a warm golden pool at its foot.
//
//   wayLamp([x, y], {shafts, zone}, level) -> {x, y, level, tone?, reach?, high?}   (indoors.js exitLamps)

const SHAFT_REST = 0.15; // the well's light on the cobbles at rest
const SHAFT_HOT = 2.6; // and under the pointer
const SHAFT_REACH = 3.2; // squares
const HOT = 3.5; // the level of a way out under the pointer (glows.js)
const DAY_REST = 0.45; // the ladder's daylight on the floor at rest: a soft pool
const DAY_HOT = 1.6; // and under the pointer
const DAY_REACH = 2.2; // squares

export function wayLamp([x, y], { shafts, zone }, level) {
  const shaft = shafts.find(({ cell }) => cell[0] === x && cell[1] === y)?.shaft;
  if (!shaft) {
    // a road off the map: a soft daylight mist a square past the edge, where the road runs on into the trees
    const out = (v, n) => (v <= 0 ? -1 : v >= n - 1 ? 1 : 0);
    const [ox, oy] = [out(x, zone.width), out(y, zone.height)];
    return { x: x + ox, y: y + oy, level: Math.sqrt(level), tone: "road", reach: 4, high: 0.8 };
  }
  if (!shaft.down && shaft.foot) {
    // daylight down a shaft lies in a soft warm pool at its foot, much stronger under the pointer (the way out)
    const [fx, fz] = shaft.foot;
    const hot = Math.min(1, Math.max(0, (level - 1) / (HOT - 1)));
    return {
      x: fx - 0.5,
      y: fz - 0.5,
      level: DAY_REST + (DAY_HOT - DAY_REST) * hot,
      tone: "day",
      reach: DAY_REACH,
    };
  }
  // the cobbles catch a little at rest; under the pointer the light wells up out of the shaft and spills round it
  const [fx, fz] = shaft.at;
  const hot = Math.min(1, Math.max(0, (level - 1) / (HOT - 1)));
  return { x: fx - 0.5, y: fz - 0.5, level: SHAFT_REST + (SHAFT_HOT - SHAFT_REST) * hot, reach: SHAFT_REACH };
}
