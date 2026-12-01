// Name plates when figures stand close (play-1 finding 11, fix-3 low 13): every figure on the screen keeps a
// readable plate; no plate over another or over a figure's body when a free place exists; a plate touches its
// figure or is tied to it; a plate keeps its place until it must move.
import { test } from "node:test";
import assert from "node:assert/strict";
import { crowdPlates, spotBox } from "../../web/js/board/figures/plate-crowd.js";

// A figure whose base front is at (x, y) on the screen, its head 70 px over it, 60 px per square.
const fig = (id, x, y, more = {}) => ({
  id,
  foot: { x, y, ppu: 60 },
  top: { x, y: y - 70 },
  width: 60,
  height: 20,
  ...more,
});

const SIZE = { w: 1200, h: 800 };
const crowd = (items, opts = {}) => crowdPlates(items, { bounds: SIZE, ...opts });

const overlaps = (a, b) => a.l < b.r && a.r > b.l && a.t < b.b && a.b > b.t;
const body = (f) => ({ l: f.foot.x - 20, r: f.foot.x + 20, t: f.top.y, b: f.foot.y });

function noPlateOverPlate(spots) {
  const shown = [...spots.values()].filter((s) => s.where !== "hidden");
  for (const a of shown) {
    for (const b of shown) assert.ok(a === b || !overlaps(a.box, b.box), "two plates overlap");
  }
}

test("a figure standing alone keeps its plate just under its base, untied", () => {
  const spot = crowd([fig("nib", 300, 300)]).get("nib");
  assert.equal(spot.where, "below");
  assert.ok(spot.box.t >= 300 && spot.box.t <= 306, `top ${spot.box.t}`);
  assert.equal((spot.box.l + spot.box.r) / 2, 300);
  assert.equal(spot.tied, false);
});

test("in a column the back figure's plate keeps off the body in front and stays shown", () => {
  const items = [fig("roman", 200, 200), fig("nina", 200, 260)];
  const spots = crowd(items);
  assert.equal(spots.get("nina").where, "below");
  assert.notEqual(spots.get("roman").where, "hidden");
  assert.ok(!overlaps(spots.get("roman").box, body(items[1])), "Roman's plate is on Nina");
});

test("a tight column of three keeps every plate, none over another", () => {
  const items = [fig("roman", 200, 200), fig("nina", 200, 220), fig("gorp", 200, 240)];
  const spots = crowd(items);
  for (const f of items) assert.notEqual(spots.get(f.id).where, "hidden", f.id);
  noPlateOverPlate(spots);
});

test("four in a knot seen from low keep four plates, none over a plate or a body", () => {
  const items = [fig("roman", 200, 200), fig("nina", 250, 200), fig("nib", 200, 240), fig("gorp", 250, 240)];
  const spots = crowd(items);
  noPlateOverPlate(spots);
  for (const f of items) {
    const spot = spots.get(f.id);
    assert.notEqual(spot.where, "hidden", f.id);
    for (const o of items) {
      if (o !== f) assert.ok(!overlaps(spot.box, body(o)), `${f.id}'s plate on ${o.id}`);
    }
  }
});

test("a plate away from its figure is tied to it; a plate that touches is not", () => {
  const items = [fig("roman", 200, 200), fig("nina", 200, 220), fig("gorp", 200, 240)];
  for (const spot of crowd(items).values()) {
    const cx = (spot.box.l + spot.box.r) / 2;
    const touches = Math.abs(cx - spot.anchor.x) < (spot.box.r - spot.box.l) / 2 - 4;
    const near = spot.where === "below" ? spot.box.t - spot.anchor.y < 8 : spot.anchor.y - spot.box.b < 18;
    assert.equal(spot.tied, !(touches && near), spot.key);
  }
});

test("the speaking plate is raised and wins its place", () => {
  const spots = crowd([fig("roman", 200, 200, { speaking: true }), fig("nina", 200, 160)]);
  assert.equal(spots.get("roman").where, "above");
  assert.ok(!overlaps(spots.get("nina").box, spots.get("roman").box));
});

test("the current fighter's plate is placed before the others", () => {
  // Both want the same place under them; the one whose turn it is keeps it.
  const a = fig("nib", 200, 300, { turn: true });
  const b = fig("gorp", 230, 300);
  const spots = crowd([b, a]);
  assert.equal(spots.get("nib").key, "below:0:0");
  assert.notEqual(spots.get("gorp").key, "below:0:0");
});

test("figures side by side keep both plates just below", () => {
  const spots = crowd([fig("nib", 100, 300), fig("gorp", 220, 300)]);
  assert.deepEqual([spots.get("nib").key, spots.get("gorp").key], ["below:0:0", "below:0:0"]);
});

test("a plate keeps its place while a body edge only brushes it, and moves when it must", () => {
  const roman = fig("roman", 200, 200);
  const first = crowd([roman, fig("nina", 260, 260)]).get("roman");
  assert.equal(first.key, "below:0:0");
  const before = new Map([["roman", first.key]]);
  // Nina's side brushes the plate's edge: Roman's plate stays where it was.
  const brushed = crowd([roman, fig("nina", 249, 260)], { before }).get("roman");
  assert.equal(brushed.key, first.key);
  // Nina stands right in front: it must move.
  const covered = crowd([roman, fig("nina", 200, 250)], { before }).get("roman");
  assert.notEqual(covered.key, first.key);
});

