// The light a zone wears: a preset (presets.js) by its name, as always, or a zone's own values over a preset. Pure:
// no three.js, no DOM.
//
//   "lighting": "dusk"
//   "lighting": {"preset": "dusk", "sky": {"top": "#5c6676"}, "sun": {"strength": 1.4, "from": [-3, 1, 1]},
//                "haze": "#2a2e36", "ground": [0.7, 0.72, 0.78], "post": {"vignette": 0.6}}
//
// The fields are a preset's own (presets.js says what each is): sun {colour, strength, from}, sky {top, bottom,
// strength} and post {glow, glowFrom, vignette, blur} replace the preset's field by field; every other field whole.
// A colour is "#rrggbb"; `from` is made a unit. With no "preset", the zone's hour picks it (presetFor). The content
// check (game/content/check_lighting.py) holds the same fields.
//
//   FIELDS                                 "preset" and the fields of a preset
//   lightingOf({lighting, tint, mood}) -> preset   the very preset object for a name (nothing copied), else a new one

import { PRESETS, presetFor } from "./presets.js";

export const FIELDS = ["preset", ...Object.keys(PRESETS.day)];
const PARTS = ["sun", "sky", "post"]; // replaced field by field
const COLOURS = { sun: ["colour"], sky: ["top", "bottom"] };

const hexOf = (value) => (typeof value === "string" ? parseInt(value.replace("#", ""), 16) : value);

function unit(v) {
  const n = Math.hypot(v[0], v[1], v[2]) || 1;
  return [v[0] / n, v[1] / n, v[2] / n];
}

// One part (sun, sky, post) of the preset with the zone's own values over it.
function partOf(name, base, own) {
  const out = { ...base, ...own };
  for (const key of COLOURS[name] || []) out[key] = hexOf(out[key]);
  if (name === "sun") out.from = unit(out.from);
  return out;
}

export function lightingOf({ lighting, tint, mood } = {}) {
  if (!lighting || typeof lighting !== "object") return PRESETS[presetFor({ lighting, tint, mood })];
  const base = PRESETS[presetFor({ lighting: lighting.preset, tint, mood })];
  const out = { ...base };
  for (const key of FIELDS) {
    if (key === "preset" || lighting[key] === undefined) continue;
    if (PARTS.includes(key)) out[key] = partOf(key, base[key], lighting[key]);
    else out[key] = key === "haze" ? hexOf(lighting[key]) : lighting[key];
  }
  return out;
}
