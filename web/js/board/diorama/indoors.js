// The light inside a building, as plain data. Pure: no three.js, no DOM.
//
// Under a roof there is no sun: a room is a little darker than the street and warmer, lit by its own fires, lamps
// and candles. Each lamp lights only the building it stands in, so its light never shows through a wall.
//
//   LAMPS                                 how many lamps the shaders take at once
//   indoorBytes(plans, W, H) -> Uint8Array(W * H * 4)   per square: byte 0 255 under a roof (128 on a wall square:
//                                         the wall stands on the middle of its square, so the room's light ends
//                                         there), byte 1 the number of its building (1, 2, ...);
//                                         plans: [{building: {cells, shell}, recipe}]
//   numberOf(plans, id) -> the number of a building in indoorBytes, or 0
//   flameOf(model) -> {kind, colour, radius, strength, high} | null    the flame of a model of the bank, by its
//                                         name: a lit bonfire, a torch, a lantern, a candle
//   lampsFor(flames, open, t, still) -> [{x, y, z, radius, colour: [r, g, b], number, strength}]   the lamps of
//                                         the open buildings, the strongest first, LAMPS at most; flames near each
//                                         other are one lamp; t: ms, for the flicker (none when still)
//     flames: [{x, y, z, number, flame}] in squares; open: a Set of building numbers
//   daylightFor(ways, open, sun) -> lamps  the day falling in through the open doors of the open buildings: a pale
//                                         light a square inside each door, so a room is lighter by its door and
//                                         darker deep inside; ways: [{number, x, z, open: 0 to 1}]; sun: the
//                                         preset's sun {colour, strength} (none at night: a little of the sky)
//   exitLamps(exits, t, still) -> lamps    the cold light of the ways out, out of doors (number 0): one lamp on
//                                         each, breathing; exits: [{x, y, level?}] in squares, as the board names
//                                         them; level: 1 at rest, more while the pointer is on it (glows.js);
//                                         tone: "road" for a road off the map (pale daylight), "day" for
//                                         daylight down a shaft (a warm golden pool), "warm" / "cool" for a thing
//                                         under the pointer (glows.js thingLamp), else cold blue; high, reach:
//                                         its height and reach in squares, if not a way out's
//   glowLamps(glows, look, most) -> lamps  the light of glowing things (a crystal) on the rock and floor round
//                                         them, in their own colour (number 0): the `most` nearest the look
//                                         point [x, z]; glows: [{x, y, z, colour: "#rrggbb", size}] (set-melt.js
//                                         lampsOf)
//   outdoorFlames(flames, lit, t, still) -> lamps   the flames out of doors (number 0) as lamps, while the lamps
//                                         are lit (lit: the preset's lamps, 0 to 1)
//   brightest(lamps) -> lamps             the LAMPS strongest of a list
//   INDOOR_GLSL                           the shader part: the uniforms and lampLight(at, normal, number)

export const LAMPS = 24;
const DAY_IN = 0.55; // the day through an open door, at the full sun of a clear day
const FULL_SUN = 3.1; // the sun of the day preset (presets.js)
const NIGHT_IN = 0.08; // what comes in through an open door with no sun
const DAY_REACH = 3.5; // squares the day reaches into a room
const MERGE = 1.25; // flames nearer than this, in squares, light as one lamp (a candlestick of three candles)
const FLICKER = 0.12; // how much a flame's light wavers
const EXIT_TONE = [0.3, 0.6, 1.0]; // the cold blue of a way out
const ROAD_TONE = [0.9, 0.93, 0.95]; // the day at the end of a road off the map: a pale mist, not a warm spot
const DAY_TONE = [1.0, 0.84, 0.58]; // daylight fallen down a shaft into a cave: a warm golden pool
const WARM_TONE = [1.0, 0.72, 0.42]; // a thing under the pointer glows warmly from within
const COOL_TONE = [0.55, 0.72, 1.0]; // light leaking from behind a locked gate
const EXIT_STRENGTH = 0.8;
const EXIT_REACH = 3; // squares
const EXIT_HIGH = 0.3; // squares above the ground: in the fire round a hero's feet
const EXIT_BREATH = 2600; // ms, as marks.js EXIT_PULSE

const FLAMES = [
  {
    test: /bonfire_lit|fire-basket/i,
    kind: "fire",
    colour: 0xff8a3d,
    radius: 4.5,
    strength: 1.15,
    high: 0.45,
  },
  { test: /torch/i, kind: "torch", colour: 0xff9a4a, radius: 3.5, strength: 0.8, high: 0.9 },
  { test: /lantern/i, kind: "lantern", colour: 0xffb560, radius: 3, strength: 0.65, high: 0.6 },
  { test: /candle/i, kind: "candle", colour: 0xffc070, radius: 2.4, strength: 0.42, high: 0.95 },
];

