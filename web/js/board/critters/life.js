// How a critter lives (docs/decisions.md section 7): a rat scurries along the walls in darts with a stop between,
// a frog sits a long while and hops a little. Within 3 squares of a hero each one flees its own way: a rat runs
// for cover far off, a frog hops away. Its haunt stays where it was placed: once the heroes have gone it wanders
// back there (two screens that saw a flight a little apart meet again). Pure: positions in squares, times in seconds.
//
// The time is the wall clock (Date.now() / 1000) on every screen, and each critter's choices are seeded by its own
// salt and the number of its time slot, so two screens that show the same zone pick the same next spot at the same
// moment: they agree again at each slot even when one loaded later. Where it flees to is chosen from where it is
// and where the heroes are, which both screens see alike.
//
//   startLife(critter, now)                     its first state: resting where it was placed
//   stepLife(critter, ground, heroes, now)      flee or choose the next leg; heroes: [[x, z]] (squares), each
//                                               counted at the middle of its square (both screens agree on it)
//   poseAt(critter, now) -> {x, z, y, heading, moving}   y: how high a hop has it; heading: degrees, 0 = south
//   FLEE                                        squares from a hero that start a flight

import { seeded } from "../diorama/scatter.js";

export const FLEE = 3;
const TRIES = 10;

// Each way of moving: how long a slot lasts, how likely it moves in one, how far from home it goes, how fast.
const WAYS = {
  scurry: {
    slot: [3, 7],
    goes: 0.6,
    reach: 3,
    run: { speed: 1.8, stop: 0.5, pause: [0.2, 0.9] },
    flee: { reach: 6, speed: 4.5, stop: 0, pause: [0, 0] },
  },
  hop: {
    slot: [5, 11],
    goes: 0.4,
    reach: 1.6,
    run: { hop: 0.5, time: 0.34, gap: [0.12, 0.6], arc: 0.12 },
    flee: { reach: 3.5, hop: 0.9, time: 0.4, gap: [0.03, 0.1], arc: 0.22 },
  },
};

function wayOf(critter) {
  const way = WAYS[critter.moves];
  if (!way) throw new Error(`no critter moves "${critter.moves}" (${critter.kind})`);
  return way;
}

function mix(a, b) {
  return (Math.imul(a ^ (b * 2654435761), 1597334677) ^ (a >>> 15)) >>> 0;
}

function randomOf(critter, k) {
  const random = seeded(mix(critter.salt, k));
  random();
  return random;
}

const within = ([lo, hi], r) => lo + (hi - lo) * r;
const dist = ([x, z], [a, b]) => Math.hypot(a - x, b - z);
// A point kept this far inside its square, off the wall or the barrel beside it.
const INSET = 0.25;
const inset = (v) => Math.floor(v) + Math.min(1 - INSET, Math.max(INSET, v - Math.floor(v)));

function slotOf(critter, now) {
  const random = randomOf(critter, 0x51ab);
  const length = within(wayOf(critter).slot, random());
  return Math.floor(now / length + random());
}

export function startLife(critter, now) {
  critter.steps = [];
  critter.rest = { at: critter.at, heading: critter.heading };
  critter.slot = slotOf(critter, now);
  critter.fleeing = -Infinity;
}

// A move: {t0, t1, from, to, arc}. Darts with a stop between (scurry) or a row of hops (hop).
function legOf(critter, from, to, how, random, now) {
  const length = Math.hypot(to[0] - from[0], to[1] - from[1]);
  if (critter.moves === "hop") return hops(from, to, length, how, random, now);
  const cut = length > 1 && random() < how.stop ? 0.3 + random() * 0.4 : 1;
  const mid = [from[0] + (to[0] - from[0]) * cut, from[1] + (to[1] - from[1]) * cut];
  const t1 = now + (length * cut) / how.speed;
  const first = { t0: now, t1, from, to: mid, arc: 0 };
  if (cut === 1) return [first];
  const t2 = t1 + within(how.pause, random());
  return [first, { t0: t2, t1: t2 + (length * (1 - cut)) / how.speed, from: mid, to, arc: 0 }];
}

function hops(from, to, length, how, random, now) {
  const count = Math.max(1, Math.round(length / how.hop));
  const out = [];
  let t = now;
  for (let i = 0; i < count; i++) {
    const a = i / count;
    const b = (i + 1) / count;
    const at = (s) => [from[0] + (to[0] - from[0]) * s, from[1] + (to[1] - from[1]) * s];
    out.push({ t0: t, t1: t + how.time, from: at(a), to: at(b), arc: how.arc });
    t += how.time + within(how.gap, random());
  }
  return out;
}

function nearest(heroes, at) {
  return heroes.reduce((best, hero) => Math.min(best, dist(hero, at)), Infinity);
}

