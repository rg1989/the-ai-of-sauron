import assert from "node:assert/strict";
import test from "node:test";

import {
  RISE,
  clipRoles,
  isTail,
  missingRoles,
  roleAt,
  slumpStep,
  spanOf,
  tailSway,
  walkPace,
} from "../../web/js/board/figures/clips.js";

test("the roles of a rigged model's clips, by name", () => {
  const robot = [
    "Dance",
    "Death",
    "Idle",
    "Jump",
    "No",
    "Punch",
    "Running",
    "Sitting",
    "Standing",
    "Walking",
    "WalkJump",
  ];
  assert.deepEqual(clipRoles(robot), { idle: 2, walk: 9, attack: 5, fall: 1 });
  const tripo = ["preset:idle", "preset:walk", "preset:slash", "preset:hurt", "preset:fall"];
  assert.deepEqual(clipRoles(tripo), { idle: 0, walk: 1, attack: 2, hit: 3, fall: 4 });
  assert.deepEqual(clipRoles(["fall", "hurt", "idle", "slash", "walk"]), {
    idle: 2,
    walk: 4,
    attack: 3,
    hit: 1,
    fall: 0,
  });
  assert.deepEqual(clipRoles(["preset:quadruped:walk"]), { walk: 0 });
  assert.deepEqual(clipRoles(["Armature|run", "Armature|jump"]), {});
  assert.deepEqual(clipRoles([]), {});
});

test("a block is not an attack and a jump is not a walk", () => {
  const kaykit = ["Death_A", "Hit_A", "Idle_A", "Walking_A", "Melee_1H_Attack_Chop", "Melee_Block_Attack"];
  assert.deepEqual(clipRoles(kaykit), { idle: 2, walk: 3, attack: 4, hit: 1, fall: 0 });
});

test("the roles the catalogue promises must be in the file", () => {
  assert.deepEqual(missingRoles(["idle", "walk", "attack"], { idle: 0, walk: 1, attack: 2 }), []);
  assert.deepEqual(missingRoles(["idle", "walk", "attack", "hit"], { idle: 0, walk: 1 }), ["attack", "hit"]);
  assert.deepEqual(missingRoles([], {}), []);
});

test("which clip plays: a fall over a hit over an attack over a walk over standing", () => {
  const all = { idle: 2000, walk: 1000, attack: 800, hit: 500, fall: 1500 };
  const calm = { down: false, walking: false, sinceHit: Infinity, sinceAttack: Infinity };
  assert.equal(roleAt(calm, all), "idle");
  assert.equal(roleAt({ ...calm, walking: true }, all), "walk");
  assert.equal(roleAt({ ...calm, walking: true, sinceAttack: 100 }, all), "attack");
  assert.equal(roleAt({ ...calm, sinceAttack: 900 }, all), "idle");
  assert.equal(roleAt({ ...calm, sinceAttack: 100, sinceHit: 100 }, all), "hit");
  assert.equal(roleAt({ ...calm, down: true, sinceHit: 100 }, all), "fall");
});

test("a role with no clip leaves the figurine motion", () => {
  const calm = { down: false, walking: false, sinceHit: Infinity, sinceAttack: Infinity };
  assert.equal(roleAt({ ...calm, down: true }, { idle: 2000 }), null);
  assert.equal(roleAt({ ...calm, walking: true }, { idle: 2000 }), "idle");
  assert.equal(roleAt(calm, {}), null);
});

test("an emote clip plays only when nothing else does", () => {
  const lengths = { idle: 15000, walk: 2300, attack: 1400, hit: 1000, fall: 3000, emote: 4000 };
  const calm = { down: false, walking: false, sinceHit: -1, sinceAttack: -1, sinceUp: -1, sinceEmote: 500 };
  assert.equal(roleAt(calm, lengths), "emote");
  assert.equal(roleAt({ ...calm, walking: true }, lengths), "walk");
  assert.equal(roleAt({ ...calm, sinceHit: 100 }, lengths), "hit");
  assert.equal(roleAt({ ...calm, sinceEmote: 4100 }, lengths), "idle");
});

test("a long attack or hit clip plays only its strike or flinch", () => {
  assert.deepEqual(spanOf("attack", 6600), [900, 2300]);
  assert.deepEqual(spanOf("hit", 13870), [0, 1000]);
  assert.deepEqual(spanOf("attack", 900), [0, 900]);
  assert.deepEqual(spanOf("idle", 15370), [0, 15370]);
});

test("a tail sways a little at each bone, the tip lagging the root", () => {
  assert.ok(isTail("tripo::Tail_3") && isTail("tail_01") && !isTail("tripo::Spine_2"));
  for (let t = 0; t < 3000; t += 97) assert.ok(Math.abs(tailSway(t, 4)) <= (3.5 * Math.PI) / 180 + 1e-9);
  assert.equal(tailSway(0, 0), 0);
  assert.ok(tailSway(0, 3) < 0);
});

test("the walk clip's speed follows the walk, within bounds", () => {
  assert.equal(walkPace(1.4, 1000), 1);
  assert.equal(walkPace(0.1, 1100), 0.6);
  assert.equal(walkPace(20, 1100), 2.5);
  assert.equal(walkPace(0, 1100), 1);
});

test("a figure that gets up plays its fall clip backwards first", () => {
  const lengths = { idle: 2000, fall: 3000 };
  const up = { down: false, walking: false, sinceHit: Infinity, sinceAttack: Infinity };
  assert.equal(roleAt({ ...up, sinceUp: 100 }, lengths), "rise");
  assert.equal(roleAt({ ...up, sinceUp: RISE }, lengths), "idle");
  assert.equal(roleAt({ ...up, sinceUp: 100 }, { idle: 2000 }), "idle");
});

test("a slump takes its time down and back up", () => {
  assert.equal(slumpStep(0, true, 350), 0.5);
  assert.equal(slumpStep(0.9, true, 350), 1);
  assert.equal(slumpStep(1, false, 350), 0.5);
  assert.equal(slumpStep(0, true, Infinity), 1);
});
