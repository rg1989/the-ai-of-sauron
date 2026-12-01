// The walls of a building as slabs on the line of its wall squares (web/js/board/diorama/wall-graph.js): one rule
// for every wall, a slab through the middles of its squares, posts where runs stop, openings where doors and
// windows stand in a straight run. And both slice zones keep to it: no door or window lost in a corner, no wall two
// squares thick.
import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";

import { buildingsOf } from "../../web/js/board/diorama/buildings.js";
import { THICK, openingsOf, wallGraph } from "../../web/js/board/diorama/wall-graph.js";

const legend = { ".": "grass", "#": "wall", "+": "door", "w": "window", "_": "floor-wood" };
const mapOf = (rows, diorama) => ({ width: rows[0].length, height: rows.length, legend, rows, diorama });
const graphOf = (rows, at = 0) => {
  const map = mapOf(rows);
  return { map, ...wallGraph(map, buildingsOf(map)[at]) };
};
const cellsOf = (run) => run.cells.map((c) => c.join(",")).join(" ");

test("a wall is about a third of a square thick", () => {
  assert.ok(THICK > 0.3 && THICK < 0.36);
});

test("a square room: four runs from corner to corner, a post at each corner, none between", () => {
  const { runs, nodes } = graphOf([".....", ".###.", ".#_#.", ".###.", "....."]);
  assert.equal(runs.length, 4);
  for (const run of runs) {
    assert.equal(run.length, 2);
    assert.equal(run.from, THICK / 2);
    assert.equal(run.to, 2 - THICK / 2);
  }
  const posts = [...nodes.values()].filter((n) => n.post).map((n) => `${n.x},${n.y}`);
  assert.deepEqual(posts.sort(), ["1,1", "1,3", "3,1", "3,3"]);
});

test("a run knows which hand looks into the room", () => {
  const { runs } = graphOf([".....", ".###.", ".#_#.", ".###.", "....."]);
  const north = runs.find((r) => cellsOf(r) === "1,1 2,1 3,1");
  assert.ok(north, runs.map(cellsOf).join(" | "));
  assert.deepEqual(north.inside, { left: false, right: true }); // running east, the room is on the right (south)
});

test("squares that touch by a corner only are joined slantwise: a stepped ring is round", () => {
  const rows = [".......", "..###..", ".#___#.", ".#___#.", ".#___#.", "..###..", "......."];
  const { runs, nodes } = graphOf(rows);
  const slants = runs.filter((r) => r.dx !== 0 && r.dy !== 0);
  assert.equal(slants.length, 4);
  for (const run of slants) assert.ok(Math.abs(run.step - Math.SQRT2) < 1e-9);
  assert.ok(nodes.get("1,2").slant);
});

test("no slant across a corner that a wall square closes already", () => {
  const { runs } = graphOf([".....", ".##..", ".###.", "....."]);
  assert.equal(runs.filter((r) => r.dx !== 0 && r.dy !== 0).length, 0, runs.map(cellsOf).join(" | "));
});

test("a door and a window in a straight run are openings; side by side doors are one", () => {
  const { map, runs, nodes } = graphOf([".......", ".#####.", ".#___#.", ".#___#.", ".#++w#.", "......."]);
  const south = runs.find((r) => r.cells.every(([, y]) => y === 4));
  const openings = openingsOf(map, south, nodes);
  assert.deepEqual(
    openings.map(({ kind, wide, at }) => [kind, wide, at]),
    [
      ["door", 2, 1.5],
      ["window", 1, 3],
    ],
  );
});

test("a wall square in the middle of a crossing is a post, so no run goes through a T", () => {
  const { runs, nodes } = graphOf(
    ["......", ".####.", ".#_#_#", ".####.", "......"].map((r) => r.padEnd(6, ".")),
  );
  assert.ok(nodes.get("3,1").post);
  assert.ok(runs.every((run) => run.cells.length >= 2));
});

test("four wall squares in a block are a pier", () => {
  const { piers } = graphOf([".....", ".###.", ".##_.", ".###.", "....."]);
  assert.deepEqual(piers, [
    [1, 1],
    [1, 2],
  ]);
});

test("a wall that ends against the next building runs on into it when this one draws the join", () => {
  const map = mapOf([".....#..", ".####...", "....#...", "........"], {
    buildings: [
      { id: "yard", box: [1, 1, 3, 1] },
      { id: "house", box: [4, 0, 2, 3] },
    ],
  });
  const yard = buildingsOf(map).find((b) => b.id === "yard");
  const alone = wallGraph(map, yard);
  assert.equal(alone.runs.length, 1);
  assert.equal(alone.runs[0].length, 2);
  const joined = wallGraph(map, yard, new Map([["4,1", { draws: true }]]));
  assert.equal(joined.runs.length, 1);
  assert.equal(joined.runs[0].length, 3);
  assert.equal(joined.runs[0].to, 3); // no post at the far end: the next building's wall stands there
});

// ---------------------------------------------------------------- the slice's zones
const ZONES = new URL("../../content/worlds/dappled-downs/zones/", import.meta.url);
const zoneOf = (id) => JSON.parse(fs.readFileSync(new URL(`${id}.json`, ZONES)));
const WALLED = (b) => b.recipe !== "landmark"; // a set stands for a landmark (the toll gate)

for (const id of ["thimblewick", "underburrow"]) {
  test(`${id}: every door and window stands in a straight run, none lost in a corner`, () => {
    const map = zoneOf(id);
    const lost = [];
    for (const building of buildingsOf(map).filter(WALLED)) {
      const { nodes } = wallGraph(map, building);
      for (const node of nodes.values()) {
        if ((node.kind === "door" || node.kind === "window") && node.post)
          lost.push(`${building.id} ${node.x},${node.y}`);
      }
    }
    assert.deepEqual(lost, []);
  });

  test(`${id}: no wall two squares thick (no pier but a chimney breast)`, () => {
    const map = zoneOf(id);
    const piers = buildingsOf(map).flatMap((b) => wallGraph(map, b).piers.map((p) => `${b.id} ${p}`));
    assert.deepEqual(piers, id === "thimblewick" ? ["inkwell-tower 8,3"] : []);
  });
}
