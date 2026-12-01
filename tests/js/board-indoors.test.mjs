import assert from "node:assert/strict";
import test from "node:test";

import {
  LAMPS,
  brightest,
  daylightFor,
  exitLamps,
  GLOW_DROP,
  glowLamps,
  flameOf,
  indoorBytes,
  lampsFor,
  outdoorFlames,
  numberOf,
} from "../../web/js/board/diorama/indoors.js";

const roofed = { walls: { tall: 1.7 }, roof: { pitch: 40 } };
const yard = { walls: { tall: 0.7 }, cap: "#ccc" }; // walls and no roof: the sky over it
const plans = [
  {
    building: {
      id: "hall",
      cells: [
        [1, 1],
        [2, 1],
      ],
    },
    recipe: roofed,
  },
  { building: { id: "yard", cells: [[4, 1]] }, recipe: yard },
  { building: { id: "shed", cells: [[1, 3]] }, recipe: roofed },
];

const at = (bytes, W, x, y) => [bytes[(y * W + x) * 4], bytes[(y * W + x) * 4 + 1]];

test("the squares under a roof carry their building's number; a yard and the street carry none", () => {
  const bytes = indoorBytes(plans, 6, 5);
  assert.deepEqual(at(bytes, 6, 1, 1), [255, 1]);
  assert.deepEqual(at(bytes, 6, 2, 1), [255, 1]);
  assert.deepEqual(at(bytes, 6, 1, 3), [255, 3]);
  assert.deepEqual(at(bytes, 6, 4, 1), [0, 0]); // the yard has no roof
  assert.deepEqual(at(bytes, 6, 0, 0), [0, 0]);
  assert.equal(numberOf(plans, "shed"), 3);
  const walled = indoorBytes([{ ...plans[0], building: { ...plans[0].building, shell: [[1, 1]] } }], 6, 5);
  assert.deepEqual(at(walled, 6, 1, 1), [128, 1]); // the wall's square: half in the room's light
  assert.deepEqual(at(walled, 6, 2, 1), [255, 1]);
  assert.equal(numberOf(plans, "yard"), 0);
  assert.equal(numberOf(plans, "nowhere"), 0);
});

test("a flame is known by its model's name; an unlit bonfire is no flame", () => {
  assert.equal(flameOf("quaternius-lowpoly-village/Bonfire_Lit.glb").kind, "fire");
  assert.equal(flameOf("quaternius-lowpoly-village/Bonfire.glb"), null);
  assert.equal(flameOf("props/CandleStick_Triple.gltf").kind, "candle");
  assert.equal(flameOf("kenney-graveyard-kit/lantern-candle.glb").kind, "lantern");
  assert.equal(flameOf("props/Torch_Metal.gltf").kind, "torch");
  assert.equal(flameOf("props/Barrel.gltf"), null);
});

const fire = flameOf("Bonfire_Lit.glb");
const candle = flameOf("Candle_1.gltf");

test("only the buildings the party stands in are lit, and each lamp keeps its building's number", () => {
  const flames = [
    { x: 1.5, y: 0.4, z: 1.5, number: 1, flame: fire },
    { x: 1.5, y: 0.8, z: 3.5, number: 3, flame: candle },
  ];
  const lamps = lampsFor(flames, new Set([1]), 0, true);
  assert.equal(lamps.length, 1);
  assert.equal(lamps[0].number, 1);
  assert.equal(lamps[0].radius, fire.radius);
});

test("candles side by side are one lamp, brighter than one candle", () => {
  const three = [0, 0.3, 0.6].map((dx) => ({ x: 2 + dx, y: 1, z: 2, number: 1, flame: candle }));
  const [lamp] = lampsFor(three, new Set([1]), 0, true);
  assert.equal(lampsFor(three, new Set([1]), 0, true).length, 1);
  assert.ok(lamp.strength > candle.strength);
});

test("a flame wavers with time, and not with reduced motion", () => {
  const flames = [{ x: 1.5, y: 0.4, z: 1.5, number: 1, flame: fire }];
  const still = [0, 700, 1900].map((t) => lampsFor(flames, new Set([1]), t, true)[0].strength);
  const moving = [0, 700, 1900].map((t) => lampsFor(flames, new Set([1]), t, false)[0].strength);
  assert.equal(new Set(still).size, 1);
  assert.ok(new Set(moving).size > 1);
});

test("the day falls in through an open door of a lit building, more with the sun, a little at night", () => {
  const ways = [
    { number: 1, x: 2, z: 2, open: 1 },
    { number: 3, x: 1, z: 3, open: 1 }, // the party is not in this one
    { number: 1, x: 1, z: 1, open: 0 }, // shut
  ];
  const day = daylightFor(ways, new Set([1]), { colour: 0xffffff, strength: 3.1 });
  const night = daylightFor(ways, new Set([1]), { colour: 0xffffff, strength: 0 });
  assert.equal(day.length, 1);
  assert.equal(day[0].number, 1);
  assert.ok(day[0].strength > night[0].strength);
  assert.ok(night[0].strength > 0);
});

