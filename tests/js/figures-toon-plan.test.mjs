import assert from "node:assert/strict";
import test from "node:test";

import {
  STRIPS,
  flyerOf,
  frameAt,
  hitLooks,
  kindOf,
  missLooks,
  popAt,
} from "../../web/js/board/figures/toon-plan.js";

const names = (list) => list.map((one) => one.look);

test("every strip fits the software screen: a frame of 256 px at most, a strip of 2048 px at most", () => {
  for (const [name, s] of Object.entries(STRIPS)) {
    assert.ok(s.size <= 256, name);
    assert.ok(s.frames * s.size <= 2048, name);
    assert.ok(s.frames >= 1 && s.ms > 0, name);
  }
});

test("a strip plays its frames in order over its time and then is over", () => {
  const { frames, ms } = STRIPS.pow;
  assert.equal(frameAt("pow", -10), -1, "not started");
  assert.equal(frameAt("pow", 0), 0);
  assert.equal(frameAt("pow", ms - 1), frames - 1);
  assert.equal(frameAt("pow", ms), -1, "over");
  let last = 0;
  for (let t = 0; t < ms; t += 7) {
    const i = frameAt("pow", t);
    assert.ok(i >= last && i < frames);
    last = i;
  }
  assert.equal(frameAt("pow", ms * 2, ms * 3), frames - 1, "a longer time holds the last frame");
});

test("a pop grows past its size and settles", () => {
  assert.ok(popAt(0) < 0.5);
  const peak = Math.max(...[0.1, 0.15, 0.2, 0.25].map(popAt));
  assert.ok(peak > 1.1, `peak ${peak}`);
  assert.ok(Math.abs(popAt(0.6) - 1) < 0.03);
  assert.ok(Math.abs(popAt(1) - 1) < 0.03);
});

test("the kind of a blow is read from the use and the weapon's damage type", () => {
  assert.equal(kindOf("blade"), "cut");
  assert.equal(kindOf("axe"), "cut");
  assert.equal(kindOf("axe", "bludgeoning"), "smash", "a mace or a flail");
  assert.equal(kindOf("blade", "piercing"), "cut", "a shortsword's blow is still a blade's slash");
  assert.equal(kindOf("staff"), "smash");
  assert.equal(kindOf("dagger"), "pierce");
  assert.equal(kindOf("spear"), "pierce");
  assert.equal(kindOf("bow"), "shot");
  assert.equal(kindOf("thrown"), "throw");
  assert.equal(kindOf("food"), "food");
  assert.equal(kindOf("spell"), "spell");
  assert.equal(kindOf("claws"), "claws");
  assert.equal(kindOf("bite"), "bite");
  for (const use of ["shield", "unarmed", "slam"]) assert.equal(kindOf(use), "smash");
  assert.throws(() => kindOf("banana"), /use/);
});

test("a hit draws its cartoon: a slash for a blade, a stab for a dagger, a pow for a mace", () => {
  assert.deepEqual(names(hitLooks("blade")), ["glint", "slash", "splat"]);
  assert.deepEqual(names(hitLooks("dagger")), ["glint", "stab", "splat"]);
  assert.deepEqual(names(hitLooks("spear")), ["glint", "stab", "splat"]);
  assert.deepEqual(names(hitLooks("axe", { type: "bludgeoning" })), ["glint", "pow"]);
  assert.deepEqual(names(hitLooks("staff")), ["glint", "pow"]);
  assert.deepEqual(names(hitLooks("shield")), ["glint", "pow"]);
  assert.deepEqual(names(hitLooks("bow")), ["glint", "pow", "splat"]);
  assert.deepEqual(names(hitLooks("thrown", { type: "piercing" })), ["glint", "stab", "splat"]);
  assert.deepEqual(names(hitLooks("claws")), ["glint", "slash", "slash", "slash", "splat"]);
  assert.deepEqual(names(hitLooks("bite")), ["glint", "pow", "splat"]);
  assert.deepEqual(names(hitLooks("food")), ["pow", "splat"]);
  assert.deepEqual(names(hitLooks("spell")), ["spell"]);
});

test("claws rake three slashes side by side across their stroke, one after the other", () => {
  const three = hitLooks("claws").filter((one) => one.look === "slash");
  const across = three.map((one) => one.across).sort((a, b) => a - b);
  assert.ok(across[1] - across[0] >= three[0].size * 0.35, "apart, not in one heap");
  assert.ok(across[2] - across[1] >= three[0].size * 0.35);
  assert.deepEqual(
    three.map((one) => one.delay),
    [0, 60, 120],
  );
  assert.ok(
    three.every((one) => one.steep),
    "a rake runs down, not across",
  );
});

test("the blood is red, a pie's splat is its cream and filling", () => {
  const blood = hitLooks("blade").find((one) => one.look === "splat");
  const pie = hitLooks("food").find((one) => one.look === "splat");
  assert.equal(blood.paint, "blood");
  assert.equal(pie.paint, "pie");
});

test("a critical hit is bigger, and always has its pow", () => {
  const plain = hitLooks("blade");
  const crit = hitLooks("blade", { crit: true });
  assert.ok(names(crit).includes("pow"));
  const size = (list, look) => list.find((one) => one.look === look).size;
  assert.ok(size(crit, "slash") > size(plain, "slash") * 1.2);
  assert.ok(size(hitLooks("staff", { crit: true }), "pow") > size(hitLooks("staff"), "pow") * 1.2);
});

test("a miss swishes past and puffs dust at the dodge; a shot or a throw lands in the ground", () => {
  assert.deepEqual(names(missLooks("blade")), ["whoosh", "puff"]);
  assert.deepEqual(names(missLooks("staff")), ["whoosh", "puff"]);
  assert.deepEqual(names(missLooks("bow")), ["puff"]);
  assert.deepEqual(names(missLooks("thrown")), ["puff"]);
  assert.deepEqual(names(missLooks("spell")), ["spell"]);
});

test("a bow looses an arrow; a throw throws a copy of what is in the hand", () => {
  const dagger = { rest: "forward", length: 0.3 };
  const javelin = { rest: "up", length: 1.0 };
  const pie = { rest: "flat", length: 0.3 };
  assert.deepEqual(flyerOf("bow", null), { thing: "arrow", spin: "point" });
  assert.deepEqual(flyerOf("bow", javelin), { thing: "arrow", spin: "point" });
  assert.deepEqual(flyerOf("thrown", dagger), { thing: "copy", spin: "tumble" });
  assert.deepEqual(flyerOf("thrown", javelin), { thing: "copy", spin: "point" });
  assert.deepEqual(flyerOf("food", pie), { thing: "copy", spin: "flat" });
  assert.deepEqual(flyerOf("spell", null), { thing: "orb", spin: "point" });
  assert.equal(flyerOf("blade", dagger), null);
  assert.throws(() => flyerOf("thrown", null), /nothing/);
});
