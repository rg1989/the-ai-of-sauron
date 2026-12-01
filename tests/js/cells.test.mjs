// Cell names (column letters then the row number) into [x, y] squares, and a zone file's exits into the
// snapshot's exit shape (for a snapshot that does not list them).
import { test } from "node:test";
import assert from "node:assert/strict";
import { cellOfName, exitsOfZone, nameOfCell } from "../../web/js/ui/cells.js";

test("A1 is [0, 0], Z1 is [25, 0], AA1 is [26, 0], J26 is [9, 25]", () => {
  assert.deepEqual(cellOfName("A1"), [0, 0]);
  assert.deepEqual(cellOfName("Z1"), [25, 0]);
  assert.deepEqual(cellOfName("AA1"), [26, 0]);
  assert.deepEqual(cellOfName("J26"), [9, 25]);
});

test("a cell that is already [x, y] stays; nonsense is null", () => {
  assert.deepEqual(cellOfName([3, 4]), [3, 4]);
  assert.equal(cellOfName("26J"), null);
  assert.equal(cellOfName(""), null);
});

test("a zone file's exits become {cell, to, zone, closed}", () => {
  const zone = {
    exits: {
      J26: { to: "The Underburrow (down the old well)", zone: "underburrow" },
      K26: { to: "The pass", zone: "pass", closed: "The rockfall." },
    },
  };
  assert.deepEqual(exitsOfZone(zone), [
    { cell: [9, 25], to: "The Underburrow (down the old well)", zone: "underburrow", closed: null },
    { cell: [10, 25], to: "The pass", zone: "pass", closed: "The rockfall." },
  ]);
  assert.deepEqual(exitsOfZone(null), []);
});

test("a square's name: column letters, then the row from 1", () => {
  assert.equal(nameOfCell([9, 25]), "J26");
  assert.equal(nameOfCell([0, 0]), "A1");
  assert.equal(nameOfCell([26, 3]), "AA4");
  assert.deepEqual(cellOfName(nameOfCell([29, 13])), [29, 13]);
});
