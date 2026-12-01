// The generic picker's rules (docs/heroes.md section 2, pending): choose count of the options, or share out points
// with each option at most its `most`; the prepared-spell picker chooses up to its count; the level command sends
// every pick's answer at once.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  allDone,
  levelBody,
  pickDone,
  progress,
  shift,
  startAnswers,
  toggle,
} from "../../web/js/ui/heroes/picks.js";

const spells = {
  id: "spells",
  label: "Two spells",
  count: 2,
  options: [
    { id: "sleep", name: "Sleep" },
    { id: "thunderwave", name: "Thunderwave" },
    { id: "false-life", name: "False Life" },
  ],
};
const style = {
  id: "style",
  label: "Fighting Style",
  count: 1,
  options: [{ id: "defense" }, { id: "archery" }],
};
const asi = {
  id: "asi",
  label: "Ability Score Improvement",
  points: 2,
  options: [
    { id: "str", most: 2 },
    { id: "cha", most: 1 },
  ],
};

test("the answers start empty, or with a pick's own chosen ids", () => {
  assert.deepEqual(startAnswers([spells, asi]), { spells: [], asi: {} });
  assert.deepEqual(startAnswers([{ ...spells, chosen: ["sleep"] }]), { spells: ["sleep"] });
});

test("a count pick switches options on and off, never more than its count", () => {
  let answer = toggle(spells, [], "sleep");
  answer = toggle(spells, answer, "thunderwave");
  assert.deepEqual(toggle(spells, answer, "false-life"), ["sleep", "thunderwave"]);
  assert.deepEqual(toggle(spells, answer, "sleep"), ["thunderwave"]);
  assert.equal(progress(spells, answer), "2 of 2 chosen");
  assert.ok(pickDone(spells, answer));
  assert.ok(!pickDone(spells, ["sleep"]));
});

test("a pick of one swaps its option", () => {
  assert.deepEqual(toggle(style, ["defense"], "archery"), ["archery"]);
});

test("a points pick shares out its points, each option at most its most", () => {
  let answer = shift(asi, {}, "cha", 1);
  assert.deepEqual(shift(asi, answer, "cha", 1), { cha: 1 });
  answer = shift(asi, answer, "str", 1);
  assert.deepEqual(answer, { cha: 1, str: 1 });
  assert.deepEqual(shift(asi, answer, "str", 1), answer, "no point is left");
  assert.ok(pickDone(asi, answer));
  assert.equal(progress(asi, answer), "All 2 points given");
  answer = shift(asi, answer, "cha", -1);
  assert.deepEqual(answer, { str: 1 });
  assert.equal(progress(asi, answer), "1 point left");
  assert.deepEqual(shift(asi, {}, "str", -1), {});
});

test("an up-to pick is done with fewer than its count", () => {
  const prepare = { ...spells, upTo: true };
  assert.ok(pickDone(prepare, ["sleep"]));
  assert.ok(pickDone(prepare, []));
});

test("all the picks are done, and the level command carries every answer", () => {
  const answers = { spells: ["sleep", "false-life"], asi: { str: 2 } };
  assert.ok(allDone([spells, asi], answers));
  assert.ok(!allDone([spells, asi], { spells: ["sleep"], asi: { str: 2 } }));
  assert.deepEqual(levelBody(3, [spells, asi], answers), {
    seat: 3,
    picks: { spells: ["sleep", "false-life"], asi: { str: 2 } },
  });
});

test("an option the board cannot run yet says so apart from its text", async () => {
  const { optionWords } = await import("../../web/js/ui/heroes/picks.js");
  assert.deepEqual(optionWords({ text: "Level 1 evocation. A cone of flame. (not in play yet)" }), {
    text: "Level 1 evocation. A cone of flame.",
    later: true,
  });
  assert.deepEqual(optionWords({ text: "Intelligence" }), { text: "Intelligence", later: false });
  assert.deepEqual(optionWords({}), { text: "", later: false });
});

test("the picker keeps its cards after a choice: only their state changes (scroll and focus stay)", async () => {
  const { installDom, el } = await import("./fake-dom.mjs");
  const { makePicker } = await import("../../web/js/ui/heroes/picker.js");
  installDom();
  const root = el();
  const seen = [];
  const picker = makePicker(root, [spells, asi], startAnswers([spells, asi]), (a) => seen.push(a));
  const before = root.querySelectorAll(".pk-opt");
  before[1].click();
  const after = root.querySelectorAll(".pk-opt");
  assert.equal(after.length, 3);
  assert.ok(
    after.every((card, i) => card === before[i]),
    "the same cards",
  );
  assert.equal(after[1].classList.contains("on"), true);
  assert.equal(after[1].attributes["aria-pressed"], "true");
  assert.equal(root.querySelectorAll(".pk-progress")[0].textContent, "1 of 2 chosen");
  const plus = root.querySelectorAll(".pk-step")[1];
  plus.click();
  assert.equal(root.querySelectorAll(".pk-step")[1], plus);
  assert.equal(root.querySelectorAll(".pk-n")[0].textContent, "+1");
  assert.deepEqual(picker.answers(), { spells: ["thunderwave"], asi: { str: 1 } });
  assert.equal(seen.length, 2);
});
