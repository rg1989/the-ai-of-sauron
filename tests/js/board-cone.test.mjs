// A pointed roof over a round building (web/js/board/diorama/cone.js): as many sides as its wall, meeting the top
// of the wall's outer face, a skirt past it, one peak.
import assert from "node:assert/strict";
import test from "node:test";

import { coneRoof, hullOf } from "../../web/js/board/diorama/cone.js";

// The middles of an eight-sided ring of wall squares (a stepped round tower), and one square inside it.
const ring = [
  [3.5, 1.5],
  [5.5, 1.5],
  [6.5, 2.5],
  [6.5, 4.5],
  [5.5, 5.5],
  [3.5, 5.5],
  [2.5, 4.5],
  [2.5, 2.5],
  [4.5, 3.5],
];

test("the hull goes round the outer points only, with no point on a straight edge", () => {
  const hull = hullOf([...ring, [4.5, 1.5]]);
  assert.equal(hull.length, 8);
  assert.ok(!hull.some(([x]) => x === 4.5));
});

test("the roof meets the wall's height over the wall's outer face and peaks over the middle, under its most", () => {
  const roof = coneRoof(ring, { tall: 2, face: 0.17, overhang: 0.3, pitch: 40, max: 3.5 });
  assert.deepEqual(roof.peak, [4.5, 3.5]);
  assert.ok(roof.top <= 3.5 && roof.top > 2);
  const ys = roof.positions.filter((_, i) => i % 3 === 1);
  assert.ok(Math.max(...ys) === roof.top);
  assert.ok(Math.min(...ys) < 2); // the skirt falls past the wall
  assert.equal(roof.heightAt(4.5, 3.5), roof.top);
  assert.equal(roof.heightAt(4.5, 1.5 - 0.17), 2); // over the wall's outer face
});

test("every slate triangle has its uvs, and the fascia hangs under the edge", () => {
  const roof = coneRoof(ring, { tall: 2, face: 0.17, overhang: 0.3, pitch: 40 });
  assert.equal(roof.uvs.length / 2, roof.positions.length / 3);
  assert.equal(roof.positions.length / 9, 8 * 3);
  assert.equal(roof.fascia.length / 9, 8 * 2);
});
