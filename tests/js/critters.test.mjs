import assert from "node:assert/strict";
import test from "node:test";

import { groundOf } from "../../web/js/board/critters/ground.js";
import { FLEE, poseAt, startLife, stepLife } from "../../web/js/board/critters/life.js";
import { placeCritters, seedOf } from "../../web/js/board/critters/place.js";

// A yard: grass round a walled house (its box), a barrel, a pond in the corner, one square a set piece blocks.
const ROWS = [
  "..............",
  ".#####........",
  ".#___#....o...",
  ".#___#........",
  ".##+##........",
  "..............",
  "..........~~WW",
  "..........~~WW",
];
const ZONE = {
  id: "yard",
  width: 14,
  height: 8,
  rows: ROWS,
  legend: {
    ".": "grass",
    "#": "wall",
    "_": "floor-wood",
    "+": "door",
    "o": "barrel",
    "~": "water-shallow",
    "W": "water-deep",
  },
  diorama: { buildings: [{ id: "house", box: [1, 1, 5, 4] }] },
  critters: { rat: 5, frog: 3 },
};
const CATALOG = {
  rat: { moves: "scurry", on: ["grass", "floor-wood"], near: ["wall", "barrel"] },
  frog: { moves: "hop", on: ["grass", "water-shallow"], near: ["water-shallow", "water-deep"] },
};
const BLOCKED = [[7, 0]];
const SEED = seedOf("g-20261118-0900/yard");

const cellOf = ([x, z]) => [Math.floor(x), Math.floor(z)];
const inHouse = ([x, y]) => x >= 1 && y >= 1 && x < 6 && y < 5;

test("the same seed places the same critters; another seed places others", () => {
  const a = placeCritters(ZONE, CATALOG, SEED, BLOCKED);
  const b = placeCritters(ZONE, CATALOG, SEED, BLOCKED);
  const c = placeCritters(ZONE, CATALOG, seedOf("g-20261118-0901/yard"), BLOCKED);
  assert.deepEqual(a, b);
  assert.equal(a.length, 8);
  assert.notDeepEqual(
    a.map((critter) => critter.at),
    c.map((critter) => critter.at),
  );
});

test("critters start only on their own ground, never in a building or on a blocked square", () => {
  for (let game = 0; game < 40; game++) {
    for (const critter of placeCritters(ZONE, CATALOG, seedOf(`g-${game}/yard`), BLOCKED)) {
      const [x, y] = cellOf(critter.at);
      const tile = ZONE.legend[ROWS[y][x]];
      assert.ok(CATALOG[critter.kind].on.includes(tile), `${critter.id} on ${tile}`);
      assert.ok(!inHouse([x, y]), `${critter.id} in the house at ${x},${y}`);
      assert.notDeepEqual([x, y], [7, 0]);
      assert.ok(groundOf(ZONE, CATALOG[critter.kind], BLOCKED).rests(x, y));
    }
  }
});

test("a rat rests by a wall or a barrel, a frog by the water", () => {
  const ground = groundOf(ZONE, CATALOG.frog);
  assert.ok(ground.rests(9, 6));
  assert.ok(!ground.rests(2, 7));
  assert.ok(groundOf(ZONE, CATALOG.rat).rests(10, 3));
  assert.ok(!groundOf(ZONE, CATALOG.rat).rests(8, 6));
});

test("a kind the catalogue lacks is an error, never a stand-in", () => {
  assert.throws(() => placeCritters({ ...ZONE, critters: { crow: 2 } }, CATALOG, SEED), /crow/);
});

// Runs a critter for `seconds` with these heroes; every tenth of a second, `look(pose, now)`.
function live(critter, heroes, seconds, look) {
  const ground = groundOf(ZONE, CATALOG[critter.kind], BLOCKED);
  const start = 1_800_000_000;
  startLife(critter, start);
  for (let now = start; now < start + seconds; now += 0.1) {
    stepLife(critter, ground, heroes, now);
    look(poseAt(critter, now), now);
  }
  return ground;
}

test("wandering keeps a critter on squares it may cross, and it rests only where it may rest", () => {
  for (const critter of placeCritters(ZONE, CATALOG, SEED, BLOCKED)) {
    let moved = false;
    const ground = groundOf(ZONE, CATALOG[critter.kind], BLOCKED);
    live(critter, [], 120, (pose) => {
      const [x, y] = cellOf([pose.x, pose.z]);
      assert.ok(ground.crosses(x, y), `${critter.id} crossed ${x},${y}`);
      if (pose.moving) moved = true;
    });
    const [x, y] = cellOf(critter.rest.at);
    assert.ok(ground.rests(x, y), `${critter.id} rests at ${x},${y}`);
    assert.ok(moved, `${critter.id} never moved in two minutes`);
  }
});

test("a frog hops: off the ground in a hop, on it between hops", () => {
  const frog = placeCritters(ZONE, CATALOG, SEED, BLOCKED).find((c) => c.kind === "frog");
  let high = 0;
  live(frog, [], 120, (pose) => (high = Math.max(high, pose.y)));
  assert.ok(high > 0.05);
});