test("a plate goes back under its figure once the place there is free", () => {
  const before = new Map([["nib", "above:0:0"]]);
  assert.equal(crowd([fig("nib", 300, 300)], { before }).get("nib").key, "below:0:0");
});

test("a plate under a page part kept clear finds another place, and hides only when there is none", () => {
  const blocked = [{ l: 250, r: 350, t: 300, b: 330 }];
  const spot = crowd([fig("nib", 300, 300)], { blocked }).get("nib");
  assert.notEqual(spot.where, "hidden");
  assert.ok(!overlaps(spot.box, blocked[0]));
  const everywhere = [{ l: 0, r: 1200, t: 0, b: 800 }];
  assert.equal(crowd([fig("nib", 300, 300)], { blocked: everywhere }).get("nib").where, "hidden");
});

test("a plate stays on the canvas when a free place there exists", () => {
  const spot = crowd([fig("nib", 300, 790)]).get("nib");
  assert.ok(spot.box.b <= SIZE.h, `bottom ${spot.box.b}`);
});

test("spotBox gives the same box as the placement, so a plate can ease between two places", () => {
  const item = fig("nib", 300, 300);
  const spot = crowd([item]).get("nib");
  assert.deepEqual(spotBox(item, spot.key), spot.box);
  const above = spotBox(item, "above:0:0");
  assert.ok(above.b <= item.top.y);
});

test("a dozen figures in a block: every plate shown, none over another", () => {
  const items = [];
  for (let i = 0; i < 12; i++) items.push(fig(`f${i}`, 300 + (i % 4) * 45, 300 + Math.floor(i / 4) * 30));
  const spots = crowd(items);
  for (const f of items) assert.notEqual(spots.get(f.id).where, "hidden", f.id);
  noPlateOverPlate(spots);
  // The next frame, from these places: every plate keeps its place (calm). Its speed is in the notes (R30).
  const next = crowd(items, { before: new Map([...spots].map(([id, s]) => [id, s.key])) });
  for (const f of items) assert.equal(next.get(f.id).key, spots.get(f.id).key, f.id);
});

test("close up, a plate in a column steps beside the body in front instead of lying on it", () => {
  // Seen from high and close (dev page, the row along its length): bodies are wider than any plate.
  const near = (id, y) => ({
    ...fig(id, 670, y),
    foot: { x: 670, y, ppu: 184 },
    top: { x: 670, y: y - 240 },
  });
  const items = [near("roman", 210), near("nina", 383), near("folio", 600), near("nib", 800)];
  const spots = crowd(items);
  const wide = (f) => ({ l: 670 - 0.34 * 184, r: 670 + 0.34 * 184, t: f.top.y, b: f.foot.y });
  for (const f of items) {
    for (const o of items) {
      if (o !== f) assert.ok(!overlaps(spots.get(f.id).box, wide(o)), `${f.id}'s plate on ${o.id}`);
    }
  }
  assert.equal(spots.get("nina").tied, true);
});

test("a tie never ends on another figure: a back figure's plate is tied to the part of it still seen", () => {
  // Seen from high behind a column: Roman's base lies behind Nina's body, only his upper body shows.
  const at = (id, foot, top) => ({
    ...fig(id, 590, foot),
    foot: { x: 590, y: foot, ppu: 180 },
    top: { x: 590, y: top },
  });
  const items = [at("roman", 229, -40), at("nina", 383, 142), at("folio", 560, 362), at("nib", 780, 600)];
  const spots = crowd(items);
  const wide = (f) => ({ l: 590 - 0.34 * 180, r: 590 + 0.34 * 180, t: f.top.y, b: f.foot.y });
  for (const f of items) {
    const spot = spots.get(f.id);
    assert.notEqual(spot.where, "hidden", f.id);
    for (const o of items) {
      if (o === f || o.foot.y < f.foot.y) continue;
      const inside = (p) => p.x > wide(o).l && p.x < wide(o).r && p.y > wide(o).t && p.y < wide(o).b;
      assert.ok(!inside(spot.anchor), `${f.id}'s plate is tied to ${o.id}`);
    }
  }
  assert.equal(spots.get("roman").where, "beside");
});

test("a plate tied to a figure seen only behind a nearer one is marked covered", () => {
  const at = (id, foot, top) => ({
    ...fig(id, 590, foot),
    foot: { x: 590, y: foot, ppu: 180 },
    top: { x: 590, y: top },
  });
  const items = [at("roman", 229, -40), at("nina", 383, 142), at("folio", 560, 362)];
  const spots = crowd(items);
  assert.equal(spots.get("roman").covered, false);
  assert.equal(spots.get("folio").covered, false);
  // Gorp stands right behind Nina and is no taller: every point of him is behind her.
  const gorp = at("gorp", 370, 200);
  const hidden = crowd([...items, gorp]).get("gorp");
  assert.equal(hidden.tied, true);
  assert.equal(hidden.covered, true);
});

test("a plate that has just moved holds its new place a moment, even when the old one is free again", () => {
  const before = new Map([["nib", "above:0:0"]]);
  const held = new Set(["nib"]);
  assert.equal(crowd([fig("nib", 300, 300)], { before, held }).get("nib").key, "above:0:0");
  // ...unless the place it holds gets covered.
  const tall = { ...fig("gorp", 300, 240), top: { x: 300, y: 120 } }; // stands behind Nib, over his head
  const covered = crowd([fig("nib", 300, 300), tall], { before, held }).get("nib");
  assert.notEqual(covered.key, "above:0:0");
});
