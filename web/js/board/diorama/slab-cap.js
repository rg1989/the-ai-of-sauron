// The cap of a wall run (slab-shape.js): its top, laid with the wall's painting flat at its true size (the painting
// repeats both ways). A hole that reaches the top of the run is a notch, and the cap stops at it: the sunk stub of a
// wall leaves its doorway open (house-walls.js), with no strip of wall lying over it. Pure.
//
//   capUv(spec) -> ([x, y, z]) -> [u, v]       spec: {period, paint?, tall}
//   capPieces(run, spans) -> [[s0, s1]]  the stretches of the run, from run.from to run.to, the cap covers;
//                                        spans: [[a, b]] of the notches along the run
//   notches(spec, holes) -> holes              the holes that reach the top

export const capUv =
  (spec) =>
  ([x, , z]) => [x / spec.period, z / (spec.paint || spec.tall)];

export const notches = (spec, holes) => holes.filter((hole) => hole.top >= spec.tall - 1e-6);

export function capPieces(run, spans) {
  const pieces = [];
  let s = run.from;
  for (const [a, b] of [...spans].sort((p, q) => p[0] - q[0])) {
    if (a > s + 1e-6) pieces.push([s, a]);
    s = Math.max(s, b);
  }
  if (run.to > s + 1e-6) pieces.push([s, run.to]);
  return pieces;
}
