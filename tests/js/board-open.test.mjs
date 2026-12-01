import assert from "node:assert/strict";
import test from "node:test";

import { cueGlow, entranceCue, openIds, openSides, sinks } from "../../web/js/board/diorama/open.js";

const hut = { id: "hut", has: new Set(["1,1", "2,1", "1,2", "2,2"]), rooms: new Set(["2,2"]) };
const shed = { id: "shed", has: new Set(["6,6"]), rooms: new Set() };

test("a building is open while a hero stands in it", () => {
  assert.deepEqual([...openIds([hut, shed], [[2, 2]])], ["hut"]);
  assert.deepEqual([...openIds([hut, shed], [[6, 6]])], ["shed"]);
  assert.deepEqual([...openIds([hut, shed], [[4, 4]])], []);
  assert.deepEqual(
    [
      ...openIds(
        [hut, shed],
        [
          [2, 2],
          [6, 6],
        ],
      ),
    ].sort(),
    ["hut", "shed"],
  );
});

test("the building closes again when the last hero leaves", () => {
  assert.deepEqual(
    [
      ...openIds(
        [hut],
        [
          [2, 2],
          [1, 2],
        ],
      ),
    ],
    ["hut"],
  );
  assert.deepEqual(
    [
      ...openIds(
        [hut],
        [
          [2, 2],
          [5, 5],
        ],
      ),
    ],
    ["hut"],
  );
  assert.deepEqual(
    [
      ...openIds(
        [hut],
        [
          [4, 2],
          [5, 5],
        ],
      ),
    ],
    [],
  );
  assert.deepEqual([...openIds([hut], [])], []);
});

test("openIds takes no camera: looking at a room does not open it", () => {
  assert.equal(openIds.length, 2);
});

const known = (more = {}) => ({ known: true, open: false, locked: false, hidden: false, ...more });

test("a door into a room glows warm, a locked one cool", () => {
  assert.equal(entranceCue(hut, known(), false), "warm");
  assert.equal(entranceCue(hut, known({ open: true }), false), "warm");
  assert.equal(entranceCue(hut, known({ locked: true }), false), "cool");
  assert.equal(entranceCue(hut, known({ locked: true, open: true }), false), "warm"); // unlocked and opened
});

test("no light at a block of walls, a hidden door, an open building or a door not yet told", () => {
  assert.equal(entranceCue(shed, known(), false), null); // no room inside
  assert.equal(entranceCue(hut, known({ hidden: true }), false), null);
  assert.equal(entranceCue(hut, known({ hidden: true, locked: true }), false), null);
  assert.equal(entranceCue(hut, known(), true), null); // the party stands inside
  assert.equal(entranceCue(hut, known({ known: false }), false), null);
  assert.equal(entranceCue(hut, null, false), null);
});

test("the glow is brighter at night and through an open door, dimmer at a locked door", () => {
  const still = true;
  const day = cueGlow("warm", { still });
  assert.ok(day > 0.3); // it shows in daylight too
  assert.ok(cueGlow("warm", { lamps: 1, still }) > day);
  assert.ok(cueGlow("warm", { open: true, still }) > day);
  assert.ok(cueGlow("cool", { still }) < day);
  assert.ok(cueGlow("warm", { lamps: 1, open: true, still }) <= 1);
  assert.equal(cueGlow(null, { still }), 0);
});

test("the glow pulses slowly, and not at all with reduced motion", () => {
  const at = (t, still) => cueGlow("warm", { t, still });
  assert.notEqual(at(700, false), at(2100, false)); // a quarter and three quarters of a breath
  assert.equal(at(700, true), at(2100, true));
  assert.ok(Math.abs(at(700, false) - at(700, true)) <= 0.15 * at(700, true)); // gentle: a few hundredths up and down
});

// A tent: walls round three sides, its room open to the north on squares 1..3 of row 0.
const tentRoom = [
  [1, 0],
  [2, 0],
  [3, 0],
  [1, 1],
  [2, 1],
  [3, 1],
];
const tentShell = [
  [0, 0],
  [4, 0],
  [0, 1],
  [4, 1],
  [0, 2],
  [1, 2],
  [2, 2],
  [3, 2],
  [4, 2],
];
const keys = (cells) => new Set(cells.map(([x, y]) => `${x},${y}`));
const tent = {
  id: "tent",
  room: tentRoom,
  rooms: keys(tentRoom),
  has: keys([...tentRoom, ...tentShell]),
};

test("an open front is one run of room squares that give onto the outside", () => {
  assert.deepEqual(openSides(tent), [{ side: "north", x: 1, y: 0, length: 3 }]);
});

test("a building walled all round has no open front", () => {
  assert.deepEqual(openSides(hut), []);
  assert.deepEqual(openSides(shed), []);
});

test("an open front invites as an open door does", () => {
  assert.equal(entranceCue(tent, known({ open: true }), false), "warm");
  assert.equal(entranceCue(tent, known({ open: true }), true), null);
});

test("the walls on the camera's side sink", () => {
  assert.equal(sinks("south", 0), true); // yaw 0: the camera stands to the south
  assert.equal(sinks("north", 0), false);
  assert.equal(sinks("east", 0), false);
  assert.equal(sinks("east", Math.PI / 4), true); // the camera stands to the south-east
  assert.equal(sinks("south", Math.PI / 4), true);
  assert.equal(sinks("west", Math.PI / 2), false);
});

test("a side wall on the camera's side sinks too, one on the far side stands", () => {
  assert.equal(sinks("east", 0, 3), true); // a step of a round tower, south of its middle
  assert.equal(sinks("east", 0, -3), false); // the same step north of its middle
  assert.equal(sinks("north", 0, 3), false); // it faces away: its inner face shows
});
