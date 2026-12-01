// The figure dev page's ?cast= address (web/dev/figures-server.js castOf, stateOf): any catalogue figures in a
// row in place of the fixed CAST. Run by test_figures_dev_page.py (pytest), so `make check` runs it.
import assert from "node:assert/strict";
import { test } from "node:test";
import { CAST, castOf, stateOf } from "../../../web/dev/figures-server.js";

const catalog = {
  figures: { "karnholt-vale/lord": {}, "runaway-bestiary/roman": {}, "runaway-bestiary/nina": {} },
  items: { longsword: { skin: "longsword-paladin" }, quarterstaff: { skin: "staff" }, dagger: { skin: "d" } },
};

test("without cast the page shows its fixed cast", () => {
  assert.equal(castOf(""), CAST);
  assert.equal(castOf("?knot=line"), CAST);
});

test("cast names figures by catalogue key: the name is the key's last part, neutral, empty hands", () => {
  const rows = castOf("?cast=karnholt-vale/lord,runaway-bestiary/roman");
  assert.deepEqual(rows, [
    ["lord", "lord", "karnholt-vale/lord", "neutral", {}],
    ["roman", "roman", "runaway-bestiary/roman", "neutral", {}],
  ]);
  const s = stateOf(catalog, rows);
  assert.deepEqual(
    s.figures.map((f) => [f.id, f.model, f.side, f.holds]),
    [
      ["lord", "karnholt-vale/lord", "neutral", {}],
      ["roman", "runaway-bestiary/roman", "neutral", {}],
    ],
  );
});

test("hold puts that item in every right hand", () => {
  const s = stateOf(catalog, castOf("?cast=karnholt-vale/lord,runaway-bestiary/roman&hold=longsword"));
  for (const f of s.figures) {
    assert.deepEqual(f.holds, { right: { item: "longsword", skin: "longsword-paladin" } });
  }
});

test("a key the catalogue does not know is an error, never left out", () => {
  assert.throws(() => stateOf(catalog, castOf("?cast=karnholt-vale/nobody")), /karnholt-vale\/nobody/);
  assert.throws(() => stateOf(catalog, castOf("?cast=karnholt-vale/lord&hold=pie")), /pie/);
});

test("the same last part twice gets its own id", () => {
  const ids = castOf("?cast=a/lord,b/lord").map(([id]) => id);
  assert.deepEqual(ids, ["lord", "lord-2"]);
});
