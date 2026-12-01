// The board dev page's address (web/dev/board-query.js): ?zone=<id>&world=<world> loads a zone of any world, and the
// camera opens on the zone's own start when the page knows none for it.
import { test } from "node:test";
import assert from "node:assert/strict";
import { boardPlace, startCell } from "../../web/dev/board-query.js";

test("the zone and the world come from the address", () => {
  assert.deepEqual(boardPlace("?zone=karnholt&world=karnholt-vale"), {
    zone: "karnholt",
    world: "karnholt-vale",
  });
});

test("without a world the page shows the first campaign's zone, as before", () => {
  assert.deepEqual(boardPlace("?zone=underburrow"), { zone: "underburrow", world: "dappled-downs" });
  assert.deepEqual(boardPlace(""), { zone: "thimblewick", world: "dappled-downs" });
});

test("the camera opens on ?at, else the page's own start, else the zone's first hero spawn", () => {
  const karnholt = {
    spawns: {
      hero: [
        [22, 32],
        [23, 32],
      ],
    },
  };
  assert.deepEqual(startCell("?at=B3", "karnholt", karnholt), [1, 2]);
  assert.deepEqual(startCell("", "thimblewick", {}), [8, 14]);
  assert.deepEqual(startCell("", "karnholt", karnholt), [22, 32]);
  assert.deepEqual(startCell("", "karnholt", { spawns: [[4, 5]] }), [4, 5]);
  assert.deepEqual(startCell("", "nowhere", {}), [0, 0]);
});
