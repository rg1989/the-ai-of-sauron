// Where the camera looks when a fight starts and at each turn (ui/fight-fit.js): every fighter's whole figure and
// its plate stand on the free part of the screen (under the top band, over the bottom bar, clear of the party cards
// and the roll card). It pans first; when they do not all fit at the present distance it moves back a little; a turn
// may come back toward the distance the fight opened at, never nearer. Split from framing.test.mjs (300 lines).
import { test } from "node:test";
import assert from "node:assert/strict";
import { distFor } from "../../web/js/board/camera.js";
import { fighterBox, fitFighters, fitsIn, plateReach, turnBegins } from "../../web/js/ui/fight-fit.js";

const size = { w: 1440, h: 900 };
const free = { l: 260, t: 150, r: 1424, b: 660 };
const map = { W: 40, H: 40 };
const view = { x: 20.5, y: 20.5, yaw: 0, tilt: (55 * Math.PI) / 180, dist: distFor(16, size) };
const far = distFor(60, size);
const plate = { w: 90, h: 22 };
const at = (x, y) => ({ x: x + 0.5, y: y + 0.5, top: 1.9, n: 1, plate });
const boxes = (v, fighters) => fighters.map((f) => fighterBox(v, size, f));
const allIn = (v, fighters) => boxes(v, fighters).every((b) => b && fitsIn(b, free));
const fit = (fighters, extra = {}) => fitFighters({ view, size, free, fighters, far, map, ...extra });
const middle = (list) => {
  const l = Math.min(...list.map((b) => b.l));
  const r = Math.max(...list.map((b) => b.r));
  const t = Math.min(...list.map((b) => b.t));
  const b = Math.max(...list.map((x) => x.b));
  return [(l + r) / 2, (t + b) / 2];
};

test("a fighter's box holds its head, its base and the plate under the base", () => {
  const box = fighterBox(view, size, at(20, 20));
  assert.ok(box.r - box.l >= plate.w);
  assert.ok(box.b - box.t > 2 * plate.h, "a figure is taller than its plate");
  const behind = fighterBox({ ...view, dist: 0.5, tilt: 0.45 }, size, at(20, 30));
  assert.equal(behind, null, "a figure behind the eye has no box");
});

test("at a turn, fighters all on the free part leave the camera alone", () => {
  assert.equal(fit([at(19, 20), at(21, 21)]), null);
});

test("at a fight's start the fighters stand in the screen's middle across and the free part's middle down", () => {
  const fighters = [at(19, 20), at(23, 21), at(21, 23)];
  const aim = fit(fighters, { always: true });
  const seen = { ...view, ...aim };
  assert.equal(aim.dist, view.dist);
  assert.ok(allIn(seen, fighters));
  const [cx, cy] = middle(boxes(seen, fighters));
  assert.ok(Math.abs(cx - size.w / 2) < 12, `x ${cx}`);
  assert.ok(Math.abs(cy - (free.t + free.b) / 2) < 12, `y ${cy}`);
});

test("a free part cut at the right (the roll card) moves them left only as far as it takes", () => {
  const fighters = [at(19, 20), at(23, 21), at(21, 23)];
  const narrow = { ...free, r: 800 };
  const aim = fitFighters({ view, size, free: narrow, fighters, far, map, always: true });
  const box = boxes({ ...view, ...aim }, fighters).reduce((u, b) => ({
    l: Math.min(u.l, b.l),
    r: Math.max(u.r, b.r),
  }));
  assert.ok(box.r <= narrow.r + 1, `right ${box.r}`);
  assert.ok(box.r > narrow.r - 12, `no farther left than it takes: right ${box.r}`);
});

test("a hero under the top band is brought onto the free part by a pan", () => {
  const fighters = [at(20, 17), at(21, 20)]; // the far one stands high on the screen
  assert.ok(!allIn(view, fighters));
  const aim = fit(fighters);
  assert.equal(aim.dist, view.dist);
  assert.ok(allIn({ ...view, ...aim }, fighters));
});

