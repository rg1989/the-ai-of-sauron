// The name plates of figures that stand close, second round (the critic's findings on the first build): a speaker
// near the top keeps a plate on the canvas; a tie ends on its own figure's head, never between horns on the figure
// behind; a far place costs more than a near one, so a plate comes back in; a hidden figure is tied to the part of
// it still seen, else the dashed tie stops at the edge of the figure in front; ties do not tangle.
import { test } from "node:test";
import assert from "node:assert/strict";
import { crowdPlates } from "../../web/js/board/figures/plate-crowd.js";
import { anchorOf, screenBoxes } from "../../web/js/board/figures/plate-spots.js";
import { tieLine } from "../../web/js/board/figures/plate-ease.js";

const SIZE = { w: 1200, h: 800 };
const crowd = (items, opts = {}) => crowdPlates(items, { bounds: SIZE, ...opts });
const fig = (id, x, y, more = {}) => ({
  id,
  foot: { x, y, ppu: 60 },
  top: { x, y: y - 70 },
  width: 60,
  height: 20,
  ...more,
});
const onCanvas = (box) => box.l >= 0 && box.t >= 0 && box.r <= SIZE.w && box.b <= SIZE.h;
const overlaps = (a, b) => a.l < b.r && a.r > b.l && a.t < b.b && a.b > b.t;

test("a speaker whose head is under a strip kept clear keeps a plate on the canvas", () => {
  const strip = { l: 0, r: 1200, t: 0, b: 85 };
  const item = fig("snikk", 500, 190, { top: { x: 500, y: 52 }, speaking: true, width: 90, height: 28 });
  const spot = crowd([item], { blocked: [strip] }).get("snikk");
  assert.notEqual(spot.where, "hidden");
  assert.ok(onCanvas(spot.box), `box ${JSON.stringify(spot.box)}`);
  assert.ok(!overlaps(spot.box, strip), "the plate is under the strip");
});

test("a speaker whose head is at the top edge keeps a whole plate on the canvas", () => {
  const item = fig("snikk", 500, 150, { top: { x: 500, y: 20 }, speaking: true, width: 90, height: 28 });
  const spot = crowd([item]).get("snikk");
  assert.notEqual(spot.where, "hidden");
  assert.ok(onCanvas(spot.box), `box ${JSON.stringify(spot.box)}`);
});

test("a place wholly off the canvas is never taken", () => {
  // Under the feet is off the bottom; the head is near the bottom edge too: the plate goes over the head.
  const item = fig("gorp", 600, 860, { top: { x: 600, y: 790 } });
  const spot = crowd([item]).get("gorp");
  assert.notEqual(spot.where, "hidden");
  assert.ok(spot.box.t < SIZE.h, `box ${JSON.stringify(spot.box)}`);
});

test("a tie from over the head ends on the head the board gives, not between horns", () => {
  const item = fig("nib", 300, 300, { head: { x: 302, y: 255 } });
  assert.deepEqual(anchorOf(item, "above:0:3"), { x: 302, y: 255 });
});

// Only beside the body is free: under the feet and over the head are kept clear.
const besideOnly = [
  { l: 0, r: 1200, t: 302, b: 800 },
  { l: 0, r: 1200, t: 0, b: 226 },
];

test("beside the body, the place next to it costs less than one a plate further out", () => {
  const spot = crowd([fig("roman", 300, 300)], { blocked: besideOnly }).get("roman");
  assert.ok(["beside:0:3", "beside:0:4"].includes(spot.key), spot.key);
});

test("a plate that went far out comes back next to its figure once that is free", () => {
  const before = new Map([["roman", "beside:0:6"]]);
  const spot = crowd([fig("roman", 300, 300)], { blocked: besideOnly, before }).get("roman");
  assert.ok(["beside:0:3", "beside:0:4"].includes(spot.key), spot.key);
});

// Seen low from behind a column: Roman in front; Nina right behind him, her head over his shoulders.
const column = () => [
  fig("roman", 600, 600, { top: { x: 600, y: 380 }, head: { x: 600, y: 410 } }),
  fig("nina", 600, 560, { top: { x: 600, y: 330 }, head: { x: 600, y: 360 } }),
];
// What a figure's body hides on the screen: narrower than the box plates keep off (plate-spots.js screenBoxes).
const inner = (f) => ({ l: f.foot.x - 0.26 * 60, r: f.foot.x + 0.26 * 60, t: f.top.y - 4, b: f.foot.y });
const inside = (p, b) => p.x > b.l && p.x < b.r && p.y > b.t && p.y < b.b;

