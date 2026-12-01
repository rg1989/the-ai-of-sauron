// A figure away from the screen's middle leans on the screen (the board's camera has perspective): its head is
// left or right of its base front. The boxes the plates keep off (bodyBox) and the parts it hides of the figures
// behind it (screenBoxes) follow that lean. The points come from the board's own camera and screen.js, as in play.
import { test } from "node:test";
import assert from "node:assert/strict";
import { basis, project } from "../../web/js/board/camera.js";
import { footPoint, headPoint, topPoint } from "../../web/js/board/figures/screen.js";
import { bodyBox, screenBoxes } from "../../web/js/board/figures/plate-spots.js";
import { depthIn, inside, leaning, overlaps, shiftAt } from "../../web/js/board/figures/plate-boxes.js";
import { insideOf, stopAt } from "../../web/js/board/figures/plate-lines.js";
import { crowdPlates } from "../../web/js/board/figures/plate-crowd.js";

const SIZE = { w: 1600, h: 857 };
const DEG = Math.PI / 180;
const HIGH_CLOSE = { x: 10, y: 10, yaw: 0, tilt: 50 * DEG, dist: 7 };
const PLAY = { x: 10, y: 10, yaw: 0, tilt: 55 * DEG, dist: 12 };

function stageOf(view) {
  const [x, , z] = basis(view).eye;
  return { camera: { position: { x, z } }, project: (gx, gy, h) => project(view, SIZE, gx, gy, h) };
}

// A medium figure with no head bone standing at (gx, gy), as index.js plateAt sees it.
function itemAt(view, gx, gy, h = 1.5) {
  const stage = stageOf(view);
  const pose = { gx, gz: gy, x: gx, z: gy, top: h, bob: 0 };
  const f = { h, template: {}, body: { stand: { position: { x: gx, z: gy } } } };
  return {
    foot: footPoint(stage, pose, 1),
    top: topPoint(stage, pose),
    head: headPoint(stage, f, pose),
    width: 60,
  };
}

// The figure's own middle line on the screen, from its feet to its top.
function axisAt(view, gx, gy, h) {
  return project(view, SIZE, gx, gy, h);
}

for (const [name, view] of [
  ["high and close", HIGH_CLOSE],
  ["at play distance", PLAY],
]) {
  for (const gx of [8.5, 11.5]) {
    const side = gx < 10 ? "left" : "right";

    test(`${name}, a figure ${side} of the middle: its whole leaning body is inside the box plates keep off`, () => {
      const item = itemAt(view, gx, 10);
      const box = bodyBox(item);
      assert.ok(Math.abs(item.top.x - item.foot.x) > 0.34 * item.foot.ppu * 0.5, "the figure leans");
      for (const h of [0, 0.5, 1, 1.5]) {
        const p = axisAt(view, gx, 10, h);
        assert.ok(inside(p, box), `h ${h}: ${JSON.stringify(p)} not in ${JSON.stringify(box)}`);
      }
      assert.ok(inside(item.top, box), "its top");
      // Beside the body, half a body's width out from its middle, is free.
      for (const h of [0.3, 0.75, 1.2]) {
        const p = axisAt(view, gx, 10, h);
        for (const out of [-1, 1]) {
          const beside = { x: p.x + out * 0.6 * p.ppu, y: p.y };
          assert.ok(!inside(beside, box), `h ${h}: ${JSON.stringify(beside)} in ${JSON.stringify(box)}`);
        }
      }
    });

    test(`${name}, a figure ${side} of the middle hides behind its real head and body`, () => {
      const item = itemAt(view, gx, 10);
      for (const slim of [true, false]) {
        const [column, body] = screenBoxes({ ...item, slim });
        assert.ok(
          inside(item.head, column),
          `its head ${JSON.stringify(item.head)} in ${JSON.stringify(column)}`,
        );
        for (const h of [0, 0.3, 0.6, 0.9]) {
          const p = axisAt(view, gx, 10, h);
          assert.ok(inside(p, body), `h ${h}: ${JSON.stringify(p)} not in ${JSON.stringify(body)}`);
        }
      }
    });
  }
}

test("a figure at the middle of the screen stands upright: its boxes are as narrow as before", () => {
  const item = itemAt(HIGH_CLOSE, 10, 10);
  const box = bodyBox(item);
  const half = 0.34 * item.foot.ppu;
  assert.ok(Math.abs(box.r - box.l - 2 * half) < 1, `${box.r - box.l} px wide`);
  const [column] = screenBoxes({ ...item, slim: true });
  assert.ok(Math.abs(column.r - column.l - 2 * 0.16 * item.foot.ppu) < 1, `${column.r - column.l} px wide`);
});

