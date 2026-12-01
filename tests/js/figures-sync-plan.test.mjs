import assert from "node:assert/strict";
import test from "node:test";

import { downOf, planGround, planSync, shownFigures } from "../../web/js/board/figures/sync-plan.js";

const fig = (id, extra = {}) => ({ id, zone: "thimblewick", cell: [1, 1], status: "here", ...extra });

test("the figures shown are the party zone's, never the gone ones", () => {
  const state = {
    zone: "thimblewick",
    figures: [fig("nib"), fig("snikk", { zone: "underburrow" }), fig("old", { status: "gone" })],
  };
  assert.deepEqual(
    shownFigures(state).map((f) => f.id),
    ["nib"],
  );
  assert.deepEqual(shownFigures({ zone: "x" }), []);
});

test("new figures are added, known ones updated", () => {
  const state = { zone: "thimblewick", figures: [fig("nib"), fig("gorp")] };
  const plan = planSync(new Map([["nib", { busy: false }]]), state, "thimblewick");
  assert.deepEqual(
    plan.add.map((f) => f.id),
    ["gorp"],
  );
  assert.deepEqual(
    plan.update.map((f) => f.id),
    ["nib"],
  );
  assert.deepEqual(plan.gone, []);
  assert.equal(plan.newZone, false);
});

test("a figure a cue is playing is left to its cue", () => {
  const state = { zone: "thimblewick", figures: [fig("nib")] };
  const plan = planSync(new Map([["nib", { busy: true }]]), state, "thimblewick");
  assert.deepEqual(plan.update, []);
  assert.deepEqual(plan.busy, ["nib"]);
});

test("a figure that left without a cue goes, but one whose cue still plays stays for it", () => {
  const state = { zone: "thimblewick", figures: [] };
  const known = new Map([
    ["nib", { busy: false }],
    ["gorp", { busy: true }],
  ]);
  const plan = planSync(known, state, "thimblewick");
  assert.deepEqual(plan.gone, ["nib"]);
  assert.deepEqual(plan.busy, ["gorp"]);
});

test("a new zone is a new board: every figure of the old one goes", () => {
  const state = { zone: "underburrow", figures: [fig("snikk", { zone: "underburrow" })] };
  const known = new Map([
    ["nib", { busy: false }],
    ["gorp", { busy: true }],
  ]);
  const plan = planSync(known, state, "thimblewick");
  assert.equal(plan.newZone, true);
  assert.deepEqual(plan.gone.sort(), ["gorp", "nib"]);
  assert.deepEqual(
    plan.add.map((f) => f.id),
    ["snikk"],
  );
});

test("ground items of the zone are added and the ones gone are removed", () => {
  const state = {
    zone: "thimblewick",
    ground: [
      { id: "g1", zone: "thimblewick", cell: [1, 1], item: "pie" },
      { id: "g2", zone: "underburrow", cell: [1, 1], item: "pie" },
    ],
  };
  const plan = planGround(new Set(["g9"]), state);
  assert.deepEqual(
    plan.add.map((g) => g.id),
    ["g1"],
  );
  assert.deepEqual(plan.gone, ["g9"]);
  assert.deepEqual(planGround(new Set(), {}).add, []);
});

test("a hero, a friend or a person at 0 HP is down: the snapshot has no down field", () => {
  assert.equal(downOf(fig("roman", { side: "hero", kind: "wizard", hp: 0, max_hp: 9 })), true);
  assert.equal(downOf(fig("folio", { side: "friend", kind: "person", hp: 0, max_hp: 6 })), true);
  assert.equal(downOf(fig("mayor", { side: "neutral", kind: "person", hp: 0, max_hp: 4 })), true);
  assert.equal(downOf(fig("crumpet", { side: "friend", kind: "giant-badger", hp: 0, max_hp: 9 })), true);
  assert.equal(downOf(fig("roman", { side: "hero", kind: "wizard", hp: 3, max_hp: 9 })), false);
});

test("a creature at 0 HP is caught (its burst follows), not down", () => {
  assert.equal(downOf(fig("nib", { side: "foe", kind: "kobold", hp: 0, max_hp: 5 })), false);
  assert.equal(downOf(fig("snikk", { side: "neutral", kind: "kobold", hp: 0, max_hp: 5 })), false);
});

test("a down field, when a snapshot has one, is the answer", () => {
  assert.equal(downOf(fig("roman", { side: "hero", hp: 4, max_hp: 9, down: true })), true);
  assert.equal(downOf(fig("roman", { side: "hero", hp: 0, max_hp: 9, down: false })), false);
  assert.equal(downOf(fig("sign", {})), false); // no hit points told: standing
});

test("a figure that left the party's sight fades out quietly: never gone with a warning, never a burst", () => {
  const fog = { seen: "80", known: "c0" };
  const state = { zone: "thimblewick", figures: [fig("nib")], map: { fog } };
  const known = new Map([
    ["nib", { busy: false }],
    ["professor", { busy: false }],
  ]);
  const plan = planSync(known, state, "thimblewick");
  assert.deepEqual(plan.unseen, ["professor"]);
  assert.deepEqual(plan.gone, []);
});

test("with no fog in the snapshot a figure that left with no cue is gone (and the board warns)", () => {
  const state = { zone: "thimblewick", figures: [] };
  const plan = planSync(new Map([["nib", { busy: false }]]), state, "thimblewick");
  assert.deepEqual(plan.gone, ["nib"]);
  assert.deepEqual(plan.unseen, []);
});

test("a figure that comes into sight is added (it fades in)", () => {
  const state = { zone: "thimblewick", figures: [fig("professor")], map: { fog: { seen: "", known: "" } } };
  const plan = planSync(new Map(), state, "thimblewick");
  assert.deepEqual(
    plan.add.map((f) => f.id),
    ["professor"],
  );
});
