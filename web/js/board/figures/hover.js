// The hover light of a figure or a thing lying on the ground (the owner, 2026-11-14: everything a player can use
// or talk to shows it is interactable with a slight glow): light on the model itself, a lift in brightness that
// eases in and out, never a ring or a sprite drawn over it. Pure maths; figure.js, model-body.js and
// ground-items.js paint it.
//
//   easeGlow(now, target, dtMs) -> the glow (0 to 1) after dtMs, easing toward the target over about GLOW_MS
//   litColour(colour, glow, flash) -> {r, g, b}   a mesh's own colour, brighter by its glow (and the red flash)
//   litEmissive(glow, flash) -> [r, g, b]          a soft warm light of its own, plus the red flash

export const GLOW_MS = 140; // ms the glow takes to come up or go
export const LIFT = 0.42; // how much brighter its own colours are, fully lit
export const WARM = [0.075, 0.06, 0.04]; // its own soft warm light, fully lit

export function easeGlow(now, target, dtMs) {
  const part = Math.min(1, Math.max(0, dtMs) / GLOW_MS);
  const next = now + (target - now) * part;
  return Math.abs(next - target) < 0.004 ? target : next;
}

export function litColour(colour, glow = 0, flash = 0) {
  const k = 1 + LIFT * glow;
  return { r: colour.r * k, g: (1 - 0.65 * flash) * colour.g * k, b: (1 - 0.7 * flash) * colour.b * k };
}

export function litEmissive(glow = 0, flash = 0) {
  return [0.25 * flash + WARM[0] * glow, 0.02 * flash + WARM[1] * glow, WARM[2] * glow];
}