test("fighters too far apart for the present distance: the camera moves back a little, no more", () => {
  const fighters = [at(12, 16), at(30, 24)];
  const aim = fit(fighters);
  assert.ok(aim.dist > view.dist);
  assert.ok(allIn({ ...view, ...aim }, fighters));
  const less = { ...view, ...aim, dist: aim.dist / 1.12 };
  assert.ok(!allIn(fitAt(less, fighters), fighters), "a step nearer would not hold them all");
});

function fitAt(v, fighters) {
  const again = fitFighters({ view: v, size, free, fighters, far, map, always: true, grow: false });
  return { ...v, ...again };
}

test("never closer by itself: a camera already far back stays at its distance", () => {
  const back = { ...view, dist: view.dist * 2 };
  const aim = fitFighters({
    view: back,
    size,
    free,
    fighters: [at(19, 20), at(21, 20)],
    far,
    map,
    always: true,
  });
  assert.equal(aim.dist, back.dist);
});

test("in a corner of the map the look point stays on the map and the camera backs out instead", () => {
  const corner = { ...view, x: 2, y: 2 };
  const fighters = [at(0, 0), at(1, 0), at(3, 1), at(0, 2)];
  const aim = fitFighters({ view: corner, size, free, fighters, far, map, always: true });
  assert.ok(aim.x >= 0 && aim.y >= 0 && aim.x <= map.W && aim.y <= map.H);
  assert.ok(allIn({ ...corner, ...aim }, fighters));
});

test("the camera never goes past its farthest zoom, nor past three times as far as it stood", () => {
  const fighters = [at(0, 0), at(39, 39)];
  const aim = fit(fighters, { far: view.dist * 1.5 });
  assert.ok(aim.dist <= view.dist * 1.5 + 1e-9);
  const free0 = { l: 700, t: 440, r: 740, b: 460 }; // a free part too small for anyone
  const most = fitFighters({ view, size, free: free0, fighters: [at(20, 20)], far, map });
  assert.ok(most.dist <= view.dist * 3 + 1e-9, `dist ${most.dist}`);
});

test("the view the board really draws (tilted up out of a roof) is the one that is checked", () => {
  const fighters = [at(19, 20), at(21, 21)];
  const aimed = (v) => ({ ...v, tilt: (80 * Math.PI) / 180 });
  const aim = fitFighters({ view, size, free, fighters, far, map, aimed, always: true });
  const seen = aimed({ ...view, ...aim });
  assert.ok(boxes(seen, fighters).every((b) => fitsIn(b, free)));
});

test("a turn begins when the fight's round, place or fighter changes; the first one starts the fight", () => {
  const one = { round: 1, at: 0, current: "nib" };
  assert.equal(turnBegins(one, null), "start");
  assert.equal(turnBegins(one, one), null);
  assert.equal(turnBegins({ ...one }, one), null);
  assert.equal(turnBegins({ ...one, at: 1, current: "roman" }, one), "turn");
  assert.equal(turnBegins({ ...one, round: 2 }, one), "turn");
  assert.equal(turnBegins(null, one), null);
});

// The page parts themselves (with the gap kept round each) and an edge along the canvas's sides: a fighter is on the
// free part when its box is inside the edge and clear of every part, even beside the party cards above the free
// part's top (the free rectangle is where they are centred, not all the room there is).
const party = { l: 16, t: 16, r: 230, b: 430 };
const parts = [party, { l: 220, t: 700, r: 1220, b: 884 }];
const room = { parts, gap: 10, edge: 40 };
const clearOf = (v, fighters) =>
  boxes(v, fighters).every(
    (b) =>
      b &&
      b.l >= room.edge &&
      b.t >= room.edge &&
      b.r <= size.w - room.edge &&
      b.b <= size.h - room.edge &&
      parts.every((p) => b.r <= p.l - 10 || b.l >= p.r + 10 || b.b <= p.t - 10 || b.t >= p.b + 10),
  );