test("a critter flees from a hero within 3 squares, and not from one farther off", () => {
  for (const critter of placeCritters(ZONE, CATALOG, SEED, BLOCKED)) {
    const at = critter.at;
    const near = [at[0] + 1.5, at[1]];
    const ground = groundOf(ZONE, CATALOG[critter.kind], BLOCKED);
    startLife(critter, 1000);
    stepLife(critter, ground, [near], 1000);
    const end = critter.rest.at;
    const middle = [Math.floor(near[0]) + 0.5, Math.floor(near[1]) + 0.5]; // a hero counts at its square's middle
    const away = Math.hypot(end[0] - middle[0], end[1] - middle[1]);
    const before = Math.hypot(at[0] - middle[0], at[1] - middle[1]);
    assert.ok(away >= before + 1, `${critter.id} did not get away`); // a square farther off at least
    if (critter.kind === "rat") assert.ok(away > FLEE - 0.5, `${critter.id} stayed close`);
    for (const step of critter.steps)
      assert.ok(ground.clear(step.from, step.to), `${critter.id} fled through a wall`);
    assert.ok(poseAt(critter, 1000.05).moving);

    const calm = { ...critter, at, rest: undefined };
    startLife(calm, 1000);
    stepLife(calm, ground, [[at[0] + 5, at[1]]], 1000);
    assert.deepEqual(calm.rest.at, at);
    assert.equal(calm.steps.length, 0);
  }
});

test("two screens choose the same flight and the same next spot", () => {
  const one = placeCritters(ZONE, CATALOG, SEED, BLOCKED)[0];
  const two = placeCritters(ZONE, CATALOG, SEED, BLOCKED)[0];
  const hero = [one.at[0] + 1, one.at[1] + 1];
  const ground = groundOf(ZONE, CATALOG[one.kind], BLOCKED);
  startLife(one, 500);
  startLife(two, 500.4); // the second screen is a little late
  stepLife(one, ground, [hero], 500.1);
  stepLife(two, ground, [hero], 500.5);
  assert.deepEqual(one.rest.at, two.rest.at);
});

// Seen live (decisions round 1): a hero walked at a rat; one screen drew him a fraction of a square further on its
// frame than the other, so the rat fled east on one screen and north on the other, and never met itself again.
test("two screens that draw a walking hero at different points of the same square choose the same flight", () => {
  for (const index of [0, 1, 2, 3]) {
    const one = placeCritters(ZONE, CATALOG, SEED, BLOCKED)[index];
    const two = placeCritters(ZONE, CATALOG, SEED, BLOCKED)[index];
    const ground = groundOf(ZONE, CATALOG[one.kind], BLOCKED);
    const square = [Math.floor(one.at[0]) + 2, Math.floor(one.at[1])];
    startLife(one, 700);
    startLife(two, 700);
    stepLife(one, ground, [[square[0] + 0.15, square[1] + 0.3]], 700.1);
    stepLife(two, ground, [[square[0] + 0.85, square[1] + 0.7]], 700.3);
    assert.deepEqual(one.rest.at, two.rest.at, `${one.id} fled two ways`);
  }
});

// Seen live: two screens play a hero's walk a moment apart, so a rat that fled from it twice rested 1.3 squares
// apart on the two screens. Once the hero has gone it goes back to its own haunt, the same way on both screens,
// and it never wanders back to a hero who stands there.
test("after a flight two screens that differed meet again once the heroes have gone", () => {
  for (const index of [0, 3, 7]) {
    const one = placeCritters(ZONE, CATALOG, SEED, BLOCKED)[index];
    const two = placeCritters(ZONE, CATALOG, SEED, BLOCKED)[index];
    const ground = groundOf(ZONE, CATALOG[one.kind], BLOCKED);
    const home = one.at;
    const start = 1_800_000_000;
    const walk = (t) => [home[0] + 2.6 - Math.min(2, Math.max(0, t)), home[1] + 0.5]; // the hero comes up beside it
    startLife(one, start);
    startLife(two, start);
    for (let t = 0; t < 60; t += 0.1) {
      const there = t < 8 ? 1 : 0;
      stepLife(one, ground, [walk(t)].slice(0, there), start + t);
      stepLife(two, ground, [walk(t - 0.6)].slice(0, there), start + t); // its walk plays 0.6 s later
      if (there && t > 3) {
        const pose = poseAt(one, start + t);
        const middle = [Math.floor(walk(t)[0]) + 0.5, Math.floor(walk(t)[1]) + 0.5];
        assert.ok(
          pose.moving || Math.hypot(pose.x - middle[0], pose.z - middle[1]) >= 2.4,
          `${one.id} came back`,
        );
      }
    }
    const a = poseAt(one, start + 60);
    const b = poseAt(two, start + 60);
    assert.ok(Math.hypot(a.x - b.x, a.z - b.z) < 0.01, `${one.id} rests in two places`);
  }
});
