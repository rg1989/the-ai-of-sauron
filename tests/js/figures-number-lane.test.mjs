// The floating "-3" / "+5" rises clear of the name plates (fix-3 low 13: plates and numbers in a knot).
import { test } from "node:test";
import assert from "node:assert/strict";
import { numberAnchor, numberLane, numberSide, riseFrom } from "../../web/js/board/figures/numbers.js";

const top = { x: 300, y: 200, ppu: 60 };
const overlaps = (a, b) => a.l < b.r && a.r > b.l && a.t < b.b && a.b > b.t;

test("with no plate near, the number rises right of the head as before", () => {
  const lane = numberLane(top, "-3", []);
  assert.equal(lane.dx, numberSide(top.ppu));
});

test("a plate right of the head sends the number to the left", () => {
  const plate = { l: 305, r: 380, t: 150, b: 172 };
  const lane = numberLane(top, "-3", [plate]);
  assert.ok(lane.dx < 0, `dx ${lane.dx}`);
  assert.ok(!overlaps(lane.box, plate));
});

test("plates on both sides send the number further out, never onto a plate", () => {
  const plates = [
    { l: 305, r: 380, t: 150, b: 172 },
    { l: 220, r: 296, t: 150, b: 172 },
  ];
  const lane = numberLane(top, "+12", plates);
  for (const p of plates) assert.ok(!overlaps(lane.box, p));
});

test("the lane's box covers the whole rise of the number", () => {
  const lane = numberLane(top, "-3", []);
  assert.ok(lane.box.b >= top.y && lane.box.t < top.y - 30);
});

test("a number rises clear of the other figures' bodies when a free lane exists", () => {
  // Folio stands right of Nib's head: Nib's "-2" must not rise over Folio, or it reads as Folio's.
  const folio = { l: 310, r: 400, t: 120, b: 260 };
  const lane = numberLane(top, "-2", [], [folio]);
  assert.ok(!overlaps(lane.box, folio), `lane ${JSON.stringify(lane.box)}`);
});

test("a number keeps off a plate before it keeps off a body", () => {
  const right = { l: 310, r: 400, t: 120, b: 260 };
  const left = { l: 150, r: 296, t: 100, b: 210 };
  const plates = [{ l: 180, r: 296, t: 150, b: 172 }];
  const lane = numberLane(top, "-2", plates, [right, left]);
  for (const p of plates) assert.ok(!overlaps(lane.box, p));
});

test("a number rises over its figure's head while that head is seen", () => {
  const plate = { l: 270, r: 330, t: 300, b: 320 };
  assert.deepEqual(numberAnchor(top, null), top);
  assert.deepEqual(numberAnchor(top, { plate, byHead: true }), top);
});

test("a number of a figure whose head is hidden rises right beside its name plate", () => {
  // Nib ducks behind Gorp: a "-2" at the empty place of his head would read as the figure in front.
  const plate = { l: 270, r: 330, t: 300, b: 320 };
  const at = numberAnchor(top, { plate, byHead: false });
  const lane = numberLane(at, "-2", [plate]);
  assert.ok(lane.box.l >= plate.r && lane.box.l - plate.r < 12, `lane ${JSON.stringify(lane.box)}`);
  assert.ok(lane.box.b >= plate.t && lane.box.b <= plate.b + 2, `lane ${JSON.stringify(lane.box)}`);
});

test("a number keeps the place it rises from for its whole rise, though the head comes out again", () => {
  const plate = { l: 270, r: 330, t: 300, b: 320 };
  const one = {};
  const hidden = riseFrom(one, top, { mark: () => ({ plate, byHead: false }) });
  const later = riseFrom(one, top, { mark: () => ({ plate, byHead: true }) });
  assert.deepEqual(later, hidden);
  assert.notDeepEqual(later, top);
});
