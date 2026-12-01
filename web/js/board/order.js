// The draw order of the board, one rule for every module (docs/SPEC.md section 8).
// The ground draws first and writes no depth. Scenery is opaque and writes depth. The x-ray twins of the figures
// draw next with depthFunc GreaterDepth, so they show only where scenery is nearer than the figure. Then the
// figures themselves (opaque), then flat marks and plates, then effects.
export const ORDER = {
  ground: 0,
  scenery: 1,
  xray: 2,
  figure: 3,
  marks: 4,
  vfx: 5,
};