test("the shaders take the strongest lamps, so many at most", () => {
  const many = Array.from({ length: LAMPS + 3 }, (_, i) => ({ strength: i }));
  const kept = brightest(many);
  assert.equal(kept.length, LAMPS);
  assert.equal(kept[0].strength, LAMPS + 2);
});

test("each way out is a lamp of no building, in its ring of fire", () => {
  const lamps = exitLamps([
    { x: 46, y: 0 },
    { x: 47, y: 0 },
  ]);
  assert.equal(lamps.length, 2);
  assert.deepEqual(
    lamps.map((lamp) => [lamp.x, lamp.z, lamp.number]),
    [
      [46.5, 0.5, 0],
      [47.5, 0.5, 0],
    ],
  );
  assert.ok(lamps.every((lamp) => lamp.radius > 0 && lamp.colour[2] > lamp.colour[0]));
});

test("a way out under the pointer lights the ground round it more strongly and further", () => {
  const [rest] = exitLamps([{ x: 9, y: 25 }], 0, true);
  const [hot] = exitLamps([{ x: 9, y: 25, level: 3.5 }], 0, true);
  assert.ok(hot.strength >= rest.strength * 3, `${hot.strength} against ${rest.strength}`);
  assert.ok(hot.radius > rest.radius);
});

test("a glowing thing (a crystal) lights the rock and floor round it in its own colour, the nearest ones first", () => {
  const glows = [
    { x: 40, y: 1, z: 40, colour: "#6fc3ff", size: 1.7 },
    { x: 5, y: 1, z: 5, colour: "#ff80c0", size: 1.7 },
    { x: 6, y: 1, z: 6, colour: "#80ffc0", size: 0.8 },
  ];
  const lamps = glowLamps(glows, [5, 5], 2);
  assert.equal(lamps.length, 2);
  assert.deepEqual(
    lamps.map((lamp) => [lamp.x, lamp.z, lamp.number]),
    [
      [5, 5, 0.25],
      [6, 6, 0.25],
    ],
  ); // out of doors (0), a quarter off: a glow's light reaches round the rock beside it
  assert.ok(lamps[0].colour[0] > lamps[0].colour[1]); // pink
  assert.ok(lamps[0].radius > lamps[1].radius); // a bigger crystal reaches further
});

test("a glow up on the rock lights the top round it and reaches over the edge to the floor", () => {
  const [low] = glowLamps([{ x: 5, y: 0.4, z: 5, colour: "#40e0d0", size: 1 }], [5, 5], 1);
  const [high] = glowLamps([{ x: 5, y: 2.3, z: 5, colour: "#40e0d0", size: 1 }], [5, 5], 1);
  assert.equal(low.y, 0.4);
  assert.ok(high.y > 2.3, `${high.y}`); // over the top, so the top round it is lit
  // and the floor at the rock's foot too: a glow's light falls by height GLOW_DROP times as fast as across
  assert.ok(high.radius > high.y * GLOW_DROP + 1, `${high.radius}`);
  // a small source: its pool on the ground is about two or three squares across, never a wash over a whole room
  assert.ok(high.radius <= 3.4, `${high.radius}`);
});

test("a flame out of doors lights the ground round it where the lamps are lit (a cave), and not by day", () => {
  const flames = [
    { x: 4.5, y: 0.9, z: 4.5, number: 0, flame: flameOf("Torch_Metal.gltf") },
    { x: 1.5, y: 0.4, z: 1.5, number: 1, flame: fire },
  ];
  const lamps = outdoorFlames(flames, 1, 0, true);
  assert.equal(lamps.length, 1);
  assert.equal(lamps[0].number, 0);
  assert.ok(lamps[0].colour[0] > lamps[0].colour[2]); // warm
  assert.deepEqual(outdoorFlames(flames, 0, 0, true), []);
});

test("a glow's light is a pool in its own colour, not a white wash: no channel above its colour's own", () => {
  const [lamp] = glowLamps([{ x: 5, y: 1, z: 5, colour: "#6fc3ff", size: 1 }], [5, 5], 1);
  assert.ok(lamp.colour[2] > lamp.colour[0] * 2);
  assert.ok(Math.max(...lamp.colour) <= 1.2);
});

test("a road off the map glows as pale daylight at its edge, not as the cold blue of a magic way", () => {
  const [road] = exitLamps([{ x: 27, y: 0, tone: "road" }], 0, true);
  const [well] = exitLamps([{ x: 9, y: 25 }], 0, true);
  assert.ok(road.colour[0] >= road.colour[2] * 0.85, `${road.colour}`);
  assert.ok(well.colour[2] > well.colour[0]);
});
