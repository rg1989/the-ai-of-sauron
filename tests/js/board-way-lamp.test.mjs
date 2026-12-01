// The lamp of a way out on the ground (web/js/board/diorama/way-lamp.js).
import assert from "node:assert/strict";
import test from "node:test";

import { wayLamp } from "../../web/js/board/diorama/way-lamp.js";

const zone = { width: 56, height: 42 };

test("a road off the map glows as a pale mist a square past the edge, where the road runs on", () => {
  const lamp = wayLamp([27, 0], { shafts: [], zone }, 1);
  assert.deepEqual([lamp.x, lamp.y, lamp.tone], [27, -1, "road"]);
  const east = wayLamp([55, 20], { shafts: [], zone }, 4);
  assert.deepEqual([east.x, east.y, east.level], [56, 20, 2]);
});

test("daylight down a shaft going up lies in a warm pool at its foot; a well's lamp is soft in its mouth", () => {
  const up = { cell: [3, 9], shaft: { down: false, at: [3.5, 8.7], foot: [3.6, 9.6] } };
  const down = { cell: [9, 25], shaft: { down: true, at: [9.6, 25.5] } };
  const ladder = wayLamp([3, 9], { shafts: [up], zone }, 1);
  assert.equal(ladder.tone, "day");
  assert.ok(Math.abs(ladder.y - 9.1) < 1e-9);
  const well = wayLamp([9, 25], { shafts: [down], zone }, 1);
  assert.ok(well.level < 1 && !well.tone);
});

test("a well's lamp is faint at rest and a clear cool pool over the cobbles under the pointer", () => {
  const down = { cell: [9, 25], shaft: { down: true, at: [9.6, 25.5] } };
  const rest = wayLamp([9, 25], { shafts: [down], zone }, 1);
  const hot = wayLamp([9, 25], { shafts: [down], zone }, 3.5);
  assert.ok(rest.level <= 0.2, `${rest.level}`);
  assert.ok(hot.level >= rest.level * 5, `${hot.level}`);
  assert.ok(hot.reach >= 2.5);
});

test("the ladder's daylight is a soft pool at rest, clearly stronger under the pointer (the way out)", () => {
  const up = { cell: [3, 9], shaft: { down: false, at: [3.5, 8.7], foot: [3.6, 9.6] } };
  const rest = wayLamp([3, 9], { shafts: [up], zone }, 1);
  const hot = wayLamp([3, 9], { shafts: [up], zone }, 3.5);
  assert.ok(rest.level <= 0.6, `${rest.level}`);
  assert.ok(hot.level >= rest.level * 2.5, `${hot.level}`);
  assert.ok(rest.reach >= 1.5 && rest.reach <= 2.6, "a soft pool round the ladder's foot, not a wash");
});