test("a fighter squeezed against the canvas's edge is framed again (after-slice critic finding 2)", () => {
  const fighters = [at(20, 20), at(21, 20)];
  const bar = { l: 220, t: 700, r: 1220, b: 884 };
  const open = { l: 0, t: 0, r: size.w, b: bar.t - 10 }; // the free part as it was measured, no edge
  const edged = { parts: [bar], gap: 10, edge: 40 };
  const aside = fitFighters({ view, size, free: open, fighters, far, map, always: true, ...edged });
  let edgy = null; // look so far right that the first fighter's box starts 10 to 35 px from the left edge
  for (let dx = 0; dx < 20 && !edgy; dx += 0.05) {
    const v = { ...view, ...aside, x: aside.x + dx };
    const box = boxes(v, fighters)[0];
    if (box.l > 10 && box.l < 35) edgy = v;
  }
  assert.ok(edgy, "a view with the fighter against the edge was found");
  assert.equal(
    fitFighters({ view: edgy, size, free: open, fighters, far, map }),
    null,
    "no edge: it counted",
  );
  const aim = fitFighters({ view: edgy, size, free: open, fighters, far, map, ...edged });
  assert.ok(aim, "framed again");
  assert.ok(boxes({ ...edgy, ...aim }, fighters).every((b) => b.l >= 40 && b.r <= size.w - 40));
});

test("a fighter clear of every page part but above the free part's top is on the free part", () => {
  const fighters = [at(20, 20), at(21, 20)];
  const top = { ...free, t: party.b + 10 }; // the party cards cut the free part from the top
  const aim = fitFighters({ view, size, free: top, fighters, far, map, always: true, ...room });
  let shown = null; // a little up the screen: above the free part's top, right of the cards
  for (let dy = -6; dy <= 6 && !shown; dy += 0.05) {
    const v = { ...view, ...aim, y: aim.y + dy };
    if (boxes(v, fighters).some((b) => b.t < top.t - 20) && clearOf(v, fighters)) shown = v;
  }
  assert.ok(shown, "the view is the case asked for");
  assert.equal(fitFighters({ view: shown, size, free: top, fighters, far, map, ...room }), null);
});

// After-slice critic finding 3: the distance only grew, so the figures ended up tiny. A turn may come back toward
// the distance the fight opened at (never nearer), when all the fighters fit there and it gains more than a step.
test("a turn comes back toward the fight's opening distance when all fit there", () => {
  const fighters = [at(19, 20), at(21, 21)];
  const back = { ...view, dist: view.dist * 1.8 };
  const aim = fitFighters({ view: back, size, free, fighters, far, map, base: view.dist });
  assert.ok(aim, "framed");
  assert.ok(Math.abs(aim.dist - view.dist) < 1e-9, `dist ${aim.dist} against ${view.dist}`);
  assert.ok(allIn({ ...back, ...aim }, fighters));
});

test("a turn never comes nearer than the fight's opening distance, nor for less than a step", () => {
  const fighters = [at(19, 20), at(21, 21)];
  const near = { ...view, dist: view.dist * 1.08 };
  assert.equal(fitFighters({ view: near, size, free, fighters, far, map, base: view.dist }), null);
  const wide = [at(12, 16), at(30, 24)];
  const back = { ...view, dist: view.dist * 3 };
  const aim = fitFighters({ view: back, size, free, fighters: wide, far, map, base: view.dist });
  const fitted = fitFighters({ view, size, free, fighters: wide, far, map });
  assert.ok(
    aim && Math.abs(aim.dist - fitted.dist) < 1e-9,
    "as far back as they need from the opening distance",
  );
  assert.ok(aim.dist > view.dist);
});

// A plate does not always hang right under its base: plate-crowd.js may put it a row lower, beside or over the head
// (the rematch at 1024 by 768: Nina's plate a row under her base, under her own turn bar). How far the plate as the
// page shows it reaches past the box fighterBox models is measured, and a fighter's box then reaches as far.
test("a plate shown past the modelled box makes the fighter's box reach as far", () => {
  const fighter = at(20, 20);
  const model = fighterBox(view, size, fighter);
  const shown = { l: model.l + 5, t: model.b + 2, r: model.r - 5, b: model.b + 30 }; // a row lower
  const reach = plateReach(model, shown);
  assert.deepEqual({ ...reach, b: Math.round(reach.b) }, { l: 0, t: 0, r: 0, b: 30 });
  const box = fighterBox(view, size, { ...fighter, reach });
  assert.ok(Math.abs(box.b - (model.b + 30)) < 1e-6);
  assert.equal(box.t, model.t);
  assert.equal(plateReach(model, null), null);
});
