// The figures' dev page can stand figures in a line or a knot (the name plates of figures that stand close).
import { test } from "node:test";
import assert from "node:assert/strict";
import { KNOTS, standIn } from "../../web/dev/figures-knots.js";

const cast = () => ({
  v: 3,
  figures: ["roman", "nina", "nib", "gorp", "folio"].map((id, i) => ({ id, cell: [2 + i * 2, 6] })),
});

test("standing figures moves the named ones to their squares and the rest far off", () => {
  const s = standIn(cast(), { roman: [14, 8], nina: [15, 8] });
  const at = Object.fromEntries(s.figures.map((f) => [f.id, f.cell]));
  assert.deepEqual(at.roman, [14, 8]);
  assert.deepEqual(at.nina, [15, 8]);
  assert.equal(at.nib[1], 1);
  assert.equal(at.gorp[1], 1);
  assert.notDeepEqual(at.nib, at.gorp);
  assert.equal(s.v, 4);
});

test("standing figures leaves the snapshot it was given as it was", () => {
  const before = cast();
  standIn(before, { roman: [14, 8] });
  assert.deepEqual(before.figures[0].cell, [2, 6]);
});

test("a named knot is a set of squares no two of which are the same", () => {
  for (const [name, cells] of Object.entries(KNOTS)) {
    const keys = Object.values(cells).map((c) => c.join(","));
    assert.equal(new Set(keys).size, keys.length, name);
  }
  assert.ok(KNOTS.knot && KNOTS.line && KNOTS.pie && KNOTS.ladder);
});

test("an unknown figure in the squares is an error, never skipped", () => {
  assert.throws(() => standIn(cast(), { nobody: [1, 1] }), /nobody/);
});
