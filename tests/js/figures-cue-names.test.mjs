// Nothing happens without a picture: every cue of the one list both sides read (web/js/board/figures/cues.json) has
// its handler on the board, and the board plays no cue that is not in the list. The Python side checks that the
// server sends only these (tests/table/test_cue_names.py).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import { CUES } from "../../web/js/board/figures/cue-rules.js";
import { CUE_NAMES } from "../../web/js/board/figures/cues.js";

const list = JSON.parse(
  readFileSync(new URL("../../web/js/board/figures/cues.json", import.meta.url), "utf8"),
);

test("every cue of the list has a handler on the board", () => {
  const missing = Object.keys(list.cues).filter((name) => !CUE_NAMES.includes(name));
  assert.deepEqual(missing, [], `cues with no handler: ${missing.join(", ")}`);
});

test("the board plays only the cues of the list, and checks beats against the same names", () => {
  assert.deepEqual([...CUE_NAMES].sort(), Object.keys(list.cues).sort());
  assert.deepEqual([...CUES].sort(), Object.keys(list.cues).sort());
});

test("the heal is a cue, and the quiet names are no cue", () => {
  assert.ok(CUE_NAMES.includes("heal") && CUE_NAMES.includes("down"));
  for (const name of Object.keys(list.quiet)) assert.ok(!CUE_NAMES.includes(name), name);
});

test("no name is listed twice in the file (JSON would keep only the last)", () => {
  const raw = readFileSync(new URL("../../web/js/board/figures/cues.json", import.meta.url), "utf8");
  const names = [...raw.matchAll(/^ {4}"([a-z_]+)":/gm)].map((m) => m[1]);
  const twice = names.filter((name, i) => names.indexOf(name) !== i);
  assert.deepEqual(twice, [], `listed twice: ${twice.join(", ")}`);
});
