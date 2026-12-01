// The lighting of a diorama, as plain data. Pure: no three.js, no DOM.
//
//   PRESETS                              day, dusk, night, overcast, torch
//   presetFor({lighting, tint, mood})    -> the name of the preset a board wears
//                                           lighting: the map's "diorama.lighting": "sky" or a preset's name
//                                           tint: the story's hour (dm/game/delight.py): morning ... dusk
//                                           mood: the scene's mood (dm/story/vocab.py MOODS)
//   mixPresets(a, b, k)                  -> the preset k of the way from a to b (k: 0 to 1)
//   hasSun(preset), sunYaw(from)         -> the turn about the up axis that faces the sun
//
// A preset:
//   sun     colour, strength, and `from`: the unit vector toward the sun [east, up, south]. Strength 0: no sun.
//   sky     the fill light: its colour from above and from below, and its strength
//   shadow  how dark a cast shadow is on the ground (0 to 1)
//   ground  multiplies the ground painting; seen multiplies it again where the heroes see now
//   cutout  multiplies the cut-outs and the sprite figures (they are not lit); shade: one in a building's shadow
//   haze    the colour far away and past the edge of the map
//   lamps   how much the windows and the lamps glow (0 to 1)
//   indoor  multiplies the light under a roof, where no sun falls: a little darker and warmer than the street
//   indoorFill  the warm light of a room itself, on its lit models (its lamps are lit at night)
//   figureFill  the light a figure takes of its own out of a room: none by day, some in a cave or at night
//   post    the soft-focus pass: glow, glowFrom, vignette, blur

const UP = [0, 1, 0];

function unit(v) {
  const n = Math.hypot(v[0], v[1], v[2]) || 1;
  return [v[0] / n, v[1] / n, v[2] / n];
}

export const PRESETS = {
  day: {
    sun: { colour: 0xffe2b8, strength: 3.1, from: unit([-0.8, 0.62, 0.42]) },
    sky: { top: 0xbcd3f0, bottom: 0x7a6a4c, strength: 1.95 },
    shadow: 0.38,
    ground: [1, 1, 1],
    seen: [1, 1, 1],
    cutout: [1, 1, 1],
    shade: [0.6, 0.64, 0.78],
    haze: 0xcdd6de,
    lamps: 0,
    indoor: [1.1, 0.98, 0.8],
    indoorFill: [0.28, 0.22, 0.15],
    figureFill: [0, 0, 0],
    post: { glow: 0.4, glowFrom: 0.6, vignette: 0.42, blur: 3 },
  },
  dusk: {
    sun: { colour: 0xff9d5c, strength: 2.3, from: unit([-0.9, 0.3, 0.25]) },
    sky: { top: 0x8f7fc0, bottom: 0x6a4a52, strength: 1.5 },
    shadow: 0.42,
    ground: [1.0, 0.84, 0.78],
    seen: [1, 1, 1],
    cutout: [1.0, 0.86, 0.82],
    shade: [0.5, 0.46, 0.7],
    haze: 0xd9a58c,
    lamps: 0.7,
    indoor: [1.08, 0.94, 0.76],
    indoorFill: [0.3, 0.22, 0.15],
    figureFill: [0.06, 0.05, 0.05],
    post: { glow: 0.52, glowFrom: 0.55, vignette: 0.48, blur: 3 },
  },
  night: {
    sun: { colour: 0x9db4ff, strength: 0.9, from: unit([0.5, 0.7, 0.5]) },
    sky: { top: 0x33416b, bottom: 0x1a1c2c, strength: 0.9 },
    shadow: 0.3,
    ground: [0.42, 0.5, 0.78],
    seen: [1.15, 1.1, 1.0],
    cutout: [0.5, 0.58, 0.85],
    shade: [0.7, 0.72, 0.85],
    haze: 0x141b33,
    lamps: 1,
    indoor: [1.7, 1.25, 0.72],
    indoorFill: [0.32, 0.24, 0.15],
    figureFill: [0.2, 0.2, 0.26],
    post: { glow: 0.6, glowFrom: 0.45, vignette: 0.55, blur: 3 },
  },
  overcast: {
    sun: { colour: 0xffffff, strength: 0, from: UP },
    sky: { top: 0xd5dbe0, bottom: 0x8a8f8c, strength: 2.7 },
    shadow: 0.15,
    ground: [0.86, 0.9, 0.93],
    seen: [1, 1, 1],
    cutout: [0.88, 0.92, 0.95],
    shade: [0.9, 0.9, 0.92],
    haze: 0xc3c9cd,
    lamps: 0.15,
    indoor: [1.1, 0.98, 0.8],
    indoorFill: [0.25, 0.2, 0.14],
    figureFill: [0.04, 0.04, 0.05],
    post: { glow: 0.3, glowFrom: 0.68, vignette: 0.46, blur: 3 },
  },
  torch: {
    sun: { colour: 0xffffff, strength: 0, from: UP },
    sky: { top: 0xd6cbbd, bottom: 0x4a4038, strength: 1.9 },
    shadow: 0.2,
    ground: [0.88, 0.92, 0.96],
    // where the party sees: the floor on screen at about two thirds of Thimblewick's ground by day (the cave's
    // painting is darker than the town's, so it is shown near its full value), and a little cooler than the
    // painting so the warm lamps and the grade leave it in its own colours, not terracotta
    seen: [1.0, 1.0, 0.98],
    cutout: [0.86, 0.82, 0.76],
    shade: [0.8, 0.8, 0.85],
    haze: 0x0f0b09,
    lamps: 1,
    indoor: [1.0, 0.9, 0.75],
    indoorFill: [0.2, 0.15, 0.1],
    figureFill: [0.26, 0.25, 0.24],
    post: { glow: 0.5, glowFrom: 0.62, vignette: 0.5, blur: 3 },
  },
};

