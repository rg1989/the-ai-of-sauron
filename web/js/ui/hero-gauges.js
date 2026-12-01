// The round hero card's gauges (owner, 2026-11-22): round the portrait an outer ring of health and an inner ring of
// the squares left to walk, both open at the bottom, where the name and the numbers sit. SVG circles with a path of
// length 100: a ring's dash is its share of the open SWEEP, turned so the gap is at the bottom.
//
//   SWEEP                       how much of the circle a ring covers (100: all of it)
//   dashOf(share) -> "a 100"    the dash of a ring at that share (0 to 1)
//   makeGauges() -> {node, paint({health, moves})}   health: 0 to 1; moves: 0 to 1, or null (no fight: the ring dims)

const SVG = "http://www.w3.org/2000/svg";
export const SWEEP = 70; // of 100: the gap at the bottom is the rest
const TURN = 90 + (360 * (100 - SWEEP)) / 200; // the start: the gap's left end, clockwise from 3 o'clock
const RINGS = { health: 46, moves: 40.5 }; // radii in the card's 100 x 100 box

export function dashOf(share) {
  const part = Math.max(0, Math.min(1, Number(share) || 0));
  return `${Math.round(part * SWEEP * 100) / 100} 100`;
}

function circle(className, r) {
  const node = document.createElementNS(SVG, "circle");
  for (const [name, value] of Object.entries({
    cx: 50,
    cy: 50,
    r,
    pathLength: 100,
    transform: `rotate(${TURN} 50 50)`,
  }))
    node.setAttribute(name, String(value));
  node.setAttribute("class", className);
  return node;
}

export function makeGauges() {
  const node = document.createElementNS(SVG, "svg");
  node.setAttribute("viewBox", "0 0 100 100");
  node.setAttribute("class", "gauges");
  node.setAttribute("aria-hidden", "true");
  const fills = {};
  for (const [name, r] of Object.entries(RINGS)) {
    const track = circle(`track ${name}`, r);
    track.setAttribute("stroke-dasharray", dashOf(1));
    fills[name] = circle(`fill ${name}`, r);
    node.append(track, fills[name]);
  }
  return {
    node,
    paint({ health, moves }) {
      fills.health.setAttribute("stroke-dasharray", dashOf(health));
      fills.health.classList.toggle("low", health <= 0.3);
      fills.health.classList.toggle("mid", health > 0.3 && health <= 0.6);
      fills.moves.setAttribute("stroke-dasharray", dashOf(moves ?? 0));
      node.classList.toggle("no-moves", moves === null || moves === undefined);
    },
  };
}