test("a figure behind another is tied to a part of it seen, or by dashes that stop before the one in front", () => {
  const items = column();
  const over = { l: 0, r: 1200, t: 0, b: 328 }; // over her head is kept clear: her plate goes beside
  const spot = crowd(items, { blocked: [over] }).get("nina");
  assert.equal(spot.tied, true, spot.key);
  assert.ok(
    !inside(spot.anchor, inner(items[0])),
    `Nina's tie ends on Roman at ${JSON.stringify(spot.anchor)}`,
  );
});

test("a figure wholly behind another has a dashed tie that stops at the edge of the one in front", () => {
  const roman = fig("roman", 600, 600, { top: { x: 600, y: 380 }, head: { x: 600, y: 410 } });
  const nib = fig("nib", 600, 560, { top: { x: 600, y: 470 }, head: { x: 600, y: 490 } });
  const spot = crowd([roman, nib]).get("nib");
  assert.equal(spot.covered, true);
  assert.ok(
    !inside(spot.anchor, inner(roman)),
    `the dashes run onto Roman to ${JSON.stringify(spot.anchor)}`,
  );
  const line = tieLine(spot.box, spot.anchor);
  assert.ok(line, "a covered plate still has a tie");
});

const cross = (a, b) => {
  const side = (p, q, r) => Math.sign((q.x - p.x) * (r.y - p.y) - (q.y - p.y) * (r.x - p.x));
  const [p1, p2, p3, p4] = [
    { x: a.x1, y: a.y1 },
    { x: a.x2, y: a.y2 },
    { x: b.x1, y: b.y1 },
    { x: b.x2, y: b.y2 },
  ];
  return side(p1, p2, p3) * side(p1, p2, p4) < 0 && side(p3, p4, p1) * side(p3, p4, p2) < 0;
};

test("in a block seen from the side, ties stay short and never cross each other", () => {
  // Twelve figures, three deep, close up from low: the rows hide each other's bodies.
  const items = [];
  for (let i = 0; i < 12; i++) {
    const x = 400 + (i % 4) * 70;
    const y = 520 - Math.floor(i / 4) * 40;
    items.push({
      ...fig(`f${i}`, x, y, { width: i % 3 === 0 ? 150 : 70 }),
      foot: { x, y, ppu: 110 },
      top: { x, y: y - 160 },
      head: { x, y: y - 135 },
    });
  }
  const spots = crowd(items);
  const lines = [];
  for (const spot of spots.values()) {
    if (spot.where === "hidden" || !spot.tied) continue;
    const line = tieLine(spot.box, spot.anchor);
    if (!line) continue;
    const long = Math.hypot(line.x2 - line.x1, line.y2 - line.y1);
    assert.ok(long < 170, `${spot.key} tie ${long.toFixed(0)} px`);
    lines.push(line);
  }
  for (const a of lines) for (const b of lines) assert.ok(a === b || !cross(a, b), "two ties cross");
});

test("a head seen just over a nearer figure's head counts as seen (the air over a head hides nothing)", () => {
  const nina = fig("nina", 600, 560, { top: { x: 600, y: 330 }, head: { x: 600, y: 360 } });
  const romanHead = { x: 600, y: 328 }; // Roman stands behind her, his head just over hers
  for (const box of screenBoxes(nina)) assert.ok(!inside(romanHead, box), JSON.stringify(box));
});

// The row seen low from behind, as the dev page measured it (yaw 180, tilt 26, dist 7; 1340 x 857).
const behindRow = (bob) =>
  [
    {
      id: "roman",
      foot: { x: 670, y: 858.6, ppu: 292 },
      top: { x: 670, y: 362.7 },
      head: { x: 653, y: 442 },
    },
    { id: "nina", foot: { x: 670, y: 697.9, ppu: 243 }, top: { x: 670, y: 301 }, head: { x: 660, y: 359.5 } },
    {
      id: "folio",
      foot: { x: 670, y: 583.2, ppu: 209 },
      top: { x: 670, y: 283 + bob },
      head: { x: 670, y: 332 + bob },
    },
    {
      id: "nib",
      foot: { x: 670, y: 497.1, ppu: 182 },
      top: { x: 670, y: 256.9 },
      head: { x: 668, y: 301.7 },
    },
    {
      id: "gorp",
      foot: { x: 670, y: 430.2, ppu: 162 },
      top: { x: 670, y: 216.8 },
      head: { x: 659, y: 265.2 },
    },
  ].map((item) => ({ width: 48, height: 21, ...item }));

