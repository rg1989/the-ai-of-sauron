import assert from "node:assert/strict";
import test from "node:test";

import { buildingsOf } from "../../web/js/board/diorama/buildings.js";
import { trimOf } from "../../web/js/board/diorama/trim.js";
import { THICK } from "../../web/js/board/diorama/wall-graph.js";

const legend = {
  ".": "grass",
  ",": "dirt",
  "#": "wall",
  "+": "door",
  "w": "window",
  "T": "tree",
  "*": "bush",
  "~": "water-deep",
};
// A house (x 2 to 7, y 2 to 5): a door on its south wall, a window on its north and on its west wall, water
// before one north square. Trees near it and far from it, a bush near it.
const village = {
  width: 14,
  height: 11,
  legend,
  rows: [
    "..............",
    "...~..........",
    "..###w##......",
    "..w....#.T....",
    "..#....#.*....",
    "..##+###......",
    "..............",
    "T,T...........",
    "TTT.........TT",
    "TTT.........TT",
    "..............",
  ],
};
const pieces = {
  "planter-box": { tall: 0.45, vary: 0.05 },
  "woodpile-logs": { tall: 0.7, vary: 0.05 },
  "cart-hand": { tall: 0.8, vary: 0.05 },
  "sign-loaf": { tall: 1.7, vary: 0 },
};
const lists = {
  planter: ["planter-box"],
  lean: ["woodpile-logs", "cart-hand"],
};
const shop = { walls: { piece: "wall-brick", tall: 1.6 }, dress: true, sign: "sign-loaf" };
const shed = { walls: { piece: "wall-stone", tall: 0.7 }, dress: false };
const plansOf = (recipe) => buildingsOf(village).map((building) => ({ building, recipe }));
const ALWAYS = { planter: 1, lean: 1 };
const NEVER = { planter: 0, lean: 0 };
const tile = (x, y) => legend[village.rows[y][x]];

test("trim is the same on every load, and odds of nothing put nothing out", () => {
  assert.deepEqual(
    trimOf(village, plansOf(shop), lists, pieces),
    trimOf(village, plansOf(shop), lists, pieces),
  );
  const none = trimOf(village, plansOf(shop), lists, pieces, NEVER);
  assert.deepEqual(
    none.map((i) => i.piece),
    ["sign-loaf"],
  ); // a shop always has its sign
});

// How far a piece stands out from the middle line of its wall square (the wall is a slab THICK across on that line).
const outFrom = (item) => {
  const [cx, cy] = item.cell;
  return Math.max(Math.abs(item.x - (cx + 0.5)), Math.abs(item.z - (cy + 0.5)));
};

test("trim stands on a wall or window square, just outside its wall's face, never on or beside a door", () => {
  const items = trimOf(village, plansOf(shop), lists, pieces, ALWAYS);
  assert.ok(items.length >= 6);
  for (const item of items) {
    const [cx, cy] = item.cell;
    assert.ok(["wall", "window"].includes(tile(cx, cy)), item.piece);
    const out = outFrom(item) - THICK / 2;
    assert.ok(out > 0 && out <= 0.5, `${item.piece} stands ${out} outside its wall`);
    const byDoor = Math.abs(cx - 4) <= 1 && cy === 5;
    assert.ok(!byDoor || item.piece === "sign-loaf", `${item.piece} at ${item.cell}`);
  }
});

test("a sign stands beside the door of a building whose recipe names one, once", () => {
  const signs = trimOf(village, plansOf(shop), lists, pieces).filter((i) => i.piece === "sign-loaf");
  assert.equal(signs.length, 1);
  assert.equal(signs[0].cell[1], 5);
  assert.equal(Math.abs(signs[0].cell[0] - 4), 1);
  assert.ok(signs[0].z > 6); // out past the eaves
  assert.equal(
    trimOf(village, plansOf({ ...shop, sign: null }), lists, pieces, ALWAYS).filter(
      (i) => i.piece === "sign-loaf",
    ).length,
    0,
  );
});

test("a planter stands under a window where the ground outside is open; nothing stands before water", () => {
  const items = trimOf(village, plansOf(shop), lists, pieces, ALWAYS);
  const planters = items.filter((i) => i.piece === "planter-box").map((i) => i.cell.join(","));
  assert.ok(planters.includes("5,2")); // the north window
  assert.ok(planters.includes("2,3")); // the west window
  assert.ok(!items.some((i) => i.cell[0] === 3 && i.cell[1] === 2)); // water before it
  const north = items.find((i) => i.piece === "planter-box" && i.cell[1] === 2);
  assert.ok(north.z < 2.5 - THICK / 2 && north.z > 2.5 - THICK / 2 - 0.3 && Math.abs(north.x - 5.5) < 1e-9);
});

test("things leant on a wall keep a free square between them", () => {
  const items = trimOf(village, plansOf(shop), lists, pieces, ALWAYS);
  const leant = items.filter((i) => lists.lean.includes(i.piece));
  assert.ok(leant.length >= 2);
  for (const a of leant) {
    for (const b of leant) {
      if (a === b || (a.cell[0] !== b.cell[0] && a.cell[1] !== b.cell[1])) continue;
      const apart = Math.abs(a.cell[0] - b.cell[0]) + Math.abs(a.cell[1] - b.cell[1]);
      assert.ok(apart >= 2, `${a.cell} and ${b.cell}`);
    }
  }
});

test("each piece of trim faces out of its wall: 0 degrees south, 90 east, 180 north, -90 west", () => {
  const items = trimOf(village, plansOf(shop), lists, pieces, ALWAYS);
  const faces = { south: 0, north: 180, west: -90, east: 90 };
  for (const item of items) {
    const [cx, cy] = item.cell;
    const [dx, dz] = [item.x - (cx + 0.5), item.z - (cy + 0.5)];
    const offFace = (d) => [0.14, 0.45].some((out) => Math.abs(Math.abs(d) - THICK / 2 - out) < 1e-9);
    let side = dx > 0 ? "east" : "west";
    if (offFace(dz) && !offFace(dx)) side = dz > 0 ? "south" : "north";
    assert.equal(item.face, faces[side], `${item.piece} at ${item.cell}`);
  }
  assert.ok(new Set(items.map((item) => item.face)).size >= 3, "several walls have trim");
});

test("a house whose recipe is not dressed gets no trim", () => {
  const plain = trimOf(village, plansOf(shed), lists, pieces, ALWAYS);
  assert.deepEqual(plain, []);
});

test("trim pieces the kit lacks are left out", () => {
  const bare = trimOf(
    village,
    plansOf({ ...shop, sign: "sign-mug" }),
    { planter: [], lean: [] },
    pieces,
    ALWAYS,
  );
  assert.deepEqual(bare, []);
});
