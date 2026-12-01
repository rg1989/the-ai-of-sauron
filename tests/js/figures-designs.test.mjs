import assert from "node:assert/strict";
import test from "node:test";

import {
  GROUND,
  OFFSETS,
  SLOTS,
  boneFor,
  designOf,
  heldList,
  lyingTurn,
  offsetFor,
  skinOf,
} from "../../web/js/board/figures/designs.js";

const catalog = {
  items: {
    pie: { name: "pie", slot: "hand", use: "food", skin: "pie-berry" },
    quarterstaff: { name: "quarterstaff", slot: "hand", use: "staff", skin: "staff-crystal" },
    ghost: { name: "ghost", slot: "hand", use: "food", skin: "no-such-skin" },
  },
  skins: {
    "pie-berry": {
      model: "props/Shield_Wooden.gltf",
      tint: "#c2763a",
      lean: -90,
      length: 0.28,
      grip: 0.5,
      rest: "flat",
    },
    "pie-dark": { model: "props/Shield_Wooden.gltf", tint: "#4a4f58", lean: -90, length: 0.28, rest: "flat" },
    "staff-crystal": { build: "staff", length: 1.05, grip: 0.42, rest: "up" },
  },
};

test("a held item takes its own skin, else its item's default skin", () => {
  assert.equal(skinOf({ item: "pie" }, catalog).id, "pie-berry");
  assert.equal(skinOf({ item: "pie", skin: "pie-dark" }, catalog).id, "pie-dark");
  assert.equal(skinOf({ item: "quarterstaff" }, catalog).build, "staff");
});

test("an unknown item or skin is an error, never a stand-in", () => {
  assert.throws(() => skinOf({ item: "banana" }, catalog), /item/);
  assert.throws(() => skinOf({ item: "ghost" }, catalog), /skin/);
  assert.throws(() => skinOf({ item: "pie", skin: "pie-gold" }, catalog), /skin/);
});

test("a skin's design: a kit model or a built shape, its tint, lean, length, grip and rest", () => {
  const pie = designOf(skinOf({ item: "pie" }, catalog));
  assert.equal(pie.model, "props/Shield_Wooden.gltf");
  assert.equal(pie.tint, 0xc2763a);
  assert.ok(Math.abs(pie.lean + Math.PI / 2) < 1e-9);
  assert.equal(pie.rest, "flat");
  const staff = designOf(skinOf({ item: "quarterstaff" }, catalog));
  assert.equal(staff.build, "staff");
  assert.equal(staff.tint, null);
  assert.equal(staff.lean, 0);
  assert.equal(staff.grip, 0.42);
  assert.equal(designOf(catalog.skins["pie-dark"]).grip, 0.5);
});

test("a skin built as none is shown by the figure's own model (armour): nothing to draw", () => {
  const none = designOf({ build: "none" });
  assert.equal(none.build, "none");
  assert.equal(none.model, null);
});

test("a skin's turn (degrees about x, y, z) stands up a model that came lying or tip down", () => {
  const plain = designOf({ model: "made/x.glb", length: 0.5, rest: "forward" });
  assert.deepEqual(plain.turn, [0, 0, 0]);
  const turned = designOf({ model: "made/x.glb", turn: [90, 0, -90], length: 0.5, rest: "forward" });
  assert.ok(Math.abs(turned.turn[0] - Math.PI / 2) < 1e-9);
  assert.equal(turned.turn[1], 0);
  assert.ok(Math.abs(turned.turn[2] + Math.PI / 2) < 1e-9);
  const both = designOf({ model: "made/x.glb", turn: [0, 180, 0], lean: -90, length: 0.5, rest: "side" });
  assert.ok(Math.abs(both.turn[1] - Math.PI) < 1e-9);
  assert.ok(Math.abs(both.lean + Math.PI / 2) < 1e-9); // the lean keeps working beside it
  assert.deepEqual(designOf({ build: "none" }).turn, [0, 0, 0]);
});

test("a turn that is not three numbers is an error", () => {
  assert.throws(() => designOf({ model: "m.glb", turn: [90, 0], length: 1, rest: "up" }), /turn/);
  assert.throws(() => designOf({ model: "m.glb", turn: "90", length: 1, rest: "up" }), /turn/);
  assert.throws(() => designOf({ model: "m.glb", turn: [0, "a", 0], length: 1, rest: "up" }), /turn/);
});

test("a staff skin may leave its crystal out (a plain spear)", () => {
  assert.equal(designOf({ build: "staff", crystal: false, length: 0.95, rest: "up" }).crystal, false);
  assert.equal(designOf({ build: "staff", length: 1, rest: "up" }).crystal, true);
});

test("a skin with no shape, no length or an unknown rest is an error", () => {
  assert.throws(() => designOf({ length: 1, rest: "up" }), /model or build/);
  assert.throws(() => designOf({ build: "staff", rest: "up" }), /length/);
  assert.throws(() => designOf({ build: "staff", length: 1, rest: "sideways" }), /rest/);
  assert.throws(() => designOf({ build: "wand", length: 1, rest: "up" }), /build/);
});

test("a slot rides on the bone the catalogue names; a static model has none", () => {
  const bones = { right: "R_Hand", left: "L_Hand", head: "Head", back: "Spine02" };
  assert.equal(boneFor("right", bones), "R_Hand");
  assert.equal(boneFor("back", bones), "Spine02");
  assert.equal(boneFor("right", {}), null);
  assert.throws(() => boneFor("tail", bones), /slot/);
});

test("a static model carries its props at fixed offsets, which its entry may move", () => {
  assert.deepEqual(offsetFor("right", {}), OFFSETS.right);
  assert.ok(OFFSETS.right[0] < 0 && OFFSETS.left[0] > 0); // it faces +Z: its right hand is on -X
  assert.deepEqual(offsetFor("right", { offsets: { right: [0, 0.5, 0.2] } }), [0, 0.5, 0.2]);
  for (const slot of SLOTS) assert.equal(OFFSETS[slot].length, 3);
});

test("what a figure holds and wears, one slot after another", () => {
  const holds = { left: { item: "pie" }, right: { item: "pie" } };
  const wears = { head: { item: "hat" } };
  assert.deepEqual(
    heldList(holds, wears).map((h) => h.slot),
    ["right", "left", "head"],
  );
  assert.deepEqual(heldList({}, {}), []);
  assert.deepEqual(heldList(undefined, undefined), []);
});

test("an item lies on the ground: a flat one as it is, a long one on its side", () => {
  assert.deepEqual(lyingTurn("flat"), [0, 0, 0]);
  assert.ok(Math.abs(lyingTurn("up")[2] - Math.PI / 2) < 1e-9);
  assert.ok(Math.abs(lyingTurn("forward")[2] - Math.PI / 2) < 1e-9);
  assert.ok(Math.abs(lyingTurn("side")[0] + Math.PI / 2) < 1e-9);
  assert.ok(GROUND > 0.5 && GROUND < 2);
});

test("worn armour (the body) is the figure's own model: no prop is drawn for it, and no error", () => {
  const holds = { right: { item: "dagger" } };
  const wears = { body: { item: "leather-armor", skin: "on-model" } };
  assert.deepEqual(
    heldList(holds, wears).map((h) => h.slot),
    ["right"],
  );
});
