// The vision cone as one smooth shape on the ground (docs/sight-and-sneak.md section 5; the owner, 2026-11-17: "it
// should be visibly a cone ... as close as possible to [the squares]"): rays from the figure's middle every few
// degrees across its cone, each ending where the server's squares end along it (or at its sight), so a wall cuts
// the cone the way the squares say. The page reads the given squares only; it computes no rule.
import { test } from "node:test";
import assert from "node:assert/strict";
import { bearingOf, rayEnd, visionShapes } from "../../web/js/board/watch-cone.js";

const CENTRE = [5.5, 5.5]; // the middle of square [5, 5]
const dist = ([x, y]) => Math.hypot(x - CENTRE[0], y - CENTRE[1]);

// Every square whose middle lies within `r` of [5, 5], in front (`keep`), as the server lists them.
function disc(r, keep = () => true) {
  const cells = [];
  for (let y = 0; y <= 12; y += 1) {
    for (let x = 0; x <= 12; x += 1) {
      const d = Math.hypot(x - 5, y - 5);
      if (d > 0 && d <= r && keep(x, y)) cells.push([x, y]);
    }
  }
  return cells;
}

const south = (x, y) => y >= 5; // a half disc toward the south (facing 180)

test("bearings: 0 is north (up the board, -y), 90 east, 180 south", () => {
  assert.equal(bearingOf([0, 0], [0, -1]), 0);
  assert.equal(bearingOf([0, 0], [1, 0]), 90);
  assert.equal(bearingOf([0, 0], [0, 1]), 180);
  assert.equal(bearingOf([0, 0], [-1, 0]), 270);
});

test("a ray over open squares runs to its reach", () => {
  const has = new Set(disc(6).map((c) => c.join(",")));
  const end = rayEnd(CENTRE, 180, 6, has);
  assert.ok(Math.abs(dist(end) - 6) < 0.01);
  assert.ok(Math.abs(end[0] - 5.5) < 1e-9 && end[1] > 5.5, "south is +y");
});

test("a ray blocked after 2 squares stops near 2", () => {
  const has = new Set(["5,4", "5,3"]); // north of [5, 5]: two squares, then nothing
  const d = dist(rayEnd(CENTRE, 0, 6, has));
  assert.ok(d >= 2 && d <= 2.6, `stopped at ${d}`);
});

test("a thing in the way that the figure sees past does not cut the ray", () => {
  const has = new Set(["5,6", "5,8", "5,9"]); // [5, 7] missing (a barrel), squares behind it seen
  assert.ok(dist(rayEnd(CENTRE, 180, 4, has)) > 3.4);
});

test("a clear 180-degree cone is a half disc of radius `sight`", () => {
  const watch = { facing: 180, cone: 180, sight: 6, sees: disc(6, south), sneak: [] };
  const { cone } = visionShapes(watch, CENTRE);
  assert.deepEqual(cone[0], CENTRE, "the apex is the figure's middle");
  const ends = cone.slice(1);
  assert.ok(ends.length >= 80, "a ray every 2 degrees or so");
  for (const point of ends) {
    assert.ok(Math.abs(dist(point) - 6) < 0.05, `${point} lies on the arc`);
    assert.ok(point[1] >= 5.5 - 1e-9, `${point} is south of the middle`);
  }
  assert.ok(
    Math.abs(ends[0][0] - 11.5) < 0.05 || Math.abs(ends[0][0] + 0.5) < 0.05,
    "it opens to east and west",
  );
});

test("a wall cuts the cone where the squares end", () => {
  const sees = disc(6, (x, y) => y >= 5 && !(x >= 4 && x <= 6 && y >= 8)); // a wall from row 8 on, straight south
  const { cone } = visionShapes({ facing: 180, cone: 90, sight: 6, sees, sneak: [] }, CENTRE);
  const straight = cone.slice(1).reduce((a, b) => (Math.abs(b[0] - 5.5) < Math.abs(a[0] - 5.5) ? b : a));
  assert.ok(dist(straight) < 2.7, `the ray straight south stops at the wall (${dist(straight)})`);
});

test("the sneaking cone is the near half's squares, under the full cone's reach", () => {
  const watch = { facing: 90, cone: 120, sight: 6, sees: disc(6), sneak: disc(3, (x) => x > 5) };
  const { sneak } = visionShapes(watch, CENTRE);
  for (const point of sneak.slice(1)) assert.ok(dist(point) <= 3.01);
  assert.ok(sneak.slice(1).some((p) => dist(p) > 2.9));
});

test("the hearing ring: squares seen outside the cone make a faint circle all round; none, no ring", () => {
  const front = disc(6, (x, y) => Math.abs(x - 5) <= y - 5); // a 90-degree cone toward the south
  const watch = { facing: 180, cone: 90, sight: 6, sees: [...front, ...disc(2)], sneak: [] };
  const shapes = visionShapes(watch, CENTRE);
  assert.ok(shapes.ring.length >= 60);
  for (const point of shapes.ring) assert.ok(dist(point) > 1.95, `${point} is on the ring or the cone`);
  const behind = shapes.ring.filter(([, y]) => y < 5.5);
  for (const point of behind) assert.ok(Math.abs(dist(point) - 2) < 0.05, `${point} is on the ring`);
  const deaf = visionShapes({ ...watch, sees: front }, CENTRE);
  assert.equal(deaf.ring, null);
});

test("no squares, no shapes", () => {
  const empty = visionShapes({ facing: 0, cone: 180, sight: 4, sees: [], sneak: [] }, CENTRE);
  assert.deepEqual(empty, { cone: null, sneak: null, ring: null });
});