const GLOOMY = new Set(["dread", "eerie", "grim", "sad"]);
const EVENING = new Set(["golden", "dusk"]);

export function presetFor({ lighting, tint, mood } = {}) {
  if (lighting && lighting !== "sky" && PRESETS[lighting]) return lighting;
  if (EVENING.has(tint)) return "dusk";
  if (GLOOMY.has(mood)) return "overcast";
  return "day";
}

export function hasSun(preset) {
  return preset.sun.strength > 0.05;
}

export function sunYaw(from) {
  return Math.atan2(from[0], from[2]);
}

function mixNumber(a, b, k) {
  return a + (b - a) * k;
}

function mixHex(a, b, k) {
  let out = 0;
  for (const shift of [16, 8, 0]) {
    const from = (a >> shift) & 255;
    const to = (b >> shift) & 255;
    out |= Math.round(mixNumber(from, to, k)) << shift;
  }
  return out;
}

function mixList(a, b, k) {
  return a.map((value, i) => mixNumber(value, b[i], k));
}

export function mixPresets(a, b, k) {
  if (k <= 0) return a;
  if (k >= 1) return b;
  return {
    sun: {
      colour: mixHex(a.sun.colour, b.sun.colour, k),
      strength: mixNumber(a.sun.strength, b.sun.strength, k),
      from: unit(mixList(a.sun.from, b.sun.from, k)),
    },
    sky: {
      top: mixHex(a.sky.top, b.sky.top, k),
      bottom: mixHex(a.sky.bottom, b.sky.bottom, k),
      strength: mixNumber(a.sky.strength, b.sky.strength, k),
    },
    shadow: mixNumber(a.shadow, b.shadow, k),
    ground: mixList(a.ground, b.ground, k),
    seen: mixList(a.seen, b.seen, k),
    cutout: mixList(a.cutout, b.cutout, k),
    shade: mixList(a.shade, b.shade, k),
    haze: mixHex(a.haze, b.haze, k),
    lamps: mixNumber(a.lamps, b.lamps, k),
    indoor: mixList(a.indoor, b.indoor, k),
    indoorFill: mixList(a.indoorFill, b.indoorFill, k),
    figureFill: mixList(a.figureFill, b.figureFill, k),
    post: {
      glow: mixNumber(a.post.glow, b.post.glow, k),
      glowFrom: mixNumber(a.post.glowFrom, b.post.glowFrom, k),
      vignette: mixNumber(a.post.vignette, b.post.vignette, k),
      blur: mixNumber(a.post.blur, b.post.blur, k),
    },
  };
}
