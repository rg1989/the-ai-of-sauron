import assert from "node:assert/strict";
import test from "node:test";

import {
  MOVES,
  blowOf,
  gripAt,
  handFor,
  lengthOf,
  poseAt,
  releases,
  weaponMoveOf,
} from "../../web/js/board/figures/weapon-moves.js";

const ITEMS = {
  quarterstaff: { use: "staff", stats: { props: ["versatile"] } },
  dagger: { use: "dagger", stats: { props: ["finesse", "light", "thrown"] } },
  javelin: { use: "thrown", stats: { props: ["thrown"] } },
  shortbow: { use: "bow", stats: { props: ["ammunition"] } },
  shield: { use: "shield", stats: {} },
  mace: { use: "axe", stats: { props: [] } },
};

test("each use of a weapon has its move: a staff and an axe chop, a dagger and a spear thrust", () => {
  assert.equal(weaponMoveOf("staff"), "chop");
  assert.equal(weaponMoveOf("axe"), "chop");
  assert.equal(weaponMoveOf("blade"), "cut");
  assert.equal(weaponMoveOf("dagger"), "thrust");
  assert.equal(weaponMoveOf("spear"), "thrust");
  assert.equal(weaponMoveOf("bow"), "draw");
  assert.equal(weaponMoveOf("thrown"), "throw");
  assert.equal(weaponMoveOf("food"), "throw");
  assert.equal(weaponMoveOf("shield"), "bash");
  assert.equal(weaponMoveOf("unarmed"), "punch");
  assert.equal(weaponMoveOf("claws"), "swipe");
  assert.equal(weaponMoveOf("spell"), null);
  assert.throws(() => weaponMoveOf("banana"), /use/);
});

test("every move goes back, comes through at its blow, and ends where it began", () => {
  for (const name of Object.keys(MOVES)) {
    const blow = blowOf(name);
    assert.ok(blow > 150 && blow < 800, `${name} blow ${blow}`);
    assert.ok(lengthOf(name) > blow + 150, `${name} ends after its blow`);
    const start = poseAt(name, 0, "up");
    const end = poseAt(name, lengthOf(name), "up");
    const after = poseAt(name, lengthOf(name) + 500, "up");
    for (const pose of [start, after]) {
      assert.deepEqual(pose.turn, [0, 0, 0], name);
      assert.deepEqual(pose.shift, [0, 0, 0], name);
      assert.deepEqual(pose.squash, [1, 1, 1], name);
    }
    for (const k of [0, 1, 2]) assert.ok(Math.abs(Math.cos(end.arm[k]) - 1) < 1e-9, `${name} arm at rest`);
  }
});

test("a chop lifts the weapon back over the shoulder, then brings it down forward at the blow", () => {
  const blow = blowOf("chop");
  const wound = poseAt("chop", blow * 0.6, "up");
  const struck = poseAt("chop", blow, "up");
  assert.ok(wound.turn[0] < -0.8, "the tip goes back");
  assert.ok(wound.shift[1] > 0.15, "the weapon goes up");
  assert.ok(struck.turn[0] > 0.5, "the tip comes forward and down");
  assert.ok(struck.shift[2] > 0.1, "the weapon comes forward");
});

test("a thrust levels a long weapon held upright and drives it forward", () => {
  const blow = blowOf("thrust");
  const spear = poseAt("thrust", blow, "up");
  const dagger = poseAt("thrust", blow, "forward");
  assert.ok(Math.abs(spear.turn[0] - Math.PI / 2) < 0.2, "a spear points forward");
  assert.ok(Math.abs(dagger.turn[0]) < 0.2, "a dagger already points forward");
  assert.ok(spear.shift[2] > poseAt("thrust", blow * 0.5, "up").shift[2] + 0.2, "it drives forward");
});

test("a bow is raised to the line, drawn with a short squash and snaps back at the release", () => {
  const blow = blowOf("draw");
  const drawn = poseAt("draw", blow - 40, "up");
  const loosed = poseAt("draw", blow + 120, "up");
  assert.ok(drawn.shift[1] > 0.15, "raised to the chest");
  assert.ok(drawn.squash[1] < 0.92 && drawn.squash[0] > 1.25, "bent deep enough to see while drawn");
  assert.ok(Math.abs(loosed.squash[1] - 1) < 0.08, "back to its shape after the release");
  assert.ok(drawn.arm[0] < -1.1, "the bow arm is raised to the line");
  assert.ok(drawn.other[0] < -0.6, "the other hand is at the string");
});

test("a throw goes back over the shoulder and comes over the top", () => {
  const blow = blowOf("throw");
  const back = poseAt("throw", blow * 0.7, "forward");
  const out = poseAt("throw", blow, "forward");
  assert.ok(back.turn[0] < -1, "the weapon points back over the shoulder");
  assert.ok(Math.sin(back.arm[0]) > 0.4 && -Math.cos(back.arm[0]) > 0.3, "the arm up and back");
  assert.ok(Math.sin(out.arm[0]) < -0.5, "the arm forward at the release");
});

test("only a bow and a throw let a thing go at the blow", () => {
  assert.equal(releases("draw"), true);
  assert.equal(releases("throw"), true);
  for (const name of ["chop", "cut", "thrust", "bash", "punch", "swipe"]) assert.equal(releases(name), false);
});

test("the grip eases from the hand into the move and back, never a jump", () => {
  const end = lengthOf("chop");
  assert.equal(gripAt("chop", 0), 0);
  assert.equal(gripAt("chop", blowOf("chop")), 1);
  assert.equal(gripAt("chop", end), 0);
  assert.ok(gripAt("chop", 30) > 0 && gripAt("chop", 30) < 1);
});

test("the hand that moves is the one that holds the weapon of that use", () => {
  assert.equal(handFor("bow", { right: { item: "dagger" }, left: { item: "shortbow" } }, ITEMS), "left");
  assert.equal(handFor("staff", { right: { item: "quarterstaff" } }, ITEMS), "right");
  assert.equal(handFor("shield", { right: { item: "mace" }, left: { item: "shield" } }, ITEMS), "left");
  assert.equal(handFor("axe", { right: { item: "mace" }, left: { item: "shield" } }, ITEMS), "right");
  assert.equal(handFor("thrown", { left: { item: "javelin" } }, ITEMS), "left");
  assert.equal(handFor("thrown", { right: { item: "dagger" } }, ITEMS), "right");
  assert.equal(handFor("unarmed", {}, ITEMS), "right");
  assert.equal(handFor("claws", undefined, ITEMS), "right");
});

test("the upper arm is found on every skeleton we have, never the forearm", async () => {
  const { UPPER_ARM } = await import("../../web/js/board/figures/weapon-moves.js");
  for (const name of [
    "CC_Base_R_Upperarm_049",
    "tripoR_UpperArm_12",
    "upper_arm.R",
    "mixamorigRightArm",
    "mixamorig:LeftArm",
  ])
    assert.ok(UPPER_ARM.test(name), name);
  for (const name of [
    "mixamorigRightForeArm",
    "mixamorigRightHand",
    "mixamorigRightShoulder",
    "CC_Base_R_Forearm_050",
  ])
    assert.ok(!UPPER_ARM.test(name), name);
});