// A spot near `centre` it may rest on (or, `passing`, cross) and reach from `from` in a straight line, or null.
function spotNear(ground, from, centre, reach, random, passing = false) {
  const fits = passing ? ground.crosses : ground.rests;
  for (let i = 0; i < TRIES; i++) {
    const angle = random() * Math.PI * 2;
    const far = reach * Math.sqrt(random());
    const to = [inset(centre[0] + Math.sin(angle) * far), inset(centre[1] + Math.cos(angle) * far)];
    if (fits(Math.floor(to[0]), Math.floor(to[1])) && ground.clear(from, to)) return to;
  }
  return null;
}

// The squares of the critter and of the hero nearest it: what both screens see alike when it flees.
function fleeKey(heroes, from) {
  const near = heroes.reduce((a, b) => (dist(b, from) < dist(a, from) ? b : a));
  const cell = ([x, z]) => Math.floor(x) * 131 + Math.floor(z) * 7919;
  return mix(cell(from), cell(near) + 1);
}

// The best way out: of the spots it may reach (straight, or round one corner), the one farthest from every hero,
// if at least a square farther off than it is now (a small pond: as far as it can). A path of one or two points.
function escape(critter, ground, heroes, from, random) {
  const reach = wayOf(critter).flee.reach;
  let best = null;
  let score = nearest(heroes, from) + 1;
  const consider = (path) => {
    const away = nearest(heroes, path[path.length - 1]) + random() * 0.3;
    if (away > score) [best, score] = [path, away];
  };
  for (let i = 0; i < TRIES * 3; i++) {
    const to = spotNear(ground, from, from, reach, random);
    if (to) consider([to]);
  }
  for (let i = 0; i < TRIES; i++) {
    const corner = spotNear(ground, from, from, reach / 2, random, true);
    const to = corner && spotNear(ground, corner, corner, reach / 2, random);
    if (to) consider([corner, to]);
  }
  return best;
}

function setLeg(critter, moves) {
  const last = moves[moves.length - 1];
  critter.steps = moves;
  critter.rest = { at: last.to, heading: headingOf(last) };
}

function flee(critter, ground, heroes, at, now) {
  const random = randomOf(critter, fleeKey(heroes, at));
  const path = escape(critter, ground, heroes, at, random);
  if (!path) return false;
  const how = wayOf(critter).flee;
  const moves = [];
  let from = at;
  for (const to of path) {
    const start = moves.length ? moves[moves.length - 1].t1 : now;
    moves.push(...legOf(critter, from, to, how, random, start));
    from = to;
  }
  setLeg(critter, moves); // its haunt (home) stays: once the heroes go it wanders back, alike on every screen
  critter.fleeing = critter.steps[critter.steps.length - 1].t1;
  return true;
}

// The next leg near its haunt, or a rest; never a spot by a hero (it would only flee again).
function wander(critter, ground, heroes, at, now) {
  const way = wayOf(critter);
  const random = randomOf(critter, critter.slot);
  if (random() > way.goes) {
    critter.rest = { at, heading: critter.rest.heading + (random() - 0.5) * 120 };
    critter.steps = [];
    return;
  }
  const to = spotNear(ground, at, critter.home, way.reach, random);
  if (to && nearest(heroes, to) >= FLEE + 1) setLeg(critter, legOf(critter, at, to, way.run, random, now));
}

// A hero counts at the middle of its square: two screens draw a walking hero a little apart (each its own frame),
// but agree on its square, so they start the same flight the same way.
const middleOf = ([x, z]) => [Math.floor(x) + 0.5, Math.floor(z) + 0.5];

export function stepLife(critter, ground, drawn, now) {
  const heroes = drawn.map(middleOf);
  const pose = poseAt(critter, now);
  const at = [pose.x, pose.z];
  if (now >= critter.fleeing && nearest(heroes, at) < FLEE && flee(critter, ground, heroes, at, now)) return;
  const done = !critter.steps.length || now >= critter.steps[critter.steps.length - 1].t1;
  const slot = slotOf(critter, now);
  if (slot === critter.slot || !done) return;
  critter.slot = slot;
  wander(critter, ground, heroes, at, now);
}

function headingOf(move) {
  const dx = move.to[0] - move.from[0];
  const dz = move.to[1] - move.from[1];
  return dx === 0 && dz === 0 ? 0 : (Math.atan2(dx, dz) * 180) / Math.PI;
}

export function poseAt(critter, now) {
  const moves = critter.steps || [];
  const going = moves.find((m) => now >= m.t0 && now < m.t1);
  if (going) {
    const s = (now - going.t0) / (going.t1 - going.t0);
    const x = going.from[0] + (going.to[0] - going.from[0]) * s;
    const z = going.from[1] + (going.to[1] - going.from[1]) * s;
    return { x, z, y: going.arc * 4 * s * (1 - s), heading: headingOf(going), moving: true };
  }
  const before = moves.filter((m) => m.t1 <= now).pop();
  if (before && before !== moves[moves.length - 1]) {
    return { x: before.to[0], z: before.to[1], y: 0, heading: headingOf(before), moving: false };
  }
  const { at, heading } = critter.rest;
  return { x: at[0], z: at[1], y: 0, heading, moving: false };
}
