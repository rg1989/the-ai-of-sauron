// The fog of war as bits (web/js/board/diorama/fog-bits.js): the snapshot's map.fog hex strings, the goals of the
// board's fog texture, and the dev page's circle of sight.
import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";

import {
  BAND,
  bitsOf,
  buildingSquares,
  fogOf,
  goalsOf,
  hexOf,
  sightOf,
} from "../../web/js/board/diorama/fog-bits.js";
import { cellXY } from "../../web/js/board/diorama/tiles.js";

const ZONES = new URL("../../content/worlds/dappled-downs/zones/", import.meta.url);
const thimblewick = JSON.parse(fs.readFileSync(new URL("thimblewick.json", ZONES)));

test("the first square is the highest bit of the first byte, row by row from the top-left", () => {
  const bits = bitsOf("80" + "01", 4, 4);
  assert.equal(bits.length, 16);
  assert.equal(bits[0], 1);
  assert.equal(bits[15], 1);
  assert.equal(
    bits.reduce((a, b) => a + b, 0),
    2,
  );
});

test("hex and bits go both ways; a short field is padded with dark squares", () => {
  const bits = new Uint8Array(10);
  bits[1] = 1;
  bits[9] = 1;
  assert.equal(hexOf(bits), "4040");
  assert.deepEqual([...bitsOf("4040", 5, 2)], [...bits]);
  assert.deepEqual([...bitsOf("", 3, 1)], [0, 0, 0]);
  assert.equal(bitsOf(null, 3, 1), null);
});

test("the goals of the texture: seen in the red, known in the green, a seen square is known", () => {
  const goals = goalsOf({ seen: "80", known: "40" }, 2, 1);
  assert.deepEqual([...goals], [255, 255, 0, 255, 0, 255, 0, 255]);
  assert.equal(goalsOf(null, 2, 1), null);
});

test("sight: a circle round the eye, cut by what blocks sight; the wall in view is seen", () => {
  const zone = {
    width: 7,
    height: 1,
    rows: [".#....."],
    legend: { ".": "grass", "#": "wall" },
  };
  const bits = sightOf(zone, [0, 0], 5);
  assert.deepEqual([...bits], [1, 1, 0, 0, 0, 0, 0]);
  const open = sightOf({ ...zone, rows: ["......."] }, [0, 0], 3);
  assert.deepEqual([...open], [1, 1, 1, 1, 0, 0, 0]);
});

test("a shut door blocks sight, an open one lets it through", () => {
  const zone = { width: 4, height: 1, rows: ["..+."], legend: { ".": "floor", "+": "door" } };
  assert.deepEqual([...sightOf(zone, [0, 0], 9)], [1, 1, 1, 0]);
  assert.deepEqual([...sightOf(zone, [0, 0], 9, [[2, 0]])], [1, 1, 1, 1]);
});

test("the dev page's fog on Thimblewick: inside the tower nothing of the lane is seen", () => {
  const door = cellXY("I15");
  const fog = fogOf(thimblewick, cellXY("I12"), 6);
  const seen = bitsOf(fog.seen, thimblewick.width, thimblewick.height);
  const at = ([x, y]) => seen[y * thimblewick.width + x];
  assert.equal(at(cellXY("I12")), 1);
  assert.equal(at(door), 1); // the shut door is seen, not what is past it
  assert.equal(at(cellXY("I17")), 0);
  assert.equal(fog.known, fog.seen);
  const all = bitsOf(fogOf(thimblewick, cellXY("I12"), 6, { known: true }).known, 56, 42);
  assert.equal(
    all.every((bit) => bit === 1),
    true,
  );
});

// Owner, 2026-11-22: "a wider buffer between the seen and unseen areas, where we see terrain and objects". The ground
// and the scenery near sight show dim, fading out over BAND squares; the figures there stay hidden (the server sends
// only those in sight).
test("a band past sight shows dim, fading out with the distance", () => {
  const goals = goalsOf({ seen: "80", known: "00" }, 9, 1);
  const knownAt = (x) => goals[x * 4 + 1];
  assert.equal(goals[0], 255);
  assert.equal(knownAt(1), 255);
  assert.ok(knownAt(2) > knownAt(3) && knownAt(3) > 0, "it fades");
  assert.equal(knownAt(BAND + 1), 0, "past the band: the dark");
  assert.equal(goals[4], 0, "the band is never seen: red stays 0");
});

// Owner, 2026-11-22 (a house beside the hero stood black): a building whose outline is in sight is seen whole, its
// roof and walls; who is inside stays hidden (the server sends no figure there).
test("a building with any square in sight is seen whole", () => {
  const goals = goalsOf({ seen: "80", known: "00" }, 8, 1, [[0, 1, 2, 3, 4, 5, 6]]);
  assert.equal(goals[6 * 4], 255, "the far end of the house is seen");
  assert.equal(goals[7 * 4], 0, "the square past it is not");
});

test("the building boxes of a zone, as square numbers", () => {
  const zone = { width: 5, diorama: { buildings: [{ id: "hut", box: [1, 0, 2, 2] }] } };
  assert.deepEqual(buildingSquares(zone), [[1, 2, 6, 7]]);
});
