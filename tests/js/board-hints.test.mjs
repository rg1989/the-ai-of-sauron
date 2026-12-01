// What the thing under the pointer is and what a click does (web/js/board/diorama/hints.js), on Thimblewick and the
// Underburrow as they are.
import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";

import { hintOf, wayOut } from "../../web/js/board/diorama/hints.js";
import { cellXY } from "../../web/js/board/diorama/tiles.js";

const ZONES = new URL("../../content/worlds/dappled-downs/zones/", import.meta.url);
const zoneOf = (id) => JSON.parse(fs.readFileSync(new URL(`${id}.json`, ZONES)));
const thimblewick = zoneOf("thimblewick");
const underburrow = zoneOf("underburrow");
const at = (name, kind = "set") => ({ kind, cell: cellXY(name) });

test("a shut door opens, an open one lets you in, a locked one is tried; a hidden one says nothing", () => {
  const door = { kind: "door", cell: cellXY("I15"), squares: [cellXY("I15"), cellXY("J15")] };
  assert.deepEqual(
    hintOf(thimblewick, door, () => ({ open: false })),
    {
      kind: "door",
      name: "The Inkwell Tower's door",
      hint: "Open the Inkwell Tower's door",
      cell: cellXY("I15"),
    },
  );
  assert.equal(
    hintOf(thimblewick, door, () => ({ open: true })).hint,
    "Go in through the Inkwell Tower's door",
  );
  const locked = hintOf(thimblewick, at("AH13", "door"), () => ({ locked: true }));
  assert.equal(locked.hint, "Try the night watchman's door (it is locked)");
  assert.equal(
    hintOf(thimblewick, at("AB39", "door"), () => ({ hidden: true })),
    null,
  );
});

test("the old well is a way out: its name and where it goes", () => {
  assert.deepEqual(hintOf(thimblewick, at("J26")), {
    kind: "exit",
    name: "The old well",
    hint: "Go down the old well to the Underburrow",
    cell: cellXY("J26"),
  });
  assert.equal(hintOf(underburrow, at("D10")).hint, "Go up the old well to Thimblewick");
});

test("every way out of the slice says where it goes in plain words", () => {
  assert.equal(wayOut("The North Road to the Glimmerwood"), "Follow the North Road to the Glimmerwood");
  assert.equal(wayOut("The Glimmerwood (the mine mouth)"), "Take the mine mouth to the Glimmerwood");
  assert.equal(wayOut("Snoozeberry Peak (the lift)"), "Take the lift to Snoozeberry Peak");
});

test("a named thing can be looked at; a secret one and a bare square have no hint", () => {
  assert.deepEqual(hintOf(thimblewick, at("AD14")), {
    kind: "object",
    name: "The Missing Pages board",
    hint: "Look at the Missing Pages board",
    cell: cellXY("AD14"),
  });
  assert.equal(hintOf(thimblewick, at("F27", "ground")), null); // the loose flagstone is a secret
  assert.equal(hintOf(thimblewick, at("C3", "ground")), null);
  assert.equal(hintOf(thimblewick, null), null);
});

test("a gate a set stands for (the Toll Gate) is a door: a locked one is tried, never only looked at", () => {
  const gate = at("X20");
  assert.deepEqual(
    hintOf(underburrow, gate, () => null),
    {
      kind: "door",
      name: "The Toll Gate",
      hint: "Try the Toll Gate (it is locked)",
      cell: cellXY("X20"),
    },
  );
  assert.equal(hintOf(underburrow, gate, () => ({ open: true })).hint, "Go in through the Toll Gate");
});