test("a head that moves a little at the edge of a nearer figure keeps every plate where it is", () => {
  // Folio hovers behind Nina, his head at the edge of her shoulders. A flier's own bob is left out of its points
  // (screen.js); what is left is a few px of idle motion, which must not move any plate.
  const changes = new Map();
  let before = new Map();
  for (let frame = 0; frame < 120; frame++) {
    const spots = crowdPlates(behindRow(4 * Math.sin(frame / 6)), { before, bounds: { w: 1340, h: 857 } });
    for (const [id, spot] of spots) {
      if (before.has(id) && before.get(id) !== spot.key) changes.set(id, (changes.get(id) || 0) + 1);
    }
    before = new Map([...spots].map(([id, s]) => [id, s.key]));
  }
  for (const [id, n] of changes) assert.ok(n <= 1, `${id} changed place ${n} times`);
});

test("a nearer figure hides behind its head only as wide as a head, and its body under the shoulders", () => {
  const nina = { ...fig("nina", 600, 760), foot: { x: 600, y: 760, ppu: 200 }, top: { x: 600, y: 330 } };
  const [head, body] = screenBoxes({ ...nina, head: { x: 600, y: 390 }, slim: true });
  assert.ok(head.r - head.l < body.r - body.l, "the head is as wide as the body");
  assert.ok(!inside({ x: 650, y: 370 }, head), "a point beside her head counts as hidden");
  assert.ok(inside({ x: 600, y: 370 }, head), "a point right behind her head counts as seen");
  assert.ok(inside({ x: 640, y: 600 }, body), "a point behind her body counts as seen");
  assert.ok(head.t > 330 && head.t < 390, `the air over her head hides from ${head.t}`);
  // A point just over her shoulders, in front of the head's lower edge, is as hidden as one under them.
  const seam = { x: 600 + 0.1 * 200, y: body.t - 1 };
  assert.ok(inside(seam, head) && seam.y < body.t && head.b - seam.y > 10, "a seam at her shoulders");
});

test("a figure with no head of its own (a book, a statue) hides as wide at the top as at its body", () => {
  const folio = { ...fig("folio", 600, 760), foot: { x: 600, y: 760, ppu: 200 }, top: { x: 600, y: 330 } };
  const [top, body] = screenBoxes({ ...folio, head: { x: 600, y: 390 } });
  assert.equal(top.r - top.l, body.r - body.l);
});

test("a plate says whether a number may rise over its figure's head: alone and seen, not in a knot", () => {
  const alone = crowd([fig("gorp", 900, 600)]);
  assert.equal(alone.get("gorp").byHead, true);
  // Nib right behind Roman: their bodies touch, Nib's head is hidden; a "-2" rises by each one's plate.
  const roman = fig("roman", 600, 600, { top: { x: 600, y: 380 }, head: { x: 600, y: 410 } });
  const nib = fig("nib", 600, 560, { top: { x: 600, y: 470 }, head: { x: 600, y: 490 } });
  const knot = crowd([roman, nib]);
  assert.equal(knot.get("roman").byHead, false);
  assert.equal(knot.get("nib").byHead, false);
});

test("which figure stands in front goes by its depth from the camera, not by how low its base is", () => {
  // Seen from high, a figure's base point can lie higher on the screen than one behind it (or a flier's book in
  // front can hide a figure whose base is lower). The nearer figure's plate is placed first and keeps the place.
  const folio = fig("folio", 305, 290);
  folio.foot.depth = 4;
  const nib = fig("nib", 250, 300);
  nib.foot.depth = 5;
  const spots = crowd([nib, folio]);
  assert.equal(spots.get("folio").key, "below:0:0");
  assert.notEqual(spots.get("nib").key, "below:0:0");
});

test("two plates keep a px or two apart, never just touching", () => {
  const spots = crowd([fig("nib", 300, 300), fig("gorp", 361, 300)]);
  const [a, b] = [spots.get("nib").box, spots.get("gorp").box];
  const apart = Math.max(b.l - a.r, a.l - b.r, b.t - a.b, a.t - b.b);
  assert.ok(apart >= 2, `${apart} px apart`);
});
