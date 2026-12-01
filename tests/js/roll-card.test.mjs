// The roll card on the page: a miss shows its verdict and nothing after it. A null handed to append() is written
// out by a browser as the word "null" (seen on the play screen after "MISS": recordings/mine/after1/08-roll46).
import { test } from "node:test";
import assert from "node:assert/strict";
import { installDom, FakeElement } from "./fake-dom.mjs";

installDom();
const { makeRollCard } = await import("../../web/js/ui/dice.js");

const MISS = {
  what: "attack",
  label: "Gorp attacks Nina",
  dice: [5, 2],
  bonus: -3,
  total: 2,
  against: "AC 13",
  ok: false,
  damage: null,
};

test("a miss shows the title, the sum and the verdict, and nothing after it", () => {
  const root = new FakeElement("div");
  makeRollCard(root).show(MISS);
  assert.equal(root.children.length, 3);
  assert.equal(root.children[2].textContent, "MISS");
  assert.ok(!root.textContent.includes("null"));
});

test("a hit shows its damage after the verdict", () => {
  const root = new FakeElement("div");
  makeRollCard(root).show({ ...MISS, dice: [19], total: 16, ok: true, damage: 2 });
  assert.equal(root.children.length, 4);
  assert.equal(root.children[3].textContent, "2 damage");
});