export function flameOf(model) {
  const name = String(model || "")
    .split("/")
    .pop();
  const found = FLAMES.find((flame) => flame.test.test(name));
  if (!found) return null;
  const { kind, colour, radius, strength, high } = found;
  return { kind, colour, radius, strength, high };
}

const roofed = (plan) => !!plan.recipe?.roof && !!plan.recipe?.walls;

export function indoorBytes(plans, W, H) {
  const bytes = new Uint8Array(W * H * 4);
  plans.forEach((plan, i) => {
    if (!roofed(plan) || i >= 254) return;
    const wall = new Set((plan.building.shell || []).map(([x, y]) => `${x},${y}`));
    for (const [x, y] of plan.building.cells) {
      if (x < 0 || y < 0 || x >= W || y >= H) continue;
      bytes[(y * W + x) * 4] = wall.has(`${x},${y}`) ? 128 : 255;
      bytes[(y * W + x) * 4 + 1] = i + 1;
    }
  });
  return bytes;
}

export function numberOf(plans, id) {
  const i = plans.findIndex((plan) => plan.building.id === id);
  return i >= 0 && i < 254 && roofed(plans[i]) ? i + 1 : 0;
}

function rgb(hex) {
  return [((hex >> 16) & 255) / 255, ((hex >> 8) & 255) / 255, (hex & 255) / 255];
}

// Flames of one building near each other become one lamp: as bright as the strongest of them and a little more
// for each other one, as wide as the widest.
function gathered(flames) {
  const lamps = [];
  for (const one of flames) {
    const near = lamps.find(
      (lamp) => lamp.number === one.number && Math.hypot(lamp.x - one.x, lamp.z - one.z) < MERGE,
    );
    if (!near) {
      lamps.push({ ...one, count: 1, strength: one.flame.strength, radius: one.flame.radius });
      continue;
    }
    near.count += 1;
    near.strength = Math.max(near.strength, one.flame.strength) + one.flame.strength * 0.25;
    near.radius = Math.max(near.radius, one.flame.radius);
  }
  return lamps;
}

// A flame wavers: two slow waves of its own, from where it stands, so no two flames waver together.
function flicker(lamp, t, still) {
  if (still) return 1;
  const seed = lamp.x * 12.9898 + lamp.z * 78.233;
  const wave = Math.sin(t * 0.011 + seed) * 0.6 + Math.sin(t * 0.027 + seed * 1.7) * 0.4;
  return 1 + FLICKER * wave;
}

export function lampsFor(flames, open, t = 0, still = false) {
  const lit = flames.filter((one) => open.has(one.number));
  return gathered(lit)
    .sort((a, b) => b.strength - a.strength)
    .slice(0, LAMPS)
    .map((lamp) => {
      const k = lamp.strength * flicker(lamp, t, still);
      const [r, g, b] = rgb(lamp.flame.colour);
      return {
        x: lamp.x,
        y: lamp.y,
        z: lamp.z,
        radius: lamp.radius,
        colour: [r * k, g * k, b * k],
        number: lamp.number,
        strength: k,
      };
    });
}

export function daylightFor(ways, open, sun) {
  const strength = sun && sun.strength > 0.05 ? DAY_IN * Math.min(1, sun.strength / FULL_SUN) : NIGHT_IN;
  const [r, g, b] = rgb(sun?.colour ?? 0xffffff);
  return ways
    .filter((way) => open.has(way.number) && way.open > 0)
    .map((way) => {
      const k = strength * way.open;
      return {
        x: way.x,
        y: 0.9,
        z: way.z,
        radius: DAY_REACH,
        colour: [r * k, g * k, b * k],
        number: way.number,
        strength: k,
      };
    });
}

const TONES = { road: ROAD_TONE, day: DAY_TONE, warm: WARM_TONE, cool: COOL_TONE };

export function exitLamps(exits, t = 0, still = false) {
  return exits.map((exit, i) => {
    const breath = still ? 0 : Math.sin((t / EXIT_BREATH) * Math.PI * 2 - i);
    const level = exit.level ?? 1;
    const k = EXIT_STRENGTH * (0.85 + 0.15 * breath) * level;
    return {
      x: exit.x + 0.5,
      y: exit.high ?? EXIT_HIGH,
      z: exit.y + 0.5,
      radius: (exit.reach ?? EXIT_REACH) * (0.8 + 0.2 * level),
      colour: (TONES[exit.tone] || EXIT_TONE).map((c) => c * k * (exit.tone === "road" ? 0.6 : 1)),
      number: 0,
      strength: k,
    };
  });
}

