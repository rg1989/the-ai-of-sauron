// The wood past a map's edge (web/js/board/diorama/beyond-plants.js): the map's own squares mirrored, the zone's own
// plants scattered on them, roads left open, open grass growing into wood further out; the trees on the camera's side
// of the board step out of its way.
import assert from "node:assert/strict";
import test from "node:test";

import { awayFrom, mirrorOf, plantsBeyond, REACH } from "../../web/js/board/diorama/beyond-plants.js";

const pieces = {
  "tree-oak": { tall: 3, vary: 0.1, jitter: 0.3, tags: ["tree"] },
  "tree-apple": { tall: 2, vary: 0.1, jitter: 0.3, tags: ["tree"] },
  "bush-round": { tall: 0.8, vary: 0.1, jitter: 0.2, tags: ["bush"] },
  "hedge-box": { tall: 0.9, vary: 0, jitter: 0, tags: ["hedge"] },
  "lamp-post": { tall: 2.1 },
};
const legend = { ".": "grass", "T": "tree", ",": "dirt", "*": "bush", "#": "wall" };
// a road (columns 2 and 3) runs off the north edge between trees; a wall stands on the south edge
const map = { width: 6, height: 4, legend, rows: ["TT,,TT", "T.,,.*", "..,,..", "##,,.."] };
const props = {
  props: { tree: ["tree-oak", "tree-apple"], bush: ["bush-round", "hedge-box"] },
  at: {},
  items: [],
};

const pastOf = ([x, y]) => Math.max(-x, -y, x - map.width + 1, y - map.height + 1);

test("a square past the edge shows the map's square mirrored at the edge, as the ground's painting does", () => {
  assert.deepEqual(
    [-1, -2, -3].map((i) => mirrorOf(i, 6)),
    [0, 1, 2],
  );
  assert.deepEqual(
    [6, 7, 8].map((i) => mirrorOf(i, 6)),
    [5, 4, 3],
  );
  assert.equal(mirrorOf(3, 6), 3);
  assert.equal(mirrorOf(-9, 2), 1); // a narrow map: the last square, never past it
});

test("only plants stand past the edge, never on the map, and each is marked as scenery past the edge", () => {
  const plants = plantsBeyond(map, props, pieces);
  assert.ok(plants.length > 0);
  for (const item of plants) {
    assert.ok(pastOf(item.cell) >= 1 && pastOf(item.cell) <= REACH, `${item.cell} is past the edge`);
    assert.ok(pieces[item.piece].tags.some((tag) => ["tree", "bush"].includes(tag)));
    assert.equal(item.beyond, true);
  }
});

test("the road runs on past the edge with nothing standing on it", () => {
  const north = plantsBeyond(map, props, pieces).filter((item) => item.cell[1] < 0);
  assert.ok(
    north.every((item) => item.cell[0] < 2 || item.cell[0] > 3),
    "the road's two columns stay open",
  );
});

test("open ground grows into wood further out: every square but the road is wooded a few squares past the edge", () => {
  const plants = plantsBeyond(map, props, pieces);
  const taken = new Set(plants.map((item) => item.cell.join()));
  for (let x = -REACH; x < map.width + REACH; x++) {
    if ([2, 3].includes(mirrorOf(x, map.width))) continue; // the road, and its mirror as the painting shows it
    for (const y of [-5, -REACH, map.height + 4, map.height + REACH - 1]) {
      assert.ok(taken.has(`${x},${y}`), `${x},${y} is wood`);
    }
  }
});

test("a clipped hedge is a garden's: none stands in the wild wood past the edge", () => {
  assert.ok(plantsBeyond(map, props, pieces).every((item) => !item.piece.startsWith("hedge-")));
});

test("the wood past the edge is the same on every load", () => {
  assert.deepEqual(plantsBeyond(map, props, pieces), plantsBeyond(map, props, pieces));
});

test("a cave's rock runs on past its edge with no plants on it", () => {
  const cave = {
    width: 3,
    height: 3,
    legend: { "#": "cave-wall", ".": "cave-floor" },
    rows: ["###", "#.#", "###"],
  };
  assert.deepEqual(plantsBeyond(cave, { props: {}, at: {}, items: [] }, pieces), []);
});

test("each plant knows which edge it stands past", () => {
  for (const item of plantsBeyond(map, props, pieces)) {
    const [x, y] = item.cell;
    const want = [x < 0 ? -1 : x >= map.width ? 1 : 0, y < 0 ? -1 : y >= map.height ? 1 : 0];
    assert.deepEqual(item.out, want);
  }
});

test("the trees past the edge the camera looks across step out of its way; those it looks toward stay", () => {
  const south = [0, 1];
  assert.equal(awayFrom(south, 0), 0); // the camera stands south of the board: the south wood is in its way
  assert.equal(awayFrom(south, Math.PI), 1); // it looks south: the south wood is the far side
  assert.equal(awayFrom(south, Math.PI / 2), 1); // it looks along the south edge: the wood stays
  assert.equal(awayFrom([1, 1], Math.PI / 4), 0); // the south-east corner, the camera south-east of the board
  assert.equal(awayFrom([0, 0], 0), 1);
});
