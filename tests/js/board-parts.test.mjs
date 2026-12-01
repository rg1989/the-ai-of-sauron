// Small pure parts of the board: the walk path's dots (marks.js), the sun's shadow box (light.js), the doors' states
// (diorama/door-states.js), the backdrop of a zone (diorama/index.js), the room light of the open buildings
// (diorama/rooms.js).
import assert from "node:assert/strict";
import test from "node:test";

import { distFor } from "../../web/js/board/camera.js";
import { solidAt } from "../../web/js/board/diorama/card-pick.js";
import { doorStates } from "../../web/js/board/diorama/door-states.js";
import { backdropOf, hazeOf } from "../../web/js/board/diorama/index.js";
import { makeRooms } from "../../web/js/board/diorama/rooms.js";
import { PRESETS } from "../../web/js/board/diorama/presets.js";
import { shadowBox } from "../../web/js/board/light.js";
import { pathDots } from "../../web/js/board/marks.js";

test("a walk path is dotted through the middles of its squares, ending on the last", () => {
  const dots = pathDots([
    [1, 1],
    [2, 1],
    [2, 2],
  ]);
  const points = [];
  for (let i = 0; i < dots.length; i += 3) points.push([dots[i], dots[i + 2]]);
  assert.deepEqual(points[0], [1.5, 1.5]);
  assert.deepEqual(points.at(-1), [2.5, 2.5]);
  assert.ok(points.length >= 12, `${points.length} dots`); // 0.17 squares apart
  assert.ok(points.every(([x, z]) => x >= 1.5 && x <= 2.5 && z >= 1.5 && z <= 2.5));
});

test("the sun's shadow box covers the ground on screen, inside the zone, in steps that do not shimmer", () => {
  const size = { w: 1200, h: 800 };
  const zone = { W: 56, H: 42 };
  const view = { x: 20, y: 20, yaw: 0, tilt: Math.PI / 2 - 0.01, dist: distFor(16, size) };
  const box = shadowBox(view, size, zone);
  assert.deepEqual([box.x, box.z], [20, 20]);
  assert.ok(box.half >= 8 + 3, `${box.half}`); // half the 16 squares across, and the margin
  assert.ok(Number.isInteger(Math.round((Math.log(box.half) / Math.log(1.25)) * 1e6) / 1e6));
  const nudged = shadowBox({ ...view, x: 20.2 }, size, zone);
  assert.deepEqual(nudged, box); // a small glide does not move it
  const far = shadowBox({ ...view, x: 0, y: 0 }, size, zone);
  assert.ok(far.x >= 0 && far.z >= 0, "clamped to the zone");
});

// A double door B1-C1, a locked door E1, a hidden door E3, and a door B3 the zone does not name.
const doorZone = {
  width: 6,
  height: 3,
  legend: { "#": "wall", ".": "floor-stone", "+": "door" },
  rows: ["#++#+#", "#....#", "#+##+#"],
  doors: { B1: { name: "front" }, E1: { name: "back", lock: 12 }, E3: { name: "secret", hidden: true } },
};

test("a zone's doors stand open on the open cells; a door with a lock, or a hidden one, is shut and shows so", () => {
  const shut = doorStates(doorZone, []);
  assert.deepEqual(
    shut.slice(0, 3).map((d) => [d.cells, d.open, d.locked, d.hidden]),
    [
      [
        [
          [1, 0],
          [2, 0],
        ],
        false,
        false,
        false,
      ],
      [[[4, 0]], false, true, false],
      [[[4, 2]], false, false, true],
    ],
  );
  const open = doorStates(doorZone, [[4, 0]]);
  assert.deepEqual([open[1].open, open[1].locked], [true, false]);
  assert.equal(doorStates(doorZone, [[2, 0]])[0].open, true, "any square of a double door opens it");
  assert.deepEqual(doorStates({ ...doorZone, rows: ["######", "#....#", "######"], doors: {} }, []), []);
});

test("a door square no name of the zone reaches stands open: the server lets a figure walk through it", () => {
  const loose = doorStates(doorZone, []).slice(3);
  assert.deepEqual(
    loose.map((d) => [d.cells, d.open, d.locked, d.hidden, d.named]),
    [[[[1, 2]], true, false, false, false]],
  );
  const none = doorStates({ ...doorZone, doors: undefined }, []);
  assert.equal(none.length, 4);
  assert.ok(
    none.every((d) => d.open && !d.named),
    "a zone with no doors block: every door stands open",
  );
});

test("past the edge of the zone is the far haze, darker: a pale haze reads as distance, a dark one stays dark", () => {
  assert.equal(backdropOf(0xffffff), 0x8c8c8c);
  assert.equal(backdropOf(0x2a4cc8), 0x172a6e);
  assert.equal(backdropOf(0x000000), 0);
});

test("the ground and the cards melt into the backdrop's own colour, so no line shows where the ground ends", () => {
  for (const haze of [0xcdd6de, 0x141b33, 0x0f0b09]) {
    const back = backdropOf(haze);
    const channels = [16, 8, 0].map((shift) => ((back >> shift) & 255) / 255);
    assert.deepEqual(hazeOf(haze), channels);
  }
});

test("a flame lights only the open building it burns in; the ways out light the ground round them", () => {
  const building = (id, cells) => ({ id, cells, has: new Set(cells.map(([x, y]) => `${x},${y}`)) });
  const roofed = { walls: { tall: 2 }, roof: { kind: "hip" } };
  const plans = [
    { building: building("hut", [[1, 1]]), recipe: roofed },
    { building: building("barn", [[5, 5]]), recipe: roofed },
  ];
  const rooms = makeRooms(plans);
  const flame = { kind: "candle", colour: 0xffc070, radius: 2.4, strength: 0.42, high: 0.95 };
  const flames = [{ x: 1.5, y: 1, z: 1.5, flame, cell: [1, 1] }];
  const now = { flames, daylight: [], exits: [], preset: PRESETS.night, still: true };
  assert.equal(rooms.lamps(0, { ...now, open: new Set() }).length, 0);
  const lit = rooms.lamps(0, { ...now, open: new Set(["hut"]) });
  assert.deepEqual([lit.length, lit[0].number], [1, 1]);
  assert.equal(rooms.lamps(0, { ...now, open: new Set(["barn"]) }).length, 0);
  const out = rooms.lamps(0, { ...now, open: new Set(), exits: [{ x: 9, y: 25, level: 1 }] });
  assert.deepEqual([out.length, out[0].number, out[0].x, out[0].z], [1, 0, 9.5, 25.5]);
  const glows = [{ x: 3, y: 1, z: 4, colour: "#6fc3ff", size: 1 }];
  const crystal = rooms.lamps(0, { ...now, open: new Set(), glows, look: [3, 4] });
  // out of doors (0), a quarter off: a glow's light reaches round the rock beside it (indoors.js)
  assert.deepEqual([crystal.length, crystal[0].number, crystal[0].x], [1, 0.25, 3]);
});

test("a card takes the pointer where its picture is solid, or a pixel beside it is", () => {
  const mask = { w: 4, h: 4, alpha: new Uint8Array(16) };
  mask.alpha[1 * 4 + 1] = 255; // one solid pixel, row 1 from the top, column 1
  assert.equal(solidAt(mask, 1 / 3, 2 / 3), true); // on it
  assert.equal(solidAt(mask, 2 / 3, 2 / 3), true); // beside it
  assert.equal(solidAt(mask, 1, 0), false); // the far corner, at the foot
});