const GLOW_STRENGTH = 0.95; // the cave round a glow is lit now (presets torch): a pool, not a burn
const GLOW_REACH = 2.1; // squares a glow of size 1 reaches on the ground beside it
const GLOW_MOST = 3.2; // squares the biggest glow reaches: a small source, never a wash over a room
const HIGH_GLOW = 1.2; // a glow higher than this stands on the rock
const GLOW_OVER = 0.12; // squares over a glow up on the rock: its core lies on the top right by it
export const GLOW_DROP = 0.45; // a glow's light falls this much as fast by height as across (INDOOR_GLSL): from a
// crystal up on the rock it pools on the floor at the rock's foot, not only on the rock's top
const GLOW_WRAP = 0.25; // a lamp's number a quarter off its building's: its light reaches round a face turned away
const OUT_FLAME = 1.35; // a flame out of doors, against its light in a room (no walls give its light back)

function hexRgb(colour) {
  return rgb(parseInt(String(colour).replace("#", ""), 16));
}

export function glowLamps(glows, [lx, lz], most) {
  const far = (glow) => Math.hypot(glow.x - lx, glow.z - lz);
  return [...glows]
    .sort((a, b) => far(a) - far(b))
    .slice(0, most)
    .map((glow) => {
      const high = glow.y > HIGH_GLOW; // up on the rock: its light lies on the top round it and falls over its edge
      const y = high ? glow.y + GLOW_OVER : glow.y;
      return {
        x: glow.x,
        y,
        z: glow.z,
        radius: Math.min(GLOW_MOST, GLOW_REACH * Math.max(0.6, glow.size || 1) * (high ? 0.85 : 1) + 0.5),
        colour: saturated(hexRgb(glow.colour)).map((c) => c * GLOW_STRENGTH),
        number: GLOW_WRAP, // a glow's light reaches round the rock beside it (INDOOR_GLSL)
        strength: GLOW_STRENGTH,
      };
    });
}

// A glow's colour, deeper: a pool of blue light and not a pale wash.
function saturated(rgb) {
  const top = Math.max(...rgb, 0.001);
  return rgb.map((c) => (c * c) / top);
}

// The flames out of doors (number 0: a torch in a cave, a lantern on a post) light the ground round them while the
// lamps are lit (`lit`: the preset's lamps, 0 by day to 1 in a cave or at night).
export function outdoorFlames(flames, lit, t = 0, still = false) {
  if (!(lit > 0)) return [];
  return flames
    .filter((one) => one.number === 0)
    .map((one) => {
      const k = one.flame.strength * OUT_FLAME * lit * flicker(one, t, still);
      const [r, g, b] = rgb(one.flame.colour);
      const lamp = { x: one.x, y: one.y, z: one.z, radius: one.flame.radius, number: 0, strength: k };
      return { ...lamp, colour: [r * k, g * k, b * k] };
    });
}

export function brightest(lamps) {
  return [...lamps].sort((a, b) => b.strength - a.strength).slice(0, LAMPS);
}

// The light of a building's lamps at a point of it. at: in squares (x, height, z); normal: the surface's, in the
// world; number: the building the point is in. A lamp lights only its own building, and a face turned from it a
// little only (the light of the room comes back off the walls).
export const INDOOR_GLSL = /* glsl */ `
uniform sampler2D indoor;
uniform vec3 indoorTint;
uniform vec3 indoorFill;
uniform vec3 figureFill;
uniform vec4 lampAt[${LAMPS}];
uniform vec4 lampTone[${LAMPS}];

vec3 lampLight(vec3 at, vec3 normal, float number) {
  vec3 sum = vec3(0.0);
  for (int i = 0; i < ${LAMPS}; i++) {
    float radius = lampAt[i].w;
    float off = abs(lampTone[i].a - number);
    if (radius <= 0.0 || off > 0.5) continue;
    float glow = step(0.2, off); // a glow (number + 0.25): a small bright source on the rock or the floor
    vec3 to = lampAt[i].xyz - at;
    float d = length(vec3(to.x, to.y * mix(1.0, ${GLOW_DROP.toFixed(2)}, glow), to.z));
    float near = clamp(1.0 - d / radius, 0.0, 1.0);
    float facing = 0.3 + 0.7 * max(dot(normal, normalize(to)), 0.0);
    facing = mix(facing, 0.55 + 0.45 * facing, glow); // a glow's light reaches round the rock, a little less
    float face = mix(1.0, facing, clamp(d, 0.0, 1.0)); // a light right by a thing reaches round it
    float core = exp(-d * d * mix(14.0, 40.0, glow) / (radius * radius)); // a tight bright core by the source
    sum += lampTone[i].rgb * near * near * (0.6 + mix(0.8, 2.2, glow) * core) * face * mix(1.0, 1.8, glow);
  }
  return sum;
}

// Light that adds up softly: many lamps or one close by never burn a surface to a flat colour.
vec3 lampSoft(vec3 light) {
  return light / (1.0 + 0.45 * light);
}
`;