// Seen from nearly straight above, a figure off the middle lies almost flat on the screen: its box holds it from
// its feet to its top and does not reach far past either end.
test("a figure lying nearly flat on the screen is held from end to end by a box no longer than it", () => {
  const view = { x: 10, y: 10, yaw: 0, tilt: 85 * DEG, dist: 7 };
  const item = itemAt(view, 14, 10.5);
  assert.ok(Math.abs(item.top.x - item.foot.x) > 5 * Math.abs(item.top.y - item.foot.y), "it lies flat");
  const box = bodyBox(item);
  for (const h of [0, 0.5, 1, 1.5]) assert.ok(inside(axisAt(view, 14, 10.5, h), box), `h ${h}`);
  const long = Math.abs(item.top.x - item.foot.x) + 2 * 0.34 * item.foot.ppu;
  assert.ok(box.r - box.l <= long + 1e-9, `${box.r - box.l} px for a figure ${long} px long`);
  const ends = [item.foot.x, item.top.x];
  for (const y of [box.t, box.b]) {
    const [l, r] = [box.l + shiftAt(box, y), box.r + shiftAt(box, y)];
    const near = l >= Math.min(...ends) - long && r <= Math.max(...ends) + long;
    assert.ok(near, `at y ${y.toFixed(0)} it spans ${l.toFixed(0)}..${r.toFixed(0)}, the figure ${ends}`);
  }
  const [column] = screenBoxes({ ...item, slim: true });
  assert.ok(inside(item.head, column), "its head hides what is behind it");
});

// Seen high and close, three figures in a column off the middle, the farthest first: the plates over the heads
// keep off the leaning bodies behind them (before, the middle one's plate lay on the upper body of the one behind).
const realBody = (view, gx, gy, box) => {
  for (let h = 0; h <= 1.5; h += 0.1) {
    const p = axisAt(view, gx, gy, h);
    const half = 0.26 * p.ppu;
    if (box.l < p.x + half && box.r > p.x - half && box.t < p.y && box.b > p.y) return h.toFixed(1);
  }
  return null;
};

for (const gx of [7.5, 12.5]) {
  for (const width of [60, 120]) {
    test(`in a leaning column at x ${gx} no plate ${width} px wide lies on a real body`, () => {
      for (const step of [0.8, 1]) {
        const ys = [9, 9 + step, 9 + 2 * step];
        const items = ys.map((y, i) => ({ id: "abc"[i], ...itemAt(HIGH_CLOSE, gx, y), width, height: 20 }));
        const spots = crowdPlates(items, { bounds: SIZE });
        for (const item of items) {
          const spot = spots.get(item.id);
          assert.notEqual(spot.where, "hidden", item.id);
          for (const [j, other] of items.entries()) {
            const h = other === item ? null : realBody(HIGH_CLOSE, gx, ys[j], spot.box);
            assert.equal(h, null, `step ${step}: ${item.id}'s plate (${spot.key}) on ${other.id} at h ${h}`);
          }
        }
      }
    });
  }
}

// A box leaning 0.5 px right for each px up, 20 px wide at its foot (y 200), from y 100 to 200.
const slanted = leaning(10, 100, 200, [500, 200], [550, 100]);

test("a leaning box holds what its slanted sides hold, and nothing in the corners of its upright bounds", () => {
  assert.ok(inside({ x: 545, y: 110 }, slanted) && !inside({ x: 505, y: 110 }, slanted));
  assert.ok(inside({ x: 502, y: 195 }, slanted) && !inside({ x: 545, y: 195 }, slanted));
  assert.ok(
    Math.abs(depthIn({ x: 525, y: 150 }, slanted) - 10) < 1e-9,
    "the middle is 10 px from both sides",
  );
  assert.ok(overlaps({ l: 540, r: 600, t: 90, b: 110 }, slanted), "a plate over its top end");
  assert.ok(!overlaps({ l: 470, r: 505, t: 90, b: 110 }, slanted), "a plate left of its top end");
  assert.ok(!overlaps({ l: 540, r: 600, t: 180, b: 200 }, slanted), "a plate right of its foot");
});

test("a tie across a leaning box runs inside it as far as it really does, and stops at its slanted side", () => {
  const across = { x1: 400, y1: 150, x2: 700, y2: 150 }; // the box spans x 515..535 at y 150
  assert.ok(Math.abs(insideOf(across, slanted) - 20) < 1e-9);
  const stop = stopAt({ x: 400, y: 150 }, { x: 525, y: 150 }, slanted);
  assert.ok(stop.x < 515 && stop.x > 513, `stops at ${stop.x}`);
});
